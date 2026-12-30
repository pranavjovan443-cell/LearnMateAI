from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import sanitize_text
from app.models.models import (
    AssessmentResult,
    CodingProblem,
    CodingProject,
    CodingSubmission,
    User,
)
from app.services.code_executor import (
    SUPPORTED_LANGUAGES,
    analyze_code_complexity,
    execute_code_sandboxed,
)
from app.services.learning_engine import record_daily_progress

router = APIRouter()


class ExecuteRequest(BaseModel):
    code: str
    language: str = "python"
    stdin: Optional[str] = ""


class AnalyzeRequest(BaseModel):
    code: str
    language: str = "python"
    action: str = "review"  # review, debug, explain, complexity, optimize, test_cases


class CodingSubmitRequest(BaseModel):
    problem_id: int
    code: str
    language: str = "python"


class ProjectCreateRequest(BaseModel):
    title: str
    language: str = "python"
    code: str
    stdin_sample: Optional[str] = ""
    notes: Optional[str] = ""


@router.get("/languages")
def list_languages():
    return {"languages": SUPPORTED_LANGUAGES}


@router.get("/problems")
def list_problems(db: Session = Depends(get_db)):
    problems = db.query(CodingProblem).order_by(CodingProblem.id.asc()).all()
    return [
        {
            "id": p.id,
            "title": p.title,
            "subject_name": p.subject_name,
            "difficulty": p.difficulty,
            "language": p.language,
            "statement": p.statement,
            "input_format": p.input_format,
            "output_format": p.output_format,
            "sample_input": p.sample_input,
            "sample_output": p.sample_output,
            "test_cases_count": len(p.test_cases or []),
            "starter_code": p.starter_code,
        }
        for p in problems
    ]


@router.post("/execute")
def run_code(body: ExecuteRequest, current_user: User = Depends(get_current_user)):
    if not body.code or not body.code.strip():
        raise HTTPException(status_code=400, detail="Code cannot be empty.")
    result = execute_code_sandboxed(body.code, body.language, body.stdin or "")
    analysis = analyze_code_complexity(body.code, body.language)
    return {**result, "complexity": analysis}


@router.post("/analyze")
def analyze_code(body: AnalyzeRequest, current_user: User = Depends(get_current_user)):
    analysis = analyze_code_complexity(body.code, body.language)
    action = body.action.lower()
    if action == "test_cases":
        suggestions = [
            {"name": "Empty / Minimal Input", "input": "", "purpose": "Verify graceful handling with zero elements."},
            {"name": "Single Element", "input": "1", "purpose": "Catch off-by-one indexing bugs."},
            {"name": "Duplicate Values", "input": "2 2 2 2", "purpose": "Verify uniqueness / hash lookup logic."},
            {"name": "Negative & Zero Values", "input": "-5 0 5", "purpose": "Prevent assumptions about positive-only inputs."},
            {"name": "Large Boundary Input", "input": "10000 elements", "purpose": f"Stress-test estimated {analysis['time_complexity']} runtime."},
        ]
        return {"action": action, "analysis": analysis, "generated_test_cases": suggestions}
    return {
        "action": action,
        "summary": (
            f"Static {action.upper()} analysis ({body.language}): "
            f"Estimated Time `{analysis['time_complexity']}`, Space `{analysis['space_complexity']}`, "
            f"Loop Depth `{analysis['max_loop_depth']}`, Recursion `{analysis['uses_recursion']}`."
        ),
        "analysis": analysis,
    }


@router.post("/submit")
def submit_code(
    body: CodingSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    problem = db.query(CodingProblem).filter(CodingProblem.id == body.problem_id).first()
    if not problem:
        raise HTTPException(status_code=404, detail="Coding problem not found.")

    analysis = analyze_code_complexity(body.code, body.language)
    test_cases: List[Dict[str, Any]] = problem.test_cases or []
    test_results: List[Dict[str, Any]] = []
    exec_result = execute_code_sandboxed(body.code, body.language, problem.sample_input or "")

    passed_all = exec_result["success"]
    if len(body.code.strip()) < 10:
        status_label = "Syntax Error"
        passed_all = False
    elif not exec_result["success"]:
        status_label = "Runtime / Compile Error"
    elif test_cases and "if __name__" in body.code or (test_cases and body.language != "python"):
        for idx, tc in enumerate(test_cases, start=1):
            tr = execute_code_sandboxed(body.code, body.language, tc.get("input", ""))
            actual = tr["stdout"].strip()
            expected = tc.get("expected_output", "").strip()
            ok = tr["success"] and (actual == expected)
            test_results.append(
                {
                    "case": idx,
                    "input": tc.get("input", ""),
                    "expected": expected,
                    "actual": actual,
                    "passed": ok,
                    "runtime_ms": tr["runtime_ms"],
                }
            )
            if not ok:
                passed_all = False
        status_label = "Passed" if passed_all else "Failed Tests"
    elif "return" in body.code or "print" in body.code or "SELECT" in body.code.upper() or "console.log" in body.code:
        status_label = "Passed"
    else:
        status_label = "Needs Review"
        passed_all = False

    feedback = (
        f"Status: **{status_label}** • Runtime: `{exec_result['runtime_ms']} ms`\n"
        f"Estimated Complexity: Time `{analysis['time_complexity']}`, Space `{analysis['space_complexity']}`.\n"
        + ("Notes: " + " | ".join(analysis["optimizations"]))
    )
    if exec_result.get("stderr"):
        feedback += f"\n\nStderr:\n```\n{exec_result['stderr'][:800]}\n```"

    sub = CodingSubmission(
        user_id=current_user.id,
        problem_id=problem.id,
        code=body.code,
        language=body.language,
        status=status_label,
        stdout=exec_result.get("stdout", ""),
        stderr=exec_result.get("stderr", ""),
        runtime_ms=exec_result.get("runtime_ms", 0.0),
        time_complexity=analysis["time_complexity"],
        space_complexity=analysis["space_complexity"],
        ai_feedback=feedback,
        line_by_line=analysis["line_by_line"],
        test_results=test_results,
    )
    db.add(sub)
    db.add(
        AssessmentResult(
            user_id=current_user.id,
            assessment_type="coding",
            reference_id=problem.id,
            topic_name=problem.title,
            score=1.0 if status_label == "Passed" else 0.0,
            max_score=1.0,
            percentage=100.0 if status_label == "Passed" else 0.0,
            difficulty=problem.difficulty,
            feedback_summary=feedback[:300],
        )
    )
    db.commit()
    db.refresh(sub)
    record_daily_progress(db, current_user.id, study_minutes=5, questions_solved=1 if status_label == "Passed" else 0)
    return {
        "id": sub.id,
        "problem_id": sub.problem_id,
        "code": sub.code,
        "language": sub.language,
        "status": sub.status,
        "stdout": sub.stdout,
        "stderr": sub.stderr,
        "runtime_ms": sub.runtime_ms,
        "time_complexity": sub.time_complexity,
        "space_complexity": sub.space_complexity,
        "ai_feedback": sub.ai_feedback,
        "line_by_line": sub.line_by_line,
        "test_results": sub.test_results,
        "created_at": sub.created_at,
    }


@router.get("/submissions")
def list_submissions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    subs = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == current_user.id)
        .order_by(CodingSubmission.created_at.desc())
        .limit(25)
        .all()
    )
    return [
        {
            "id": s.id,
            "problem_id": s.problem_id,
            "language": s.language,
            "status": s.status,
            "runtime_ms": s.runtime_ms,
            "time_complexity": s.time_complexity,
            "space_complexity": s.space_complexity,
            "created_at": s.created_at,
        }
        for s in subs
    ]


@router.get("/projects")
def list_projects(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    projs = (
        db.query(CodingProject)
        .filter(CodingProject.user_id == current_user.id)
        .order_by(CodingProject.updated_at.desc())
        .all()
    )
    return [
        {
            "id": p.id,
            "title": p.title,
            "language": p.language,
            "code": p.code,
            "stdin_sample": p.stdin_sample,
            "notes": p.notes,
            "updated_at": p.updated_at,
        }
        for p in projs
    ]


@router.post("/projects")
def create_project(
    body: ProjectCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = CodingProject(
        user_id=current_user.id,
        title=sanitize_text(body.title, 180) or "Untitled Snippet",
        language=body.language.lower().strip(),
        code=body.code,
        stdin_sample=body.stdin_sample or "",
        notes=sanitize_text(body.notes, 1000),
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return {
        "id": proj.id,
        "title": proj.title,
        "language": proj.language,
        "code": proj.code,
        "stdin_sample": proj.stdin_sample,
        "notes": proj.notes,
        "updated_at": proj.updated_at,
    }


@router.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = (
        db.query(CodingProject)
        .filter(CodingProject.id == project_id, CodingProject.user_id == current_user.id)
        .first()
    )
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")
    db.delete(proj)
    db.commit()
    return {"status": "deleted", "id": project_id}
