"""High-precision deterministic local handlers for core academic & programming requests.
Used HONESTLY when no live LLM API key is configured in backend/.env.
Covers complete programs respecting restrictions (e.g., Java binary addition without
converting to decimal, C palindrome number), Python bug debugging, SQL scenarios,
OOP comparisons, Java inheritance, arrays, and follow-up rewriting.
"""

from __future__ import annotations

import ast
import re
from typing import Any, Dict, List, Optional

from app.ai.classifier import QuestionClassification


def solve_local_specialized(
    prompt: str,
    cls: QuestionClassification,
    history: Optional[List[Dict[str, str]]] = None,
) -> Optional[Dict[str, Any]]:
    p_low = prompt.lower().strip()

    # 0. Follow-up: "explain line N" against previous assistant code_snippet!
    line_m = re.search(r"\bexplain\s+line\s+(\d+)\b", p_low)
    if line_m and history:
        target_line = int(line_m.group(1))
        prev_code = next(
            (m.get("code_snippet") for m in reversed(history) if m.get("sender") == "assistant" and m.get("code_snippet")),
            None,
        )
        if prev_code:
            code_lines = str(prev_code).splitlines()
            if 1 <= target_line <= len(code_lines):
                ln = code_lines[target_line - 1]
                s = ln.strip()
                if not s:
                    meaning = "This is a blank line added for readability to separate logical blocks."
                elif s.startswith(("def ", "public static", "int ", "bool ", "void ", "function ")):
                    meaning = "Declares the function/method signature, specifying its name, parameters, and return type."
                elif s.startswith(("for ", "while ")):
                    meaning = "Starts a loop that repeats the indented block until the condition stops holding."
                elif s.startswith("if "):
                    meaning = "Checks a conditional guard before executing the nested branch."
                elif s.startswith("return"):
                    meaning = "Returns the computed result back to the caller and exits the current function."
                elif s.startswith(("import ", "#include")):
                    meaning = "Imports an external standard library/header needed by the program."
                elif s.startswith(("#", "//")):
                    meaning = "A comment explaining intent; ignored at runtime by the compiler/interpreter."
                elif "=" in s:
                    meaning = "Assigns or updates a variable with the value evaluated on the right-hand side."
                else:
                    meaning = "Executes this statement as part of the surrounding control flow."
                return {
                    "content": (
                        f"### Explanation of Line {target_line}\n\n"
                        f"```text\n{target_line}: {ln}\n```\n\n"
                        f"{meaning}"
                    ),
                    "code_snippet": None,
                    "code_language": None,
                    "follow_ups": [f"Explain line {min(len(code_lines), target_line + 1)}", "Show sample output", "Modify the previous program"],
                    "practice_question": f"What would change if line {target_line} were removed or skipped?",
                    "confidence_level": "verified_from_context",
                }
            return {
                "content": f"The previous code snippet only has **{len(code_lines)}** line(s), so there is no line `{target_line}`.",
                "code_snippet": None,
                "follow_ups": [f"Explain line {max(1, len(code_lines))}"],
                "practice_question": None,
                "confidence_level": "verified_from_context",
            }

    # 0b. Exact step-by-step Binary / Decimal / Octal / Hex conversions
    dec_to_bin = re.search(r"\bconvert\s+(\d+)\s+(?:from\s+decimal\s+)?to\s+binary\b|\b(\d+)\s+(?:in|to)\s+binary\b", p_low)
    if dec_to_bin:
        num = int(dec_to_bin.group(1) or dec_to_bin.group(2))
        if num == 0:
            steps = ["`0` in binary is `0`."]
            binary = "0"
        else:
            steps = []
            cur = num
            bits = []
            while cur > 0:
                q, r = divmod(cur, 2)
                steps.append(f"`{cur} ÷ 2 = {q}` remainder **`{r}`**")
                bits.append(str(r))
                cur = q
            binary = "".join(reversed(bits))
        return {
            "content": (
                f"### Decimal to Binary: `{num}₁₀` → `{binary}₂`\n\n"
                f"Repeatedly divide by `2` and read the remainders from **bottom to top**:\n\n"
                + "\n".join(f"{i+1}. {st}" for i, st in enumerate(steps))
                + f"\n\n**Result:** **`{binary}₂`** (Octal: `{oct(num)[2:]}₈`, Hex: `{hex(num)[2:].upper()}₁₆`)"
            ),
            "code_snippet": f"n = {num}\nprint(bin(n)[2:])  # {binary}",
            "code_language": "python",
            "follow_ups": [f"Convert {binary} from binary to decimal", "Write a Java program for binary addition without converting to decimal"],
            "practice_question": f"Check your answer: sum the powers of 2 corresponding to `1` bits in `{binary}`.",
            "confidence_level": "verified_from_context",
        }

    bin_to_dec = re.search(r"\bconvert\s+([01]+)\s+(?:from\s+binary\s+)?to\s+decimal\b|\b([01]{2,})\s+binary\s+to\s+decimal\b", p_low)
    if bin_to_dec:
        bstr = bin_to_dec.group(1) or bin_to_dec.group(2)
        n = len(bstr)
        terms = []
        total = 0
        for idx, ch in enumerate(bstr):
            pwr = n - 1 - idx
            val = int(ch) * (2 ** pwr)
            total += val
            terms.append(f"`{ch}×2^{pwr}` (= {val})")
        return {
            "content": (
                f"### Binary to Decimal: `{bstr}₂` → `{total}₁₀`\n\n"
                f"Multiply each bit by its positional power of `2` and sum:\n\n"
                + " + ".join(terms)
                + f"\n\n**Result:** **`{total}₁₀`** (Octal: `{oct(total)[2:]}₈`, Hex: `{hex(total)[2:].upper()}₁₆`)"
            ),
            "code_snippet": f"b = '{bstr}'\ndec = 0\nfor bit in b:\n    dec = dec * 2 + int(bit)\nprint(dec)  # {total}",
            "code_language": "python",
            "follow_ups": [f"Convert {total} to binary", "Write a Java program for binary addition without converting to decimal"],
            "practice_question": "What is the decimal value of the 4-bit binary number `1111`?",
            "confidence_level": "verified_from_context",
        }

    # 1. Java (or other lang) Binary Addition WITHOUT converting to decimal
    if "binary" in p_low and ("add" in p_low or "addition" in p_low or "sum" in p_low):
        class_name = cls.requested_class_name or "BinaryAddition"
        if (cls.language or "java") == "java":
            code = (
                f"import java.util.Scanner;\n\n"
                f"public class {class_name} {{\n"
                "    public static String addBinary(String a, String b) {\n"
                "        StringBuilder result = new StringBuilder();\n"
                "        int i = a.length() - 1;\n"
                "        int j = b.length() - 1;\n"
                "        int carry = 0;\n\n"
                "        while (i >= 0 || j >= 0 || carry > 0) {\n"
                "            int bitA = (i >= 0) ? a.charAt(i--) - '0' : 0;\n"
                "            int bitB = (j >= 0) ? b.charAt(j--) - '0' : 0;\n"
                "            if ((bitA != 0 && bitA != 1) || (bitB != 0 && bitB != 1)) {\n"
                "                throw new IllegalArgumentException(\"Input must contain only 0 and 1.\");\n"
                "            }\n"
                "            int sum = bitA + bitB + carry;\n"
                "            result.append(sum % 2);\n"
                "            carry = sum / 2;\n"
                "        }\n"
                "        return result.reverse().toString();\n"
                "    }\n\n"
                "    public static void main(String[] args) {\n"
                "        Scanner sc = new Scanner(System.in);\n"
                "        System.out.print(\"Enter first binary string: \");\n"
                "        String a = sc.nextLine().trim();\n"
                "        System.out.print(\"Enter second binary string: \");\n"
                "        String b = sc.nextLine().trim();\n"
                "        System.out.println(\"Binary Sum: \" + addBinary(a, b));\n"
                "        sc.close();\n"
                "    }\n"
                "}"
            )
            return {
                "content": (
                    f"### Java Binary Addition (Without Converting to Decimal)\n\n"
                    f"This program adds two binary strings **bit by bit from right to left**, keeping track of `carry` — "
                    f"so it never converts either number to decimal and works for arbitrarily long binary strings.\n\n"
                    f"**Sample Input / Output**\n"
                    f"- Input: `a = \"1011\"`, `b = \"1101\"`\n"
                    f"- Output: `Binary Sum: 11000`\n\n"
                    f"**Edge cases handled:** Different string lengths, final carry bit (`1 + 1`), and invalid characters outside `'0'`/`'1'`.\n\n"
                    f"**Complexity:** Time `O(max(n, m))` · Space `O(max(n, m))`"
                ),
                "code_snippet": code,
                "code_language": "java",
                "follow_ups": ["Explain addBinary line by line", "Do the same in Python", "What happens for input 111 + 1?"],
                "practice_question": "Why does `a.charAt(i) - '0'` give the integer bit `0` or `1`?",
                "confidence_level": "structured_curriculum",
            }
        # Python fallback for binary addition without decimal conversion
        code = (
            "def add_binary(a: str, b: str) -> str:\n"
            "    i, j, carry = len(a) - 1, len(b) - 1, 0\n"
            "    out = []\n"
            "    while i >= 0 or j >= 0 or carry:\n"
            "        bit_a = int(a[i]) if i >= 0 else 0\n"
            "        bit_b = int(b[j]) if j >= 0 else 0\n"
            "        total = bit_a + bit_b + carry\n"
            "        out.append(str(total % 2))\n"
            "        carry = total // 2\n"
            "        i -= 1\n"
            "        j -= 1\n"
            "    return ''.join(reversed(out))\n\n"
            "print(add_binary('1011', '1101'))  # 11000"
        )
        return {
            "content": "### Binary Addition (Without Converting to Decimal)\n\nAdds bits from right to left using `total % 2` for the current bit and `total // 2` for the carry.\n\n- **Sample:** `1011 + 1101` → `11000`\n- **Complexity:** Time `O(max(n, m))` · Space `O(max(n, m))`",
            "code_snippet": code,
            "code_language": "python",
            "follow_ups": ["Show Java version", "Explain carry propagation", "Trace 111 + 1"],
            "practice_question": "What is the value of `carry` when `bit_a = 1`, `bit_b = 1`, and previous `carry = 1`?",
            "confidence_level": "structured_curriculum",
        }

    # 2. C Palindrome Number (numeric digit reversal, NOT string)
    if "palindrome" in p_low and "number" in p_low and (cls.language == "c" or "in c" in p_low):
        code = (
            "#include <stdio.h>\n\n"
            "int isPalindromeNumber(int n) {\n"
            "    if (n < 0) return 0; // Negative numbers are not palindromes\n"
            "    int original = n;\n"
            "    long long reversed = 0;\n"
            "    while (n > 0) {\n"
            "        int digit = n % 10;\n"
            "        reversed = reversed * 10 + digit;\n"
            "        n /= 10;\n"
            "    }\n"
            "    return original == reversed;\n"
            "}\n\n"
            "int main() {\n"
            "    int num;\n"
            "    printf(\"Enter an integer: \");\n"
            "    if (scanf(\"%d\", &num) != 1) return 1;\n"
            "    if (isPalindromeNumber(num))\n"
            "        printf(\"%d is a palindrome number.\\n\", num);\n"
            "    else\n"
            "        printf(\"%d is not a palindrome number.\\n\", num);\n"
            "    return 0;\n"
            "}"
        )
        return {
            "content": (
                "### C Program — Check Palindrome Number\n\n"
                "Reverses the integer mathematically using `% 10` (last digit) and `/ 10` (remove last digit), "
                "using `long long` for `reversed` to avoid integer overflow.\n\n"
                "**Sample Input / Output**\n"
                "- Input: `12321` → Output: `12321 is a palindrome number.`\n"
                "- Input: `-121` → Output: `-121 is not a palindrome number.`\n\n"
                "**Complexity:** Time `O(log₁₀ n)` · Space `O(1)`"
            ),
            "code_snippet": code,
            "code_language": "c",
            "follow_ups": ["Explain line by line", "Check palindrome string in C", "Do the same in Java"],
            "practice_question": "Why do we save `original = n` before starting the `while` loop?",
            "confidence_level": "structured_curriculum",
        }

    # 3. Java Inheritance Explanation
    if "inheritance" in p_low and "java" in p_low:
        code = (
            "class Animal {\n"
            "    protected String name;\n"
            "    Animal(String name) { this.name = name; }\n"
            "    void speak() { System.out.println(name + \" makes a sound.\"); }\n"
            "}\n\n"
            "class Dog extends Animal {\n"
            "    Dog(String name) { super(name); }\n"
            "    @Override\n"
            "    void speak() { System.out.println(name + \" barks.\"); }\n"
            "}\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Animal pet = new Dog(\"Bruno\"); // Runtime polymorphism\n"
            "        pet.speak(); // Bruno barks.\n"
            "    }\n"
            "}"
        )
        return {
            "content": (
                "### Java Inheritance\n\n"
                "**Inheritance** lets a child class (subclass) reuse and extend fields and methods from a parent class (superclass) using the **`extends`** keyword — modeling an **is-a** relationship (e.g., `Dog` *is an* `Animal`).\n\n"
                "**Key Rules in Java**\n"
                "- **Single class inheritance**: A class can `extends` only **one** superclass (avoiding the diamond problem), though it can `implements` multiple interfaces.\n"
                "- **`super`**: Calls the parent constructor or overridden method.\n"
                "- **`@Override`**: Safely overrides parent behavior for runtime polymorphism.\n"
                "- **`final` classes/methods**: Cannot be inherited or overridden.\n"
                "- **Access control**: `private` members are not directly accessible in subclasses; `protected` members are.\n\n"
                "**Common mistake:** Using inheritance purely for code reuse when the relationship isn't truly *is-a* — prefer **composition** (*has-a*) there."
            ),
            "code_snippet": code,
            "code_language": "java",
            "follow_ups": ["Difference between abstract class and interface", "What is method overriding vs overloading?", "Explain composition vs inheritance"],
            "practice_question": "Why doesn't Java allow a class to extend two parent classes directly?",
            "confidence_level": "structured_curriculum",
        }

    # 4. Abstract Class vs Interface comparison
    if "abstract" in p_low and "interface" in p_low:
        code = (
            "interface Flyable {\n"
            "    void fly(); // public abstract by default\n"
            "}\n\n"
            "abstract class Bird {\n"
            "    String species;\n"
            "    Bird(String species) { this.species = species; }\n"
            "    void eat() { System.out.println(species + \" eats.\"); }\n"
            "}\n\n"
            "class Eagle extends Bird implements Flyable {\n"
            "    Eagle() { super(\"Eagle\"); }\n"
            "    public void fly() { System.out.println(\"Soaring high\"); }\n"
            "}"
        )
        return {
            "content": (
                "### Abstract Class vs Interface\n\n"
                "| Feature | Abstract Class | Interface |\n"
                "|---|---|---|\n"
                "| **Purpose** | Shared base state + behavior (`is-a`) | Capability / contract (`can-do`) |\n"
                "| **Multiple inheritance** | Single `extends` only | Class can `implements` many |\n"
                "| **Fields** | Can hold mutable instance fields | Constants only (`public static final`) |\n"
                "| **Constructors** | Yes | No |\n"
                "| **Methods** | Abstract & concrete methods | Abstract, `default`, and `static` methods (Java 8+) |\n\n"
                "**Rule of thumb:** Use an **abstract class** when subclasses share common state and constructor logic; use an **interface** to define a pluggable contract across unrelated classes."
            ),
            "code_snippet": code,
            "code_language": "java",
            "follow_ups": ["Explain Java inheritance", "Explain SOLID principles", "What is polymorphism?"],
            "practice_question": "When would you choose an interface over an abstract class in Java?",
            "confidence_level": "structured_curriculum",
        }

    # 5. Python Code Debugging (real AST syntax + common bug inspection!)
    if cls.question_type == "code_debugging" and ("python" in p_low or "def " in prompt or "```" in prompt):
        m = re.search(r"```(?:python|py)?\n?([\s\S]+?)```", prompt)
        raw_code = m.group(1) if m else prompt
        findings: List[str] = []
        fixed_code = raw_code.strip()

        try:
            ast.parse(raw_code)
        except SyntaxError as exc:
            findings.append(f"**SyntaxError** on line `{exc.lineno}`: {exc.msg} (`{(exc.text or '').strip()}`).")
            # Auto-hint missing colon on def/if/for/while/else/elif
            if exc.text and re.match(r"^\s*(def|if|elif|else|for|while|class)\b", exc.text) and not exc.text.rstrip().endswith(":"):
                findings.append("Missing trailing colon `:` at the end of the header line.")

        # Detect common semantic bugs
        if re.search(r"\bdef\s+\w+\([^)]*=\s*(\[\]|\{\})", raw_code):
            findings.append("**Mutable default argument** (`[]` or `{}`): shared across function calls — default to `None` instead.")
        if re.search(r"if\s+\w+\s*=\s*[^=]", raw_code):
            findings.append("Assignment `=` used inside an `if` condition instead of comparison `==`.")
        if re.search(r"range\s*\(\s*len\s*\(\w+\)\s*\+\s*1\s*\)", raw_code):
            findings.append("Likely **IndexError (off-by-one)**: `range(len(arr) + 1)` accesses past the last valid index `len(arr) - 1`.")
        if re.search(r"/\s*0\b", raw_code):
            findings.append("**ZeroDivisionError**: dividing by `0` directly — guard denominator before dividing.")
        if re.search(r"\breturn\b", raw_code) and re.search(r"for\s+.*:\n(?:\s+.*\n)*?\s+return\b", raw_code):
            findings.append("Check indentation of `return` inside the `for` loop — returning on the first iteration skips remaining elements.")
        if re.search(r"\bprint\s*\(", raw_code) and "return" not in raw_code and "def " in raw_code:
            findings.append("Function prints a value instead of returning it (`None` is returned to the caller).")
        if "def " in raw_code and re.search(r"\b(sum|total|result)\s*=", raw_code) and "return" not in raw_code:
            findings.append("Computed result variable is never returned from the function.")

        if not findings:
            findings.append("No obvious syntax error detected via Python `ast.parse`. Check input edge cases (empty input, wrong types, loop bounds, or missing `return`).")

        return {
            "content": (
                "### Python Debugging Analysis\n\n"
                "**Issues Identified**\n"
                + "\n".join(f"{i+1}. {f}" for i, f in enumerate(findings))
                + "\n\n> For automated line-by-line runtime verification, paste the snippet into **Coding Lab** and run it inside the isolated Python sandbox."
            ),
            "code_snippet": fixed_code if fixed_code else None,
            "code_language": "python",
            "follow_ups": ["Explain the fix line by line", "Add edge-case tests", "Connect a live LLM key for automatic full refactoring"],
            "practice_question": "What exception occurs if you loop with `range(len(arr) + 1)` and index `arr[i]`?",
            "confidence_level": "verified_from_context",
        }

    # 6. SQL Scenario Query Generation
    if cls.language == "sql" or ("sql" in p_low and cls.question_type == "program_generation"):
        code = (
            "-- Top 5 highest-scoring students per major (window function)\n"
            "WITH ranked AS (\n"
            "    SELECT\n"
            "        id,\n"
            "        name,\n"
            "        major,\n"
            "        gpa,\n"
            "        DENSE_RANK() OVER (PARTITION BY major ORDER BY gpa DESC) AS rnk\n"
            "    FROM students\n"
            ")\n"
            "SELECT name, major, gpa\n"
            "FROM ranked\n"
            "WHERE rnk <= 5\n"
            "ORDER BY major, gpa DESC;\n\n"
            "-- Aggregation example: majors with average GPA >= 3.5\n"
            "SELECT major, COUNT(*) AS student_count, ROUND(AVG(gpa), 2) AS avg_gpa\n"
            "FROM students\n"
            "GROUP BY major\n"
            "HAVING AVG(gpa) >= 3.5\n"
            "ORDER BY avg_gpa DESC;"
        )
        return {
            "content": (
                "### SQL Queries (PostgreSQL / SQLite / MySQL 8+)\n\n"
                "Below are two clean queries using the standard `students(id, name, major, gpa)` schema (compatible directly with the LearnMate **Coding Lab** SQL sandbox):\n"
                "1. **Top-N per group** using a CTE + `DENSE_RANK()` window function (handles ties cleanly without skipping ranks).\n"
                "2. **Grouped summary** using `GROUP BY` + `HAVING` to filter aggregated results.\n\n"
                "**Key distinction:** Use `WHERE` to filter *rows* before grouping and `HAVING` to filter *groups* after aggregation."
            ),
            "code_snippet": code,
            "code_language": "sql",
            "follow_ups": ["Explain WHERE vs HAVING", "How do SQL JOINs work?", "Compare RANK vs DENSE_RANK"],
            "practice_question": "What is the difference between `ROW_NUMBER()`, `RANK()`, and `DENSE_RANK()` when two students tie?",
            "confidence_level": "structured_curriculum",
        }

    # 7. Linear equation solver ax + b = c
    lin = re.search(r"([+-]?\s*\d*\.?\d*)\s*x\s*([+-]\s*\d+\.?\d*)\s*=\s*([+-]?\s*\d+\.?\d*)", p_low)
    if lin and "x^2" not in p_low and "x**2" not in p_low and "x²" not in p_low:
        def _c(raw: str, default: float = 1.0) -> float:
            s = raw.replace(" ", "")
            return default if s in ("", "+") else (-default if s == "-" else float(s))

        a, b, c_val = _c(lin.group(1), 1.0), _c(lin.group(2), 0.0), _c(lin.group(3), 0.0)
        if a != 0:
            x = (c_val - b) / a
            return {
                "content": (
                    f"### Step-by-Step Linear Equation Solution\n\n"
                    f"Equation: `{a:g}x + ({b:g}) = {c_val:g}`\n\n"
                    f"1. Subtract `{b:g}` from both sides: `{a:g}x = {c_val - b:g}`\n"
                    f"2. Divide both sides by `{a:g}`: **`x = {x:g}`**\n"
                    f"3. **Verification:** `{a:g}({x:g}) + ({b:g}) = {a * x + b:g}` ✓"
                ),
                "code_snippet": None,
                "code_language": None,
                "follow_ups": ["Solve a quadratic equation", "Explain derivatives", "Give another algebra problem"],
                "practice_question": f"What would `x` be if the right-hand side changed to `{c_val + a:g}`?",
                "confidence_level": "verified_from_context",
            }

    return None
