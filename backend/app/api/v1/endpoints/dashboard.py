from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.models import (
    CodingSubmission,
    Conversation,
    Document,
    Flashcard,
    InterviewSession,
    LearningGoal,
    Progress,
    QuizAttempt,
    StudyPlan,
    StudyTask,
    Subject,
    Topic,
    User,
)
from app.services.learning_engine import build_learning_dna, compute_transparent_mastery
from app.services.orchestrator import active_llm_provider

router = APIRouter()


@router.get("/overview")
def get_dashboard_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = datetime.now(timezone.utc).date()
    today_str = today.isoformat()

    prog = db.query(Progress).filter(Progress.user_id == current_user.id, Progress.date == today_str).first()
    today_minutes = prog.study_minutes if prog else 0
    solved_count = prog.questions_solved if prog else 0
    quizzes_count = prog.quizzes_completed if prog else 0
    streak_count = prog.streak_count if prog else 0

    # Real quiz accuracy — 0.0 when no attempts exist (never fabricated)
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == current_user.id).all()
    total_q = sum(a.total_questions for a in attempts)
    total_c = sum(a.score for a in attempts)
    overall_accuracy = round((total_c / total_q) * 100.0, 1) if total_q > 0 else 0.0

    # 7-day persisted activity trend for charts
    activity_trend = []
    for i in range(6, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        row = db.query(Progress).filter(Progress.user_id == current_user.id, Progress.date == d).first()
        activity_trend.append(
            {
                "date": d,
                "label": (today - timedelta(days=i)).strftime("%a"),
                "study_minutes": row.study_minutes if row else 0,
                "questions_solved": row.questions_solved if row else 0,
                "quizzes_completed": row.quizzes_completed if row else 0,
            }
        )

    # Continue Learning card from real latest conversation / document
    last_conv = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .first()
    )
    last_doc = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .first()
    )
    if last_conv:
        continue_card = {
            "type": "conversation",
            "id": last_conv.id,
            "title": last_conv.title,
            "subtitle": f"Agent: {last_conv.active_agent or 'tutor'} • Mode: {last_conv.level}",
            "updated_at": last_conv.updated_at.isoformat(),
        }
    elif last_doc:
        continue_card = {
            "type": "document",
            "id": last_doc.id,
            "title": last_doc.title,
            "subtitle": f"{last_doc.page_count} page(s) • RAG Ready",
            "updated_at": last_doc.created_at.isoformat(),
        }
    else:
        continue_card = {
            "type": "starter",
            "id": 0,
            "title": "Start your first intelligent study session",
            "subtitle": "Ask the Multi-Agent Tutor, upload notes, or launch the Coding Lab.",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    # Upcoming tasks strictly from StudyTask + active StudyPlan
    upcoming_tasks = []
    db_tasks = (
        db.query(StudyTask)
        .filter(StudyTask.user_id == current_user.id, StudyTask.is_completed == False)  # noqa: E712
        .order_by(StudyTask.due_date.asc())
        .limit(5)
        .all()
    )
    for t in db_tasks:
        upcoming_tasks.append(
            {
                "task_id": t.id,
                "title": t.title,
                "topic": t.title,
                "due_date": t.due_date,
                "priority": t.priority,
                "hours": round((t.estimated_minutes or 45) / 60.0, 1),
                "task_type": t.task_type,
            }
        )
    if len(upcoming_tasks) < 5:
        active_plans = db.query(StudyPlan).filter(StudyPlan.user_id == current_user.id, StudyPlan.status == "active").all()
        for plan in active_plans:
            for item in plan.daily_tasks or []:
                if not item.get("is_completed"):
                    upcoming_tasks.append(
                        {
                            "plan_id": plan.id,
                            "day": item.get("day"),
                            "topic": item.get("topic"),
                            "hours": item.get("hours"),
                            "task_type": item.get("task_type"),
                            "target_exam": plan.target_exam,
                        }
                    )
                    if len(upcoming_tasks) >= 5:
                        break
            if len(upcoming_tasks) >= 5:
                break

    # Weak topics strictly from persisted DB records
    weak_db_topics = (
        db.query(Topic)
        .join(Subject)
        .filter(Subject.user_id == current_user.id, Topic.is_weak == True)  # noqa: E712
        .order_by(Topic.mastery_level.asc())
        .limit(6)
        .all()
    )
    weak_topics_list = [
        {
            "id": wt.id,
            "title": wt.title,
            "subject": wt.subject.title if wt.subject else "General",
            "mastery_level": wt.mastery_level,
            "attempts_count": wt.attempts_count or 0,
        }
        for wt in weak_db_topics
    ]

    # Subject progress strictly from persisted topics
    subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()
    subject_progress = []
    for s in subjects:
        top_count = len(s.topics)
        avg_mastery = round(sum(t.mastery_level for t in s.topics) / top_count, 1) if top_count > 0 else 0.0
        subject_progress.append(
            {
                "id": s.id,
                "title": s.title,
                "code": s.code,
                "color": s.color,
                "topics_count": top_count,
                "mastery_percentage": avg_mastery,
            }
        )

    due_flashcards = (
        db.query(Flashcard)
        .filter(Flashcard.user_id == current_user.id, Flashcard.next_review_at <= datetime.now(timezone.utc).replace(tzinfo=None))
        .count()
    )
    mastery = compute_transparent_mastery(db, current_user.id)
    first_name = (current_user.full_name or "Learner").split()[0]

    return {
        "greeting": f"Welcome back, {first_name}",
        "user_name": current_user.full_name,
        "today_study_minutes": today_minutes,
        "daily_goal_minutes": current_user.daily_goal_minutes,
        "streak_days": streak_count,
        "questions_solved": solved_count,
        "quizzes_completed": quizzes_count,
        "total_quiz_attempts": len(attempts),
        "overall_accuracy": overall_accuracy,
        "due_flashcards_count": due_flashcards,
        "documents_count": db.query(Document).filter(Document.user_id == current_user.id).count(),
        "coding_submissions_count": db.query(CodingSubmission).filter(CodingSubmission.user_id == current_user.id).count(),
        "interviews_count": db.query(InterviewSession).filter(InterviewSession.user_id == current_user.id).count(),
        "active_goals_count": db.query(LearningGoal).filter(LearningGoal.user_id == current_user.id, LearningGoal.status == "active").count(),
        "mastery_summary": mastery,
        "learning_dna": build_learning_dna(db, current_user.id),
        "activity_trend": activity_trend,
        "continue_learning": continue_card,
        "upcoming_tasks": upcoming_tasks,
        "weak_topics": weak_topics_list,
        "subject_progress": subject_progress,
        "ai_provider": active_llm_provider(),
    }
