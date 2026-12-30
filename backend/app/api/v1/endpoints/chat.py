from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import sanitize_text
from app.models.models import Conversation, Message, User
from app.services.learning_engine import record_daily_progress
from app.services.orchestrator import (
    AGENTS_CATALOG,
    AgentOrchestrator,
    TEACHING_MODES,
    active_llm_provider,
)

router = APIRouter()


class ChatQueryRequest(BaseModel):
    conversation_id: Optional[int] = None
    subject_id: Optional[int] = None
    document_id: Optional[int] = None
    prompt: str
    level: Optional[str] = "beginner"
    agent: Optional[str] = None


def _serialize_message(m: Message) -> dict:
    return {
        "id": m.id,
        "sender": m.sender,
        "content": m.content,
        "code_snippet": m.code_snippet,
        "follow_ups": m.follow_ups or [],
        "practice_question": m.practice_question,
        "agent_used": m.agent_used or "tutor",
        "mode": m.mode or "beginner",
        "confidence_level": m.confidence_level or "structured_curriculum",
        "citations": m.citations or [],
        "provider": m.provider or "local_engine",
        "created_at": m.created_at,
    }


def _serialize_conv(c: Conversation, include_messages: bool = True) -> dict:
    data = {
        "id": c.id,
        "title": c.title,
        "level": c.level,
        "active_agent": c.active_agent or "tutor",
        "subject_id": c.subject_id,
        "created_at": c.created_at,
        "updated_at": c.updated_at,
    }
    if include_messages:
        data["messages"] = [_serialize_message(m) for m in c.messages]
    return data


@router.get("/meta")
def get_chat_meta():
    return {
        "agents": AGENTS_CATALOG,
        "teaching_modes": TEACHING_MODES,
        "ai_provider": active_llm_provider(),
    }


class ConversationRenameRequest(BaseModel):
    title: str


@router.get("/conversations")
def list_conversations(
    q: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(Conversation.title.ilike(like))
    convs = query.order_by(Conversation.updated_at.desc()).limit(40).all()
    return [_serialize_conv(c, include_messages=False) for c in convs]


@router.patch("/conversations/{conversation_id}")
def rename_conversation(
    conversation_id: int,
    body: ConversationRenameRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    new_title = sanitize_text(body.title, 140)
    if not new_title:
        raise HTTPException(status_code=400, detail="Title cannot be empty.")
    conv.title = new_title
    conv.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(conv)
    return _serialize_conv(conv, include_messages=False)


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return _serialize_conv(conv, include_messages=True)


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conv)
    db.commit()
    return {"status": "deleted", "id": conversation_id}


@router.post("/query")
def query_tutor(
    body: ChatQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prompt = sanitize_text(body.prompt, 4000)
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    mode = (body.level or "beginner").lower().strip()
    conversation = None
    if body.conversation_id:
        conversation = (
            db.query(Conversation)
            .filter(Conversation.id == body.conversation_id, Conversation.user_id == current_user.id)
            .first()
        )
    if not conversation:
        conversation = Conversation(
            user_id=current_user.id,
            subject_id=body.subject_id,
            title=prompt[:55] + ("..." if len(prompt) > 55 else ""),
            level=mode,
            active_agent=body.agent or "tutor",
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    user_msg = Message(
        conversation_id=conversation.id,
        sender="user",
        content=prompt,
        mode=mode,
        agent_used=body.agent or "tutor",
    )
    db.add(user_msg)
    db.commit()

    # Load recent conversation turns INCLUDING code_snippet so follow-ups like "explain line 5"
    # or "modify the previous program" have exact access to earlier code!
    prior_msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .order_by(Message.id.asc())
        .all()
    )
    history = [
        {"sender": m.sender, "content": m.content, "code_snippet": m.code_snippet}
        for m in prior_msgs[:-1][-10:]
    ]

    out = AgentOrchestrator.run(
        db=db,
        user=current_user,
        prompt=prompt,
        mode=mode,
        requested_agent=body.agent,
        document_id=body.document_id,
        history=history,
    )

    ai_msg = Message(
        conversation_id=conversation.id,
        sender="assistant",
        content=out["content"],
        code_snippet=out.get("code_snippet"),
        follow_ups=out.get("follow_ups", []),
        practice_question=out.get("practice_question"),
        agent_used=out["agent_used"],
        mode=out["mode"],
        confidence_level=out.get("confidence_level", "structured_curriculum"),
        citations=out.get("citations", []),
        provider=out.get("provider", "local_engine"),
    )
    db.add(ai_msg)
    conversation.level = out["mode"]
    conversation.active_agent = out["agent_used"]
    conversation.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(conversation)

    record_daily_progress(db, current_user.id, study_minutes=2, questions_solved=1)
    payload = _serialize_conv(conversation, include_messages=True)
    payload["latest_meta"] = {
        "agent_used": out["agent_used"],
        "provider": out["provider"],
        "llm_configured": out["llm_configured"],
        "memories_saved": out.get("memories_saved", []),
        "citations_count": len(out.get("citations", [])),
    }
    return payload
