from typing import Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.models import (
    AssessmentResult,
    Document,
    DocumentChunk,
    LearningMemory,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    User,
)
from app.services.ai_service import ai_service
from app.services.learning_engine import (
    build_learning_dna,
    record_daily_progress,
    update_topic_mastery_from_quiz,
)

router = APIRouter()


class QuizCreateRequest(BaseModel):
    subject_id: Optional[int] = None
    document_id: Optional[int] = None
    topic: Optional[str] = "General"
    num_questions: Optional[int] = 5
    difficulty: Optional[str] = "Medium"  # Easy, Medium, Hard, Adaptive
    question_type: Optional[str] = "mcq"  # mcq, descriptive, coding
    time_limit_minutes: Optional[int] = 15


class QuizSubmitRequest(BaseModel):
    answers: Dict[int, str]
    time_taken_seconds: Optional[int] = 0


def _serialize_quiz(q: Quiz) -> dict:
    return {
        "id": q.id,
        "title": q.title,
        "description": q.description,
        "difficulty": q.difficulty,
        "time_limit_minutes": q.time_limit_minutes or 15,
        "quiz_mode": q.quiz_mode or "standard",
        "created_at": q.created_at,
        "questions": [
            {
                "id": qq.id,
                "question_text": qq.question_text,
                "question_type": qq.question_type,
                "options": qq.options,
                "correct_answer": qq.correct_answer,
                "explanation": qq.explanation,
                "topic_name": qq.topic_name,
                "difficulty": qq.difficulty or q.difficulty,
            }
            for qq in q.questions
        ],
    }


@router.get("/")
def list_quizzes(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    quizzes = (
        db.query(Quiz)
        .filter(Quiz.user_id == current_user.id)
        .order_by(Quiz.created_at.desc())
        .limit(30)
        .all()
    )
    return [_serialize_quiz(q) for q in quizzes]


@router.get("/history")
def quiz_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.completed_at.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": a.id,
            "quiz_id": a.quiz_id,
            "quiz_title": a.quiz.title if a.quiz else "Quiz",
            "score": a.score,
            "total_questions": a.total_questions,
            "accuracy_percentage": a.accuracy_percentage,
            "time_taken_seconds": a.time_taken_seconds or 0,
            "weak_topics": a.weak_topics or [],
            "completed_at": a.completed_at,
        }
        for a in attempts
    ]


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_quiz(
    req: QuizCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    topic = (req.topic or "General").strip()
    diff = req.difficulty or "Medium"
    quiz_mode = "standard"
    if diff.lower() == "adaptive":
        dna = build_learning_dna(db, current_user.id)
        diff = dna["recommended_next_difficulty"]
        quiz_mode = "adaptive"

    context_text = None
    if req.document_id:
        doc = db.query(Document).filter(Document.id == req.document_id, Document.user_id == current_user.id).first()
        if doc:
            topic = topic if topic != "General" else doc.title
            chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).limit(5).all()
            context_text = "\n".join(c.text for c in chunks)

    num_q = max(1, min(15, req.num_questions or 5))
    q_type = (req.question_type or "mcq").lower()

    if q_type == "descriptive":
        q_list = [
            {
                "question_text": f"Explain the core architecture/principle behind {topic} and identify one trade-off ({diff} level).",
                "question_type": "descriptive",
                "options": None,
                "correct_answer": f"A strong answer defines {topic}, explains its invariant/mechanism, gives a concrete example, and analyzes complexity or edge cases.",
                "explanation": "Evaluated on clarity, core invariant, example, and boundary analysis.",
                "topic_name": topic,
            }
            for _ in range(min(num_q, 3))
        ]
    elif q_type == "coding":
        q_list = [
            {
                "question_text": f"Write pseudocode or Python code solving a representative problem in {topic}, noting time and space complexity.",
                "question_type": "coding",
                "options": None,
                "correct_answer": "Includes function definition, handles base/edge cases, returns correct output, and states Big-O.",
                "explanation": "Verified for correctness, edge cases, and complexity analysis.",
                "topic_name": topic,
            }
            for _ in range(min(num_q, 3))
        ]
    else:
        q_list = ai_service.generate_quiz(topic=topic, context=context_text, num_questions=num_q, difficulty=diff)

    quiz = Quiz(
        user_id=current_user.id,
        subject_id=req.subject_id,
        document_id=req.document_id,
        title=f"{topic} ({diff} {q_type.upper()})",
        description=f"Auto-generated {quiz_mode} assessment on {topic}.",
        difficulty=diff,
        time_limit_minutes=req.time_limit_minutes or max(5, num_q * 2),
        quiz_mode=quiz_mode,
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)

    for q_data in q_list:
        db.add(
            QuizQuestion(
                quiz_id=quiz.id,
                question_text=q_data["question_text"],
                question_type=q_data.get("question_type", q_type),
                options=q_data.get("options"),
                correct_answer=q_data["correct_answer"],
                explanation=q_data.get("explanation", "Review the core concept definition."),
                topic_name=q_data.get("topic_name", topic),
                difficulty=diff,
            )
        )
    db.commit()
    db.refresh(quiz)
    return _serialize_quiz(quiz)


@router.post("/{quiz_id}/submit")
def submit_quiz(
    quiz_id: int,
    req: QuizSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    score = 0
    total = len(quiz.questions)
    weak_topics: List[str] = []
    q_results = []

    for q in quiz.questions:
        ans = req.answers.get(q.id)
        if ans is None:
            ans = req.answers.get(str(q.id))  # type: ignore
        ans_str = (ans or "").strip()

        if q.question_type in ("descriptive", "coding"):
            keywords = [w for w in q.correct_answer.lower().split() if len(w) > 4]
            matched_kw = sum(1 for w in keywords[:8] if w in ans_str.lower())
            is_correct = len(ans_str) >= 25 and matched_kw >= 1
        else:
            is_correct = ans_str.lower() == (q.correct_answer or "").strip().lower()

        if is_correct:
            score += 1
        elif q.topic_name not in weak_topics:
            weak_topics.append(q.topic_name)

        update_topic_mastery_from_quiz(db, current_user.id, q.topic_name, is_correct)
        q_results.append(
            {
                "question_id": q.id,
                "user_answer": ans_str,
                "correct_answer": q.correct_answer,
                "is_correct": is_correct,
                "explanation": q.explanation,
                "topic_name": q.topic_name,
            }
        )

    accuracy = round((score / total) * 100.0, 1) if total > 0 else 0.0
    attempt = QuizAttempt(
        quiz_id=quiz.id,
        user_id=current_user.id,
        score=score,
        total_questions=total,
        accuracy_percentage=accuracy,
        time_taken_seconds=req.time_taken_seconds or 0,
        user_answers={str(k): v for k, v in req.answers.items()},
        question_results=q_results,
        weak_topics=weak_topics,
    )
    db.add(attempt)
    db.add(
        AssessmentResult(
            user_id=current_user.id,
            assessment_type="quiz",
            reference_id=quiz.id,
            topic_name=quiz.title,
            score=float(score),
            max_score=float(total),
            percentage=accuracy,
            difficulty=quiz.difficulty,
            feedback_summary=f"Scored {score}/{total} ({accuracy}%). Weak topics: {', '.join(weak_topics) or 'None'}.",
        )
    )
    for wt in weak_topics[:3]:
        db.add(
            LearningMemory(
                user_id=current_user.id,
                memory_type="assessment_insight",
                topic_name=wt,
                content=f"Missed question on {wt} in quiz '{quiz.title}' ({accuracy}%).",
                source="quiz",
                importance=4,
            )
        )
    db.commit()
    db.refresh(attempt)
    record_daily_progress(db, current_user.id, study_minutes=max(1, (req.time_taken_seconds or 180) // 60), questions_solved=score, quizzes_completed=1)

    return {
        "id": attempt.id,
        "quiz_id": quiz.id,
        "score": score,
        "total_questions": total,
        "accuracy_percentage": accuracy,
        "weak_topics": weak_topics,
        "question_results": q_results,
        "completed_at": attempt.completed_at,
    }


@router.post("/{quiz_id}/retest", status_code=status.HTTP_201_CREATED)
def personalized_retest(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    last_attempt = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.quiz_id == quiz_id, QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.completed_at.desc())
        .first()
    )
    topic = (last_attempt.weak_topics[0] if (last_attempt and last_attempt.weak_topics) else "Core Review")
    return generate_quiz(
        QuizCreateRequest(topic=topic, num_questions=4, difficulty="Adaptive"),
        db=db,
        current_user=current_user,
    )
