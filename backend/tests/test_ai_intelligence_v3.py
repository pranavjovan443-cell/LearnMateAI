"""Comprehensive test suite for LearnMate AI v3 intelligence engine.

Covers all 10 required academic & programming scenarios plus:
- Question classifier & constraint extraction
- Quality validator (syntax, constraints, class name, honesty, anti-repetition)
- Live LLM regeneration loop (mocked provider verifying real prompt + retry flow)
- All /api/ai/* REST endpoints
"""

import io
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.ai.classifier import classify_question
from app.ai.model_client import LLMResponse, LLMUsage
from app.ai.quality_validator import validate_response
from app.api.deps import get_db
from app.core.database import Base
from app.main import app, seed_initial_data

TEST_DB_URL = "sqlite:///./test_ai_v3.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
with TestingSession() as _db:
    seed_initial_data(_db)


def override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
client = TestClient(app)


def _headers():
    r = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "password123"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_classifier_and_constraints():
    c1 = classify_question("Write a Java program for binary addition without converting to decimal using class BinarySum")
    assert c1.question_type == "program_generation"
    assert c1.language == "java"
    assert c1.agent == "programming"
    assert c1.tier == "reasoning"
    assert "without converting to decimal" in c1.constraints
    assert c1.requested_class_name == "BinarySum"

    c2 = classify_question("Explain the difference between abstract classes and interfaces")
    assert c2.question_type == "comparison"
    assert c2.agent == "tutor"

    c3 = classify_question("Solve 2x + 5 = 17")
    assert c3.question_type == "math_calculation"
    assert c3.agent == "mathematics"

    c4 = classify_question("in java", history=[{"sender": "user", "content": "palindrome program"}])
    assert c4.is_follow_up is True


def test_quality_validator_catches_bad_code_and_violations():
    cls = classify_question("Write a Java program for binary addition without converting to decimal using class MyAdder")
    bad_java = "public class Wrong { public static void main(String[] a) { int x = Integer.parseInt(\"10\", 2); } }"
    report = validate_response("Here is the program.", bad_java, cls, "binary add")
    assert report.passed is False
    assert any("parseInt" in i for i in report.issues)
    assert any("MyAdder" in i for i in report.issues)

    py_cls = classify_question("Write a Python program to greet")
    bad_py = "def greet(name)\n    print(name)"
    rep_py = validate_response("Greeting program.", bad_py, py_cls, "greet")
    assert rep_py.code_syntax_ok is False

    # Honesty check: forbid false claim of executing code
    honest = validate_response("I just ran this code and it works perfectly.", "def ok(): return 1", py_cls, "ok", code_executed=False)
    assert honest.passed is False

    # Repetition check
    history = [
        {"sender": "user", "content": "What is OS?"},
        {"sender": "assistant", "content": "An operating system manages hardware, processes, memory, and files for applications."},
    ]
    rep = validate_response(
        "An operating system manages hardware, processes, memory, and files for applications.",
        None,
        classify_question("Explain DBMS"),
        "Explain DBMS",
        history=history,
    )
    assert rep.is_repetitive is True


def test_ten_core_scenarios_via_api():
    hdr = _headers()

    # 1. Explain Java inheritance
    r1 = client.post("/api/ai/explain", headers=hdr, json={"topic": "Java inheritance", "level": "beginner"})
    assert r1.status_code == 200
    assert "extends" in r1.json()["content"].lower()
    assert r1.json()["code_snippet"] is not None

    # 2. Java program for binary addition WITHOUT converting to decimal
    r2 = client.post("/api/ai/generate-code", headers=hdr, json={
        "problem": "binary addition without converting to decimal",
        "language": "java",
        "class_name": "BinAddExact",
    })
    assert r2.status_code == 200
    code2 = r2.json()["code_snippet"]
    assert "class BinAddExact" in code2
    assert "parseInt" not in code2
    assert "main(" in code2
    assert r2.json()["validation_passed"] is True

    # 3. C program for palindrome numbers
    r3 = client.post("/api/ai/generate-code", headers=hdr, json={
        "problem": "check palindrome number",
        "language": "c",
    })
    assert r3.status_code == 200
    assert "#include <stdio.h>" in r3.json()["code_snippet"]
    assert "% 10" in r3.json()["code_snippet"]
    assert r3.json()["validation_passed"] is True

    # 4. Explain arrays with examples
    r4 = client.post("/api/ai/explain", headers=hdr, json={"topic": "arrays with examples"})
    assert r4.status_code == 200
    assert "array" in r4.json()["content"].lower()
    assert "contiguous" in r4.json()["content"].lower()

    # 5. Debug incorrect Python program
    r5 = client.post("/api/ai/debug-code", headers=hdr, json={
        "language": "python",
        "code": "def add(items=[]):\n    for i in range(len(items) + 1)\n        return items[i]",
    })
    assert r5.status_code == 200
    assert "syntaxerror" in r5.json()["content"].lower()

    # 6. Compare abstract classes vs interfaces
    r6 = client.post("/api/ai/chat", headers=hdr, json={
        "prompt": "Explain the difference between abstract classes and interfaces in Java",
    })
    assert r6.status_code == 200
    assert "|" in r6.json()["content"]  # structured comparison table
    assert "interface" in r6.json()["content"].lower()

    # 7. Solve math equations step by step (linear + quadratic)
    r7a = client.post("/api/ai/chat", headers=hdr, json={"prompt": "Solve 2x + 5 = 17"})
    assert r7a.status_code == 200
    assert "6" in r7a.json()["content"]
    r7b = client.post("/api/ai/chat", headers=hdr, json={"prompt": "Solve x^2 - 5x + 6 = 0"})
    assert r7b.status_code == 200
    assert "3" in r7b.json()["content"] and "2" in r7b.json()["content"]

    # 8. Generate SQL queries for scenario
    r8 = client.post("/api/ai/generate-code", headers=hdr, json={
        "problem": "top 5 students per major and majors with avg GPA >= 3.5",
        "language": "sql",
    })
    assert r8.status_code == 200
    assert "SELECT" in r8.json()["code_snippet"]
    assert "GROUP BY" in r8.json()["code_snippet"]

    # 9. Explain concept from uploaded PDF (using real pdfminer.six extraction)
    body = b"BT /F1 12 Tf 72 720 Td (BPlus trees store sorted keys in linked leaf pages for range scans.) Tj ET"
    objs = [
        b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n",
        b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n",
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>endobj\n",
        b"4 0 obj<< /Length " + str(len(body)).encode() + b" >>stream\n" + body + b"\nendstream\nendobj\n",
        b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n",
    ]
    pdf_bytes = b"%PDF-1.4\n" + b"".join(objs) + b"trailer<< /Root 1 0 R >>\n%%EOF"
    up = client.post("/api/v1/documents/upload", headers=hdr, files={"file": ("bplus.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
    assert up.status_code == 201
    doc_id = up.json()["id"]
    r9 = client.post("/api/ai/explain", headers=hdr, json={"topic": "BPlus trees leaf pages", "document_id": doc_id})
    assert r9.status_code == 200
    assert len(r9.json()["citations"]) >= 1
    assert r9.json()["citations"][0]["page_number"] == 1

    # 10. Multi-turn follow-up conversation continuity
    start = client.post("/api/ai/chat", headers=hdr, json={"prompt": "Check whether a string is a palindrome."})
    conv_id = start.json()["conversation_id"]
    fu = client.post("/api/ai/follow-up", headers=hdr, json={"conversation_id": conv_id, "prompt": "in java"})
    assert fu.status_code == 200
    assert "public class Main" in fu.json()["code_snippet"]

    # Supporting endpoints
    assert client.get("/api/ai/models", headers=hdr).status_code == 200
    assert len(client.get("/api/ai/conversations", headers=hdr).json()) >= 1
    assert client.post("/api/ai/analyze", headers=hdr, json={"code": "for i in range(n):\n    for j in range(n):\n        pass", "language": "python"}).json()["time_complexity"] == "O(n²)"
    assert "summary_short" in client.post("/api/ai/summarize", headers=hdr, json={"document_id": doc_id}).json()


def test_live_llm_auto_regeneration_on_constraint_violation():
    """Verifies that when a live LLM is configured, a constraint-violating first draft
    triggers automatic regeneration with explicit correction feedback!
    """
    hdr = _headers()
    calls = []

    def fake_generate(system_prompt, user_prompt, **kwargs):
        calls.append(system_prompt)
        if len(calls) == 1:
            # First draft illegally uses parseInt(..., 2)
            return LLMResponse(
                ok=True,
                parsed_json={
                    "content": "Here is binary addition in Java.",
                    "code_snippet": "public class Adder { public static void main(String[] args) { System.out.println(Integer.parseInt(\"10\", 2)); } }",
                    "code_language": "java",
                    "follow_ups": [],
                    "practice_question": None,
                    "confidence_level": "structured_curriculum",
                },
                usage=LLMUsage(provider="openai", model="gpt-4o", tier="reasoning", prompt_tokens=100, completion_tokens=50, total_tokens=150),
            )
        # Second draft fixes the violation
        return LLMResponse(
            ok=True,
            parsed_json={
                "content": "Binary addition performed bit-by-bit without converting to decimal.",
                "code_snippet": "public class Adder { public static void main(String[] args) { String a = \"101\", b = \"11\"; int i=2, j=1, c=0; StringBuilder s=new StringBuilder(); while(i>=0||j>=0||c>0){ int t=(i>=0?a.charAt(i--)-'0':0)+(j>=0?b.charAt(j--)-'0':0)+c; s.append(t%2); c=t/2;} System.out.println(s.reverse()); } }",
                "code_language": "java",
                "follow_ups": ["Explain carry bit"],
                "practice_question": "Why subtract '0'?",
                "confidence_level": "structured_curriculum",
            },
            usage=LLMUsage(provider="openai", model="gpt-4o", tier="reasoning", prompt_tokens=140, completion_tokens=90, total_tokens=230),
        )

    with patch("app.ai.pipeline.model_status_summary", return_value={"llm_configured": True, "provider": "openai"}):
        with patch("app.ai.pipeline.model_client.generate", side_effect=fake_generate):
            r = client.post("/api/ai/generate-code", headers=hdr, json={
                "problem": "binary addition without converting to decimal",
                "language": "java",
                "class_name": "Adder",
            })
    assert r.status_code == 200
    assert len(calls) == 2  # Auto-regenerated!
    assert "QUALITY CORRECTION REQUIRED" in calls[1]
    assert r.json()["validation_passed"] is True
    assert "parseInt" not in r.json()["code_snippet"]
    assert r.json()["provider"] == "openai"
