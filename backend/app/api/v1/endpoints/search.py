from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from app.api.deps import get_db, get_current_user
from app.models.models import User, Document, Conversation, Message, Quiz, Flashcard, Bookmark

router = APIRouter()

@router.get("/", response_model=Dict[str, List[Dict[str, Any]]])
def global_search(
    q: str = Query(..., min_length=1, description="Search query string"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Performs global search across user documents, conversations, quizzes, flashcards, and bookmarks."""
    query_str = f"%{q}%"
    results = {
        "documents": [],
        "messages": [],
        "quizzes": [],
        "flashcards": [],
        "bookmarks": []
    }

    # Search Documents
    docs = db.query(Document).filter(
        Document.user_id == current_user.id,
        Document.title.ilike(query_str)
    ).limit(5).all()
    for d in docs:
        results["documents"].append({
            "id": d.id,
            "title": d.title,
            "file_type": d.file_type,
            "summary": d.summary_short or "Document material"
        })

    # Search Messages
    convos = db.query(Conversation).filter(Conversation.user_id == current_user.id).all()
    conv_ids = [c.id for c in convos]
    if conv_ids:
        msgs = db.query(Message).filter(
            Message.conversation_id.in_(conv_ids),
            Message.content.ilike(query_str)
        ).limit(5).all()
        for m in msgs:
            results["messages"].append({
                "id": m.id,
                "conversation_id": m.conversation_id,
                "sender": m.sender,
                "content": m.content[:120] + "..." if len(m.content) > 120 else m.content
            })

    # Search Quizzes
    quizzes = db.query(Quiz).filter(
        Quiz.user_id == current_user.id,
        Quiz.title.ilike(query_str)
    ).limit(5).all()
    for q_item in quizzes:
        results["quizzes"].append({
            "id": q_item.id,
            "title": q_item.title,
            "difficulty": q_item.difficulty
        })

    # Search Flashcards
    cards = db.query(Flashcard).filter(
        Flashcard.user_id == current_user.id,
        (Flashcard.front.ilike(query_str)) | (Flashcard.back.ilike(query_str))
    ).limit(5).all()
    for fc in cards:
        results["flashcards"].append({
            "id": fc.id,
            "front": fc.front,
            "back": fc.back,
            "topic_name": fc.topic_name
        })

    # Search Bookmarks
    bmarks = db.query(Bookmark).filter(
        Bookmark.user_id == current_user.id,
        (Bookmark.title.ilike(query_str)) | (Bookmark.content.ilike(query_str))
    ).limit(5).all()
    for b in bmarks:
        results["bookmarks"].append({
            "id": b.id,
            "title": b.title,
            "category": b.category,
            "content": b.content[:120]
        })

    return results
