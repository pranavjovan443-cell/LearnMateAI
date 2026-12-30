"""Response Quality Validation & Anti-Repetition Engine.

Performs:
1. Code syntax checking (Python AST, brace/paren balance for Java/C/C++/JS)
2. Class/main-method completeness checks for requested programs
3. Constraint compliance checks (e.g. 'without converting to decimal', 'without built-in functions')
4. Semantic duplicate / repetition detection against prior assistant messages in the thread
5. Honesty check (blocks unsupported claims that code was executed when it wasn't)
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from app.ai.classifier import QuestionClassification
from app.services.vector_store import cosine_similarity, embed_text


@dataclass
class ValidationReport:
    passed: bool
    issues: List[str] = field(default_factory=list)
    code_syntax_ok: Optional[bool] = None
    is_repetitive: bool = False
    similarity_score: float = 0.0


def check_code_syntax(code: str, language: Optional[str]) -> Optional[bool]:
    if not code or not code.strip():
        return None
    lang = (language or "").lower()
    if lang == "python":
        try:
            ast.parse(code)
            return True
        except SyntaxError:
            return False

    if lang in ("java", "c", "cpp", "javascript"):
        # Strip string literals & comments before checking bracket balance
        cleaned = re.sub(r"//.*", "", code)
        cleaned = re.sub(r"/\*[\s\S]*?\*/", "", cleaned)
        cleaned = re.sub(r'"(?:\\.|[^"\\])*"', '""', cleaned)
        cleaned = re.sub(r"'(?:\\.|[^'\\])*'", "''", cleaned)
        pairs = {"(": ")", "{": "}", "[": "]"}
        stack: List[str] = []
        for ch in cleaned:
            if ch in pairs:
                stack.append(pairs[ch])
            elif ch in pairs.values():
                if not stack or stack.pop() != ch:
                    return False
        return len(stack) == 0
    return None


def _check_constraints(code: str, cls: QuestionClassification) -> List[str]:
    issues: List[str] = []
    if not code:
        return issues
    c_low = " ".join(cls.constraints).lower()

    if "without converting to decimal" in c_low:
        forbidden = [
            (r"Integer\.parseInt\s*\([^)]*,\s*2\s*\)", "Uses Integer.parseInt(..., 2) which converts binary to decimal."),
            (r"Long\.parseLong\s*\([^)]*,\s*2\s*\)", "Uses Long.parseLong(..., 2) which converts binary to decimal."),
            (r"\bint\s*\([^)]*,\s*2\s*\)", "Uses int(..., 2) which converts binary to decimal."),
            (r"parseInt\s*\([^)]*,\s*2\s*\)", "Uses parseInt(..., 2) which converts binary to decimal."),
            (r"Integer\.toBinaryString", "Uses Integer.toBinaryString instead of direct binary digit addition."),
        ]
        for pat, msg in forbidden:
            if re.search(pat, code):
                issues.append(msg)

    if "without built-in" in c_low or "without using built-in" in c_low:
        forbidden_bi = [
            (r"\[::\s*-1\s*\]", "Uses slice reversal [::-1]."),
            (r"\breversed\s*\(", "Uses built-in reversed()."),
            (r"\.reverse\s*\(", "Uses built-in .reverse()."),
            (r"\bArrays\.sort\s*\(|\bsorted\s*\(|\.sort\s*\(", "Uses built-in sort()."),
        ]
        for pat, msg in forbidden_bi:
            if re.search(pat, code):
                issues.append(msg)

    if cls.requested_class_name and cls.language == "java":
        if not re.search(rf"\bclass\s+{re.escape(cls.requested_class_name)}\b", code):
            issues.append(f"Requested Java class name `{cls.requested_class_name}` is missing.")

    return issues


def detect_repetition(
    candidate_text: str,
    history: Optional[List[Dict[str, str]]],
    prompt: str,
    threshold: float = 0.88,
) -> tuple[bool, float]:
    """Detects whether candidate response is semantically near-duplicate of a prior assistant reply
    while the user asked a *different* question.
    """
    if not history or not candidate_text.strip():
        return False, 0.0

    # If user literally repeated the exact same factual question, same answer is fine
    prev_user = [m["content"].strip().lower() for m in history if m.get("sender") == "user"]
    if prev_user and prompt.strip().lower() == prev_user[-1]:
        return False, 0.0

    cand_vec = embed_text(candidate_text[:1800])
    max_sim = 0.0
    for msg in reversed(history[-8:]):
        if msg.get("sender") != "assistant":
            continue
        sim = cosine_similarity(cand_vec, embed_text((msg.get("content") or "")[:1800]))
        max_sim = max(max_sim, sim)

    return max_sim >= threshold, round(max_sim, 3)


def validate_response(
    content: str,
    code_snippet: Optional[str],
    cls: QuestionClassification,
    prompt: str,
    history: Optional[List[Dict[str, str]]] = None,
    code_executed: bool = False,
) -> ValidationReport:
    issues: List[str] = []
    syntax_ok: Optional[bool] = None

    if not content or len(content.strip()) < 20:
        issues.append("Response content is empty or overly brief.")

    if cls.question_type == "program_generation":
        if not code_snippet or len(code_snippet.strip()) < 15:
            # Allow code inside markdown fence as fallback
            fenced = re.search(r"```[a-zA-Z0-9_+-]*\n([\s\S]+?)```", content or "")
            if fenced:
                code_snippet = fenced.group(1)
            else:
                issues.append("User requested a program, but no complete source code was provided.")

    if code_snippet:
        syntax_ok = check_code_syntax(code_snippet, cls.language)
        if syntax_ok is False:
            issues.append(f"Generated {cls.language or 'code'} snippet failed syntax / bracket-balance validation.")
        if cls.language == "java" and cls.question_type == "program_generation":
            if "class " not in code_snippet:
                issues.append("Java program is missing a class declaration.")
            if "main(" not in code_snippet and "main (" not in code_snippet:
                issues.append("Java program is missing a `main` method.")
        if cls.language in ("c", "cpp") and cls.question_type == "program_generation":
            if "main(" not in code_snippet and "main (" not in code_snippet:
                issues.append(f"{cls.language.upper()} program is missing a `main` function.")
        issues.extend(_check_constraints(code_snippet, cls))

    if not code_executed and re.search(r"\b(?:i\s+(?:just\s+)?(?:ran|executed|tested)\s+(?:this|the)\s+code|verified\s+by\s+running)\b", content or "", re.IGNORECASE):
        issues.append("Response claims code was executed without running it in the sandbox.")

    is_rep, sim = detect_repetition(content, history, prompt)
    if is_rep:
        issues.append(f"Response is too similar ({sim}) to an earlier reply in this conversation.")

    return ValidationReport(
        passed=len(issues) == 0,
        issues=issues,
        code_syntax_ok=syntax_ok,
        is_repetitive=is_rep,
        similarity_score=sim,
    )
