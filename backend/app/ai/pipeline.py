"""Unified Multi-Agent AI Intelligence Pipeline (LearnMate AI v3).

Flow:
1. Classify question (type, subject, language, class name, constraints, follow-up, agent, tier)
2. Build shared student context (profile, weak topics, goals, long-term memory, history)
3. Retrieve relevant uploaded document excerpts (skipping binary garbage)
4. If a live LLM provider is configured -> build tailored prompt -> generate -> validate
   (syntax, constraints, completeness, anti-repetition) -> auto-regenerate once if needed
5. Otherwise -> run honest local fallback chain:
   math solver -> specialized coding/CS handlers -> multi-language recipes ->
   curated KB (with history anchoring) -> library RAG -> Wikipedia API -> honest miss
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.classifier import QuestionClassification, classify_question
from app.ai.model_client import model_client, model_status_summary
from app.ai.prompt_engine import build_system_prompt
from app.ai.quality_validator import ValidationReport, validate_response
from app.ai.specialized_local import solve_local_specialized
from app.models.models import (
    Document,
    DocumentChunk,
    LearningGoal,
    LearningMemory,
    QuizAttempt,
    Subject,
    Topic,
    User,
    UserPreference,
)
from app.services.code_executor import analyze_code_complexity
from app.services.code_recipes import match_code_recipe
from app.services.document_service import is_binary_garbage
from app.services.learning_engine import build_learning_dna, compute_transparent_mastery
from app.services.tutor_knowledge import (
    KNOWLEDGE_BASE,
    find_knowledge_entry,
    format_knowledge_answer,
    try_safe_math,
)
from app.services.vector_store import rank_chunks_semantically
from app.services.web_knowledge import fetch_wikipedia_answer

logger = logging.getLogger("ai.pipeline")

AGENTS_CATALOG: List[Dict[str, str]] = [
    {"id": "tutor", "name": "Tutor Agent", "role": "Adaptive academic explanations across CS, STEM, and general subjects"},
    {"id": "programming", "name": "Programming Agent", "role": "Complete code generation, debugging, output tracing, and optimization (C, C++, Java, Python, JS, SQL)"},
    {"id": "mathematics", "name": "Mathematics Agent", "role": "Step-by-step equations, calculus, algebra, and verified calculations"},
    {"id": "research", "name": "Research Agent", "role": "Structured academic research separating verified sources from uncertainty"},
    {"id": "document", "name": "Document Agent", "role": "Page-cited RAG answers from uploaded PDF, DOCX, PPTX, and TXT materials"},
    {"id": "assessment", "name": "Assessment Agent", "role": "Adaptive quiz generation, grading, explanations, and retests"},
    {"id": "planner", "name": "Planner Agent", "role": "Daily/weekly/monthly schedules prioritized by weak topics and deadlines"},
    {"id": "analytics", "name": "Analytics Agent", "role": "Transparent mastery breakdown, weak-topic alerts, and Learning DNA"},
    {"id": "memory", "name": "Memory Agent", "role": "Long-term persistence of goals, preferences, completed topics, and misconceptions"},
    {"id": "revision", "name": "Revision Agent", "role": "SM-2 active recall, cheat sheets, and concept flowcharts"},
]

TEACHING_MODES = [
    "beginner",
    "intermediate",
    "advanced",
    "practical",
    "interview",
    "revision",
    "debug",
    "socratic",
    "exam_prep",
]


def _clean_excerpt(text: str, max_chars: int = 220) -> str:
    compact = re.sub(r"\s+", " ", (text or "").strip())
    if len(compact) <= max_chars:
        return compact
    trimmed = compact[:max_chars].rsplit(" ", 1)[0].rstrip(" ,.;:")
    return f"{trimmed}…"


def build_shared_context(db: Session, user: User) -> Dict[str, Any]:
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    memories = (
        db.query(LearningMemory)
        .filter(LearningMemory.user_id == user.id)
        .order_by(LearningMemory.importance.desc(), LearningMemory.updated_at.desc())
        .limit(12)
        .all()
    )
    goals = (
        db.query(LearningGoal)
        .filter(LearningGoal.user_id == user.id, LearningGoal.status == "active")
        .limit(5)
        .all()
    )
    subjects = db.query(Subject).filter(Subject.user_id == user.id).all()
    s_ids = [s.id for s in subjects]
    weak_topics = (
        db.query(Topic)
        .filter(Topic.subject_id.in_(s_ids), Topic.is_weak == True)  # noqa: E712
        .limit(6)
        .all()
        if s_ids else []
    )
    recent_attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.completed_at.desc())
        .limit(4)
        .all()
    )
    return {
        "user_name": user.full_name,
        "course": user.course,
        "education_level": user.education_level,
        "target_exam": user.target_exam,
        "preferred_mode": pref.default_teaching_mode if pref else "beginner",
        "learning_style": pref.learning_style if pref else "mixed",
        "weak_topics": [t.title for t in weak_topics],
        "active_goals": [g.title for g in goals],
        "memories": [
            {"type": m.memory_type, "topic": m.topic_name, "content": m.content}
            for m in memories
        ],
        "recent_quiz_scores": [
            {"accuracy": a.accuracy_percentage, "weak_topics": a.weak_topics or []}
            for a in recent_attempts
        ],
    }


def extract_and_store_memories(db: Session, user_id: int, prompt: str, cls: QuestionClassification) -> List[str]:
    stored: List[str] = []
    p_low = prompt.lower().strip()
    rules = [
        ("goal", r"(?:my goal is|i want to master|preparing for|aiming for)\s+(.{4,120})", 5),
        ("preference", r"(?:i prefer|explain using|i learn best with)\s+(.{4,100})", 4),
        ("misconception", r"(?:i(?:'m| am) confused about|i always forget|i struggle with|i don'?t understand)\s+(.{4,100})", 4),
        ("completed_topic", r"(?:i finished|i completed|i mastered)\s+(.{4,90})", 3),
    ]
    for mem_type, pat, importance in rules:
        m = re.search(pat, p_low)
        if not m:
            continue
        topic_snippet = m.group(1).strip(" .?!").title()[:120]
        existing = (
            db.query(LearningMemory)
            .filter(
                LearningMemory.user_id == user_id,
                LearningMemory.memory_type == mem_type,
                LearningMemory.topic_name == topic_snippet,
            )
            .first()
        )
        if existing:
            existing.occurrences = (existing.occurrences or 1) + 1
            existing.content = prompt[:300]
        else:
            db.add(
                LearningMemory(
                    user_id=user_id,
                    memory_type=mem_type,
                    topic_name=topic_snippet,
                    content=prompt[:300],
                    source="chat",
                    importance=importance,
                )
            )
        stored.append(f"{mem_type}: {topic_snippet}")

    # Track programming language currently being studied
    if cls.language and cls.question_type in ("program_generation", "code_debugging"):
        lang_topic = f"Studying {cls.language.upper()}"
        existing = (
            db.query(LearningMemory)
            .filter(
                LearningMemory.user_id == user_id,
                LearningMemory.memory_type == "preference",
                LearningMemory.topic_name == lang_topic,
            )
            .first()
        )
        if existing:
            existing.occurrences = (existing.occurrences or 1) + 1
        else:
            db.add(
                LearningMemory(
                    user_id=user_id,
                    memory_type="preference",
                    topic_name=lang_topic,
                    content=f"Practicing {cls.language.upper()} programs.",
                    source="chat",
                    importance=2,
                )
            )
    if stored or (cls.language and cls.question_type in ("program_generation", "code_debugging")):
        db.commit()
    return stored


def retrieve_document_citations(
    db: Session,
    user_id: int,
    prompt: str,
    document_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    query = db.query(Document).filter(Document.user_id == user_id)
    if document_id:
        query = query.filter(Document.id == document_id)
    docs = query.order_by(Document.created_at.desc()).limit(10).all()
    if not docs:
        return []
    doc_map = {d.id: d.title for d in docs}
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id.in_(list(doc_map.keys())))
        .limit(400)
        .all()
    )
    chunk_dicts = [
        {
            "document_id": c.document_id,
            "document_title": doc_map.get(c.document_id, "Document"),
            "page_number": c.page_number or 1,
            "chunk_index": c.chunk_index,
            "text": c.text,
            "embedding_json": c.embedding_json,
        }
        for c in chunks
        if not is_binary_garbage(c.text)
    ]
    if not chunk_dicts:
        return []
    threshold = 0.08 if document_id else 0.22
    ranked = rank_chunks_semantically(prompt, chunk_dicts, top_k=3, min_score=threshold, allow_fallback=bool(document_id))
    return [
        {
            "document_id": r["document_id"],
            "document_title": r["document_title"],
            "page_number": r["page_number"],
            "relevance_score": r["score"],
            "excerpt": _clean_excerpt(r["text"]),
        }
        for r in ranked
    ]


class AIPipeline:
    @classmethod
    def run(
        cls,
        db: Session,
        user: User,
        prompt: str,
        mode: str = "beginner",
        requested_agent: Optional[str] = None,
        document_id: Optional[int] = None,
        history: Optional[List[Dict[str, str]]] = None,
        image_base64: Optional[str] = None,
        image_mime: str = "image/png",
    ) -> Dict[str, Any]:
        norm_mode = (mode or "beginner").lower().strip()
        if norm_mode == "exam_prep":
            norm_mode = "revision"
        if norm_mode not in TEACHING_MODES:
            norm_mode = "beginner"

        q_cls = classify_question(
            prompt=prompt,
            history=history,
            has_document=bool(document_id),
            requested_agent=requested_agent,
            has_image=bool(image_base64),
        )
        ctx = build_shared_context(db, user)
        saved_memories = extract_and_store_memories(db, user.id, prompt, q_cls)
        citations = retrieve_document_citations(db, user.id, prompt, document_id)
        status = model_status_summary()

        # Analytics & Memory agents read directly from live persisted DB records
        if q_cls.agent == "analytics":
            return cls._handle_analytics(db, user, q_cls, norm_mode, ctx, saved_memories)
        if q_cls.agent == "memory":
            return cls._handle_memory(q_cls, norm_mode, ctx, saved_memories)

        # LIVE LLM PATH (with quality validation + 1 regeneration retry on syntax/constraint/repetition issues)
        if status["llm_configured"]:
            llm_result = cls._run_live_llm(prompt, q_cls, norm_mode, ctx, citations, history, image_base64, image_mime)
            if llm_result:
                llm_result["memories_saved"] = saved_memories
                llm_result["citations"] = citations
                return llm_result

        # LOCAL ENGINE FALLBACK (honest, deterministic, verified)
        local_res = cls._run_local_fallback(db, user, prompt, q_cls, norm_mode, ctx, citations, saved_memories, history)
        validation: ValidationReport = validate_response(
            content=local_res["content"],
            code_snippet=local_res.get("code_snippet"),
            cls=q_cls,
            prompt=prompt,
            history=history,
        )
        local_res.update({
            "agent_used": q_cls.agent,
            "mode": norm_mode,
            "citations": citations,
            "provider": "local_engine",
            "model": "structured-local-rag-v3",
            "llm_configured": False,
            "memories_saved": saved_memories,
            "validation_passed": validation.passed,
            "validation_issues": validation.issues,
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "latency_ms": 0.0},
        })
        return local_res

    @classmethod
    def _run_live_llm(
        cls,
        prompt: str,
        q_cls: QuestionClassification,
        mode: str,
        ctx: Dict[str, Any],
        citations: List[Dict[str, Any]],
        history: Optional[List[Dict[str, str]]],
        image_base64: Optional[str],
        image_mime: str,
    ) -> Optional[Dict[str, Any]]:
        retry_feedback: Optional[str] = None
        last_payload: Optional[Dict[str, Any]] = None

        for attempt in range(2):
            sys_prompt = build_system_prompt(q_cls, mode, ctx, citations=citations, retry_feedback=retry_feedback)
            resp = model_client.generate(
                system_prompt=sys_prompt,
                user_prompt=prompt,
                history=history,
                tier=q_cls.tier,
                json_mode=True,
                temperature=0.2 if q_cls.tier == "reasoning" else 0.35,
                image_base64=image_base64,
                image_mime=image_mime,
            )
            if not resp.ok:
                logger.warning("Live LLM attempt %d failed: %s", attempt + 1, resp.error)
                return None

            data = resp.parsed_json or {"content": resp.text}
            content = (data.get("content") or resp.text or "").strip()
            code_snippet = data.get("code_snippet")
            code_lang = data.get("code_language") or q_cls.language

            validation = validate_response(
                content=content,
                code_snippet=code_snippet,
                cls=q_cls,
                prompt=prompt,
                history=history,
            )
            last_payload = {
                "agent_used": q_cls.agent,
                "mode": mode,
                "content": content,
                "code_snippet": code_snippet,
                "code_language": code_lang,
                "follow_ups": data.get("follow_ups") or [],
                "practice_question": data.get("practice_question"),
                "confidence_level": data.get("confidence_level", "verified_from_context" if citations else "structured_curriculum"),
                "provider": resp.usage.provider,
                "model": resp.usage.model,
                "llm_configured": True,
                "validation_passed": validation.passed,
                "validation_issues": validation.issues,
                "usage": {
                    "prompt_tokens": resp.usage.prompt_tokens,
                    "completion_tokens": resp.usage.completion_tokens,
                    "total_tokens": resp.usage.total_tokens,
                    "latency_ms": resp.usage.latency_ms,
                    "retries": resp.usage.retries,
                    "fallback_used": resp.usage.fallback_used,
                },
            }
            if validation.passed:
                return last_payload
            retry_feedback = "\n".join(f"- {iss}" for iss in validation.issues)

        return last_payload

    @classmethod
    def _handle_analytics(cls, db: Session, user: User, q_cls: QuestionClassification, mode: str, ctx: Dict[str, Any], saved_memories: List[str]) -> Dict[str, Any]:
        mastery = compute_transparent_mastery(db, user.id)
        dna = build_learning_dna(db, user.id)
        comps = "\n".join(
            f"- **{k.replace('_', ' ').title()}**: " + (f"{v['score']}% ({v['evidence']})" if v["measured"] else f"Not yet measured ({v['evidence']})")
            for k, v in mastery["components"].items()
        )
        weak_str = f"\n\n**Weak topics to prioritize:** {', '.join(ctx['weak_topics'][:4])}" if ctx["weak_topics"] else ""
        return {
            "agent_used": "analytics",
            "mode": mode,
            "content": (
                f"### Performance Overview\n\n"
                f"**Overall measured mastery:** `{mastery['overall_mastery_score']}%`\n\n{comps}\n\n"
                f"**Learning style:** `{dna['inferred_learning_style']}` · **Recommended difficulty:** `{dna['recommended_next_difficulty']}`"
                f"{weak_str}"
            ),
            "code_snippet": None,
            "follow_ups": ["Show my weak topics", "Recommend my next lesson", "Generate a targeted quiz"],
            "practice_question": "Which measured component has the largest impact on your score right now?",
            "confidence_level": "verified_from_context",
            "citations": [],
            "provider": "persisted_analytics",
            "model": "transparent-mastery-v1",
            "llm_configured": model_status_summary()["llm_configured"],
            "memories_saved": saved_memories,
            "validation_passed": True,
            "validation_issues": [],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "latency_ms": 0.0},
        }

    @classmethod
    def _handle_memory(cls, q_cls: QuestionClassification, mode: str, ctx: Dict[str, Any], saved_memories: List[str]) -> Dict[str, Any]:
        lines = "\n".join(f"- `[{m['type']}]` **{m['topic']}**: {m['content']}" for m in ctx["memories"][:8]) or "- No memories saved yet."
        note = f"\n\n> **Saved:** `{' | '.join(saved_memories)}`" if saved_memories else ""
        return {
            "agent_used": "memory",
            "mode": mode,
            "content": f"### Remembered Learning Context\n\n{lines}{note}",
            "code_snippet": None,
            "follow_ups": ["My goal is to master SQL indexing", "I struggle with recursion", "Show my mastery analytics"],
            "practice_question": None,
            "confidence_level": "verified_from_context",
            "citations": [],
            "provider": "persisted_memory",
            "model": "memory-store-v1",
            "llm_configured": model_status_summary()["llm_configured"],
            "memories_saved": saved_memories,
            "validation_passed": True,
            "validation_issues": [],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "latency_ms": 0.0},
        }

    @classmethod
    def _run_local_fallback(
        cls,
        db: Session,
        user: User,
        prompt: str,
        q_cls: QuestionClassification,
        mode: str,
        ctx: Dict[str, Any],
        citations: List[Dict[str, Any]],
        saved_memories: List[str],
        history: Optional[List[Dict[str, str]]],
    ) -> Dict[str, Any]:
        mem_note = f"\n\n> **Saved to memory:** `{' | '.join(saved_memories)}`" if saved_memories else ""

        # 0. Explicit document question
        if q_cls.agent == "document" and citations:
            top = citations[0]
            return {
                "content": (
                    f"Based on your notes in **{top['document_title']}** (page {top['page_number']}):\n\n"
                    f"> {top['excerpt']}\n\n"
                    f"Open **Sources** below to view all {len(citations)} matching passage(s)." + mem_note
                ),
                "code_snippet": None,
                "follow_ups": ["Summarize this document", "Generate flashcards from these notes", "Quiz me on this chapter"],
                "practice_question": f"How does page {top['page_number']} answer your question in one sentence?",
                "confidence_level": "verified_from_context",
            }

        # 1. Safe math solver (quadratic & arithmetic)
        math_ans = try_safe_math(prompt)
        if math_ans:
            math_ans["content"] += mem_note
            return math_ans

        # 2. High-precision specialized handlers (binary addition, C palindrome num, Java inheritance, OOP compare, Python debug, SQL, linear eq)
        spec = solve_local_specialized(prompt, q_cls, history=history)
        if spec:
            spec["content"] += mem_note
            return spec

        # 3. Multi-language classic program recipes (with follow-up history anchoring)
        recipe = match_code_recipe(prompt, history=history)
        if recipe:
            recipe["content"] += mem_note
            return recipe

        # 4. Greeting
        if re.match(r"^(hi|hello|hey|good morning|good afternoon|good evening|who are you)\b", prompt.lower().strip()):
            return {
                "content": (
                    f"Hi {ctx['user_name'].split()[0]}! Ask me a programming problem, debugging question, math equation, CS concept, or upload notes for page-cited answers.\n\n"
                    "*(Tip: Add `GEMINI_API_KEY` or `OPENAI_API_KEY` in `backend/.env` for live unrestricted LLM inference.)*"
                ),
                "code_snippet": None,
                "follow_ups": ["Write a Java program for binary addition without converting to decimal", "Explain Java inheritance", "Write a C program for palindrome numbers"],
                "practice_question": None,
                "confidence_level": "structured_curriculum",
            }

        # 5. Curated CS/STEM knowledge base (with history anchoring for follow-ups)
        entry, used_history = find_knowledge_entry(prompt, history=history)
        if entry:
            ans = format_knowledge_answer(entry, prompt, mode, used_history=used_history)
            if citations:
                ans["confidence_level"] = "verified_from_context"
            ans["content"] += mem_note
            return ans

        # 6. Uploaded document match (when no KB/recipe matched)
        if citations:
            top = citations[0]
            return {
                "content": (
                    f"From your uploaded notes (**{top['document_title']}**, page {top['page_number']}):\n\n"
                    f"> {top['excerpt']}{mem_note}"
                ),
                "code_snippet": None,
                "follow_ups": ["Summarize this document", "Generate flashcards from these notes", "Quiz me on this topic"],
                "practice_question": f"How does page {top['page_number']} connect to your question?",
                "confidence_level": "verified_from_context",
            }

        # 7. Real Wikipedia factual fallback (skipped for coding/follow-up/debug phrases)
        if q_cls.question_type not in ("program_generation", "code_debugging", "code_output_prediction", "follow_up"):
            wiki = fetch_wikipedia_answer(prompt, mode=mode)
            if wiki:
                wiki["content"] += mem_note
                return wiki

        # 8. Static code review fallback if user pasted code
        if q_cls.agent == "programming" and ("def " in prompt or "class " in prompt or "{" in prompt):
            ca = analyze_code_complexity(prompt, q_cls.language or "python")
            return {
                "content": (
                    f"### Static Code Review\n\n"
                    f"- **Estimated Time:** `{ca['time_complexity']}` · **Space:** `{ca['space_complexity']}`\n"
                    + "\n".join(f"- {o}" for o in ca["optimizations"])
                    + "\n\nAdd `GEMINI_API_KEY` or `OPENAI_API_KEY` in `backend/.env` for full live LLM code synthesis & refactoring."
                ),
                "code_snippet": None,
                "follow_ups": ["Run this in Coding Lab", "Check edge cases", "Explain Big-O complexity"],
                "practice_question": None,
                "confidence_level": "uncertain_verify",
            }

        return {
            "content": (
                f"To answer **\"{prompt}\"** with live AI reasoning and custom code generation, configure `GEMINI_API_KEY`, `OPENAI_API_KEY`, or `CUSTOM_LLM_BASE_URL` in `backend/.env` and restart the server.\n\n"
                "I will not fabricate an incomplete program or unrelated answer while no live LLM is connected." + mem_note
            ),
            "code_snippet": None,
            "follow_ups": ["Write a Java program for binary addition without converting to decimal", "Explain Java inheritance", "Write a C program for palindrome numbers"],
            "practice_question": None,
            "confidence_level": "uncertain_verify",
        }
