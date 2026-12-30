from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import sanitize_text
from app.models.models import AssessmentResult, InterviewSession, User, UserProfile
from app.services.learning_engine import record_daily_progress
from app.services.placement_catalog import (
    DSA_ROADMAP,
    INTERVIEW_QUESTION_BANK,
    PLACEMENT_TRACKS,
)

router = APIRouter()


class StartInterviewRequest(BaseModel):
    track: str = "dsa"
    difficulty: str = "Medium"
    resume_text: Optional[str] = ""


class AnswerInterviewRequest(BaseModel):
    answer: str


def _build_resume_questions(resume_text: str) -> List[Dict[str, str]]:
    clean = resume_text.strip()
    skills = re.findall(r"\b(Python|Java|C\+\+|JavaScript|TypeScript|React|Next\.js|FastAPI|Django|SQL|PostgreSQL|Redis|Docker|Kubernetes|AWS|ML|PyTorch|TensorFlow|Node\.js)\b", clean, re.IGNORECASE)
    unique_skills = list(dict.fromkeys(s for s in skills))[:4]
    qs = [
        {"q": f"Walk me through the architecture of your most impactful project{' using ' + ', '.join(unique_skills[:2]) if unique_skills else ''} and one tough trade-off you made.", "keywords": "architecture trade-off bottleneck metric impact"},
        {"q": "Describe a production bug or performance issue from your resume work. How did you diagnose and verify the fix?", "keywords": "logs profile root cause test verify"},
    ]
    for sk in unique_skills[:2]:
        qs.append({"q": f"You listed {sk} on your resume. Explain an advanced pitfall or optimization technique specific to {sk}.", "keywords": f"{sk.lower()} performance scaling edge case"})
    qs.append({"q": "If your top resume project had to serve 100x more users tomorrow, what would break first and how would you redesign it?", "keywords": "cache database queue bottleneck monitoring"})
    return qs


def _grade_answer(answer: str, keywords: str) -> tuple[float, str]:
    ans = answer.strip()
    if len(ans) < 15:
        return 25.0, "Answer is too brief. Aim for a 3-part response: concept definition, trade-off/complexity, and a concrete example."
    ans_lower = ans.lower()
    kws = [k.lower() for k in keywords.split() if len(k) > 2]
    hits = [k for k in kws if k in ans_lower]
    kw_score = (len(hits) / max(1, len(kws))) * 60.0
    depth_score = min(40.0, len(ans.split()) * 0.8)
    total = round(min(100.0, kw_score + depth_score), 1)
    feedback = (
        f"Score: **{total}/100**. "
        f"Key concepts covered ({len(hits)}/{len(kws)}): {', '.join(hits) or 'None matched explicitly'}. "
        + ("Strong structured answer!" if total >= 75 else "Deepen your answer by explicitly addressing trade-offs, complexity, or concrete examples.")
    )
    return total, feedback


@router.get("/overview")
def placement_overview(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    sessions = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == current_user.id)
        .order_by(InterviewSession.created_at.desc())
        .all()
    )
    completed = [s for s in sessions if s.status == "completed" and s.overall_score is not None]
    avg_score = round(sum(s.overall_score for s in completed) / len(completed), 1) if completed else 0.0
    return {
        "tracks": PLACEMENT_TRACKS,
        "dsa_roadmap": DSA_ROADMAP,
        "sessions_completed": len(completed),
        "average_interview_score": avg_score,
        "recent_sessions": [
            {
                "id": s.id,
                "track": s.track,
                "title": s.title,
                "difficulty": s.difficulty,
                "status": s.status,
                "overall_score": s.overall_score,
                "created_at": s.created_at,
            }
            for s in sessions[:12]
        ],
    }


@router.get("/tracks/{track_id}/questions")
def get_track_questions(track_id: str):
    qs = INTERVIEW_QUESTION_BANK.get(track_id.lower())
    if not qs:
        return {"track": track_id, "questions": []}
    return {"track": track_id, "questions": [{"index": i + 1, "question": item["q"]} for i, item in enumerate(qs)]}


@router.post("/interviews/start", status_code=status.HTTP_201_CREATED)
def start_interview(
    body: StartInterviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    track = body.track.lower().strip()
    resume_ctx = sanitize_text(body.resume_text, 8000)
    if track == "resume" and not resume_ctx:
        profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
        resume_ctx = profile.resume_text if (profile and profile.resume_text) else ""

    q_bank = _build_resume_questions(resume_ctx) if track == "resume" else INTERVIEW_QUESTION_BANK.get(track, INTERVIEW_QUESTION_BANK["dsa"])
    first_q = q_bank[0]["q"]
    track_meta = next((t for t in PLACEMENT_TRACKS if t["id"] == track), {"title": track.upper()})

    session = InterviewSession(
        user_id=current_user.id,
        track=track,
        title=f"{track_meta['title']} Mock ({body.difficulty})",
        difficulty=body.difficulty,
        resume_context=resume_ctx,
        transcript=[
            {
                "role": "interviewer",
                "content": first_q,
                "keywords": q_bank[0]["keywords"],
                "question_index": 0,
                "total_questions": len(q_bank),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ],
        status="active",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {
        "id": session.id,
        "track": session.track,
        "title": session.title,
        "difficulty": session.difficulty,
        "status": session.status,
        "transcript": session.transcript,
        "overall_score": session.overall_score,
        "report_summary": session.report_summary,
    }


@router.get("/interviews/{session_id}")
def get_interview(session_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    s = db.query(InterviewSession).filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    return {
        "id": s.id,
        "track": s.track,
        "title": s.title,
        "difficulty": s.difficulty,
        "status": s.status,
        "transcript": s.transcript,
        "overall_score": s.overall_score,
        "report_summary": s.report_summary,
    }


@router.post("/interviews/{session_id}/answer")
def answer_interview(
    session_id: int,
    body: AnswerInterviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    s = db.query(InterviewSession).filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    if s.status == "completed":
        raise HTTPException(status_code=400, detail="Interview session already completed.")

    q_bank = _build_resume_questions(s.resume_context or "") if s.track == "resume" else INTERVIEW_QUESTION_BANK.get(s.track, INTERVIEW_QUESTION_BANK["dsa"])
    transcript = list(s.transcript or [])
    last_interviewer = next((m for m in reversed(transcript) if m["role"] == "interviewer"), None)
    q_idx = int(last_interviewer.get("question_index", 0)) if last_interviewer else 0
    keywords = last_interviewer.get("keywords", "") if last_interviewer else ""

    score, feedback = _grade_answer(body.answer, keywords)
    transcript.append(
        {
            "role": "candidate",
            "content": sanitize_text(body.answer, 4000),
            "score": score,
            "feedback": feedback,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )

    next_idx = q_idx + 1
    if next_idx < len(q_bank):
        transcript.append(
            {
                "role": "interviewer",
                "content": q_bank[next_idx]["q"],
                "keywords": q_bank[next_idx]["keywords"],
                "question_index": next_idx,
                "total_questions": len(q_bank),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
    else:
        scores = [m["score"] for m in transcript if m["role"] == "candidate" and "score" in m]
        overall = round(sum(scores) / max(1, len(scores)), 1)
        s.overall_score = overall
        s.status = "completed"
        s.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        s.report_summary = (
            f"Completed {len(scores)} questions in **{s.title}**. "
            f"Overall rubric score: **{overall}/100**. "
            + ("Interview-ready level! Keep refining speed and edge-case rigor." if overall >= 75 else "Review weak explanations, trade-offs, and practice concise STAR / Big-O framing.")
        )
        db.add(
            AssessmentResult(
                user_id=current_user.id,
                assessment_type="interview",
                reference_id=s.id,
                topic_name=s.title,
                score=overall,
                max_score=100.0,
                percentage=overall,
                difficulty=s.difficulty,
                feedback_summary=s.report_summary,
            )
        )
        record_daily_progress(db, current_user.id, study_minutes=10, questions_solved=len(scores))

    s.transcript = transcript
    db.commit()
    db.refresh(s)
    return {
        "id": s.id,
        "track": s.track,
        "title": s.title,
        "status": s.status,
        "transcript": s.transcript,
        "overall_score": s.overall_score,
        "report_summary": s.report_summary,
    }
