"""Multi-language classic programming recipes for LearnMate AI's local engine.
Handles coding requests like 'Check whether a string is a palindrome', 'palindrome program in java',
or follow-ups like 'can you give the program' / 'in c' anchored to conversation history.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

LANG_LABELS = {
    "python": "Python",
    "javascript": "JavaScript",
    "java": "Java",
    "c": "C",
    "cpp": "C++",
}


def detect_language(text: str, default: str = "python") -> str:
    t = text.lower()
    if re.search(r"\b(c\+\+|cpp)\b", t):
        return "cpp"
    if re.search(r"\bjava\b", t) and not re.search(r"\bjavascript\b", t):
        return "java"
    if re.search(r"\b(javascript|js|node)\b", t):
        return "javascript"
    if re.search(r"\bc\s+(?:language|program|code)\b|\bin\s+c\b", t):
        return "c"
    if re.search(r"\bpython\b|\bpy\b", t):
        return "python"
    return default


RECIPES: List[Dict[str, Any]] = [
    {
        "id": "palindrome",
        "title": "Check Whether a String is a Palindrome",
        "aliases": ["palindrome", "palindromic"],
        "summary": "A **palindrome** reads the same forward and backward (for example, `madam`, `racecar`, or `level`). Using **two pointers** (`left` from start, `right` from end) checks this in **`O(n)` time** and **`O(1)` extra space** (ignoring case and non-alphanumeric characters when needed).",
        "complexity": "Time: `O(n)` · Space: `O(1)` (two-pointer) or `O(n)` (reversed copy)",
        "steps": [
            "Normalize the string (optional: lowercase and keep only letters/digits).",
            "Place `left = 0` and `right = len(s) - 1`.",
            "While `left < right`, compare `s[left]` and `s[right]`; if they differ, return `False`.",
            "Move `left += 1` and `right -= 1`. If the loop finishes, it is a palindrome (`True`).",
        ],
        "code": {
            "python": (
                "def is_palindrome(text: str) -> bool:\n"
                "    # Keep only alphanumeric characters and ignore case\n"
                "    cleaned = ''.join(ch.lower() for ch in text if ch.isalnum())\n"
                "    left, right = 0, len(cleaned) - 1\n"
                "    while left < right:\n"
                "        if cleaned[left] != cleaned[right]:\n"
                "            return False\n"
                "        left += 1\n"
                "        right -= 1\n"
                "    return True\n"
                "\n"
                "# Example usage\n"
                "for word in ['racecar', 'A man, a plan, a canal: Panama', 'hello']:\n"
                "    print(f'{word!r} -> {is_palindrome(word)}')"
            ),
            "javascript": (
                "function isPalindrome(text) {\n"
                "  const cleaned = text.toLowerCase().replace(/[^a-z0-9]/g, '');\n"
                "  let left = 0, right = cleaned.length - 1;\n"
                "  while (left < right) {\n"
                "    if (cleaned[left] !== cleaned[right]) return false;\n"
                "    left++;\n"
                "    right--;\n"
                "  }\n"
                "  return true;\n"
                "}\n"
                "\n"
                "console.log(isPalindrome('racecar')); // true\n"
                "console.log(isPalindrome('hello'));   // false"
            ),
            "java": (
                "public class Main {\n"
                "    static boolean isPalindrome(String s) {\n"
                "        int left = 0, right = s.length() - 1;\n"
                "        while (left < right) {\n"
                "            while (left < right && !Character.isLetterOrDigit(s.charAt(left))) left++;\n"
                "            while (left < right && !Character.isLetterOrDigit(s.charAt(right))) right--;\n"
                "            if (Character.toLowerCase(s.charAt(left)) != Character.toLowerCase(s.charAt(right)))\n"
                "                return false;\n"
                "            left++;\n"
                "            right--;\n"
                "        }\n"
                "        return true;\n"
                "    }\n"
                "    public static void main(String[] args) {\n"
                "        System.out.println(isPalindrome(\"racecar\")); // true\n"
                "        System.out.println(isPalindrome(\"hello\"));   // false\n"
                "    }\n"
                "}"
            ),
            "c": (
                "#include <stdio.h>\n"
                "#include <string.h>\n"
                "#include <ctype.h>\n"
                "\n"
                "int isPalindrome(const char *s) {\n"
                "    int left = 0, right = (int)strlen(s) - 1;\n"
                "    while (left < right) {\n"
                "        while (left < right && !isalnum((unsigned char)s[left])) left++;\n"
                "        while (left < right && !isalnum((unsigned char)s[right])) right--;\n"
                "        if (tolower((unsigned char)s[left]) != tolower((unsigned char)s[right]))\n"
                "            return 0;\n"
                "        left++;\n"
                "        right--;\n"
                "    }\n"
                "    return 1;\n"
                "}\n"
                "\n"
                "int main() {\n"
                "    printf(\"%s\\n\", isPalindrome(\"racecar\") ? \"Palindrome\" : \"Not palindrome\");\n"
                "    return 0;\n"
                "}"
            ),
            "cpp": (
                "#include <iostream>\n"
                "#include <string>\n"
                "#include <cctype>\n"
                "using namespace std;\n"
                "\n"
                "bool isPalindrome(const string& s) {\n"
                "    int left = 0, right = (int)s.size() - 1;\n"
                "    while (left < right) {\n"
                "        while (left < right && !isalnum((unsigned char)s[left])) left++;\n"
                "        while (left < right && !isalnum((unsigned char)s[right])) right--;\n"
                "        if (tolower((unsigned char)s[left]) != tolower((unsigned char)s[right]))\n"
                "            return false;\n"
                "        left++;\n"
                "        right--;\n"
                "    }\n"
                "    return true;\n"
                "}\n"
                "\n"
                "int main() {\n"
                "    cout << (isPalindrome(\"racecar\") ? \"true\" : \"false\") << endl;\n"
                "    return 0;\n"
                "}"
            ),
        },
        "follow_ups": ["Show palindrome program in Java", "Show palindrome program in C", "Check palindrome using recursion"],
        "practice_question": "What is the extra space difference between `s == s[::-1]` and the two-pointer approach?",
    },
    {
        "id": "fibonacci",
        "title": "Fibonacci Series Program",
        "aliases": ["fibonacci", "fib series"],
        "summary": "Each Fibonacci number is the sum of the previous two (`0, 1, 1, 2, 3, 5, 8, ...`). The iterative version runs in **`O(n)` time** and **`O(1)` space**.",
        "complexity": "Time: `O(n)` · Space: `O(1)`",
        "steps": ["Start with `a = 0, b = 1`.", "Repeat `n` times: record `a`, then update `a, b = b, a + b`."],
        "code": {
            "python": "def fibonacci(n):\n    a, b = 0, 1\n    seq = []\n    for _ in range(n):\n        seq.append(a)\n        a, b = b, a + b\n    return seq\n\nprint(fibonacci(8))  # [0, 1, 1, 2, 3, 5, 8, 13]",
            "javascript": "function fibonacci(n) {\n  let a = 0, b = 1, res = [];\n  for (let i = 0; i < n; i++) { res.push(a); [a, b] = [b, a + b]; }\n  return res;\n}\nconsole.log(fibonacci(8));",
            "java": "public class Main {\n    public static void main(String[] args) {\n        int n = 8, a = 0, b = 1;\n        for (int i = 0; i < n; i++) {\n            System.out.print(a + \" \");\n            int next = a + b; a = b; b = next;\n        }\n    }\n}",
            "c": "#include <stdio.h>\nint main() {\n    int n = 8, a = 0, b = 1;\n    for (int i = 0; i < n; i++) {\n        printf(\"%d \", a);\n        int next = a + b; a = b; b = next;\n    }\n    return 0;\n}",
            "cpp": "#include <iostream>\nusing namespace std;\nint main() {\n    int n = 8, a = 0, b = 1;\n    for (int i = 0; i < n; i++) {\n        cout << a << \" \";\n        int next = a + b; a = b; b = next;\n    }\n    return 0;\n}",
        },
        "follow_ups": ["Show Fibonacci in C", "Compare iterative vs recursive Fibonacci", "Explain Dynamic Programming"],
        "practice_question": "Why is naive recursive Fibonacci `O(2^n)` while iterative is `O(n)`?",
    },
    {
        "id": "prime",
        "title": "Check Whether a Number is Prime",
        "aliases": ["prime number", "is prime", "check prime", "prime"],
        "summary": "A **prime number** is an integer greater than `1` divisible only by `1` and itself. You only need to test divisors up to **`√n`**, giving **`O(√n)` time**.",
        "complexity": "Time: `O(√n)` · Space: `O(1)`",
        "steps": ["Return `False` for `n < 2`.", "Loop `i` from `2` while `i * i <= n`.", "If `n % i == 0`, return `False`. Otherwise return `True`."],
        "code": {
            "python": "def is_prime(n: int) -> bool:\n    if n < 2:\n        return False\n    i = 2\n    while i * i <= n:\n        if n % i == 0:\n            return False\n        i += 1\n    return True\n\nprint([x for x in range(20) if is_prime(x)])",
            "javascript": "function isPrime(n) {\n  if (n < 2) return false;\n  for (let i = 2; i * i <= n; i++) if (n % i === 0) return false;\n  return true;\n}\nconsole.log(isPrime(17), isPrime(18));",
            "java": "public class Main {\n    static boolean isPrime(int n) {\n        if (n < 2) return false;\n        for (int i = 2; i * i <= n; i++) if (n % i == 0) return false;\n        return true;\n    }\n    public static void main(String[] args) { System.out.println(isPrime(17)); }\n}",
            "c": "#include <stdio.h>\nint isPrime(int n) {\n    if (n < 2) return 0;\n    for (int i = 2; i * i <= n; i++) if (n % i == 0) return 0;\n    return 1;\n}\nint main() { printf(\"%d\\n\", isPrime(17)); return 0; }",
            "cpp": "#include <iostream>\nusing namespace std;\nbool isPrime(int n) {\n    if (n < 2) return false;\n    for (int i = 2; i * i <= n; i++) if (n % i == 0) return false;\n    return true;\n}\nint main() { cout << (isPrime(17) ? \"true\" : \"false\") << endl; }",
        },
        "follow_ups": ["Show prime program in C", "What is Sieve of Eratosthenes?", "Show Fibonacci program"],
        "practice_question": "Why can we stop checking divisors once `i * i > n`?",
    },
    {
        "id": "factorial",
        "title": "Factorial Program",
        "aliases": ["factorial"],
        "summary": "The **factorial** of `n` (`n!`) is the product of all positive integers from `1` to `n` (with `0! = 1`).",
        "complexity": "Time: `O(n)` · Space: `O(1)` iterative",
        "steps": ["Start with `result = 1`.", "Multiply `result *= i` for `i` from `2` to `n`."],
        "code": {
            "python": "def factorial(n: int) -> int:\n    res = 1\n    for i in range(2, n + 1):\n        res *= i\n    return res\n\nprint(factorial(5))  # 120",
            "javascript": "function factorial(n) {\n  let res = 1;\n  for (let i = 2; i <= n; i++) res *= i;\n  return res;\n}\nconsole.log(factorial(5));",
            "java": "public class Main {\n    static long factorial(int n) { long r = 1; for (int i = 2; i <= n; i++) r *= i; return r; }\n    public static void main(String[] args) { System.out.println(factorial(5)); }\n}",
            "c": "#include <stdio.h>\nlong long factorial(int n) { long long r = 1; for (int i = 2; i <= n; i++) r *= i; return r; }\nint main() { printf(\"%lld\\n\", factorial(5)); return 0; }",
            "cpp": "#include <iostream>\nusing namespace std;\nlong long factorial(int n) { long long r = 1; for (int i = 2; i <= n; i++) r *= i; return r; }\nint main() { cout << factorial(5) << endl; }",
        },
        "follow_ups": ["Show factorial in Java", "Explain recursion and base case", "Show Fibonacci program"],
        "practice_question": "What should `factorial(0)` return?",
    },
    {
        "id": "reverse_string",
        "title": "Reverse a String",
        "aliases": ["reverse string", "reverse a string", "string reverse"],
        "summary": "Reversing a string swaps characters from both ends moving toward the center (or uses slicing in Python).",
        "complexity": "Time: `O(n)` · Space: `O(n)` for immutable strings",
        "steps": ["Convert to a mutable char array (when needed).", "Swap `left` and `right` until they meet."],
        "code": {
            "python": "def reverse_string(s: str) -> str:\n    chars = list(s)\n    l, r = 0, len(chars) - 1\n    while l < r:\n        chars[l], chars[r] = chars[r], chars[l]\n        l += 1; r -= 1\n    return ''.join(chars)\n\nprint(reverse_string('learnmate'))  # etamnrael",
            "javascript": "const reverseString = (s) => s.split('').reverse().join('');\nconsole.log(reverseString('learnmate'));",
            "java": "public class Main {\n    public static void main(String[] args) {\n        System.out.println(new StringBuilder(\"learnmate\").reverse().toString());\n    }\n}",
            "c": "#include <stdio.h>\n#include <string.h>\nint main() {\n    char s[] = \"learnmate\";\n    int l = 0, r = (int)strlen(s) - 1;\n    while (l < r) { char t = s[l]; s[l] = s[r]; s[r] = t; l++; r--; }\n    printf(\"%s\\n\", s);\n    return 0;\n}",
            "cpp": "#include <iostream>\n#include <algorithm>\nusing namespace std;\nint main() {\n    string s = \"learnmate\";\n    reverse(s.begin(), s.end());\n    cout << s << endl;\n}",
        },
        "follow_ups": ["Check whether a string is a palindrome", "Check if two strings are anagrams", "Show reverse string in C"],
        "practice_question": "Why are strings immutable in Python and Java, and how does that affect in-place reversal?",
    },
    {
        "id": "anagram",
        "title": "Check If Two Strings Are Anagrams",
        "aliases": ["anagram", "anagrams"],
        "summary": "Two strings are **anagrams** if they contain the exact same characters with the exact same frequencies (e.g., `listen` and `silent`).",
        "complexity": "Time: `O(n)` · Space: `O(k)` (number of distinct chars)",
        "steps": ["Compare lengths first — if unequal, return `False`.", "Count character frequencies of string A and subtract counts from string B."],
        "code": {
            "python": "from collections import Counter\n\ndef are_anagrams(a: str, b: str) -> bool:\n    return Counter(a.lower().replace(' ', '')) == Counter(b.lower().replace(' ', ''))\n\nprint(are_anagrams('listen', 'silent'))  # True",
            "javascript": "function areAnagrams(a, b) {\n  const norm = s => s.toLowerCase().replace(/\\s+/g, '').split('').sort().join('');\n  return norm(a) === norm(b);\n}\nconsole.log(areAnagrams('listen', 'silent'));",
            "java": "import java.util.Arrays;\npublic class Main {\n    static boolean areAnagrams(String a, String b) {\n        char[] x = a.toLowerCase().toCharArray(), y = b.toLowerCase().toCharArray();\n        Arrays.sort(x); Arrays.sort(y);\n        return Arrays.equals(x, y);\n    }\n    public static void main(String[] args) { System.out.println(areAnagrams(\"listen\", \"silent\")); }\n}",
            "c": "#include <stdio.h>\n#include <string.h>\nint areAnagrams(const char *a, const char *b) {\n    int count[256] = {0};\n    if (strlen(a) != strlen(b)) return 0;\n    for (int i = 0; a[i]; i++) { count[(unsigned char)a[i]]++; count[(unsigned char)b[i]]--; }\n    for (int i = 0; i < 256; i++) if (count[i] != 0) return 0;\n    return 1;\n}\nint main() { printf(\"%d\\n\", areAnagrams(\"listen\", \"silent\")); return 0; }",
            "cpp": "#include <iostream>\n#include <algorithm>\nusing namespace std;\nbool areAnagrams(string a, string b) {\n    sort(a.begin(), a.end()); sort(b.begin(), b.end());\n    return a == b;\n}\nint main() { cout << areAnagrams(\"listen\", \"silent\") << endl; }",
        },
        "follow_ups": ["Check whether a string is a palindrome", "Explain Hash Tables & Hashing", "Reverse a string"],
        "practice_question": "Why is frequency counting (`O(n)`) faster than sorting both strings (`O(n log n)`)?",
    },
    {
        "id": "armstrong",
        "title": "Check Armstrong Number",
        "aliases": ["armstrong", "narcissistic number"],
        "summary": "An **Armstrong number** equals the sum of its digits each raised to the power of the number of digits (e.g., `153 = 1³ + 5³ + 3³`).",
        "complexity": "Time: `O(d)` where `d` is digit count · Space: `O(1)`",
        "steps": ["Count digits `d`.", "Extract each digit with `% 10`, add `digit ** d`, divide by `10`.", "Compare sum with original number."],
        "code": {
            "python": "def is_armstrong(n: int) -> bool:\n    digits = [int(d) for d in str(abs(n))]\n    power = len(digits)\n    return sum(d ** power for d in digits) == n\n\nprint(is_armstrong(153), is_armstrong(9474), is_armstrong(123))",
            "javascript": "function isArmstrong(n) {\n  const s = String(n), p = s.length;\n  return [...s].reduce((acc, d) => acc + Math.pow(Number(d), p), 0) === n;\n}\nconsole.log(isArmstrong(153));",
            "java": "public class Main {\n    static boolean isArmstrong(int n) {\n        int temp = n, sum = 0, p = String.valueOf(n).length();\n        while (temp > 0) { int d = temp % 10; sum += (int)Math.pow(d, p); temp /= 10; }\n        return sum == n;\n    }\n    public static void main(String[] args) { System.out.println(isArmstrong(153)); }\n}",
            "c": "#include <stdio.h>\n#include <math.h>\nint main() {\n    int n = 153, t = n, sum = 0;\n    while (t > 0) { int d = t % 10; sum += d * d * d; t /= 10; }\n    printf(\"%s\\n\", sum == n ? \"Armstrong\" : \"Not Armstrong\");\n    return 0;\n}",
            "cpp": "#include <iostream>\nusing namespace std;\nint main() {\n    int n = 153, t = n, sum = 0;\n    while (t > 0) { int d = t % 10; sum += d * d * d; t /= 10; }\n    cout << (sum == n ? \"Armstrong\" : \"Not Armstrong\") << endl;\n}",
        },
        "follow_ups": ["Check whether a number is prime", "Check whether a string is a palindrome", "Show Fibonacci program"],
        "practice_question": "Is `370` an Armstrong number? Trace the digit cube sum.",
    },
    {
        "id": "two_sum",
        "title": "Two Sum Problem",
        "aliases": ["two sum", "2sum", "pair sum"],
        "summary": "Find indices of two numbers in an array that add up to `target`. Using a **hash map** solves this in a single **`O(n)`** pass.",
        "complexity": "Time: `O(n)` · Space: `O(n)`",
        "steps": ["Maintain a map `seen[value] = index`.", "For each `x`, check if `target - x` is already in `seen`."],
        "code": {
            "python": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        diff = target - x\n        if diff in seen:\n            return [seen[diff], i]\n        seen[x] = i\n    return []\n\nprint(two_sum([2, 7, 11, 15], 9))  # [0, 1]",
            "javascript": "function twoSum(nums, target) {\n  const seen = new Map();\n  for (let i = 0; i < nums.length; i++) {\n    if (seen.has(target - nums[i])) return [seen.get(target - nums[i]), i];\n    seen.set(nums[i], i);\n  }\n  return [];\n}\nconsole.log(twoSum([2, 7, 11, 15], 9));",
            "java": "import java.util.*;\npublic class Main {\n    static int[] twoSum(int[] nums, int target) {\n        Map<Integer, Integer> seen = new HashMap<>();\n        for (int i = 0; i < nums.length; i++) {\n            if (seen.containsKey(target - nums[i])) return new int[]{seen.get(target - nums[i]), i};\n            seen.put(nums[i], i);\n        }\n        return new int[]{};\n    }\n    public static void main(String[] args) { System.out.println(Arrays.toString(twoSum(new int[]{2,7,11,15}, 9))); }\n}",
            "c": "#include <stdio.h>\nint main() {\n    int a[] = {2,7,11,15}, n = 4, target = 9;\n    for (int i = 0; i < n; i++)\n        for (int j = i + 1; j < n; j++)\n            if (a[i] + a[j] == target) printf(\"[%d, %d]\\n\", i, j);\n    return 0;\n}",
            "cpp": "#include <iostream>\n#include <vector>\n#include <unordered_map>\nusing namespace std;\nint main() {\n    vector<int> a = {2,7,11,15}; int target = 9;\n    unordered_map<int,int> seen;\n    for (int i = 0; i < (int)a.size(); i++) {\n        if (seen.count(target - a[i])) { cout << seen[target - a[i]] << \" \" << i << endl; break; }\n        seen[a[i]] = i;\n    }\n}",
        },
        "follow_ups": ["Show Two Sum in C++", "Explain Hash Tables & Hashing", "What is Big-O complexity?"],
        "practice_question": "What happens in Two Sum if the array contains duplicate values like `[3, 3]` with `target = 6`?",
    },
]


def match_code_recipe(
    prompt: str,
    history: Optional[List[Dict[str, str]]] = None,
) -> Optional[Dict[str, Any]]:
    p_lower = prompt.lower().strip()
    lang = detect_language(p_lower, default="python")

    def _find_in(text: str) -> Optional[Dict[str, Any]]:
        for rec in RECIPES:
            for alias in rec["aliases"]:
                if re.search(rf"\b{re.escape(alias)}\b", text):
                    return rec
        return None

    matched = _find_in(p_lower)
    used_history = False

    # Anchor follow-ups like "can you give the program", "in java", "show code", "give program"
    followup_code_cue = bool(
        re.search(
            r"\b(program|code|solution|script|implement|implementation|snippet|in\s+(?:python|java|c\+\+|cpp|c|javascript|js))\b",
            p_lower,
        )
    )
    if not matched and history and followup_code_cue:
        recent = " ".join(m.get("content", "")[:260] for m in reversed(history[-6:])).lower()
        matched = _find_in(recent)
        if matched:
            used_history = True

    if not matched:
        return None

    label = LANG_LABELS.get(lang, "Python")
    code = matched["code"].get(lang) or matched["code"]["python"]
    prefix = f"*(Continuing with **{matched['title']}**)*\n\n" if used_history else ""
    steps_md = "\n".join(f"{i+1}. {s}" for i, s in enumerate(matched["steps"]))
    content = (
        f"{prefix}### {matched['title']} ({label})\n\n"
        f"{matched['summary']}\n\n"
        f"**How it works**\n{steps_md}\n\n"
        f"**Complexity:** {matched['complexity']}"
    )
    return {
        "content": content,
        "code_snippet": code,
        "code_language": lang,
        "follow_ups": matched["follow_ups"],
        "practice_question": matched["practice_question"],
        "confidence_level": "structured_curriculum",
    }
