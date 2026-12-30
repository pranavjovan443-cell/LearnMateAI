"""Backward-compatible facade delegating to the unified v3 AI pipeline (`app.ai.pipeline`)."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.model_client import model_status_summary
from app.ai.pipeline import AGENTS_CATALOG, AIPipeline, TEACHING_MODES, build_shared_context
from app.models.models import User


def active_llm_provider() -> Dict[str, Any]:
    s = model_status_summary()
    return {
        "provider": s["provider"],
        "llm_configured": s["llm_configured"],
        "model": s["model"],
        "reasoning_model": s["reasoning_model"],
    }


def build_shared_learning_context(db: Session, user: User) -> Dict[str, Any]:
    return build_shared_context(db, user)


class AgentOrchestrator:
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
        return AIPipeline.run(
            db=db,
            user=user,
            prompt=prompt,
            mode=mode,
            requested_agent=requested_agent,
            document_id=document_id,
            history=history,
            image_base64=image_base64,
            image_mime=image_mime,
        )


def generate_whiteboard_diagram(topic: str, style: str = "flowchart") -> Dict[str, Any]:
    safe = re.sub(r"[^a-zA-Z0-9 _\-&/]", "", topic).strip()[:40] or "Concept"
    if style == "mindmap":
        mermaid = (
            "flowchart LR\n"
            f"  ROOT((\"{safe}\"))\n"
            "  ROOT --> A[\"1. Core Concepts\"]\n"
            "  ROOT --> B[\"2. Algorithms / Rules\"]\n"
            "  ROOT --> C[\"3. Real-World Uses\"]\n"
            "  ROOT --> D[\"4. Common Mistakes\"]"
        )
    else:
        mermaid = (
            "flowchart TD\n"
            f"  S([\"Start: {safe}\"]) --> P[\"Understand Requirements\"]\n"
            "  P --> I[\"Apply Core Principle\"]\n"
            "  I --> E{\"Edge Cases Valid?\"}\n"
            "  E -- No --> FIX[\"Handle Boundary / Null\"] --> I\n"
            "  E -- Yes --> OPT[\"Analyze Complexity / Trade-offs\"]\n"
            "  OPT --> END([\"Verify with Practice\"])"
        )
    nodes = [
        {"id": "n1", "label": safe, "x": 300, "y": 50, "kind": "root"},
        {"id": "n2", "label": "Core Definition", "x": 120, "y": 150, "kind": "concept"},
        {"id": "n3", "label": "Mechanism / Rules", "x": 480, "y": 150, "kind": "concept"},
        {"id": "n4", "label": "Worked Example", "x": 120, "y": 255, "kind": "practice"},
        {"id": "n5", "label": "Edge Cases & Traps", "x": 480, "y": 255, "kind": "warning"},
        {"id": "n6", "label": "Active Recall / Quiz", "x": 300, "y": 350, "kind": "goal"},
    ]
    edges = [
        {"from": "n1", "to": "n2", "label": "defines"},
        {"from": "n1", "to": "n3", "label": "governs"},
        {"from": "n2", "to": "n4", "label": "illustrates"},
        {"from": "n3", "to": "n5", "label": "guards"},
        {"from": "n4", "to": "n6", "label": "tests"},
        {"from": "n5", "to": "n6", "label": "checks"},
    ]
    return {"topic": safe, "style": style, "mermaid": mermaid, "nodes": nodes, "edges": edges}


def generate_podcast_script(title: str, notes_text: str) -> str:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", notes_text) if len(s.strip()) > 20]
    if not sentences:
        sentences = [f"Break {title} into fundamentals, worked examples, and common interview traps."]
    lines = [
        f"Host A: Welcome to LearnMate Audio. Today we're breaking down {title}.",
        "Host B: Let's turn these notes into a clear conversation you can remember.",
    ]
    for i, s in enumerate(sentences[:6]):
        speaker = "Host A" if i % 2 == 0 else "Host B"
        lines.append(f"{speaker}: Key idea {i + 1}: {s[:240]}")
    lines.append("Host A: Pause and recall two main takeaways without checking your notes.")
    return "\n".join(lines)
