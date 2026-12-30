"""Unified /api/ai/* intelligence endpoints:
- POST /api/ai/chat
- POST /api/ai/explain
- POST /api/ai/generate-code
- POST /api/ai/debug-code
- POST /api/ai/analyze
- POST /api/ai/summarize
- POST /api/ai/follow-up
- GET  /api/ai/models
- GET  /api/ai/conversations
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.ai.model_client import model_status_summary, verify_provider_connectivity
from app.ai.pipeline import AGENTS_CATALOG, AIPipeline, TEACHING_MODES
from app.api.deps import get_current_user, get_db
from app.core.security import sanitize_text
from app.models.models import Conversation, Document, Message, User
from app.services.code_executor import analyze_code_complexity
from app.services.document_service import document_service

router = APIRouter()


class AIChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=8000)
    conversation_id: Optional[int] = None
    subject_id: Optional[int] = None
    document_id: Optional[int] = None
    level: Optional[str] = "beginner"
    agent: Optional[str] = None
    image_base64: Optional[str] = None
    image_mime: Optional[str] = "image/png"


class AIExplainRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=2000)
    level: Optional[str] = "beginner"
    document_id: Optional[int] = None


class AIGenerateCodeRequest(BaseModel):
    problem: str = Field(..., min_length=1, max_length=4000)
    language: Optional[str] = "python"
    constraints: Optional[List[str]] = None
    class_name: Optional[str] = None
    level: Optional[str] = "beginner"


class AIDebugCodeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=16000)
    language: Optional[str] = "python"
    error_message: Optional[str] = ""


class AIAnalyzeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=16000)
    language: Optional[str] = "python"


class AISummarizeRequest(BaseModel):
    text: Optional[str] = None
    document_id: Optional[int] = None
    title: Optional[str] = "Summary"


class AIFollowUpRequest(BaseModel):
    conversation_id: int
    prompt: str = Field(..., min_length=1, max_length=4000)
    level: Optional[str] = None


def _persist_turn(
    db: Session,
    user: User,
    prompt: str,
    result: dict,
    conversation_id: Optional[int] = None,
    subject_id: Optional[int] = None,
) -> Conversation:
    conv = None
    if conversation_id:
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id, Conversation.user_id == user.id)
            .first()
        )
    if not conv:
        conv = Conversation(
            user_id=user.id,
            subject_id=subject_id,
            title=prompt[:60] + ("..." if len(prompt) > 60 else ""),
            level=result.get("mode", "beginner"),
            active_agent=result.get("agent_used", "tutor"),
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    db.add(Message(conversation_id=conv.id, sender="user", content=prompt, mode=result.get("mode", "beginner"), agent_used=result.get("agent_used", "tutor")))
    db.add(
        Message(
            conversation_id=conv.id,
            sender="assistant",
            content=result["content"],
            code_snippet=result.get("code_snippet"),
            follow_ups=result.get("follow_ups", []),
            practice_question=result.get("practice_question"),
            agent_used=result.get("agent_used", "tutor"),
            mode=result.get("mode", "beginner"),
            confidence_level=result.get("confidence_level", "structured_curriculum"),
            citations=result.get("citations", []),
            provider=result.get("provider", "local_engine"),
        )
    )
    conv.level = result.get("mode", conv.level)
    conv.active_agent = result.get("agent_used", conv.active_agent)
    conv.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(conv)
    return conv


def _load_history(db: Session, user: User, conversation_id: Optional[int]) -> List[dict]:
    if not conversation_id:
        return []
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user.id)
        .first()
    )
    if not conv:
        return []
    return [
        {"sender": m.sender, "content": m.content, "code_snippet": m.code_snippet}
        for m in conv.messages[-12:]
    ]


class VerifyProviderRequest(BaseModel):
    provider: Optional[str] = None


class RenameConversationRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=140)


@router.post("/verify-provider")
def verify_provider(body: Optional[VerifyProviderRequest] = None, current_user: User = Depends(get_current_user)):
    return verify_provider_connectivity(body.provider if body else None)


@router.get("/models")
def list_models(current_user: User = Depends(get_current_user)):
    return {
        **model_status_summary(),
        "agents": AGENTS_CATALOG,
        "teaching_modes": TEACHING_MODES,
    }


@router.get("/conversations")
def list_ai_conversations(
    q: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    if q and q.strip():
        query = query.filter(Conversation.title.ilike(f"%{q.strip()}%"))
    convs = query.order_by(Conversation.updated_at.desc()).limit(40).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "level": c.level,
            "active_agent": c.active_agent,
            "messages_count": len(c.messages),
            "updated_at": c.updated_at,
        }
        for c in convs
    ]


@router.patch("/conversations/{conversation_id}")
def rename_ai_conversation(
    conversation_id: int,
    body: RenameConversationRequest,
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
    conv.title = sanitize_text(body.title, 140)
    conv.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    return {"id": conv.id, "title": conv.title}


@router.post("/chat")
def ai_chat(body: AIChatRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    prompt = sanitize_text(body.prompt, 8000)
    history = _load_history(db, current_user, body.conversation_id)
    result = AIPipeline.run(
        db=db,
        user=current_user,
        prompt=prompt,
        mode=body.level or "beginner",
        requested_agent=body.agent,
        document_id=body.document_id,
        history=history,
        image_base64=body.image_base64,
        image_mime=body.image_mime or "image/png",
    )
    conv = _persist_turn(db, current_user, prompt, result, body.conversation_id, body.subject_id)
    return {"conversation_id": conv.id, **result}


@router.post("/explain")
def ai_explain(body: AIExplainRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    prompt = f"Explain {sanitize_text(body.topic, 1800)}"
    result = AIPipeline.run(
        db=db,
        user=current_user,
        prompt=prompt,
        mode=body.level or "beginner",
        requested_agent="document" if body.document_id else "tutor",
        document_id=body.document_id,
    )
    return result


@router.post("/generate-code")
def ai_generate_code(body: AIGenerateCodeRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    bits = [f"Write a complete {body.language} program for: {sanitize_text(body.problem, 3500)}"]
    if body.class_name:
        bits.append(f"Use class named {body.class_name}.")
    if body.constraints:
        bits.append("Constraints: " + ", ".join(body.constraints) + ".")
    prompt = " ".join(bits)
    result = AIPipeline.run(
        db=db,
        user=current_user,
        prompt=prompt,
        mode=body.level or "beginner",
        requested_agent="programming",
    )
    return result


@router.post("/debug-code")
def ai_debug_code(body: AIDebugCodeRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    err = f"\nError message: {body.error_message}" if body.error_message else ""
    prompt = f"Debug this {body.language} program:{err}\n```{body.language}\n{body.code}\n```"
    result = AIPipeline.run(
        db=db,
        user=current_user,
        prompt=prompt,
        mode="practical",
        requested_agent="programming",
    )
    return result


@router.post("/analyze")
def ai_analyze(body: AIAnalyzeRequest, current_user: User = Depends(get_current_user)):
    return analyze_code_complexity(body.code, body.language or "python")


@router.post("/summarize")
def ai_summarize(body: AISummarizeRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if body.document_id:
        doc = db.query(Document).filter(Document.id == body.document_id, Document.user_id == current_user.id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found.")
        return {
            "title": doc.title,
            "summary_short": doc.summary_short,
            "summary_detailed": doc.summary_detailed,
            "summary_exam": doc.summary_exam,
            "key_points": doc.key_points or [],
        }
    if not body.text or not body.text.strip():
        raise HTTPException(status_code=400, detail="Provide either `document_id` or `text`.")
    return document_service.build_summaries_from_text(body.title or "Notes", [(1, sanitize_text(body.text, 20000))])


@router.post("/follow-up")
def ai_follow_up(body: AIFollowUpRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == body.conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    history = [
        {"sender": m.sender, "content": m.content, "code_snippet": m.code_snippet}
        for m in conv.messages[-12:]
    ]
    prompt = sanitize_text(body.prompt, 4000)
    result = AIPipeline.run(
        db=db,
        user=current_user,
        prompt=prompt,
        mode=body.level or conv.level or "beginner",
        history=history,
    )
    _persist_turn(db, current_user, prompt, result, conv.id, conv.subject_id)
    return {"conversation_id": conv.id, **result}
