import os
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.config import settings
from app.core.security import sanitize_filename, sanitize_text
from app.models.models import Document, DocumentChunk, User
from app.services.document_service import ALLOWED_EXTENSIONS, document_service
from app.services.vector_store import rank_chunks_semantically

router = APIRouter()


class DocAskRequest(BaseModel):
    question: str


def _serialize_doc(d: Document) -> dict:
    return {
        "id": d.id,
        "user_id": d.user_id,
        "subject_id": d.subject_id,
        "title": d.title,
        "file_type": d.file_type,
        "file_size": d.file_size,
        "page_count": d.page_count or 1,
        "word_count": d.word_count or 0,
        "summary_short": d.summary_short,
        "summary_detailed": d.summary_detailed,
        "summary_exam": d.summary_exam,
        "key_points": d.key_points or [],
        "podcast_script": d.podcast_script,
        "chunks_count": len(d.chunks),
        "created_at": d.created_at,
    }


@router.get("/")
def list_documents(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    docs = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )
    return [_serialize_doc(d) for d in docs]


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    subject_id: Optional[int] = Form(None),
    title: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    safe_name = sanitize_filename(file.filename or "notes.txt")
    ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else "txt"
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '.{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    raw_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    stored_path = os.path.join(settings.UPLOAD_DIR, f"u{current_user.id}_{safe_name}")
    with open(stored_path, "wb") as f:
        f.write(raw_bytes)

    try:
        pages = document_service.extract_pages_from_bytes(raw_bytes, ext)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    doc_title = sanitize_text(title, 200) if title else safe_name
    summaries = document_service.build_summaries_from_text(doc_title, pages)
    chunks = document_service.create_chunks_with_pages(pages)

    doc = Document(
        user_id=current_user.id,
        subject_id=subject_id,
        title=doc_title,
        file_path=stored_path,
        file_type=ext,
        file_size=len(raw_bytes),
        page_count=summaries["page_count"],
        word_count=summaries["word_count"],
        summary_short=summaries["summary_short"],
        summary_detailed=summaries["summary_detailed"],
        summary_exam=summaries["summary_exam"],
        key_points=summaries["key_points"],
        podcast_script=summaries["podcast_script"],
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    for ch in chunks:
        db.add(
            DocumentChunk(
                document_id=doc.id,
                chunk_index=ch["chunk_index"],
                page_number=ch["page_number"],
                text=ch["text"],
                embedding_json=ch["embedding_json"],
            )
        )
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.get("/{doc_id}")
def get_document(doc_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return _serialize_doc(doc)


@router.post("/{doc_id}/ask")
def ask_document(
    doc_id: int,
    body: DocAskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).all()
    chunk_dicts = [
        {
            "chunk_index": c.chunk_index,
            "page_number": c.page_number or 1,
            "text": c.text,
            "embedding_json": c.embedding_json,
        }
        for c in chunks
    ]
    ranked = rank_chunks_semantically(body.question, chunk_dicts, top_k=3, min_score=0.02)
    citations = [
        {
            "document_id": doc.id,
            "document_title": doc.title,
            "page_number": r["page_number"],
            "relevance_score": r["score"],
            "excerpt": r["text"],
        }
        for r in ranked
    ]
    if citations:
        answer = (
            f"Grounded passages from **{doc.title}** matching *\"{body.question}\"*:\n\n"
            + "\n\n".join(
                f"**[Page {c['page_number']} | score {c['relevance_score']}]**\n{c['excerpt']}"
                for c in citations
            )
        )
    else:
        answer = f"No indexed text passages were found in **{doc.title}** for that query."
    return {"answer": answer, "citations": citations, "retrieval_method": "hybrid_cosine_lexical"}


@router.delete("/{doc_id}")
def delete_document(doc_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.file_path and os.path.exists(doc.file_path):
        try:
            os.remove(doc.file_path)
        except OSError:
            pass
    db.delete(doc)
    db.commit()
    return {"status": "deleted", "id": doc_id}
