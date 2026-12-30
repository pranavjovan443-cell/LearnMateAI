import asyncio
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.api.v1.api import api_router
from app.api.v1.endpoints import ai_routes
from app.core.cache import cache
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine, ensure_schema_columns
from app.core.security import get_password_hash
from app.models.models import CodingProblem, User, UserPreference, UserProfile
from app.services.orchestrator import AGENTS_CATALOG, AgentOrchestrator, active_llm_provider
from app.services.placement_catalog import SEED_CODING_PROBLEMS
from app.services.subject_seed import seed_default_subjects_for_user

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("learnmate")

# Create all tables & safely upgrade any legacy SQLite columns
Base.metadata.create_all(bind=engine)
ensure_schema_columns(engine)


def seed_initial_data(db: Session) -> None:
    """Seeds demo student, admin account, subjects, and coding lab catalog if missing."""
    demo_student = db.query(User).filter(User.email == "student@example.com").first()
    if not demo_student:
        demo_student = User(
            email="student@example.com",
            hashed_password=get_password_hash("password123"),
            full_name="Alex Rivera",
            role="student",
            education_level="Undergraduate",
            course="Computer Science",
            semester="Semester 4",
            target_exam="End Term & Placement Prep",
            daily_goal_minutes=60,
            onboarding_completed=True,
        )
        db.add(demo_student)
        db.commit()
        db.refresh(demo_student)
        db.add(UserProfile(user_id=demo_student.id, career_target="Software Engineer", preferred_languages=["python", "cpp", "sql"]))
        db.add(UserPreference(user_id=demo_student.id, theme="dark", default_teaching_mode="beginner"))
        db.commit()

    admin_user = db.query(User).filter(User.email == "admin@learnmate.ai").first()
    if not admin_user:
        admin_user = User(
            email="admin@learnmate.ai",
            hashed_password=get_password_hash("admin12345"),
            full_name="LEARNMATE Admin",
            role="admin",
            education_level="Staff",
            course="Platform Engineering",
            semester="N/A",
            target_exam="Platform Reliability",
            daily_goal_minutes=30,
            onboarding_completed=True,
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        db.add(UserProfile(user_id=admin_user.id, career_target="Platform Administrator"))
        db.add(UserPreference(user_id=admin_user.id, theme="dark"))
        db.commit()

    seed_default_subjects_for_user(db, demo_student.id)

    existing_titles = {p.title for p in db.query(CodingProblem).all()}
    for item in SEED_CODING_PROBLEMS:
        if item["title"] not in existing_titles:
            db.add(CodingProblem(**item))
    db.commit()


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    with SessionLocal() as db:
        seed_initial_data(db)
    logger.info("LEARNMATE AI v%s ready (cache=%s, ai=%s)", settings.VERSION, cache.mode, active_llm_provider()["provider"])
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.TAGLINE,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

# Seed immediately at module load for TestClient compatibility
with SessionLocal() as _db:
    seed_initial_data(_db)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    start = time.perf_counter()
    path = request.url.path

    # Apply rate limit to API routes (skip health check & static)
    if path.startswith(settings.API_V1_STR) and not path.endswith("/health"):
        client_ip = request.client.host if request.client else "unknown"
        is_ai = any(seg in path for seg in ("/chat/query", "/quizzes/generate", "/intelligence/research"))
        limit = settings.AI_REQUESTS_PER_MINUTE if is_ai else settings.RATE_LIMIT_PER_MINUTE
        bucket = f"{'ai' if is_ai else 'api'}:{client_ip}"
        allowed, remaining = cache.check_rate_limit(bucket, limit, window_seconds=60)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please wait briefly before retrying."},
            )
    else:
        remaining = settings.RATE_LIMIT_PER_MINUTE

    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 1)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-Response-Time-Ms"] = str(elapsed_ms)
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please check server logs."},
    )


app.include_router(api_router, prefix=settings.API_V1_STR)
app.include_router(ai_routes.router, prefix="/api/ai", tags=["AI Intelligence Engine"])


@app.websocket(f"{settings.API_V1_STR}/ws/tutor")
async def websocket_tutor(ws: WebSocket):
    """Real-time streaming WebSocket endpoint for the multi-agent AI tutor."""
    await ws.accept()
    try:
        while True:
            raw = await ws.receive_text()
            data = json.loads(raw)
            token = data.get("token", "")
            prompt = (data.get("prompt") or "").strip()
            mode = data.get("mode", "beginner")
            agent = data.get("agent")

            if not token:
                await ws.send_json({"type": "error", "detail": "Authentication token required."})
                continue

            try:
                payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
                user_id = int(payload.get("sub"))
            except (JWTError, ValueError, TypeError):
                await ws.send_json({"type": "error", "detail": "Invalid or expired token."})
                continue

            with SessionLocal() as db:
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    await ws.send_json({"type": "error", "detail": "User not found."})
                    continue
                result = AgentOrchestrator.run(db, user, prompt, mode=mode, requested_agent=agent)

            await ws.send_json({"type": "start", "agent_used": result["agent_used"], "provider": result["provider"]})
            content = result["content"]
            chunk_size = 48
            for i in range(0, len(content), chunk_size):
                await ws.send_json({"type": "delta", "text": content[i : i + chunk_size]})
                await asyncio.sleep(0.01)
            await ws.send_json({"type": "done", "result": result})
    except WebSocketDisconnect:
        return


@app.get("/health", tags=["Health Check"])
def health_check():
    return {
        "status": "ok",
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "cache_backend": cache.mode,
        "ai_provider": active_llm_provider(),
        "sandbox_mode": settings.SANDBOX_MODE,
        "agents_count": len(AGENTS_CATALOG),
    }


# Serve built React SPA when present (Docker ./frontend_dist or local ../frontend/dist)
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CANDIDATE_DISTS = [
    os.path.join(_BASE_DIR, "frontend_dist"),
    os.path.join(os.path.dirname(_BASE_DIR), "frontend", "dist"),
]
_FRONTEND_DIST = next((p for p in _CANDIDATE_DISTS if os.path.isdir(p)), None)

if _FRONTEND_DIST:
    _assets_dir = os.path.join(_FRONTEND_DIST, "assets")
    if os.path.isdir(_assets_dir):
        app.mount("/assets", StaticFiles(directory=_assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith(("api/", "docs", "redoc", "openapi.json", "health")):
            raise HTTPException(status_code=404, detail="Not found")
        target = os.path.abspath(os.path.join(_FRONTEND_DIST, full_path))
        if target.startswith(os.path.abspath(_FRONTEND_DIST)) and os.path.isfile(target):
            return FileResponse(target)
        index_file = os.path.join(_FRONTEND_DIST, "index.html")
        if os.path.isfile(index_file):
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend build not found")
