"""Universal Question Classifier & Constraint Extractor.

Classifies every student prompt into:
- question_type (12 distinct academic/technical categories)
- subject / domain
- requested programming language, class name, and explicit restrictions
  (e.g., 'without converting to decimal', 'without built-in functions')
- follow-up intent & resolution
- specialized agent & model tier ('fast' vs 'reasoning')

Internal classification is NEVER leaked directly into user-visible prose unless requested.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

QUESTION_TYPES = [
    "concept_explanation",
    "program_generation",
    "code_debugging",
    "code_output_prediction",
    "math_calculation",
    "algorithm_design",
    "theory_question",
    "scenario_based",
    "comparison",
    "document_based",
    "follow_up",
    "general_knowledge",
]

SUBJECT_PATTERNS: Dict[str, List[str]] = {
    "Java": [r"\bjava\b", r"\bjvm\b", r"\bpublic class\b", r"\babstract class\b", r"\binterface\b", r"\binheritance\b"],
    "Python": [r"\bpython\b", r"\bdef\s+\w+", r"\bdict\b", r"\blist comprehension\b", r"\bdecorator\b"],
    "C++": [r"\bc\+\+\b", r"\bcpp\b", r"\bstd::\b", r"\bcout\b", r"\bvector<"],
    "C": [r"\bc\s+program\b", r"\bin\s+c\b", r"\bprintf\b", r"\bscanf\b", r"\b#include\s*<stdio\.h>"],
    "JavaScript": [r"\bjavascript\b", r"\bjs\b", r"\bnode\.js\b", r"\bconsole\.log\b", r"\basync/await\b"],
    "SQL": [r"\bsql\b", r"\bselect\b.*\bfrom\b", r"\bjoin\b", r"\bgroup by\b", r"\bwhere\b", r"\bmysql\b", r"\bpostgres"],
    "Data Structures": [r"\bdata structure", r"\barray", r"\blinked list", r"\bstack\b", r"\bqueue\b", r"\bbst\b", r"\btree\b", r"\bgraph\b", r"\bheap\b", r"\bhash\s*(?:map|table)"],
    "Algorithms": [r"\balgorithm", r"\bbinary search", r"\blinear search", r"\bdynamic programming", r"\bmerge sort", r"\bquick sort", r"\bsorting\b", r"\bgreedy\b", r"\bbacktracking\b", r"\bbig[- ]o\b", r"\bcomplexity\b", r"\bbfs\b", r"\bdfs\b"],
    "OOP": [r"\boops?\b", r"\bobject[- ]oriented", r"\bpolymorphism", r"\bencapsulation", r"\babstraction", r"\binheritance", r"\babstract class", r"\bsolid\b"],
    "Operating Systems": [r"\boperating system", r"\bprocess\b", r"\bthread\b", r"\bdeadlock", r"\bpaging\b", r"\bvirtual memory", r"\bscheduling\b", r"\bmutex\b", r"\bsemaphore\b"],
    "Computer Networks": [r"\btcp\b", r"\budp\b", r"\bhttp", r"\bhttps", r"\bdns\b", r"\btls\b", r"\bosi\b", r"\bnetwork", r"\bhandshake"],
    "DBMS": [r"\bdbms\b", r"\bnormaliz", r"\b1nf\b", r"\b2nf\b", r"\b3nf\b", r"\bbcnf\b", r"\bacid\b", r"\bmvcc\b", r"\bb\+?\s*tree", r"\btransaction"],
    "Software Engineering": [r"\bdesign pattern", r"\bmvc\b", r"\bagile\b", r"\brest api\b", r"\bmicroservice", r"\bunit test", r"\bci/cd\b", r"\bgit\b"],
    "Computer Architecture": [r"\bcpu\b", r"\bcache\b", r"\bpipeline\b", r"\brisc\b", r"\bcisc\b", r"\bregister\b", r"\balu\b"],
    "Cybersecurity": [r"\bencryption\b", r"\bjwt\b", r"\bxss\b", r"\bsql injection", r"\bcsrf\b", r"\bhashing\b", r"\bcyber"],
    "AI & ML": [r"\bmachine learning", r"\bneural network", r"\bbackprop", r"\bgradient descent", r"\btransformer", r"\brag\b", r"\bllm\b", r"\bdeep learning", r"\boverfitting"],
    "Mathematics": [r"\bequation\b", r"\bquadratic\b", r"\bderivative", r"\bintegral", r"\bcalculus", r"\bmatrix\b", r"\beigenvalue", r"\bsolve\b", r"\balgebra", r"x\^2"],
    "Physics": [r"\bphysics\b", r"\bnewton", r"\bvelocity\b", r"\bacceleration\b", r"\bthermodynamic", r"\bentropy\b", r"\bohm'?s law", r"\bquantum\b", r"\benergy\b"],
    "Chemistry": [r"\bchemistry\b", r"\bmolecule", r"\bcovalent", r"\bionic\b", r"\bph\b", r"\bstoichiometry", r"\breaction\b", r"\bperiodic table"],
    "Statistics": [r"\bprobability\b", r"\bvariance\b", r"\bstandard deviation", r"\bnormal distribution", r"\bbayes\b", r"\bhypothesis test", r"\bp-value"],
}


@dataclass
class QuestionClassification:
    question_type: str
    subject: str
    agent: str
    tier: str  # fast | reasoning
    language: Optional[str] = None
    requested_class_name: Optional[str] = None
    constraints: List[str] = field(default_factory=list)
    wants_single_simple: bool = False
    wants_multiple_approaches: bool = False
    is_follow_up: bool = False
    follow_up_intent: Optional[str] = None


def _detect_language(text_lower: str) -> Optional[str]:
    if re.search(r"\b(c\+\+|cpp)\b", text_lower):
        return "cpp"
    if re.search(r"\bjava\b", text_lower) and not re.search(r"\bjavascript\b", text_lower):
        return "java"
    if re.search(r"\b(javascript|js|node\.?js)\b", text_lower):
        return "javascript"
    if re.search(r"\bsql\b|\bselect\b[\s\S]+\bfrom\b|\bcreate table\b", text_lower):
        return "sql"
    if re.search(r"\bpython\b|\bdef\s+\w+\s*\(|\bprint\s*\(", text_lower):
        return "python"
    if re.search(r"\bin\s+c\b|\bc\s+(?:program|code|language)\b|#include\s*<stdio\.h>|\bprintf\s*\(", text_lower):
        return "c"
    return None


def _detect_subject(text_lower: str) -> str:
    best_subj = "General"
    best_hits = 0
    for subj, patterns in SUBJECT_PATTERNS.items():
        hits = sum(1 for pat in patterns if re.search(pat, text_lower))
        if hits > best_hits:
            best_hits = hits
            best_subj = subj
    return best_subj


def _extract_constraints(prompt: str) -> List[str]:
    constraints: List[str] = []
    patterns = [
        r"(without\s+converting\s+to\s+decimal)",
        r"(without\s+(?:using\s+)?built[- ]?in(?:\s+functions?)?)",
        r"(without\s+(?:using\s+)?(?:recursion|loops?|extra\s+space|sorting|temp\s+variable|third\s+variable|hash\s*map|collections?|library))",
        r"(using\s+(?:only\s+)?(?:recursion|iteration|two\s+pointers?|stack|queue|hash\s*map|bit(?:wise)?))",
        r"(in\s+o\([^)]+\)\s*(?:time|space))",
        r"(case[- ]insensitive)",
        r"(handle\s+edge\s+cases)",
        r"(line[- ]by[- ]line)",
    ]
    p_low = prompt.lower()
    for pat in patterns:
        for m in re.finditer(pat, p_low):
            val = m.group(1).strip()
            if val not in constraints:
                constraints.append(val)
    return constraints


def _extract_class_name(prompt: str) -> Optional[str]:
    m = re.search(r"\bclass\s+(?:named?|called)\s+([A-Za-z_]\w*)", prompt, re.IGNORECASE)
    if m:
        return m.group(1)
    m2 = re.search(r"\b(?:use|using)\s+(?:a\s+)?(?:different\s+)?class(?:\s+name)?\s+([A-Z][A-Za-z0-9_]*)", prompt)
    if m2:
        return m2.group(1)
    return None


def _detect_follow_up(prompt: str, has_history: bool) -> tuple[bool, Optional[str]]:
    if not has_history:
        return False, None
    p = prompt.strip().lower().rstrip("?.!")
    follow_map = [
        ("change_class_name", r"(?:use|rename)\s+(?:a\s+)?(?:different\s+)?class"),
        ("without_builtins", r"^without\s+built[- ]?in|^no\s+built[- ]?in"),
        ("line_by_line", r"explain\s+(?:it\s+)?line[- ]by[- ]line|line[- ]by[- ]line"),
        ("show_output", r"^(?:show|give|what\s+is)\s+(?:the\s+)?(?:sample\s+)?output"),
        ("another_method", r"(?:another|other|different|better|optimized)\s+(?:method|way|approach|solution)"),
        ("write_program", r"^(?:can you\s+)?(?:write|give|show)\s+(?:me\s+)?(?:the\s+)?(?:program|code|solution)|^in\s+(?:java|python|c\+\+|cpp|c|javascript|js)$"),
        ("explain_this", r"^(?:explain\s+(?:this|that|it)|simplify|in\s+simple\s+terms|tell\s+me\s+more|go\s+deeper)$"),
    ]
    for intent, pat in follow_map:
        if re.search(pat, p):
            return True, intent
    if len(p.split()) <= 5 and re.search(r"\b(it|this|that|same|above|previous)\b", p):
        return True, "explain_this"
    return False, None


def classify_question(
    prompt: str,
    history: Optional[List[Dict[str, str]]] = None,
    has_document: bool = False,
    requested_agent: Optional[str] = None,
    has_image: bool = False,
) -> QuestionClassification:
    p = prompt.strip()
    p_low = p.lower()
    lang = _detect_language(p_low)
    subject = _detect_subject(p_low)
    constraints = _extract_constraints(p)
    class_name = _extract_class_name(p)
    is_fu, fu_intent = _detect_follow_up(p, bool(history))

    wants_single_simple = bool(re.search(r"\b(one\s+simple|just\s+one|single\s+(?:simple\s+)?program|simple\s+program\s+only)\b", p_low))
    wants_multiple = bool(re.search(r"\b(multiple\s+(?:ways|approaches|methods)|different\s+(?:ways|approaches)|another\s+method|optimized\s+and\s+simple|all\s+approaches)\b", p_low)) and not wants_single_simple

    # Determine question_type (strict priority order!)
    if has_document or re.search(r"\b(uploaded\s+(?:pdf|doc|file|notes)|from\s+(?:the|my)\s+(?:pdf|document|notes)|cite\s+page|page\s+\d+)\b", p_low):
        qtype = "document_based"
    elif re.search(r"\b(debug|fix\s+(?:this|my|the)\s+(?:code|bug|error|program)|what(?:'s| is)\s+wrong\s+with|traceback|syntaxerror|typeerror|indexerror|nullpointer)\b", p_low) or (
        ("```" in p or re.search(r"\bdef\s+\w+|\bpublic\s+class\b|#include", p)) and re.search(r"\b(bug|error|fix|wrong|fail|crash|debug)\b", p_low)
    ):
        qtype = "code_debugging"
    elif re.search(r"\b(what\s+(?:is|will\s+be)\s+the\s+output|predict\s+the\s+output|trace\s+the\s+output)\b", p_low):
        qtype = "code_output_prediction"
    elif re.search(r"\b(write|generate|create|give|show|implement|build)\b[\s\S]{0,40}\b(program|code|function|class|method|script|sql\s+quer(?:y|ies)|query|queries)\b", p_low) or re.search(
        r"\b(program|code)\s+(?:for|to|in|checking)\b", p_low
    ) or re.search(r"\bcheck\s+whether\b|\bcheck\s+if\s+(?:a|the)\s+(?:string|number|array)\b", p_low):
        qtype = "program_generation"
    elif re.search(r"\b(solve|calculate|compute|evaluate|derivative\s+of|integral\s+of|roots?\s+of|factorize|simplify)\b", p_low) or (
        re.search(r"x\s*(?:\^2|\*\*2|²)|[\d]+\s*[+\-*/^]\s*[\d]+", p_low) and "=" in p_low or bool(re.fullmatch(r"[\d\s+\-*/().^%]+", p_low.strip("? ")))
    ):
        qtype = "math_calculation"
    elif re.search(r"\b(difference\s+between|compare|vs\.?|versus|contrast)\b", p_low):
        qtype = "comparison"
    elif is_fu:
        qtype = "follow_up"
    elif re.search(r"\b(design\s+an?\s+algorithm|pseudocode|optimal\s+approach|time\s+complexity\s+for\s+solving|algorithm\s+to)\b", p_low):
        qtype = "algorithm_design"
    elif re.search(r"\b(suppose|imagine|scenario|if\s+a\s+system|in\s+a\s+company|how\s+would\s+you\s+design|case\s+study|at\s+100x\s+scale)\b", p_low):
        qtype = "scenario_based"
    elif re.search(r"\b(state\s+and\s+prove|define\s+and\s+explain|short\s+note|essay|advantages\s+and\s+disadvantages|characteristics\s+of|types\s+of)\b", p_low):
        qtype = "theory_question"
    elif re.search(r"\b(explain|what\s+is|what\s+are|how\s+does|how\s+do|why\s+does|describe|concept\s+of)\b", p_low):
        qtype = "concept_explanation"
    else:
        qtype = "general_knowledge"

    # Override agent if explicitly requested
    valid_agents = {"tutor", "programming", "coding", "mathematics", "research", "document", "assessment", "quiz", "planner", "study_planner", "analytics", "memory", "interview", "revision"}
    if requested_agent and requested_agent in valid_agents:
        agent = {"coding": "programming", "quiz": "assessment", "study_planner": "planner"}.get(requested_agent, requested_agent)
    elif qtype in ("program_generation", "code_debugging", "code_output_prediction", "algorithm_design"):
        agent = "programming"
    elif qtype == "math_calculation":
        agent = "mathematics"
    elif qtype == "document_based":
        agent = "document"
    elif re.search(r"\b(quiz\s+me|test\s+me|practice\s+questions|generate\s+quiz|mcq)\b", p_low):
        agent = "assessment"
    elif re.search(r"\b(study\s+plan|timetable|schedule|weekly\s+plan)\b", p_low):
        agent = "planner"
    elif re.search(r"\b(my\s+progress|mastery|weak\s+topics|learning\s+dna|analytics)\b", p_low):
        agent = "analytics"
    elif re.search(r"\b(remember\s+that|my\s+goal\s+is|i\s+prefer|what\s+do\s+you\s+remember)\b", p_low):
        agent = "memory"
    elif re.search(r"\b(research|literature|citation|peer[- ]reviewed|paper)\b", p_low):
        agent = "research"
    elif re.search(r"\b(interview|star\s+method|hr\s+question)\b", p_low):
        agent = "interview"
    elif re.search(r"\b(revise|flashcard|spaced\s+repetition|cheat\s+sheet)\b", p_low):
        agent = "revision"
    else:
        agent = "tutor"

    # Model tier selection: reasoning model for complex coding/debug/math/algorithm/image tasks
    complex_types = {"program_generation", "code_debugging", "code_output_prediction", "math_calculation", "algorithm_design", "scenario_based"}
    tier = "reasoning" if (qtype in complex_types or has_image or len(constraints) > 0 or len(p) > 220) else "fast"

    return QuestionClassification(
        question_type=qtype,
        subject=subject,
        agent=agent,
        tier=tier,
        language=lang,
        requested_class_name=class_name,
        constraints=constraints,
        wants_single_simple=wants_single_simple,
        wants_multiple_approaches=wants_multiple,
        is_follow_up=is_fu,
        follow_up_intent=fu_intent,
    )
