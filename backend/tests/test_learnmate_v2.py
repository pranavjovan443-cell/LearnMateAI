import io
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.deps import get_db
from app.core.database import Base
from app.core.security import get_password_hash
from app.main import app, seed_initial_data
from app.models.models import StudyTask, User

TEST_DB_URL = "sqlite:///./test_learnmate_v2.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
with TestingSession() as _seed_db:
    seed_initial_data(_seed_db)


def override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
client = TestClient(app)


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_unauthenticated_rejected():
    r = client.get("/api/v1/dashboard/overview")
    assert r.status_code == 401
    r2 = client.get("/api/v1/admin/overview")
    assert r2.status_code == 401


def test_full_auth_lifecycle_and_rbac():
    # Register new student
    reg = client.post("/api/v1/auth/register", json={
        "email": "maya@example.com",
        "password": "password123",
        "full_name": "Maya Lin",
        "course": "Computer Science",
    })
    assert reg.status_code == 201
    data = reg.json()
    access = data["access_token"]
    refresh = data["refresh_token"]

    # Refresh token rotates
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert ref.status_code == 200
    assert ref.json()["refresh_token"] != refresh
    # Old refresh token must now fail
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": refresh}).status_code == 401
    access = ref.json()["access_token"]

    # Onboarding
    onb = client.post("/api/v1/auth/onboarding", headers=_auth_header(access), json={
        "education_level": "Undergraduate",
        "course": "Computer Science",
        "semester": "Semester 6",
        "target_exam": "Placements",
        "career_target": "Backend Engineer",
        "learning_style": "hands_on",
        "default_teaching_mode": "socratic",
        "daily_goal_minutes": 90,
        "weekly_available_hours": 18,
        "preferred_languages": ["python", "sql", "cpp"],
        "primary_goal": "Master distributed systems and SQL",
    })
    assert onb.status_code == 200
    assert onb.json()["onboarding_completed"] is True

    # Student blocked from admin endpoints
    assert client.get("/api/v1/admin/overview", headers=_auth_header(access)).status_code == 403

    # Forgot & Reset password flow
    fg = client.post("/api/v1/auth/forgot-password", json={"email": "maya@example.com"})
    assert fg.status_code == 200
    reset_tok = fg.json()["dev_reset_token"]
    rst = client.post("/api/v1/auth/reset-password", json={"reset_token": reset_tok, "new_password": "newpassword123"})
    assert rst.status_code == 200
    # Login with new password succeeds
    login = client.post("/api/v1/auth/login", json={"email": "maya@example.com", "password": "newpassword123"})
    assert login.status_code == 200

    # Admin login succeeds & accesses admin console
    adm = client.post("/api/v1/auth/login", json={"email": "admin@learnmate.ai", "password": "admin12345"})
    assert adm.status_code == 200
    adm_hdr = _auth_header(adm.json()["access_token"])
    ov = client.get("/api/v1/admin/overview", headers=adm_hdr)
    assert ov.status_code == 200
    assert ov.json()["total_users"] >= 2
    assert client.get("/api/v1/admin/audit-logs", headers=adm_hdr).status_code == 200


def test_multi_agent_memory_and_rag():
    login = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "password123"})
    hdr = _auth_header(login.json()["access_token"])

    # Upload document & verify page citations
    content = b"PostgreSQL uses Multi-Version Concurrency Control (MVCC) so readers never block writers.\fB+ Trees store sorted keys in linked leaf pages for efficient range scans."
    up = client.post(
        "/api/v1/documents/upload",
        headers=hdr,
        files={"file": ("dbms_notes.txt", io.BytesIO(content), "text/plain")},
    )
    assert up.status_code == 201
    doc = up.json()
    assert doc["page_count"] == 2
    assert doc["chunks_count"] >= 2

    ask = client.post(f"/api/v1/documents/{doc['id']}/ask", headers=hdr, json={"question": "How does PostgreSQL handle readers and writers?"})
    assert ask.status_code == 200
    assert len(ask.json()["citations"]) >= 1
    assert ask.json()["citations"][0]["page_number"] == 1

    # Memory agent auto-saves goal
    chat = client.post("/api/v1/chat/query", headers=hdr, json={
        "prompt": "My goal is to master B+ Trees and MVCC",
        "level": "socratic",
    })
    assert chat.status_code == 200
    assert len(chat.json()["latest_meta"]["memories_saved"]) >= 1

    # Analytics agent routing
    an = client.post("/api/v1/chat/query", headers=hdr, json={"prompt": "Show my progress and mastery analytics"})
    assert an.status_code == 200
    assert an.json()["latest_meta"]["agent_used"] == "analytics"

    # Memories persisted
    mems = client.get("/api/v1/intelligence/memories", headers=hdr)
    assert mems.status_code == 200
    assert len(mems.json()) >= 1


def test_coding_sandbox_multi_language_and_security():
    login = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "password123"})
    hdr = _auth_header(login.json()["access_token"])

    # Python real execution
    py = client.post("/api/v1/coding/execute", headers=hdr, json={"language": "python", "code": "print(sum([1, 2, 3, 4]))"})
    assert py.status_code == 200
    assert py.json()["success"] is True
    assert py.json()["stdout"].strip() == "10"

    # JavaScript real execution
    js = client.post("/api/v1/coding/execute", headers=hdr, json={"language": "javascript", "code": "console.log(6 * 7);"})
    assert js.status_code == 200
    assert js.json()["success"] is True
    assert js.json()["stdout"].strip() == "42"

    # SQL in-memory execution
    sq = client.post("/api/v1/coding/execute", headers=hdr, json={"language": "sql", "code": "SELECT name, gpa FROM students WHERE major='CS' ORDER BY gpa DESC;"})
    assert sq.status_code == 200
    assert sq.json()["success"] is True
    assert "Maya" in sq.json()["stdout"]

    # Security block on dangerous import
    blk = client.post("/api/v1/coding/execute", headers=hdr, json={"language": "python", "code": "import os\nprint(os.listdir('.'))"})
    assert blk.status_code == 200
    assert blk.json()["success"] is False
    assert "Blocked" in blk.json()["stderr"]

    # Project CRUD
    pr = client.post("/api/v1/coding/projects", headers=hdr, json={"title": "My Binary Search", "language": "python", "code": "print('ok')"})
    assert pr.status_code == 200
    assert len(client.get("/api/v1/coding/projects", headers=hdr).json()) >= 1
    assert client.delete(f"/api/v1/coding/projects/{pr.json()['id']}", headers=hdr).status_code == 200


def test_sm2_flashcards_planner_placement_and_intelligence():
    login = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "password123"})
    hdr = _auth_header(login.json()["access_token"])

    # SM-2 Flashcard review updates interval
    card = client.post("/api/v1/flashcards/", headers=hdr, json={"front": "What is ACID?", "back": "Atomicity, Consistency, Isolation, Durability"}).json()
    rev = client.post(f"/api/v1/flashcards/{card['id']}/review", headers=hdr, json={"rating": "good"})
    assert rev.status_code == 200
    assert rev.json()["interval_days"] == 1
    assert rev.json()["repetitions"] == 1

    # Planner + overdue auto-reschedule
    yesterday = (datetime.now(timezone.utc).date() - timedelta(days=2)).isoformat()
    client.post("/api/v1/study-plans/tasks", headers=hdr, json={"title": "Overdue Task", "due_date": yesterday, "priority": "high"})
    resched = client.post("/api/v1/study-plans/tasks/auto-reschedule", headers=hdr)
    assert resched.status_code == 200
    assert resched.json()["rescheduled_count"] >= 1

    # Placement mock interview
    iv = client.post("/api/v1/placement/interviews/start", headers=hdr, json={"track": "sql", "difficulty": "Medium"})
    assert iv.status_code == 201
    sid = iv.json()["id"]
    for _ in range(5):
        ans = client.post(f"/api/v1/placement/interviews/{sid}/answer", headers=hdr, json={
            "answer": "WHERE filters rows before GROUP BY while HAVING filters aggregates. Use indexing carefully for ACID transactions and joins."
        })
        assert ans.status_code == 200
    assert ans.json()["status"] == "completed"
    assert ans.json()["overall_score"] > 0

    # Transparent dashboard metrics reflect real persisted activity
    dash = client.get("/api/v1/dashboard/overview", headers=hdr).json()
    assert dash["ai_provider"]["provider"] in ("local_engine", "gemini", "openai", "custom")
    assert dash["mastery_summary"]["has_measured_data"] is True
    assert len(client.get("/api/v1/intelligence/knowledge-graph", headers=hdr).json()["nodes"]) > 0
    assert "mermaid" in client.post("/api/v1/intelligence/whiteboard", headers=hdr, json={"topic": "B+ Trees"}).json()
    assert "Host A" in client.post("/api/v1/intelligence/podcast", headers=hdr, json={"title": "MVCC", "notes": "Readers do not block writers in MVCC."}).json()["script"]
