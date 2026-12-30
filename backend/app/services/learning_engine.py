from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from app.models.models import (
    AssessmentResult,
    CodingSubmission,
    Conversation,
    Flashcard,
    Lesson,
    LearningMemory,
    Message,
    Progress,
    QuizAttempt,
    Subject,
    Topic,
    User,
    UserPreference,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Transparent mastery weights — exposed openly to users and analytics pages
MASTERY_WEIGHTS = {
    "quiz_accuracy": 0.45,
    "coding_pass_rate": 0.25,
    "lesson_completion": 0.20,
    "flashcard_retention": 0.10,
}


def compute_sm2_review(
    ease_factor: float,
    interval_days: int,
    repetitions: int,
    rating: str,
) -> Dict[str, Any]:
    """Authentic SuperMemo SM-2 spaced repetition algorithm."""
    quality_map = {"again": 1, "hard": 3, "good": 4, "easy": 5}
    q = quality_map.get(rating.lower(), 4)

    ef = ease_factor or 2.5
    reps = repetitions or 0
    interval = interval_days or 0

    if q < 3:
        reps = 0
        interval = 1
    else:
        if reps == 0:
            interval = 1
        elif reps == 1:
            interval = 6
        else:
            interval = max(1, round(interval * ef))
        reps += 1

    ef = ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    ef = round(max(1.3, ef), 2)
    next_review = utcnow() + timedelta(days=interval)

    return {
        "ease_factor": ef,
        "interval_days": interval,
        "repetitions": reps,
        "next_review_at": next_review,
        "last_reviewed_at": utcnow(),
    }


def compute_transparent_mastery(db: Session, user_id: int) -> Dict[str, Any]:
    """Computes real, reproducible mastery metrics strictly from persisted database records."""
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == user_id).all()
    total_q = sum(a.total_questions for a in attempts)
    total_c = sum(a.score for a in attempts)
    quiz_pct = (total_c / total_q * 100.0) if total_q > 0 else None

    submissions = db.query(CodingSubmission).filter(CodingSubmission.user_id == user_id).all()
    passed_subs = sum(1 for s in submissions if s.status == "Passed")
    coding_pct = (passed_subs / len(submissions) * 100.0) if submissions else None

    subjects = db.query(Subject).filter(Subject.user_id == user_id).all()
    subject_ids = [s.id for s in subjects]
    topics = db.query(Topic).filter(Topic.subject_id.in_(subject_ids)).all() if subject_ids else []
    topic_ids = [t.id for t in topics]
    lessons = db.query(Lesson).filter(Lesson.topic_id.in_(topic_ids)).all() if topic_ids else []
    completed_lessons = sum(1 for l in lessons if l.is_completed)
    lesson_pct = (completed_lessons / len(lessons) * 100.0) if lessons else None

    cards = db.query(Flashcard).filter(Flashcard.user_id == user_id).all()
    retained_cards = sum(1 for c in cards if (c.repetitions or 0) >= 1)
    flash_pct = (retained_cards / len(cards) * 100.0) if cards else None

    # Weighted average over ONLY components that have measured evidence (no fake defaults!)
    components = [
        ("quiz_accuracy", quiz_pct, MASTERY_WEIGHTS["quiz_accuracy"], f"{total_c}/{total_q} quiz answers correct"),
        ("coding_pass_rate", coding_pct, MASTERY_WEIGHTS["coding_pass_rate"], f"{passed_subs}/{len(submissions)} coding submissions passed"),
        ("lesson_completion", lesson_pct, MASTERY_WEIGHTS["lesson_completion"], f"{completed_lessons}/{len(lessons)} lessons completed"),
        ("flashcard_retention", flash_pct, MASTERY_WEIGHTS["flashcard_retention"], f"{retained_cards}/{len(cards)} flashcards retained (SM-2 reps >= 1)"),
    ]
    measured = [(k, v, w, ev) for k, v, w, ev in components if v is not None]
    weight_sum = sum(w for _, _, w, _ in measured)
    overall_score = round(sum(v * w for _, v, w, _ in measured) / weight_sum, 1) if weight_sum > 0 else 0.0

    return {
        "overall_mastery_score": overall_score,
        "has_measured_data": len(measured) > 0,
        "formula_explanation": (
            "Weighted average over measured components only: "
            "Quiz Accuracy (45%) + Coding Pass Rate (25%) + Lesson Completion (20%) + Flashcard Retention (10%). "
            "Unmeasured components are excluded rather than filled with arbitrary numbers."
        ),
        "components": {
            k: {
                "score": round(v, 1) if v is not None else None,
                "weight": w,
                "measured": v is not None,
                "evidence": ev,
            }
            for k, v, w, ev in components
        },
    }


def update_topic_mastery_from_quiz(
    db: Session,
    user_id: int,
    topic_name: str,
    is_correct: bool,
) -> None:
    """Updates real topic attempt counters and mastery_level when a quiz question is graded."""
    subjects = db.query(Subject).filter(Subject.user_id == user_id).all()
    if not subjects:
        return
    t_lower = topic_name.strip().lower()
    matched = (
        db.query(Topic)
        .filter(Topic.subject_id.in_([s.id for s in subjects]))
        .all()
    )
    target = None
    for t in matched:
        if t.title.strip().lower() == t_lower or t_lower in t.title.strip().lower():
            target = t
            break
    if target is None:
        return
    target.attempts_count = (target.attempts_count or 0) + 1
    target.correct_count = (target.correct_count or 0) + (1 if is_correct else 0)
    target.mastery_level = round((target.correct_count / max(1, target.attempts_count)) * 100.0, 1)
    target.is_weak = target.mastery_level < 55.0
    target.last_practiced_at = utcnow()


def build_learning_dna(db: Session, user_id: int) -> Dict[str, Any]:
    """Continuously updated profile of learning style & velocity from observed DB interactions."""
    convs = db.query(Conversation).filter(Conversation.user_id == user_id).all()
    mode_counts: Dict[str, int] = {}
    for c in convs:
        mode_counts[c.level] = mode_counts.get(c.level, 0) + 1

    user_msgs = (
        db.query(Message)
        .join(Conversation)
        .filter(Conversation.user_id == user_id, Message.sender == "user")
        .count()
    )
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == user_id).all()
    coding_subs = db.query(CodingSubmission).filter(CodingSubmission.user_id == user_id).count()
    progress_rows = db.query(Progress).filter(Progress.user_id == user_id).all()
    total_minutes = sum(p.study_minutes for p in progress_rows)
    active_days = len([p for p in progress_rows if p.study_minutes > 0 or p.questions_solved > 0 or p.quizzes_completed > 0])
    memories = db.query(LearningMemory).filter(LearningMemory.user_id == user_id).all()
    misconceptions = [m.topic_name for m in memories if m.memory_type == "misconception"]

    dominant_mode = max(mode_counts.items(), key=lambda x: x[1])[0] if mode_counts else "not_enough_data"
    avg_accuracy = (
        round(sum(a.accuracy_percentage for a in attempts) / len(attempts), 1)
        if attempts else None
    )

    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    inferred_style = pref.learning_style if pref else "mixed"
    if coding_subs >= max(3, len(attempts) * 2):
        inferred_style = "hands_on_builder"
    elif mode_counts.get("socratic", 0) >= 2:
        inferred_style = "socratic_reasoner"
    elif len(attempts) >= 3 and (avg_accuracy or 0) >= 75:
        inferred_style = "assessment_driven"

    velocity_minutes_per_day = round(total_minutes / max(1, active_days), 1) if active_days else 0.0
    recommended_difficulty = (
        "Hard" if (avg_accuracy is not None and avg_accuracy >= 80)
        else "Easy" if (avg_accuracy is not None and avg_accuracy < 50)
        else "Medium"
    )

    return {
        "observed_interactions": {
            "tutor_messages": user_msgs,
            "conversations": len(convs),
            "quiz_attempts": len(attempts),
            "coding_submissions": coding_subs,
            "active_study_days": active_days,
            "total_study_minutes": total_minutes,
        },
        "dominant_teaching_mode": dominant_mode,
        "mode_distribution": mode_counts,
        "inferred_learning_style": inferred_style,
        "velocity_minutes_per_active_day": velocity_minutes_per_day,
        "average_quiz_accuracy": avg_accuracy,
        "recommended_next_difficulty": recommended_difficulty,
        "recurring_misconceptions": list(dict.fromkeys(misconceptions))[:6],
        "transparency_note": "Learning DNA is computed directly from your persisted chat, quiz, coding, and study-log activity.",
    }


def record_daily_progress(
    db: Session,
    user_id: int,
    study_minutes: int = 0,
    questions_solved: int = 0,
    quizzes_completed: int = 0,
    flashcards_reviewed: int = 0,
    focus_sessions: int = 0,
) -> Progress:
    today_str = datetime.now(timezone.utc).date().isoformat()
    prog = db.query(Progress).filter(Progress.user_id == user_id, Progress.date == today_str).first()
    if not prog:
        yesterday_str = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
        y_prog = db.query(Progress).filter(Progress.user_id == user_id, Progress.date == yesterday_str).first()
        streak = (y_prog.streak_count + 1) if y_prog else 1
        prog = Progress(user_id=user_id, date=today_str, streak_count=streak)
        db.add(prog)
    prog.study_minutes = (prog.study_minutes or 0) + study_minutes
    prog.questions_solved = (prog.questions_solved or 0) + questions_solved
    prog.quizzes_completed = (prog.quizzes_completed or 0) + quizzes_completed
    prog.flashcards_reviewed = (prog.flashcards_reviewed or 0) + flashcards_reviewed
    prog.focus_sessions = (prog.focus_sessions or 0) + focus_sessions
    db.commit()
    db.refresh(prog)
    return prog
