import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings

SUPPORTED_LANGUAGES = ["python", "javascript", "c", "cpp", "java", "sql"]

# Minimal safety blocks for local isolated subprocess execution.
# NOTE: For multi-tenant public production deployments, set SANDBOX_MODE=docker
# and run execution inside a dedicated rootless container / Judge0 worker.
PYTHON_BLOCKED_PATTERNS = [
    r"\bimport\s+(os|subprocess|shutil|socket|urllib|http|requests|ctypes|multiprocessing|signal)\b",
    r"\bfrom\s+(os|subprocess|shutil|socket|urllib|http|requests|ctypes|multiprocessing|signal)\s+import\b",
    r"\b(__import__|eval|exec|open|compile)\s*\(",
]
JS_BLOCKED_PATTERNS = [
    r"\brequire\s*\(\s*['\"](child_process|fs|net|http|https|os|dgram|cluster)['\"]\s*\)",
    r"\bimport\s+.*from\s+['\"](child_process|fs|net|http|https|os)['\"]",
    r"\bprocess\.exit\b",
]
C_CPP_BLOCKED_PATTERNS = [
    r"\bsystem\s*\(",
    r"\bpopen\s*\(",
    r"\bexec[lv][pe]?\s*\(",
    r"\bfork\s*\(",
    r"#\s*include\s*<\s*(sys/socket|unistd|windows)\.h\s*>",
]


def _check_blocked(code: str, language: str) -> Optional[str]:
    patterns: List[str] = []
    if language == "python":
        patterns = PYTHON_BLOCKED_PATTERNS
    elif language == "javascript":
        patterns = JS_BLOCKED_PATTERNS
    elif language in ("c", "cpp"):
        patterns = C_CPP_BLOCKED_PATTERNS
    for pat in patterns:
        if re.search(pat, code):
            return f"Blocked unsafe operation matching `{pat}` inside sandbox."
    return None


def _safe_env() -> Dict[str, str]:
    """Strips all application secrets (DB URLs, JWT keys, API keys) from child process env."""
    allow = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATHEXT", "COMSPEC"}
    return {k: v for k, v in os.environ.items() if k.upper() in allow}


def _truncate(text: str) -> str:
    limit = settings.CODE_EXEC_MAX_OUTPUT_CHARS
    if len(text) > limit:
        return text[:limit] + "\n...[output truncated]"
    return text


def _run_subprocess(cmd: List[str], cwd: str, stdin_data: str, timeout_s: int) -> Tuple[int, str, str, float, bool]:
    start = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            input=stdin_data,
            text=True,
            capture_output=True,
            timeout=timeout_s,
            env=_safe_env(),
        )
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return proc.returncode, _truncate(proc.stdout or ""), _truncate(proc.stderr or ""), elapsed_ms, False
    except subprocess.TimeoutExpired as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        out = exc.stdout if isinstance(exc.stdout, str) else ""
        return -1, _truncate(out), f"Execution timed out after {timeout_s}s.", elapsed_ms, True


def _execute_sql(code: str) -> Dict[str, Any]:
    """Runs SQL queries against a fresh ephemeral in-memory SQLite database (zero host access)."""
    start = time.perf_counter()
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    try:
        # Guard against ATTACH/PRAGMA file operations
        if re.search(r"\b(attach|detach|load_extension)\b", code, re.IGNORECASE):
            return {
                "success": False,
                "stdout": "",
                "stderr": "Blocked unsafe SQL command (ATTACH/DETACH/load_extension).",
                "runtime_ms": 0.0,
                "exit_code": 1,
                "sandbox_mode": "sqlite_in_memory",
            }
        # Preload sample educational schema if user only runs SELECT without CREATE
        if "create table" not in code.lower() and any(
            tbl in code.lower() for tbl in ("students", "courses", "enrollments")
        ):
            conn.executescript(
                """
                CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT, major TEXT, gpa REAL);
                INSERT INTO students VALUES (1,'Maya','CS',3.9),(2,'Liam','Math',3.6),(3,'Noah','CS',3.4),(4,'Sofia','Physics',3.8);
                CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT, credits INTEGER);
                INSERT INTO courses VALUES (101,'Algorithms',4),(102,'DBMS',4),(103,'Operating Systems',3);
                CREATE TABLE enrollments (student_id INTEGER, course_id INTEGER, grade TEXT);
                INSERT INTO enrollments VALUES (1,101,'A'),(1,102,'A'),(2,101,'B+'),(3,102,'A-'),(4,103,'A');
                """
            )
        statements = [s.strip() for s in code.split(";") if s.strip()]
        outputs: List[str] = []
        cur = conn.cursor()
        for stmt in statements:
            cur.execute(stmt)
            if cur.description:
                cols = [d[0] for d in cur.description]
                rows = cur.fetchall()
                outputs.append(" | ".join(cols))
                outputs.append("-" * max(12, len(" | ".join(cols))))
                for r in rows[:100]:
                    outputs.append(" | ".join(str(v) for v in r))
                outputs.append(f"({len(rows)} row(s))")
            else:
                outputs.append(f"OK — {cur.rowcount if cur.rowcount >= 0 else 0} row(s) affected.")
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return {
            "success": True,
            "stdout": _truncate("\n".join(outputs)),
            "stderr": "",
            "runtime_ms": elapsed_ms,
            "exit_code": 0,
            "sandbox_mode": "sqlite_in_memory",
        }
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return {
            "success": False,
            "stdout": "",
            "stderr": f"SQL Error: {exc}",
            "runtime_ms": elapsed_ms,
            "exit_code": 1,
            "sandbox_mode": "sqlite_in_memory",
        }
    finally:
        conn.close()


def _execute_via_judge0(code: str, lang: str, stdin_data: str) -> Dict[str, Any]:
    """Dispatches untrusted code to an external Judge0 / container sandbox when configured."""
    import httpx

    lang_ids = {"c": 50, "cpp": 54, "java": 62, "python": 71, "javascript": 63, "sql": 82}
    if not settings.JUDGE0_URL:
        return {
            "success": False,
            "stdout": "",
            "stderr": "SANDBOX_MODE=judge0 is set, but JUDGE0_URL is not configured.",
            "runtime_ms": 0.0,
            "exit_code": 1,
            "sandbox_mode": "judge0_unconfigured",
        }
    headers = {"Content-Type": "application/json"}
    if settings.JUDGE0_API_KEY:
        headers["X-Auth-Token"] = settings.JUDGE0_API_KEY
    url = f"{settings.JUDGE0_URL.rstrip('/')}/submissions?base64_encoded=false&wait=true"
    try:
        with httpx.Client(timeout=15.0) as client:
            res = client.post(
                url,
                headers=headers,
                json={
                    "source_code": code,
                    "language_id": lang_ids[lang],
                    "stdin": stdin_data,
                },
            )
            data = res.json()
            stdout = _truncate(data.get("stdout") or "")
            stderr = _truncate((data.get("stderr") or "") + (data.get("compile_output") or ""))
            status_id = (data.get("status") or {}).get("id", 0)
            runtime_ms = round(float(data.get("time") or 0.0) * 1000.0, 2)
            return {
                "success": status_id == 3,
                "stdout": stdout,
                "stderr": stderr,
                "runtime_ms": runtime_ms,
                "exit_code": 0 if status_id == 3 else 1,
                "sandbox_mode": "judge0_remote",
            }
    except Exception as exc:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Judge0 sandbox request failed: {exc}",
            "runtime_ms": 0.0,
            "exit_code": 1,
            "sandbox_mode": "judge0_error",
        }


def execute_code_sandboxed(code: str, language: str = "python", stdin_data: str = "") -> Dict[str, Any]:
    lang = language.lower().strip()
    if lang not in SUPPORTED_LANGUAGES:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Unsupported language '{language}'. Supported: {', '.join(SUPPORTED_LANGUAGES)}",
            "runtime_ms": 0.0,
            "exit_code": 1,
            "sandbox_mode": settings.SANDBOX_MODE,
        }

    if settings.SANDBOX_MODE.lower() == "judge0":
        return _execute_via_judge0(code, lang, stdin_data)

    blocked_reason = _check_blocked(code, lang)
    if blocked_reason:
        return {
            "success": False,
            "stdout": "",
            "stderr": blocked_reason,
            "runtime_ms": 0.0,
            "exit_code": 126,
            "sandbox_mode": settings.SANDBOX_MODE,
        }

    if lang == "sql":
        return _execute_sql(code)

    timeout_s = settings.CODE_EXEC_TIMEOUT_SECONDS
    with tempfile.TemporaryDirectory(prefix="learnmate_sbx_") as tmpdir:
        if lang == "python":
            src = os.path.join(tmpdir, "main.py")
            with open(src, "w", encoding="utf-8") as f:
                f.write(code)
            rc, out, err, ms, timed_out = _run_subprocess(["python", "-I", src], tmpdir, stdin_data, timeout_s)

        elif lang == "javascript":
            if not shutil.which("node"):
                return {"success": False, "stdout": "", "stderr": "Node.js runtime not available.", "runtime_ms": 0.0, "exit_code": 127, "sandbox_mode": settings.SANDBOX_MODE}
            src = os.path.join(tmpdir, "main.js")
            with open(src, "w", encoding="utf-8") as f:
                f.write(code)
            rc, out, err, ms, timed_out = _run_subprocess(["node", src], tmpdir, stdin_data, timeout_s)

        elif lang == "c":
            if not shutil.which("gcc"):
                return {"success": False, "stdout": "", "stderr": "gcc compiler not installed.", "runtime_ms": 0.0, "exit_code": 127, "sandbox_mode": settings.SANDBOX_MODE}
            src = os.path.join(tmpdir, "main.c")
            exe = os.path.join(tmpdir, "main.exe" if os.name == "nt" else "main")
            with open(src, "w", encoding="utf-8") as f:
                f.write(code)
            crc, _, cerr, _, _ = _run_subprocess(["gcc", src, "-O2", "-o", exe], tmpdir, "", 10)
            if crc != 0:
                return {"success": False, "stdout": "", "stderr": f"Compilation Error:\n{cerr}", "runtime_ms": 0.0, "exit_code": crc, "sandbox_mode": settings.SANDBOX_MODE}
            rc, out, err, ms, timed_out = _run_subprocess([exe], tmpdir, stdin_data, timeout_s)

        elif lang == "cpp":
            if not shutil.which("g++"):
                return {"success": False, "stdout": "", "stderr": "g++ compiler not installed.", "runtime_ms": 0.0, "exit_code": 127, "sandbox_mode": settings.SANDBOX_MODE}
            src = os.path.join(tmpdir, "main.cpp")
            exe = os.path.join(tmpdir, "main.exe" if os.name == "nt" else "main")
            with open(src, "w", encoding="utf-8") as f:
                f.write(code)
            crc, _, cerr, _, _ = _run_subprocess(["g++", src, "-std=c++17", "-O2", "-o", exe], tmpdir, "", 12)
            if crc != 0:
                return {"success": False, "stdout": "", "stderr": f"Compilation Error:\n{cerr}", "runtime_ms": 0.0, "exit_code": crc, "sandbox_mode": settings.SANDBOX_MODE}
            rc, out, err, ms, timed_out = _run_subprocess([exe], tmpdir, stdin_data, timeout_s)

        elif lang == "java":
            if not shutil.which("javac") or not shutil.which("java"):
                return {"success": False, "stdout": "", "stderr": "JDK (javac/java) not installed.", "runtime_ms": 0.0, "exit_code": 127, "sandbox_mode": settings.SANDBOX_MODE}
            m = re.search(r"public\s+class\s+([A-Za-z_]\w*)", code)
            cls_name = m.group(1) if m else "Main"
            src = os.path.join(tmpdir, f"{cls_name}.java")
            with open(src, "w", encoding="utf-8") as f:
                f.write(code)
            crc, _, cerr, _, _ = _run_subprocess(["javac", src], tmpdir, "", 12)
            if crc != 0:
                return {"success": False, "stdout": "", "stderr": f"Compilation Error:\n{cerr}", "runtime_ms": 0.0, "exit_code": crc, "sandbox_mode": settings.SANDBOX_MODE}
            rc, out, err, ms, timed_out = _run_subprocess(["java", "-Xmx128m", "-cp", tmpdir, cls_name], tmpdir, stdin_data, timeout_s)

        return {
            "success": (rc == 0 and not timed_out),
            "stdout": out,
            "stderr": err,
            "runtime_ms": ms,
            "exit_code": rc,
            "timed_out": timed_out,
            "sandbox_mode": f"{settings.SANDBOX_MODE}_isolated_subprocess",
        }


def analyze_code_complexity(code: str, language: str = "python") -> Dict[str, Any]:
    """Performs honest static complexity analysis and optimization checks."""
    lines = code.splitlines()
    loop_depths = 0
    max_depth = 0
    in_loop = False
    for line in lines:
        stripped = line.strip()
        if re.match(r"^(for|while)\b", stripped):
            if language == "python":
                indent = len(line) - len(line.lstrip())
                depth_est = (indent // 4) + 1
                max_depth = max(max_depth, depth_est)
            else:
                loop_depths += 1
                max_depth = max(max_depth, loop_depths)
            in_loop = True
        elif language != "python" and "}" in stripped and loop_depths > 0:
            loop_depths -= 1

    uses_dict_or_set = bool(re.search(r"(\{\}|dict\(|set\(|HashMap|unordered_map|new\s+Map|new\s+Set)", code))
    uses_recursion = False
    fn_match = re.search(r"def\s+(\w+)\s*\(", code)
    if fn_match and len(re.findall(rf"\b{fn_match.group(1)}\s*\(", code)) >= 2:
        uses_recursion = True
    uses_sort = bool(re.search(r"(\.sort\(|sorted\(|Arrays\.sort|std::sort|qsort)", code))

    if uses_sort and max_depth <= 1:
        time_c = "O(n log n)"
    elif max_depth >= 3:
        time_c = "O(n³)"
    elif max_depth == 2:
        time_c = "O(n²)"
    elif max_depth == 1 or in_loop:
        time_c = "O(n)"
    elif uses_recursion:
        time_c = "O(n) – O(2ⁿ) (depends on branching)"
    else:
        time_c = "O(1)"

    space_c = "O(n)" if (uses_dict_or_set or uses_recursion or "[]" in code or "new " in code) else "O(1)"

    optimizations: List[str] = []
    if max_depth >= 2 and not uses_dict_or_set:
        optimizations.append("Nested loops detected — consider a hash map/set to trade O(n) space for O(n) time.")
    if uses_recursion and "memo" not in code.lower() and "lru_cache" not in code.lower() and "dp" not in code.lower():
        optimizations.append("Recursive function detected without memoization — consider caching overlapping subproblems.")
    if re.search(r"\bexcept\s*:", code):
        optimizations.append("Bare `except:` detected — catch specific exception types so real bugs aren't masked.")
    if len(lines) > 0 and not any("return" in l or "print" in l or "console.log" in l or "cout" in l or "printf" in l or "SELECT" in l.upper() for l in lines):
        optimizations.append("No output/return statement found — make sure your function returns or prints the result.")
    if not optimizations:
        optimizations.append("Code structure looks clean! Double-check boundary inputs (empty, single element, duplicates, negatives).")

    line_by_line = []
    for i, raw in enumerate(lines[:30], start=1):
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith("//"):
            continue
        if re.search(r"^(def |function |int |void |public |SELECT )", s, re.IGNORECASE):
            line_by_line.append({"line": i, "status": "success", "comment": "Entry declaration / query header looks well-formed."})
        elif re.match(r"^(for|while)\b", s):
            line_by_line.append({"line": i, "status": "info", "comment": "Loop contributes a multiplicative factor to runtime complexity."})
        elif "pass" == s or "TODO" in s:
            line_by_line.append({"line": i, "status": "warning", "comment": "Placeholder line detected — replace with implementation logic."})
        elif re.search(r"\b(return|console\.log|print|printf|cout)\b", s):
            line_by_line.append({"line": i, "status": "success", "comment": "Outputs or returns result from current scope."})

    return {
        "time_complexity": time_c,
        "space_complexity": space_c,
        "uses_recursion": uses_recursion,
        "max_loop_depth": max_depth,
        "optimizations": optimizations,
        "line_by_line": line_by_line,
        "method": "static_ast_heuristic",
    }
