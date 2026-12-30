from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import sanitize_text
from app.models.models import Document, DocumentChunk, Flashcard, User
from app.services.ai_service import ai_service
from app.services.learning_engine import compute_sm2_review, record_daily_progress

router = APIRouter()


class FlashcardGenRequest(BaseModel):
    subject_id: Optional[int] = None
    document_id: Optional[int] = None
    topic: Optional[str] = "General"
    count: Optional[int] = 5


class FlashcardCreateRequest(BaseModel):
    front: str
    back: str
    topic_name: Optional[str] = "General"
    difficulty: Optional[str] = "medium"


class FlashcardReviewRequest(BaseModel):
    rating: str  # again, hard, good, easy


def _serialize(c: Flashcard) -> dict:
    return {
        "id": c.id,
        "front": c.front,
        "back": c.back,
        "topic_name": c.topic_name,
        "difficulty": c.difficulty,
        "is_bookmarked": c.is_bookmarked,
        "ease_factor": c.ease_factor or 2.5,
        "interval_days": c.interval_days or 0,
        "repetitions": c.repetitions or 0,
        "next_review_at": c.next_review_at,
        "last_reviewed_at": c.last_reviewed_at,
    }


@router.get("/")
def list_flashcards(
    due_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Flashcard).filter(Flashcard.user_id == current_user.id)
    if due_only:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        q = q.filter(Flashcard.next_review_at <= now)
    cards = q.order_by(Flashcard.next_review_at.asc()).all()
    return [_serialize(c) for c in cards]


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_flashcards(
    req: FlashcardGenRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    topic = req.topic or "General"
    context = None
    if req.document_id:
        doc = db.query(Document).filter(Document.id == req.document_id, Document.user_id == current_user.id).first()
        if doc:
            topic = doc.title if topic == "General" else topic
            chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).limit(4).all()
            context = "\n".join(c.text for c in chunks)

    raw_cards = ai_service.generate_flashcards(topic=topic, context=context, count=max(1, min(15, req.count or 5)))
    created = []
    for item in raw_cards:
        card = Flashcard(
            user_id=current_user.id,
            subject_id=req.subject_id,
            document_id=req.document_id,
            front=item["front"],
            back=item["back"],
            topic_name=item.get("topic_name", topic),
            difficulty=item.get("difficulty", "medium"),
        )
        db.add(card)
        created.append(card)
    db.commit()
    for c in created:
        db.refresh(c)
    return [_serialize(c) for c in created]


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_flashcard(
    req: FlashcardCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    card = Flashcard(
        user_id=current_user.id,
        front=sanitize_text(req.front, 1000),
        back=sanitize_text(req.back, 2000),
        topic_name=sanitize_text(req.topic_name, 120) or "General",
        difficulty=req.difficulty or "medium",
    )
    db.add(card)
    db.commit()
    db.refresh(card)
    return _serialize(card)


@router.post("/{card_id}/review")
def review_flashcard(
    card_id: int,
    body: FlashcardReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    card = db.query(Flashcard).filter(Flashcard.id == card_id, Flashcard.user_id == current_user.id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found.")
    upd = compute_sm2_review(card.ease_factor or 2.5, card.interval_days or 0, card.repetitions or 0, body.rating)
    card.ease_factor = upd["ease_factor"]
    card.interval_days = upd["interval_days"]
    card.repetitions = upd["repetitions"]
    card.next_review_at = upd["next_review_at"]
    card.last_reviewed_at = upd["last_reviewed_at"]
    db.commit()
    db.refresh(card)
    record_daily_progress(db, current_user.id, study_minutes=1, flashcards_reviewed=1)
    return _serialize(card)


@router.patch("/{card_id}/bookmark")
def toggle_bookmark(card_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    card = db.query(Flashcard).filter(Flashcard.id == card_id, Flashcard.user_id == current_user.id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found.")
    card.is_bookmarked = not card.is_bookmarked
    db.commit()
    return _serialize(card)


@router.delete("/{card_id}")
def delete_flashcard(card_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    card = db.query(Flashcard).filter(Flashcard.id == card_id, Flashcard.user_id == current_user.id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found.")
    db.delete(card)
    db.commit()
    return {"status": "deleted", "id": card_id}
