from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.config import settings
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    get_password_hash,
    hash_token,
    sanitize_text,
    verify_password,
)
from app.models.models import (
    AuditLog,
    LearningGoal,
    LearningMemory,
    PasswordResetToken,
    User,
    UserPreference,
    UserProfile,
    UserSession,
)
from app.services.email_service import is_smtp_configured, send_password_reset_email
from app.services.subject_seed import seed_default_subjects_for_user

router = APIRouter()


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    education_level: Optional[str] = "Undergraduate"
    course: Optional[str] = "Computer Science"
    semester: Optional[str] = "Semester 4"
    target_exam: Optional[str] = "End Term Exams"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    reset_token: str
    new_password: str


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    education_level: Optional[str] = None
    course: Optional[str] = None
    semester: Optional[str] = None
    target_exam: Optional[str] = None
    daily_goal_minutes: Optional[int] = None
    bio: Optional[str] = None
    institution: Optional[str] = None
    career_target: Optional[str] = None
    preferred_languages: Optional[List[str]] = None
    weekly_available_hours: Optional[float] = None
    resume_text: Optional[str] = None


class PreferencesUpdateRequest(BaseModel):
    default_teaching_mode: Optional[str] = None
    learning_style: Optional[str] = None
    preferred_pace: Optional[str] = None
    daily_reminder_time: Optional[str] = None
    voice_enabled: Optional[bool] = None
    tts_rate: Optional[float] = None
    focus_pomodoro_minutes: Optional[int] = None
    theme: Optional[str] = None
    email_notifications: Optional[bool] = None


class OnboardingRequest(BaseModel):
    education_level: str = "Undergraduate"
    course: str = "Computer Science"
    semester: str = "Semester 4"
    target_exam: str = "Technical Placements"
    career_target: str = "Software Engineer"
    learning_style: str = "visual_hands_on"
    default_teaching_mode: str = "beginner"
    daily_goal_minutes: int = 60
    weekly_available_hours: float = 14.0
    preferred_languages: List[str] = ["python", "sql", "cpp"]
    primary_goal: Optional[str] = None


def _issue_session_tokens(db: Session, user: User, request: Request) -> Dict[str, Any]:
    access_token = create_access_token(subject=str(user.id), role=user.role)
    raw_refresh = generate_opaque_token(36)
    session = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(raw_refresh),
        user_agent=(request.headers.get("user-agent") or "Browser Client")[:250],
        ip_address=(request.client.host if request.client else ""),
        expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(session)
    user.last_login_at = utcnow()
    db.commit()
    return {
        "access_token": access_token,
        "refresh_token": raw_refresh,
        "token_type": "bearer",
        "session_id": session.id,
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "course": user.course,
            "education_level": user.education_level,
            "semester": user.semester,
            "target_exam": user.target_exam,
            "daily_goal_minutes": user.daily_goal_minutes,
            "onboarding_completed": bool(user.onboarding_completed),
        },
    }


def _ensure_profile_and_prefs(db: Session, user: User) -> tuple[UserProfile, UserPreference]:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        profile = UserProfile(user_id=user.id, preferred_languages=["python", "javascript", "sql"])
        db.add(profile)
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not prefs:
        prefs = UserPreference(user_id=user.id)
        db.add(prefs)
    db.commit()
    db.refresh(profile)
    db.refresh(prefs)
    return profile, prefs


def _log_audit(db: Session, user_id: Optional[int], event: str, detail: str, request: Request, status_code: int = 200) -> None:
    db.add(
        AuditLog(
            user_id=user_id,
            event_type=event,
            detail=detail[:400],
            ip_address=(request.client.host if request.client else ""),
            status_code=status_code,
        )
    )
    db.commit()


@router.post("/signup", status_code=status.HTTP_201_CREATED)
@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(user_in: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if len(user_in.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")
    email_norm = user_in.email.strip().lower()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    user = User(
        email=email_norm,
        hashed_password=get_password_hash(user_in.password),
        full_name=sanitize_text(user_in.full_name, 150) or "Student",
        role="student",
        education_level=sanitize_text(user_in.education_level, 80) or "Undergraduate",
        course=sanitize_text(user_in.course, 120) or "Computer Science",
        semester=sanitize_text(user_in.semester, 60) or "Semester 4",
        target_exam=sanitize_text(user_in.target_exam, 120) or "End Term Exams",
        daily_goal_minutes=60,
        onboarding_completed=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    _ensure_profile_and_prefs(db, user)
    seed_default_subjects_for_user(db, user.id)
    _log_audit(db, user.id, "auth.register", f"Registered {email_norm}", request, 201)
    return _issue_session_tokens(db, user, request)


@router.post("/login")
def login(user_in: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email_norm = user_in.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(user_in.password, user.hashed_password):
        _log_audit(db, None, "auth.login_failed", f"Failed login for {email_norm}", request, 401)
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account has been deactivated.")
    _ensure_profile_and_prefs(db, user)
    _log_audit(db, user.id, "auth.login", f"Signed in {email_norm}", request, 200)
    return _issue_session_tokens(db, user, request)


@router.post("/refresh")
def refresh_token(body: RefreshRequest, request: Request, db: Session = Depends(get_db)):
    t_hash = hash_token(body.refresh_token)
    session = db.query(UserSession).filter(UserSession.refresh_token_hash == t_hash).first()
    if not session or session.is_revoked or session.expires_at < utcnow():
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")
    user = db.query(User).filter(User.id == session.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User account unavailable.")

    # Rotate refresh token on every use
    session.is_revoked = True
    session.last_used_at = utcnow()
    db.commit()
    return _issue_session_tokens(db, user, request)


@router.post("/logout")
def logout(
    request: Request,
    body: Optional[RefreshRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if body and body.refresh_token:
        t_hash = hash_token(body.refresh_token)
        session = (
            db.query(UserSession)
            .filter(UserSession.refresh_token_hash == t_hash, UserSession.user_id == current_user.id)
            .first()
        )
        if session:
            session.is_revoked = True
    else:
        # Revoke all active sessions if no specific token supplied
        db.query(UserSession).filter(
            UserSession.user_id == current_user.id, UserSession.is_revoked == False  # noqa: E712
        ).update({"is_revoked": True})
    db.commit()
    _log_audit(db, current_user.id, "auth.logout", "User signed out", request, 200)
    return {"status": "logged_out"}


@router.post("/forgot-password")
def forgot_password(body: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    email_norm = body.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm).first()
    is_prod = settings.ENVIRONMENT.lower() == "production"
    # Always return consistent message to avoid account enumeration
    response: Dict[str, Any] = {
        "message": "If an account exists for that email, a password reset link has been sent.",
        "email_delivery": "smtp" if is_smtp_configured() else "local_dev_preview_only",
    }
    if user:
        raw_reset = generate_opaque_token(24)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_reset),
                expires_at=utcnow() + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES),
            )
        )
        db.commit()
        sent = send_password_reset_email(email_norm, raw_reset)
        _log_audit(db, user.id, "auth.forgot_password", f"Reset requested (smtp_sent={sent})", request, 200)
        # Never expose raw reset token in production responses
        if not is_prod and not sent:
            response["dev_reset_token"] = raw_reset
            response["expires_minutes"] = settings.PASSWORD_RESET_EXPIRE_MINUTES
    return response


@router.post("/reset-password")
def reset_password(body: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)):
    if len(body.new_password) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters.")
    t_hash = hash_token(body.reset_token.strip())
    record = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == t_hash).first()
    if not record or record.used_at is not None or record.expires_at < utcnow():
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token.")
    user = db.query(User).filter(User.id == record.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.hashed_password = get_password_hash(body.new_password)
    record.used_at = utcnow()
    # Revoke all existing sessions on password reset
    db.query(UserSession).filter(UserSession.user_id == user.id).update({"is_revoked": True})
    db.commit()
    _log_audit(db, user.id, "auth.reset_password", "Password reset completed", request, 200)
    return {"status": "password_reset_success"}


@router.get("/me")
def get_me(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    profile, prefs = _ensure_profile_and_prefs(db, current_user)
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "is_active": current_user.is_active,
        "education_level": current_user.education_level,
        "course": current_user.course,
        "semester": current_user.semester,
        "target_exam": current_user.target_exam,
        "daily_goal_minutes": current_user.daily_goal_minutes,
        "onboarding_completed": bool(current_user.onboarding_completed),
        "created_at": current_user.created_at,
        "last_login_at": current_user.last_login_at,
        "profile": {
            "bio": profile.bio,
            "institution": profile.institution,
            "career_target": profile.career_target,
            "preferred_languages": profile.preferred_languages or [],
            "weekly_available_hours": profile.weekly_available_hours,
            "resume_text": profile.resume_text or "",
        },
        "preferences": {
            "default_teaching_mode": prefs.default_teaching_mode,
            "learning_style": prefs.learning_style,
            "preferred_pace": prefs.preferred_pace,
            "daily_reminder_time": prefs.daily_reminder_time,
            "voice_enabled": prefs.voice_enabled,
            "tts_rate": prefs.tts_rate,
            "focus_pomodoro_minutes": prefs.focus_pomodoro_minutes,
            "theme": prefs.theme,
            "email_notifications": prefs.email_notifications,
        },
    }


@router.put("/profile")
def update_profile(
    user_in: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile, _ = _ensure_profile_and_prefs(db, current_user)
    for field in ("full_name", "education_level", "course", "semester", "target_exam"):
        val = getattr(user_in, field)
        if val is not None:
            setattr(current_user, field, sanitize_text(val, 160))
    if user_in.daily_goal_minutes is not None:
        current_user.daily_goal_minutes = max(10, min(600, int(user_in.daily_goal_minutes)))

    if user_in.bio is not None:
        profile.bio = sanitize_text(user_in.bio, 1000)
    if user_in.institution is not None:
        profile.institution = sanitize_text(user_in.institution, 200)
    if user_in.career_target is not None:
        profile.career_target = sanitize_text(user_in.career_target, 160)
    if user_in.preferred_languages is not None:
        profile.preferred_languages = user_in.preferred_languages[:8]
    if user_in.weekly_available_hours is not None:
        profile.weekly_available_hours = max(1.0, min(100.0, float(user_in.weekly_available_hours)))
    if user_in.resume_text is not None:
        profile.resume_text = sanitize_text(user_in.resume_text, 12000)

    db.commit()
    return get_me(db=db, current_user=current_user)


@router.put("/preferences")
def update_preferences(
    pref_in: PreferencesUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _, prefs = _ensure_profile_and_prefs(db, current_user)
    for field in (
        "default_teaching_mode",
        "learning_style",
        "preferred_pace",
        "daily_reminder_time",
        "voice_enabled",
        "tts_rate",
        "focus_pomodoro_minutes",
        "theme",
        "email_notifications",
    ):
        val = getattr(pref_in, field)
        if val is not None:
            setattr(prefs, field, val)
    db.commit()
    return get_me(db=db, current_user=current_user)


@router.post("/onboarding")
def complete_onboarding(
    body: OnboardingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile, prefs = _ensure_profile_and_prefs(db, current_user)
    current_user.education_level = sanitize_text(body.education_level, 80)
    current_user.course = sanitize_text(body.course, 120)
    current_user.semester = sanitize_text(body.semester, 60)
    current_user.target_exam = sanitize_text(body.target_exam, 120)
    current_user.daily_goal_minutes = max(10, min(480, body.daily_goal_minutes))
    current_user.onboarding_completed = True

    profile.career_target = sanitize_text(body.career_target, 120)
    profile.weekly_available_hours = max(1.0, min(100.0, body.weekly_available_hours))
    profile.preferred_languages = body.preferred_languages[:6]

    prefs.learning_style = sanitize_text(body.learning_style, 50)
    prefs.default_teaching_mode = sanitize_text(body.default_teaching_mode, 40)

    if body.primary_goal:
        g_text = sanitize_text(body.primary_goal, 200)
        db.add(LearningGoal(user_id=current_user.id, title=g_text, priority="high", target_mastery=85.0))
        db.add(
            LearningMemory(
                user_id=current_user.id,
                memory_type="goal",
                topic_name=g_text[:100],
                content=f"Onboarding goal: {g_text}",
                source="onboarding",
                importance=5,
            )
        )
    db.add(
        LearningMemory(
            user_id=current_user.id,
            memory_type="preference",
            topic_name="Learning Style",
            content=f"Prefers {body.learning_style} learning and {body.default_teaching_mode} teaching mode.",
            source="onboarding",
            importance=4,
        )
    )
    db.commit()
    return get_me(db=db, current_user=current_user)


@router.get("/sessions")
def list_sessions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == current_user.id)
        .order_by(UserSession.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": s.id,
            "user_agent": s.user_agent,
            "ip_address": s.ip_address,
            "is_revoked": s.is_revoked,
            "expires_at": s.expires_at,
            "created_at": s.created_at,
            "last_used_at": s.last_used_at,
        }
        for s in sessions
    ]


@router.delete("/sessions/{session_id}")
def revoke_session(session_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    session = (
        db.query(UserSession)
        .filter(UserSession.id == session_id, UserSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    session.is_revoked = True
    db.commit()
    return {"status": "revoked", "session_id": session_id}
