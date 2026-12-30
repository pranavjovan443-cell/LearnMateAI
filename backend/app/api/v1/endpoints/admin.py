from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_db
from app.core.cache import cache
from app.models.models import (
    AuditLog,
    CodingSubmission,
    Conversation,
    Document,
    InterviewSession,
    QuizAttempt,
    User,
)
from app.services.orchestrator import active_llm_provider

router = APIRouter()


class AdminUserUpdateRequest(BaseModel):
    role: str = "student"
    is_active: bool = True


@router.get("/overview")
def admin_overview(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    return {
        "total_users": db.query(User).count(),
        "active_users": db.query(User).filter(User.is_active == True).count(),  # noqa: E712
        "admin_users": db.query(User).filter(User.role == "admin").count(),
        "total_conversations": db.query(Conversation).count(),
        "total_documents": db.query(Document).count(),
        "total_quiz_attempts": db.query(QuizAttempt).count(),
        "total_coding_submissions": db.query(CodingSubmission).count(),
        "total_interviews": db.query(InterviewSession).count(),
        "cache_backend": cache.mode,
        "ai_provider": active_llm_provider(),
    }


@router.get("/users")
def list_users(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_active": u.is_active,
            "course": u.course,
            "onboarding_completed": bool(u.onboarding_completed),
            "created_at": u.created_at,
            "last_login_at": u.last_login_at,
        }
        for u in users
    ]


@router.patch("/users/{user_id}")
def update_user_role_status(
    user_id: int,
    body: AdminUserUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    if body.role not in ("student", "admin"):
        raise HTTPException(status_code=400, detail="Role must be 'student' or 'admin'.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.role = body.role
    user.is_active = body.is_active
    db.add(AuditLog(user_id=admin.id, event_type="admin.user_updated", detail=f"user={user.id} role={body.role} active={body.is_active}"))
    db.commit()
    return {"id": user.id, "role": user.role, "is_active": user.is_active}


@router.get("/audit-logs")
def list_audit_logs(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(60).all()
    return [
        {
            "id": l.id,
            "user_id": l.user_id,
            "event_type": l.event_type,
            "detail": l.detail,
            "ip_address": l.ip_address,
            "status_code": l.status_code,
            "created_at": l.created_at,
        }
        for l in logs
    ]
