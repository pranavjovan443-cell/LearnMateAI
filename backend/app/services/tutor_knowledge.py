"""Curated, accurate Computer Science, Engineering, Math & Science knowledge base
used by LearnMate AI's local engine when no external LLM API key is configured.
Each entry includes definitions, operations/components, types, worked examples,
real code snippets, misconceptions, interview tips, revision cheat-sheets,
practice questions, and topic-specific follow-ups.
"""

from __future__ import annotations

import ast
import cmath
import operator
import re
from typing import Any, Dict, List, Optional, Tuple

KNOWLEDGE_BASE: List[Dict[str, Any]] = [
    {
        "id": "data_structures",
        "title": "Data Structures",
        "aliases": ["data structure", "data structures", "dsa", "ds"],
        "definition": (
            "A **data structure** is a specialized format for organizing, storing, and managing data in memory "
            "so that operations like **searching, inserting, updating, and deleting** can be performed efficiently."
        ),
        "core_concepts": [
            "**Linear data structures** (elements arranged sequentially): Arrays, Linked Lists, Stacks (LIFO), Queues (FIFO).",
            "**Non-linear data structures** (hierarchical or networked): Trees (BST, Heap, Trie), Graphs.",
            "**Hash-based structures**: Hash Maps / Dictionaries and Sets for average `O(1)` lookup by key.",
            "**Abstract Data Types (ADTs)**: Logical interface (what operations exist) separated from implementation (how memory is laid out).",
        ],
        "operations": [
            "**Traversal** — Visiting every element exactly once (e.g., array loop, tree in-order, BFS/DFS).",
            "**Search** — Finding an element by value or key (`O(1)` hash, `O(log n)` binary search, `O(n)` linear scan).",
            "**Insertion** — Adding a new element at the start, end, middle, or sorted position.",
            "**Deletion** — Removing an element while preserving structure invariants (e.g., shifting arrays or rebalancing trees).",
            "**Updating / Modification** — Changing the value stored at an index, node, or key.",
            "**Sorting & Merging** — Ordering elements or combining two structures into one.",
        ],
        "example": (
            "Choosing the right data structure changes performance dramatically:\n"
            "- Checking if a username exists among 1,000,000 users: **List scan** takes up to 1,000,000 checks (`O(n)`), while a **Hash Set** takes ~1 check (`O(1)`).\n"
            "- Implementing **Undo/Redo** in an editor uses two **Stacks** (LIFO).\n"
            "- Routing packets or printing jobs uses a **Queue** (FIFO)."
        ),
        "code": (
            "# Common data structures in Python\n"
            "arr = [10, 20, 30]           # Array/List — O(1) index access\n"
            "arr.append(40)               # Insert at end — amortized O(1)\n"
            "\n"
            "stack = []                   # Stack (LIFO)\n"
            "stack.append('page1')\n"
            "last = stack.pop()           # Removes 'page1'\n"
            "\n"
            "from collections import deque\n"
            "q = deque(['job1', 'job2'])  # Queue (FIFO)\n"
            "first = q.popleft()          # Removes 'job1' in O(1)\n"
            "\n"
            "lookup = {'alice': 95}       # Hash Map — O(1) average lookup\n"
            "print(lookup.get('alice'))"
        ),
        "misconception": "One common mistake is using an array/list for frequent insertions at the front (`insert(0, x)`), which shifts all elements and costs `O(n)`. Use a `deque` or linked list instead.",
        "interview_tip": "Always justify your choice of data structure by comparing **time complexity, space complexity, and access pattern** (random access vs ordered traversal vs fast lookup).",
        "revision": "Linear: Array, Linked List, Stack, Queue | Non-linear: Tree, Graph | Hash: Map, Set | Core ops: Traverse, Search, Insert, Delete, Update, Sort.",
        "follow_ups": [
            "What operations can be done on data structures?",
            "Difference between array and linked list",
            "How does Big-O time complexity work?",
        ],
        "practice_question": "Which data structure would you choose for a browser Back button, and why?",
    },
    {
        "id": "operating_system",
        "title": "Operating Systems (OS)",
        "aliases": ["operating system", "operating systems", "os"],
        "definition": (
            "An **Operating System (OS)** is system software that sits between computer hardware and user applications. "
            "It acts as both a **resource manager** (allocating CPU, RAM, disk, and I/O devices fairly) and an "
            "**abstraction layer** (giving programs simple interfaces like files, processes, and sockets instead of raw hardware registers)."
        ),
        "core_concepts": [
            "**Kernel**: The privileged core of the OS running in kernel mode with direct hardware access.",
            "**Examples**: Linux, Windows, macOS, Android, iOS, and real-time OSes (FreeRTOS).",
            "**Key goals**: Concurrency, hardware abstraction, security/isolation between processes, and efficiency.",
        ],
        "operations": [
            "**Process Management** — Creating, scheduling, suspending, resuming, synchronizing, and terminating processes and threads.",
            "**Memory Management** — Allocating/freeing RAM, virtual memory paging, page replacement, and isolating process address spaces.",
            "**File System Management** — Creating, reading, writing, deleting, organizing directories, and managing disk permissions.",
            "**Device / I/O Management** — Controlling disks, keyboards, displays, and network cards via device drivers, buffers, and interrupts.",
            "**Security & Protection** — User authentication, access control (rwx permissions), kernel/user mode separation, and sandboxing.",
            "**Inter-Process Communication (IPC) & Networking** — Enabling programs to communicate via pipes, shared memory, message queues, and sockets.",
        ],
        "example": (
            "When you open a web browser while playing music:\n"
            "1. The OS **loads** the browser executable from disk into RAM (virtual memory).\n"
            "2. The **CPU scheduler** rapidly switches between audio playback, browser rendering, and OS background tasks (context switching).\n"
            "3. **Isolation** guarantees a crash in one app does not corrupt another app's memory.\n"
            "4. **Device drivers** send audio buffers to the speakers and HTTP packets to the network card."
        ),
        "code": (
            "# Inspecting OS-level process info in Python (conceptual)\n"
            "# Key POSIX/OS system calls:\n"
            "#   fork()  / CreateProcess()  -> create a new process\n"
            "#   exec()                     -> load a new program image\n"
            "#   open() / read() / write()  -> file & I/O operations\n"
            "#   mmap()                     -> virtual memory mapping\n"
            "#   wait() / exit()            -> synchronize & terminate\n"
            "import platform\n"
            "print('OS:', platform.system(), platform.release())"
        ),
        "misconception": "Many beginners confuse the **OS** with just the desktop GUI. The GUI is only a user-space shell; the core work (scheduling, memory protection, syscalls) happens inside the **kernel**.",
        "interview_tip": "When asked 'What does an OS do?', structure your answer around its 4 pillars: **Process scheduling, Virtual Memory, File Systems, and I/O + Security/Isolation**.",
        "revision": "OS = Hardware abstraction + Resource manager | Functions: Process mgmt, Memory mgmt, File system, I/O drivers, Security/Protection | User mode ↔ Kernel mode via syscalls.",
        "follow_ups": [
            "What operations can be done by an operating system?",
            "Difference between process and thread",
            "Explain virtual memory and paging",
        ],
        "practice_question": "Why does an OS separate user mode from kernel mode instead of letting every app access hardware directly?",
    },
    {
        "id": "process_vs_thread",
        "title": "Process vs Thread",
        "aliases": ["process vs thread", "difference between process and thread", "process", "thread", "threads", "multithreading"],
        "definition": (
            "A **process** is an independent program in execution with its own isolated virtual address space (code, data, heap, file descriptors). "
            "A **thread** is the smallest unit of CPU execution *inside* a process; threads of the same process share code, heap, and open files, "
            "while each thread keeps its own **stack, program counter, and CPU registers**."
        ),
        "core_concepts": [
            "**Isolation**: A crash in one process usually won't crash another; an unhandled crash in one thread can kill the whole process.",
            "**Context switching**: Switching threads is faster than switching processes because the OS doesn't need to swap page tables / flush the TLB.",
            "**Communication**: Threads share memory directly (fast, but needs mutexes/locks to avoid race conditions); processes use IPC (pipes, sockets, shared memory).",
        ],
        "operations": [
            "**Process operations**: `fork()`/`spawn()`, `exec()`, `wait()`, suspend/block, terminate, IPC.",
            "**Thread operations**: create, join, detach, yield, lock/unlock mutex, wait/signal condition variables.",
        ],
        "example": "A web browser runs separate **processes** for tabs/extensions (security isolation), and within each tab runs multiple **threads** for rendering, JavaScript, networking, and animations.",
        "code": (
            "import threading\n"
            "\n"
            "counter = 0\n"
            "lock = threading.Lock()\n"
            "\n"
            "def increment(n):\n"
            "    global counter\n"
            "    for _ in range(n):\n"
            "        with lock:          # Prevents race condition\n"
            "            counter += 1\n"
            "\n"
            "t1 = threading.Thread(target=increment, args=(1000,))\n"
            "t2 = threading.Thread(target=increment, args=(1000,))\n"
            "t1.start(); t2.start()\n"
            "t1.join(); t2.join()\n"
            "print(counter)  # Always 2000"
        ),
        "misconception": "Adding more threads does **not** always speed up CPU-bound work (especially with contention or Python's GIL). Use multiple processes for CPU-bound parallelism in Python.",
        "interview_tip": "Explicitly mention **what is shared** (code, data, heap, open files) vs **what is private** (stack, registers, program counter).",
        "revision": "Process = isolated memory, heavy switch, IPC | Thread = shared heap/files, private stack/PC/regs, fast switch, needs locks.",
        "follow_ups": ["Explain deadlocks and Coffman conditions", "What is a race condition and mutex?", "Explain CPU scheduling algorithms"],
        "practice_question": "Why is switching between two threads of the same process faster than switching between two different processes?",
    },
    {
        "id": "deadlock",
        "title": "Deadlocks in Operating Systems",
        "aliases": ["deadlock", "deadlocks", "coffman conditions", "bankers algorithm"],
        "definition": (
            "A **deadlock** occurs when two or more processes/threads are permanently blocked, each waiting for a resource "
            "currently held by another process in the same cycle."
        ),
        "core_concepts": [
            "**4 Necessary (Coffman) Conditions** — ALL must hold simultaneously: 1) **Mutual Exclusion**, 2) **Hold and Wait**, 3) **No Preemption**, 4) **Circular Wait**.",
            "**Prevention**: Break at least one condition (most practically, enforce a strict **global lock ordering** to break circular wait).",
            "**Avoidance**: Check safe states before allocating (e.g., Banker's Algorithm).",
            "**Detection & Recovery**: Detect cycles in the Resource Allocation Graph and abort/preempt a victim process.",
        ],
        "operations": [
            "**Lock ordering** — Acquire resources in ascending ID order.",
            "**Try-lock with timeout** — Back off and retry if a lock isn't acquired within a deadline.",
            "**Cycle detection** — Periodically check wait-for graphs.",
        ],
        "example": "Thread A locks `Account 1` and waits for `Account 2`. Thread B locks `Account 2` and waits for `Account 1`. Neither can ever proceed — classic circular wait.",
        "code": (
            "# Safe transfer using consistent lock ordering (breaks Circular Wait)\n"
            "def transfer(acc_a, acc_b, amount):\n"
            "    first, second = sorted([acc_a, acc_b], key=lambda a: a.id)\n"
            "    with first.lock:\n"
            "        with second.lock:\n"
            "            acc_a.balance -= amount\n"
            "            acc_b.balance += amount"
        ),
        "misconception": "Deadlock is different from **starvation** (a process waits indefinitely due to unfair scheduling) and **livelock** (processes keep changing state without making progress).",
        "interview_tip": "Name all 4 Coffman conditions accurately, then show how ordering locks breaks **Circular Wait** in real backend systems.",
        "revision": "Deadlock = 4 Coffman conditions (Mutual Exclusion, Hold & Wait, No Preemption, Circular Wait). Break any one to prevent.",
        "follow_ups": ["Difference between deadlock and starvation", "Difference between process and thread", "Explain mutex vs semaphore"],
        "practice_question": "Which Coffman condition is broken if every thread always acquires locks in ascending order of resource ID?",
    },
    {
        "id": "virtual_memory",
        "title": "Virtual Memory & Paging",
        "aliases": ["virtual memory", "paging", "page fault", "tlb", "thrashing", "page replacement"],
        "definition": (
            "**Virtual memory** gives every process the illusion of its own large, contiguous private address space, "
            "even if physical RAM is smaller or fragmented. **Paging** splits virtual memory into fixed-size **pages** "
            "and physical RAM into equal-size **frames**, mapped through a **page table**."
        ),
        "core_concepts": [
            "**TLB (Translation Lookaside Buffer)**: A tiny, ultra-fast CPU cache holding recent virtual→physical page translations.",
            "**Page fault**: Occurs when a program accesses a page not currently in RAM; the OS loads it from disk swap space.",
            "**Page replacement algorithms**: LRU (Least Recently Used), FIFO, Optimal (Belady's), Clock.",
            "**Thrashing**: Excessive page faulting when active working sets exceed RAM, causing CPU utilization to collapse.",
        ],
        "operations": [
            "Translate virtual address `(page#, offset)` → check TLB → fallback to page table → handle page fault if absent.",
            "Evict a victim frame (e.g., LRU) when physical memory is full.",
        ],
        "example": "A 4 KB page size means the lower 12 bits of an address are the offset inside the page, and the upper bits index the page table.",
        "code": (
            "# Simplified address translation\n"
            "PAGE_SIZE = 4096\n"
            "def translate(virtual_addr, page_table):\n"
            "    page_num = virtual_addr // PAGE_SIZE\n"
            "    offset = virtual_addr % PAGE_SIZE\n"
            "    if page_num not in page_table:\n"
            "        raise MemoryError(f'Page fault on page {page_num}')\n"
            "    frame = page_table[page_num]\n"
            "    return frame * PAGE_SIZE + offset"
        ),
        "misconception": "Virtual memory isn't 'free RAM' — hitting disk swap repeatedly causes orders-of-magnitude slowdowns (**thrashing**).",
        "interview_tip": "Trace a memory read through **CPU → TLB hit/miss → Page Table → RAM / Page Fault → Disk**.",
        "revision": "Pages (virtual) ↔ Frames (physical) via Page Table | Accelerated by TLB | Eviction: LRU, Clock, FIFO | Over-swapping = Thrashing.",
        "follow_ups": ["Explain Belady's anomaly in FIFO", "What is a process vs thread?", "What is an operating system?"],
        "practice_question": "If the page size is 4 KB, what is the page number and offset of virtual address 10,000?",
    },
    {
        "id": "binary_search",
        "title": "Binary Search",
        "aliases": ["binary search", "bisect"],
        "definition": (
            "**Binary Search** finds a target value inside a **sorted** array by repeatedly checking the middle element "
            "and discarding half of the remaining search space each step — running in **`O(log n)`** time and **`O(1)`** iterative space."
        ),
        "core_concepts": [
            "**Precondition**: Input must be **sorted** (or have a monotonic true/false predicate — 'binary search on answer').",
            "**Overflow-safe midpoint**: Use `mid = left + (right - left) // 2` in fixed-width integer languages (C++, Java).",
            "**Efficiency**: Searching 1,000,000 sorted elements takes at most **20 comparisons** (`log₂(10⁶) ≈ 20`).",
        ],
        "operations": [
            "Initialize `left = 0, right = n - 1`.",
            "While `left <= right`: compute `mid`, return if match, move `left = mid + 1` if too small, else `right = mid - 1`.",
        ],
        "example": "Target `23` in `[2, 5, 8, 12, 16, 23, 38, 56]`:\n- Step 1: `mid=3` (`12 < 23`) → search right half `[16, 23, 38, 56]`\n- Step 2: `mid=5` (`23 == 23`) → found at index `5`!",
        "code": (
            "def binary_search(nums, target):\n"
            "    left, right = 0, len(nums) - 1\n"
            "    while left <= right:\n"
            "        mid = left + (right - left) // 2\n"
            "        if nums[mid] == target:\n"
            "            return mid\n"
            "        if nums[mid] < target:\n"
            "            left = mid + 1\n"
            "        else:\n"
            "            right = mid - 1\n"
            "    return -1\n"
            "\n"
            "print(binary_search([2, 5, 8, 12, 16, 23, 38, 56], 23))  # 5"
        ),
        "misconception": "Off-by-one bugs (`left < right` vs `left <= right`, or setting `left = mid` causing infinite loops) are the #1 mistake.",
        "interview_tip": "Look for **monotonicity**, not just sorted arrays — problems like *'minimum capacity to ship packages'* use binary search on the answer range.",
        "revision": "Precondition: sorted/monotonic | Time: O(log n) | Space: O(1) iterative, O(log n) recursive | Safe mid = left + (right - left) // 2.",
        "follow_ups": ["Compare linear search vs binary search", "How to find first/last occurrence with duplicates?", "Explain Binary Search Trees"],
        "practice_question": "At most how many comparisons does binary search need on a sorted array of 1,024 elements?",
    },
    {
        "id": "bst",
        "title": "Binary Search Trees (BST)",
        "aliases": ["binary search tree", "bst", "binary tree", "avl tree", "tree traversal"],
        "definition": (
            "A **Binary Search Tree (BST)** is a binary tree where every node satisfies the ordering invariant: "
            "all keys in its **left subtree** are strictly smaller, and all keys in its **right subtree** are greater."
        ),
        "core_concepts": [
            "**In-order traversal** (`Left → Root → Right`) always visits keys in **sorted ascending order**.",
            "**Average vs Worst case**: `O(log n)` when balanced (AVL, Red-Black trees), degrades to `O(n)` if skewed (inserting already sorted keys).",
            "**Traversals**: Pre-order (Root-L-R), In-order (L-Root-R), Post-order (L-R-Root), Level-order (BFS).",
        ],
        "operations": [
            "**Search** — Compare key and move left/right (`O(h)` where `h` is height).",
            "**Insert** — Traverse down to the null spot preserving the invariant.",
            "**Delete** — Handle 3 cases: leaf node, 1 child (bypass), 2 children (replace with in-order successor/predecessor).",
        ],
        "example": "Inserting `[8, 3, 10, 1, 6]` puts `8` at root, `3` left (`1`, `6`), `10` right. In-order prints: `1, 3, 6, 8, 10`.",
        "code": (
            "class Node:\n"
            "    def __init__(self, val):\n"
            "        self.val = val\n"
            "        self.left = self.right = None\n"
            "\n"
            "def insert(root, val):\n"
            "    if not root:\n"
            "        return Node(val)\n"
            "    if val < root.val:\n"
            "        root.left = insert(root.left, val)\n"
            "    else:\n"
            "        root.right = insert(root.right, val)\n"
            "    return root\n"
            "\n"
            "def inorder(root):\n"
            "    return inorder(root.left) + [root.val] + inorder(root.right) if root else []"
        ),
        "misconception": "To validate a BST, only checking `node.left.val < node.val < node.right.val` is **wrong** — you must pass `(min_bound, max_bound)` down the recursion.",
        "interview_tip": "State time complexity in terms of height **`O(h)`**, then note `h = log n` balanced vs `h = n` skewed.",
        "revision": "Left < Root < Right | In-order = sorted | Ops: Search/Insert/Delete O(h) | Balanced: AVL, Red-Black.",
        "follow_ups": ["How does deleting a node with 2 children work?", "Difference between BFS and DFS", "Explain B+ Trees in databases"],
        "practice_question": "What happens to BST height if you insert `[1, 2, 3, 4, 5]` in sorted order without balancing?",
    },
    {
        "id": "dynamic_programming",
        "title": "Dynamic Programming (DP)",
        "aliases": ["dynamic programming", "dp", "memoization", "tabulation", "knapsack"],
        "definition": (
            "**Dynamic Programming (DP)** solves complex problems by breaking them into **overlapping subproblems** "
            "and caching each subproblem's result so it is computed only once. A problem qualifies for DP when it has: "
            "**1) Optimal Substructure** and **2) Overlapping Subproblems**."
        ),
        "core_concepts": [
            "**Top-Down (Memoization)**: Write natural recursion + store answers in a dict/array (`@lru_cache`).",
            "**Bottom-Up (Tabulation)**: Fill a DP table iteratively from base cases upward (no recursion stack overflow).",
            "**Space Optimization**: Often a 1D or 2D table can collapse to just a few variables (e.g., Fibonacci `O(1)` space).",
        ],
        "operations": [
            "1. Define the **state** (`dp[i]` means ...).",
            "2. Write the **recurrence transition**.",
            "3. Set **base cases**.",
            "4. Choose iteration order and extract the final answer.",
        ],
        "example": "Naive recursive Fibonacci `fib(40)` makes ~300 million calls (`O(2ⁿ)`). With DP memoization it takes only **40 steps (`O(n)`)**.",
        "code": (
            "# Climbing Stairs (Fibonacci DP): O(n) time, O(1) space\n"
            "def climb_stairs(n):\n"
            "    if n <= 2:\n"
            "        return n\n"
            "    prev2, prev1 = 1, 2\n"
            "    for _ in range(3, n + 1):\n"
            "        prev2, prev1 = prev1, prev2 + prev1\n"
            "    return prev1\n"
            "\n"
            "print(climb_stairs(5))  # 8 ways"
        ),
        "misconception": "DP is **not** magic guessing — always start with the brute-force recursive definition, identify repeated parameters, then cache them.",
        "interview_tip": "Walk the interviewer through: **Brute Force → Memoized Top-Down → Bottom-Up Table → Space Optimized**.",
        "revision": "DP = Optimal Substructure + Overlapping Subproblems | Memoization (recursive+cache) vs Tabulation (iterative table).",
        "follow_ups": ["Compare DP vs Greedy algorithms", "Explain 0/1 Knapsack", "Difference between recursion and DP"],
        "practice_question": "Why does Merge Sort use Divide & Conquer instead of Dynamic Programming?",
    },
    {
        "id": "graph_traversal",
        "title": "Graph Traversal (BFS & DFS)",
        "aliases": ["bfs", "dfs", "graph traversal", "breadth first search", "depth first search", "graph", "graphs"],
        "definition": (
            "A **graph** `G = (V, E)` models entities (**vertices**) and relationships (**edges**). "
            "**BFS** explores neighbors level-by-level using a **Queue**, while **DFS** explores as deeply as possible "
            "along each branch using a **Stack / Recursion**."
        ),
        "core_concepts": [
            "**Time complexity**: `O(V + E)` using an adjacency list (both BFS & DFS).",
            "**BFS** guarantees the **shortest path** (fewest edges) in an **unweighted** graph.",
            "**DFS** excels at **cycle detection, topological sorting, connected components, and backtracking**.",
            "**Always track a `visited` set** to avoid infinite loops on cyclic graphs.",
        ],
        "operations": [
            "**Add vertex / edge** — Maintain adjacency list `graph[u].append(v)`.",
            "**Traverse** — BFS (Queue) or DFS (Stack/Recursion).",
            "**Shortest path** — BFS (unweighted), Dijkstra (non-negative weights), Bellman-Ford (negative weights).",
        ],
        "example": "Finding the fewest hops between two LinkedIn users uses **BFS**. Detecting circular dependencies in a package manager uses **DFS**.",
        "code": (
            "from collections import deque\n"
            "\n"
            "def bfs(graph, start):\n"
            "    visited = {start}\n"
            "    q = deque([start])\n"
            "    order = []\n"
            "    while q:\n"
            "        node = q.popleft()\n"
            "        order.append(node)\n"
            "        for nxt in graph.get(node, []):\n"
            "            if nxt not in visited:\n"
            "                visited.add(nxt)\n"
            "                q.append(nxt)\n"
            "    return order"
        ),
        "misconception": "Marking nodes `visited` when *popping* from the BFS queue instead of when *enqueueing* causes duplicate entries and wasted memory.",
        "interview_tip": "Use **BFS** for shortest path in unweighted graphs; switch to **Dijkstra** (`heapq`) when edges carry non-negative weights.",
        "revision": "BFS = Queue, level-order, unweighted shortest path | DFS = Stack/recursion, cycles, topo-sort | Both O(V + E).",
        "follow_ups": ["When should I use Dijkstra instead of BFS?", "How to detect a cycle in a directed graph?", "What is topological sort?"],
        "practice_question": "Which traversal guarantees the shortest path in an unweighted maze, and what auxiliary data structure does it use?",
    },
    {
        "id": "arrays_linked_lists",
        "title": "Arrays vs Linked Lists & Stacks/Queues",
        "aliases": ["array", "arrays", "linked list", "linked lists", "stack", "queue", "stacks", "queues"],
        "definition": (
            "**Arrays** store elements in **contiguous** memory enabling `O(1)` random index access. "
            "**Linked Lists** store elements in separate **nodes** linked by pointers, allowing `O(1)` insert/delete when you hold the node pointer."
        ),
        "core_concepts": [
            "**Array**: `O(1)` access, cache-friendly, `O(n)` insert/delete in the middle (due to shifting).",
            "**Linked List**: `O(n)` access by index, extra pointer memory per node, `O(1)` head insert/delete.",
            "**Stack (LIFO)**: `push`, `pop`, `peek` in `O(1)` — used in recursion call stacks, undo, bracket matching.",
            "**Queue (FIFO)**: `enqueue`, `dequeue` in `O(1)` — used in BFS, task queues, scheduling.",
        ],
        "operations": [
            "Access by index, search, insert (head/tail/middle), delete, reverse, cycle detection (Floyd's slow/fast pointers).",
        ],
        "example": "A playlist where you frequently jump to song #42 fits an **Array**. An LRU cache combines a **Doubly Linked List** + **Hash Map** for `O(1)` get/put.",
        "code": (
            "# Detect a cycle in a linked list — O(n) time, O(1) space\n"
            "def has_cycle(head):\n"
            "    slow = fast = head\n"
            "    while fast and fast.next:\n"
            "        slow = slow.next\n"
            "        fast = fast.next.next\n"
            "        if slow is fast:\n"
            "            return True\n"
            "    return False"
        ),
        "misconception": "Linked list insertion is only `O(1)` if you already have the pointer to the position; finding index `k` first still costs `O(n)`.",
        "interview_tip": "Arrays usually beat linked lists in practice even for many traversals because of **CPU cache locality**.",
        "revision": "Array: contiguous, O(1) index, cache-friendly | Linked List: pointer nodes, O(1) head insert | Stack: LIFO | Queue: FIFO.",
        "follow_ups": ["Explain Floyd's cycle detection", "How does an LRU cache work?", "What are hash tables?"],
        "practice_question": "Why are arrays generally faster to iterate over than linked lists of the same size?",
    },
    {
        "id": "big_o",
        "title": "Time & Space Complexity (Big-O)",
        "aliases": ["big o", "big-o", "time complexity", "space complexity", "asymptotic", "complexity analysis"],
        "definition": (
            "**Big-O notation** describes the upper-bound growth rate of an algorithm's **runtime** or **memory** "
            "as input size `n` grows large — ignoring constants and lower-order terms."
        ),
        "core_concepts": [
            "**Ordering (fastest → slowest)**: `O(1) < O(log n) < O(n) < O(n log n) < O(n²) < O(2ⁿ) < O(n!)`.",
            "`O(1)`: Hash lookup, array index. `O(log n)`: Binary search. `O(n)`: Single loop. `O(n log n)`: Merge/Tim sort. `O(n²)`: Nested loops.",
            "**Space complexity** counts *auxiliary* extra memory allocated (including recursion call-stack depth).",
        ],
        "operations": [
            "Drop constant multipliers (`O(2n) → O(n)`), keep the dominant term (`O(n² + n) → O(n²)`), multiply nested loops, add sequential loops.",
        ],
        "example": "Two sequential loops over `n` take `O(n + n) = O(n)`. Two nested loops over `n` take `O(n × n) = O(n²)`.",
        "code": (
            "# O(n) vs O(n^2) duplicate check\n"
            "def has_dup_fast(nums):     # O(n) time, O(n) space\n"
            "    return len(nums) != len(set(nums))\n"
            "\n"
            "def has_dup_slow(nums):     # O(n^2) time, O(1) space\n"
            "    for i in range(len(nums)):\n"
            "        for j in range(i + 1, len(nums)):\n"
            "            if nums[i] == nums[j]:\n"
            "                return True\n"
            "    return False"
        ),
        "misconception": "A recursive function with no explicit lists still uses **`O(depth)` stack space**.",
        "interview_tip": "Always distinguish **input space** from **auxiliary space**, and state worst-case vs average-case (e.g., hash map lookup).",
        "revision": "O(1) < O(log n) < O(n) < O(n log n) < O(n²) < O(2ⁿ) | Drop constants & lower terms | Count call stack in space.",
        "follow_ups": ["Explain time vs space tradeoff", "What is amortized O(1)?", "Compare Merge Sort vs Quick Sort"],
        "practice_question": "What is the time complexity of a loop where `i` starts at `1` and doubles (`i *= 2`) until `i >= n`?",
    },
    {
        "id": "dbms_normalization",
        "title": "DBMS & Normalization (1NF–BCNF)",
        "aliases": ["dbms", "normalization", "1nf", "2nf", "3nf", "bcnf", "database management", "normal forms"],
        "definition": (
            "A **DBMS (Database Management System)** stores, queries, secures, and manages structured data reliably. "
            "**Normalization** organizes tables to minimize **data redundancy** and prevent **insert, update, and delete anomalies**."
        ),
        "core_concepts": [
            "**1NF**: Every column holds **atomic** (indivisible) values; no repeating groups/lists inside a cell.",
            "**2NF**: 1NF + no **partial dependency** (every non-key column depends on the *entire* composite primary key).",
            "**3NF**: 2NF + no **transitive dependency** (non-key columns depend only on the key, not on another non-key column).",
            "**BCNF**: Every functional dependency `X → Y` has `X` as a **superkey**.",
        ],
        "operations": [
            "**DDL** (`CREATE`, `ALTER`, `DROP`), **DML** (`SELECT`, `INSERT`, `UPDATE`, `DELETE`), **DCL** (`GRANT`, `REVOKE`), **TCL** (`COMMIT`, `ROLLBACK`).",
        ],
        "example": "Storing `(student_id, course_id, dept_name, dept_head)` violates 3NF because `dept_head` depends on `dept_name`, not directly on the student-course key. Split into a `departments` table.",
        "code": (
            "-- Normalized 3NF schema\n"
            "CREATE TABLE departments (\n"
            "  dept_id INT PRIMARY KEY,\n"
            "  dept_name TEXT NOT NULL,\n"
            "  dept_head TEXT\n"
            ");\n"
            "CREATE TABLE students (\n"
            "  student_id INT PRIMARY KEY,\n"
            "  name TEXT NOT NULL,\n"
            "  dept_id INT REFERENCES departments(dept_id)\n"
            ");"
        ),
        "misconception": "Over-normalizing read-heavy analytics schemas can hurt performance due to excessive JOINs — data warehouses intentionally **denormalize**.",
        "interview_tip": "Memorize the crisp mantra for 3NF: *'Every non-key attribute depends on **the key**, **the whole key**, and **nothing but the key**.'*",
        "revision": "1NF atomic | 2NF no partial dep | 3NF no transitive dep | BCNF LHS is superkey | Ops: DDL, DML, DCL, TCL.",
        "follow_ups": ["Explain ACID properties", "How do SQL JOINs work?", "Why do databases use B+ Tree indexes?"],
        "practice_question": "Which normal form eliminates transitive dependencies like `student_id → dept_id → dept_head`?",
    },
    {
        "id": "sql_joins_indexing",
        "title": "SQL Joins, Indexing & B+ Trees",
        "aliases": ["sql", "sql join", "joins", "inner join", "left join", "index", "indexing", "b+ tree", "btree"],
        "definition": (
            "**SQL JOINs** combine rows from two or more tables using a related key column. "
            "**Database Indexes** (usually **B+ Trees**) are sorted auxiliary structures that turn full table scans (`O(n)`) "
            "into logarithmic lookups (`O(log n)`)."
        ),
        "core_concepts": [
            "**INNER JOIN**: Only matching rows from both tables.",
            "**LEFT JOIN**: All rows from the left table + matching right rows (`NULL` when no match).",
            "**WHERE vs HAVING**: `WHERE` filters *individual rows* before `GROUP BY`; `HAVING` filters *aggregated groups* after `GROUP BY`.",
            "**B+ Tree advantage**: All data/pointers sit in sorted **linked leaf nodes**, making range queries (`BETWEEN`, `>`, `ORDER BY`) extremely fast.",
        ],
        "operations": [
            "`SELECT`, `JOIN`, `WHERE`, `GROUP BY`, `HAVING`, `ORDER BY`, `LIMIT`, window functions (`ROW_NUMBER()`, `RANK()`, `DENSE_RANK()`).",
        ],
        "example": "Logical SQL execution order: `FROM → JOIN → WHERE → GROUP BY → HAVING → SELECT → DISTINCT → ORDER BY → LIMIT`.",
        "code": (
            "SELECT s.name, COUNT(e.course_id) AS courses\n"
            "FROM students s\n"
            "LEFT JOIN enrollments e ON e.student_id = s.id\n"
            "WHERE s.gpa >= 3.0\n"
            "GROUP BY s.id, s.name\n"
            "HAVING COUNT(e.course_id) >= 1\n"
            "ORDER BY courses DESC;"
        ),
        "misconception": "Adding indexes on **every** column slows down `INSERT`, `UPDATE`, and `DELETE` because every index must also be updated on writes.",
        "interview_tip": "Always explain **why B+ Trees beat Hash Indexes**: Hash indexes only support equality (`=`), whereas B+ Trees also support range scans and sorting.",
        "revision": "INNER = matches | LEFT = all left + NULLs | WHERE before GROUP BY, HAVING after | B+ Tree = sorted linked leaves, O(log n).",
        "follow_ups": ["Explain ACID transactions and MVCC", "Difference between RANK and DENSE_RANK", "Explain DBMS normalization"],
        "practice_question": "Why does PostgreSQL use B+ Trees instead of Hash Indexes for `WHERE price BETWEEN 10 AND 50`?",
    },
    {
        "id": "acid_mvcc",
        "title": "ACID Transactions & MVCC",
        "aliases": ["acid", "transaction", "transactions", "mvcc", "isolation level", "dirty read", "concurrency control"],
        "definition": (
            "A **database transaction** groups one or more operations into a single logical unit of work that satisfies **ACID**: "
            "**Atomicity** (all or nothing), **Consistency** (preserves rules/constraints), **Isolation** (concurrent txns don't corrupt each other), "
            "and **Durability** (committed data survives crashes via write-ahead logs)."
        ),
        "core_concepts": [
            "**Isolation anomalies**: Dirty read (uncommitted data), Non-repeatable read (row changed), Phantom read (new rows matched).",
            "**Isolation levels** (weakest → strongest): `READ UNCOMMITTED`, `READ COMMITTED`, `REPEATABLE READ`, `SERIALIZABLE`.",
            "**MVCC** (PostgreSQL/MySQL InnoDB): Stores multiple row versions so **readers never block writers and writers never block readers**.",
        ],
        "operations": ["`BEGIN`, `COMMIT`, `ROLLBACK`, `SAVEPOINT`."],
        "example": "In a bank transfer (debit A, credit B), **Atomicity** guarantees that if power fails after debiting A, the debit is rolled back so money never disappears.",
        "code": (
            "BEGIN;\n"
            "UPDATE accounts SET balance = balance - 100 WHERE id = 1;\n"
            "UPDATE accounts SET balance = balance + 100 WHERE id = 2;\n"
            "COMMIT; -- Or ROLLBACK on any error"
        ),
        "misconception": "Higher isolation (`SERIALIZABLE`) prevents all anomalies, but increases contention/retries and lowers throughput.",
        "interview_tip": "Use the bank transfer example for ACID, then contrast **locking** vs **MVCC snapshot isolation**.",
        "revision": "Atomicity = all/none | Consistency = invariants | Isolation = concurrency | Durability = WAL survives crash | MVCC = readers don't block writers.",
        "follow_ups": ["Explain SQL JOINs and indexing", "What are deadlocks?", "Explain DBMS normalization"],
        "practice_question": "Which ACID property ensures a committed transaction is still present after a sudden server crash?",
    },
    {
        "id": "tcp_networking",
        "title": "Computer Networks: TCP, UDP & 3-Way Handshake",
        "aliases": ["tcp", "udp", "handshake", "3-way handshake", "computer network", "computer networks", "networking", "http", "https", "tls", "dns"],
        "definition": (
            "**TCP** is a connection-oriented, reliable, ordered transport protocol (with error checking, retransmission, and congestion control). "
            "**UDP** is connectionless and lightweight — no guaranteed delivery or order, but minimal latency. "
            "**HTTP/HTTPS** runs on top (HTTPS adds **TLS encryption**)."
        ),
        "core_concepts": [
            "**TCP 3-Way Handshake**: `SYN` (client → server) → `SYN-ACK` (server → client) → `ACK` (client → server).",
            "**4-Way Teardown**: `FIN`/`ACK` independently in each direction because TCP is full-duplex.",
            "**HTTP/1.1 → HTTP/2 → HTTP/3**: HTTP/2 adds multiplexing over TCP; HTTP/3 runs over **QUIC (UDP)** to eliminate TCP head-of-line blocking.",
            "**DNS**: Resolves domain names (e.g., `example.com`) to IP addresses.",
        ],
        "operations": ["DNS lookup → TCP/QUIC handshake → TLS 1.3 key exchange → HTTP request/response → Keep-alive or teardown."],
        "example": "Use **TCP** for web pages, APIs, banking, and file transfers. Use **UDP** for live video calls, online gaming, and DNS queries.",
        "code": (
            "# TCP 3-Way Handshake flow:\n"
            "# Client                          Server\n"
            "#   |---- SYN (seq=x) ------------->|\n"
            "#   |<--- SYN-ACK (seq=y, ack=x+1) -|\n"
            "#   |---- ACK (ack=y+1) ----------->|\n"
            "#   [ Connection ESTABLISHED ]"
        ),
        "misconception": "HTTP status `401 Unauthorized` actually means *unauthenticated* (no valid credentials), whereas `403 Forbidden` means authenticated but *insufficient permissions*.",
        "interview_tip": "Be ready to answer *'What happens when you type a URL into a browser?'* end-to-end: DNS → TCP → TLS → HTTP → Browser parse/render.",
        "revision": "TCP: reliable, ordered, SYN/SYN-ACK/ACK | UDP: fast, best-effort (gaming/video/DNS) | HTTPS = HTTP + TLS | HTTP/3 = QUIC/UDP.",
        "follow_ups": ["What happens when you type a URL in the browser?", "Compare HTTP/1.1, HTTP/2, and HTTP/3", "Difference between 401 and 403"],
        "practice_question": "Why does live video streaming usually prefer UDP over TCP?",
    },
    {
        "id": "oop",
        "title": "Object-Oriented Programming (OOP) & SOLID",
        "aliases": ["oop", "oops", "polymorphism", "inheritance", "encapsulation", "abstraction", "solid", "object oriented"],
        "definition": (
            "**Object-Oriented Programming (OOP)** models software around **objects** combining data (state) and behavior (methods), "
            "built on four pillars: **Encapsulation, Abstraction, Inheritance, and Polymorphism**."
        ),
        "core_concepts": [
            "**Encapsulation**: Bundling state with methods and hiding internal details behind private fields/getters.",
            "**Abstraction**: Exposing *what* an object does via clean interfaces while hiding *how* it works.",
            "**Inheritance**: Reusing/extending behavior (`is-a` relationship) — prefer **composition** (`has-a`) when flexibility matters.",
            "**Polymorphism**: Same interface behaving differently depending on the concrete object type (method overriding / dynamic dispatch).",
            "**SOLID**: Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion.",
        ],
        "operations": ["Instantiate objects, override methods, implement interfaces, inject dependencies."],
        "example": "A `PaymentProcessor` interface with `charge(amount)` implemented by `StripeProcessor` and `UpiProcessor` lets checkout code work with any provider cleanly (**Polymorphism + Dependency Inversion**).",
        "code": (
            "class PaymentMethod:\n"
            "    def pay(self, amount):\n"
            "        raise NotImplementedError\n"
            "\n"
            "class CardPayment(PaymentMethod):\n"
            "    def pay(self, amount):\n"
            "        return f'Charged ${amount} via Card'\n"
            "\n"
            "class UpiPayment(PaymentMethod):\n"
            "    def pay(self, amount):\n"
            "        return f'Paid ${amount} via UPI'\n"
            "\n"
            "for method in [CardPayment(), UpiPayment()]:\n"
            "    print(method.pay(50))"
        ),
        "misconception": "Deep inheritance hierarchies create tight coupling ('fragile base class'). Prefer **composition over inheritance** in production codebases.",
        "interview_tip": "Don't just list OOP definitions — tie **Liskov Substitution** and **Dependency Inversion** to real testable interfaces.",
        "revision": "Pillars: Encapsulation, Abstraction, Inheritance, Polymorphism | Prefer composition over inheritance | SOLID principles.",
        "follow_ups": ["Composition vs inheritance", "Abstract class vs interface", "Explain the SOLID principles"],
        "practice_question": "What is the difference between method overloading (compile-time) and method overriding (runtime polymorphism)?",
    },
    {
        "id": "machine_learning",
        "title": "Machine Learning, Neural Networks & Transformers",
        "aliases": ["machine learning", "ml", "neural network", "neural networks", "backpropagation", "gradient descent", "transformer", "transformers", "llm", "deep learning"],
        "definition": (
            "**Machine Learning (ML)** trains models to learn patterns from data instead of hardcoding explicit rules. "
            "Categories include **Supervised Learning** (labeled data), **Unsupervised Learning** (clustering/dimensionality reduction), "
            "and **Reinforcement Learning** (reward-based control)."
        ),
        "core_concepts": [
            "**Gradient Descent**: Iteratively updates weights opposite the loss gradient: `w ← w - lr * ∂L/∂w`.",
            "**Backpropagation**: Uses the calculus **chain rule** to compute loss gradients for every weight in a neural network.",
            "**Overfitting vs Underfitting**: Overfitting memorizes noise (high variance); solve with regularization, dropout, more data, or simpler models.",
            "**Transformers / Attention**: Self-attention lets every token attend to every other token in parallel (`softmax(QKᵀ/√d)V`), powering modern LLMs.",
        ],
        "operations": ["Collect/clean data → Split train/val/test → Forward pass → Loss → Backprop/Update → Evaluate (Accuracy, Precision/Recall, F1, RMSE)."],
        "example": "Predicting house prices from square footage is **regression**; flagging spam emails is **classification**; grouping customers by behavior is **clustering**.",
        "code": (
            "# One step of gradient descent on y = w * x\n"
            "x, y_true = 2.0, 10.0\n"
            "w, lr = 1.0, 0.05\n"
            "for step in range(5):\n"
            "    y_pred = w * x\n"
            "    loss = (y_pred - y_true) ** 2\n"
            "    grad = 2 * (y_pred - y_true) * x\n"
            "    w -= lr * grad\n"
            "    print(f'step {step}: w={w:.3f}, loss={loss:.3f}')"
        ),
        "misconception": "High **accuracy** can be completely misleading on imbalanced datasets (e.g., 99% non-fraud). Always check **Precision, Recall, and F1-score**.",
        "interview_tip": "Explain the **bias-variance tradeoff** and why you must never touch the **test set** during hyperparameter tuning.",
        "revision": "Supervised/Unsupervised/RL | w ← w - lr·∇L | Backprop = chain rule | Attention = softmax(QKᵀ/√d)V | Watch overfitting & data leakage.",
        "follow_ups": ["Explain bias-variance tradeoff", "Precision vs Recall vs F1", "How does RAG reduce hallucinations?"],
        "practice_question": "If a fraud detector catches 99% accuracy on data with 1% fraud by always predicting 'not fraud', what is its Recall?",
    },
    {
        "id": "rag",
        "title": "Retrieval-Augmented Generation (RAG)",
        "aliases": ["rag", "retrieval augmented", "embeddings", "vector database", "semantic search"],
        "definition": (
            "**Retrieval-Augmented Generation (RAG)** grounds an LLM's answers in external documents by: "
            "1) **Chunking** documents, 2) Converting chunks into dense **vector embeddings**, "
            "3) Retrieving top-matching chunks via **cosine similarity**, and 4) Injecting them into the prompt with citations."
        ),
        "core_concepts": [
            "**Why RAG?**: Reduces hallucinations, enables private/up-to-date knowledge without retraining, and provides verifiable source citations.",
            "**Chunking**: Balance chunk size & overlap so context isn't cut mid-sentence.",
            "**Hybrid retrieval**: Combine dense vector similarity with lexical/BM25 keyword matching for higher accuracy.",
        ],
        "operations": ["Ingest → Parse (per page) → Chunk → Embed → Store in vector index → Query embed → Retrieve top-k → Generate with citations."],
        "example": "LearnMate AI's Knowledge Library parses your uploaded PDF/DOCX/PPTX per page, embeds chunks, and returns exact page references when you ask questions.",
        "code": (
            "import numpy as np\n"
            "\n"
            "def cosine_sim(a, b):\n"
            "    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))\n"
            "\n"
            "print(round(cosine_sim([1, 2, 0], [2, 4, 0]), 3))  # 1.0 (identical direction)"
        ),
        "misconception": "RAG doesn't guarantee zero errors — bad chunking or irrelevant top-k retrieval produces wrong answers (**garbage in, garbage out**).",
        "interview_tip": "Contrast **RAG** (dynamic external knowledge + citations) with **fine-tuning** (teaching style, format, or domain behavior).",
        "revision": "RAG = Chunk + Embed + Retrieve (cosine/hybrid) + Grounded Generate | Reduces hallucinations & adds citations.",
        "follow_ups": ["RAG vs fine-tuning", "How does cosine similarity work?", "Explain Transformer attention"],
        "practice_question": "When would you choose RAG over fine-tuning a language model?",
    },
    {
        "id": "linear_search",
        "title": "Linear Search",
        "aliases": ["linear search", "sequential search", "simple search"],
        "definition": (
            "**Linear Search** (sequential search) checks every element in a list one by one from the start "
            "until it finds the target value or reaches the end. Unlike Binary Search, it works on **unsorted** data."
        ),
        "core_concepts": [
            "**Time Complexity**: Best `O(1)` (target at index 0), Average `O(n)`, Worst `O(n)` (target at end or missing).",
            "**Space Complexity**: `O(1)` auxiliary space — no extra data structures needed.",
            "**No sorting required**: Works on unsorted arrays, linked lists, and streaming data.",
            "**Comparison with Binary Search**: Linear is `O(n)` on any list; Binary is `O(log n)` but requires a sorted array.",
        ],
        "operations": [
            "Start at index `i = 0`.",
            "Compare `arr[i]` with `target`.",
            "If equal, return `i` immediately.",
            "Otherwise increment `i` and repeat until `i == len(arr)`; return `-1` if not found.",
        ],
        "example": (
            "Search for `7` in `[4, 2, 9, 7, 1]`:\n"
            "- Index `0`: `4 != 7`\n"
            "- Index `1`: `2 != 7`\n"
            "- Index `2`: `9 != 7`\n"
            "- Index `3`: `7 == 7` → Found at index **`3`** in 4 comparisons."
        ),
        "code": (
            "def linear_search(arr, target):\n"
            "    for i, val in enumerate(arr):\n"
            "        if val == target:\n"
            "            return i\n"
            "    return -1\n"
            "\n"
            "print(linear_search([4, 2, 9, 7, 1], 7))  # Output: 3"
        ),
        "misconception": "Linear search is **not** always worse than binary search: for tiny arrays or a single lookup on unsorted data, sorting first (`O(n log n)`) just to run binary search is actually slower than one `O(n)` linear pass.",
        "interview_tip": "State all three complexities (**Best `O(1)`, Avg `O(n)`, Worst `O(n)`**, **Space `O(1)`**) and mention when it beats binary search (unsorted single lookup).",
        "revision": "Works on unsorted data | Best O(1), Avg/Worst O(n), Space O(1) | Compare sequentially until match or -1.",
        "follow_ups": ["Difference between linear search and binary search", "What is Binary Search?", "Explain sorting algorithms"],
        "practice_question": "Why is sorting an unsorted list just to perform one binary search slower than a single linear search?",
    },
    {
        "id": "sorting_algorithms",
        "title": "Sorting Algorithms",
        "aliases": ["sorting", "bubble sort", "selection sort", "insertion sort", "merge sort", "quick sort", "quicksort", "mergesort"],
        "definition": (
            "**Sorting algorithms** rearrange elements into a defined order (typically ascending/descending). "
            "Basic comparison sorts take `O(n²)`, while efficient divide-and-conquer sorts take **`O(n log n)`**."
        ),
        "core_concepts": [
            "**Bubble Sort**: Repeatedly swaps adjacent out-of-order elements — `O(n²)` worst, `O(n)` best if early-exit, stable.",
            "**Insertion Sort**: Builds a sorted prefix one element at a time — `O(n²)` worst, `O(n)` nearly sorted, great for small arrays.",
            "**Selection Sort**: Finds the minimum element each pass — always `O(n²)`, `O(1)` space, not stable.",
            "**Merge Sort**: Divide-and-conquer — guaranteed **`O(n log n)`** worst-case, **stable**, uses `O(n)` extra space.",
            "**Quick Sort**: Partition around a pivot — **`O(n log n)`** average, `O(n²)` bad pivot, in-place (`O(log n)` stack), not stable.",
        ],
        "operations": ["Compare elements, swap or shift, partition around pivot (Quick Sort), merge sorted halves (Merge Sort)."],
        "example": "Python's built-in `sort()` / `sorted()` uses **Timsort** — a hybrid of **Merge Sort + Insertion Sort** that is stable and `O(n)` on already-sorted data.",
        "code": (
            "def merge_sort(arr):\n"
            "    if len(arr) <= 1:\n"
            "        return arr\n"
            "    mid = len(arr) // 2\n"
            "    left = merge_sort(arr[:mid])\n"
            "    right = merge_sort(arr[mid:])\n"
            "    res, i, j = [], 0, 0\n"
            "    while i < len(left) and j < len(right):\n"
            "        if left[i] <= right[j]:\n"
            "            res.append(left[i]); i += 1\n"
            "        else:\n"
            "            res.append(right[j]); j += 1\n"
            "    return res + left[i:] + right[j:]\n"
            "\n"
            "print(merge_sort([5, 2, 9, 1, 5, 6]))"
        ),
        "misconception": "**Stability** matters: a stable sort preserves the relative order of equal keys (critical when sorting records by one field after another).",
        "interview_tip": "Compare **Merge Sort vs Quick Sort**: Merge = guaranteed `O(n log n)` + stable + `O(n)` memory; Quick = faster cache locality + in-place + `O(n²)` worst pivot.",
        "revision": "O(n²): Bubble, Selection, Insertion | O(n log n): Merge (stable, O(n) space), Quick (in-place, avg), Heap | Python = Timsort.",
        "follow_ups": ["Compare Merge Sort vs Quick Sort", "Explain Linear Search vs Binary Search", "What is Big-O notation?"],
        "practice_question": "Which sorting algorithm guarantees `O(n log n)` worst-case time and preserves equal-element order?",
    },
    {
        "id": "recursion",
        "title": "Recursion & Backtracking",
        "aliases": ["recursion", "recursive", "backtracking", "call stack", "base case"],
        "definition": (
            "**Recursion** is a technique where a function solves a problem by calling itself on a **smaller subproblem** "
            "until it hits a **base case** that stops further calls."
        ),
        "core_concepts": [
            "**Base case**: Mandatory stopping condition — without it, recursion causes a `StackOverflow` / `RecursionError`.",
            "**Recursive case**: Moves strictly closer to the base case on every call.",
            "**Call stack space**: Every active call occupies a stack frame, so depth `d` uses **`O(d)` auxiliary space**.",
            "**Backtracking**: Try a choice → recurse → **undo** the choice (used in N-Queens, Sudoku, subsets, permutations).",
        ],
        "operations": ["Check base case → branch/recurse on smaller input → combine or backtrack."],
        "example": "Factorial: `5! = 5 × 4! = 5 × 4 × 3 × 2 × 1 = 120` (base case: `0! = 1`).",
        "code": (
            "def factorial(n):\n"
            "    if n <= 1:            # Base case\n"
            "        return 1\n"
            "    return n * factorial(n - 1)  # Recursive step\n"
            "\n"
            "print(factorial(5))  # 120"
        ),
        "misconception": "Recursion isn't automatically faster or cleaner than loops — overlapping recursive calls without memoization blow up exponentially (`O(2ⁿ)`).",
        "interview_tip": "Draw the **recursion tree** to find both time complexity (number of nodes) and space complexity (max tree height).",
        "revision": "Base case + Recursive step | Call stack = O(depth) space | Add caching → DP | Try/recurse/undo → Backtracking.",
        "follow_ups": ["Difference between recursion and dynamic programming", "Explain DFS on graphs", "Explain Big-O space complexity"],
        "practice_question": "What happens if a recursive function is missing its base case?",
    },
    {
        "id": "hash_tables",
        "title": "Hash Tables & Hashing",
        "aliases": ["hash table", "hash map", "hashmap", "hashing", "hash function", "collision", "dictionary"],
        "definition": (
            "A **Hash Table** stores key-value pairs by running each key through a **hash function** "
            "to compute an array bucket index — giving **`O(1)` average** insert, search, and delete."
        ),
        "core_concepts": [
            "**Collision**: Two distinct keys map to the same bucket index.",
            "**Collision resolution**: **Separate chaining** (linked list/bucket list at each slot) or **Open addressing** (linear/quadratic probing, double hashing).",
            "**Load factor (`α = n / capacity`)**: When `α` grows too high (e.g., > 0.75), the table **resizes & rehashes** to keep operations `O(1)` amortized.",
        ],
        "operations": ["`hash(key) % capacity` → handle collision → insert/lookup/delete."],
        "example": "Solving **Two Sum** drops from `O(n²)` (nested loops) to `O(n)` by storing seen numbers in a hash map.",
        "code": (
            "def two_sum(nums, target):\n"
            "    seen = {}\n"
            "    for i, x in enumerate(nums):\n"
            "        if target - x in seen:\n"
            "            return [seen[target - x], i]\n"
            "        seen[x] = i\n"
            "    return []\n"
            "\n"
            "print(two_sum([2, 7, 11, 15], 9))  # [0, 1]"
        ),
        "misconception": "Hash map lookup is `O(1)` **on average**, NOT guaranteed worst-case — extreme collisions degrade lookup to `O(n)`.",
        "interview_tip": "Always pair hash maps with **load factor, resizing, and collision handling** when explaining internals.",
        "revision": "hash(key)%N | Avg O(1), worst O(n) | Collisions: chaining vs open addressing | Resize when load factor > ~0.75.",
        "follow_ups": ["Explain Two Sum using a hash map", "Compare hash index vs B+ Tree index", "What is Data Structures?"],
        "practice_question": "Why does a hash table need to resize and rehash as more keys are inserted?",
    },
    {
        "id": "rest_api",
        "title": "REST APIs & HTTP Methods",
        "aliases": ["rest api", "rest", "api", "http methods", "get post put delete", "status codes", "graphql"],
        "definition": (
            "A **REST API** exposes application resources over HTTP using **standard verbs** (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`), "
            "**stateless requests**, structured JSON payloads, and meaningful **HTTP status codes**."
        ),
        "core_concepts": [
            "**Verbs**: `GET` (read, idempotent), `POST` (create), `PUT` (full replace, idempotent), `PATCH` (partial update), `DELETE` (remove).",
            "**Status codes**: `200 OK`, `201 Created`, `400 Bad Request`, `401 Unauthorized` (unauthenticated), `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`, `500 Server Error`.",
            "**Statelessness**: Every request carries its own auth (e.g., JWT) so any backend replica can serve it.",
        ],
        "operations": ["Client HTTP request → auth/rate-limit middleware → route handler → DB/service → JSON response."],
        "example": "LearnMate AI uses `POST /api/v1/auth/login`, `GET /api/v1/dashboard/overview`, `POST /api/v1/documents/upload`, and `DELETE /api/v1/flashcards/{id}`.",
        "code": (
            "import httpx\n"
            "res = httpx.get('http://127.0.0.1:8000/health')\n"
            "print(res.status_code, res.json())"
        ),
        "misconception": "`401` means *you are not logged in*; `403` means *you are logged in but lack permission*.",
        "interview_tip": "Explain **idempotency** (`PUT`/`DELETE` produce the same state if retried; `POST` might create duplicates without an idempotency key).",
        "revision": "GET/POST/PUT/PATCH/DELETE | Stateless + JSON | 2xx OK, 401 unauth, 403 forbidden, 404 missing, 429 rate-limit, 5xx server.",
        "follow_ups": ["Difference between PUT and PATCH", "Difference between 401 and 403", "Explain TCP/HTTP/HTTPS"],
        "practice_question": "Why should retrying a payment `POST` request include an idempotency key?",
    },
    {
        "id": "calculus_math",
        "title": "Calculus: Derivatives & Integrals",
        "aliases": ["derivative", "derivatives", "integral", "integrals", "calculus", "chain rule", "power rule"],
        "definition": (
            "**Calculus** analyzes continuous change (**derivatives** = instantaneous rate of change / slope of tangent line) "
            "and accumulation (**integrals** = signed area under a curve)."
        ),
        "core_concepts": [
            "**Power Rule**: `d/dx [xⁿ] = n·xⁿ⁻¹`.",
            "**Product Rule**: `(u·v)' = u'v + uv'`.",
            "**Chain Rule**: `d/dx [f(g(x))] = f'(g(x))·g'(x)` (the backbone of neural network backpropagation).",
            "**Fundamental Theorem**: `∫ₐᵇ f(x)dx = F(b) - F(a)` where `F'(x) = f(x)`.",
        ],
        "operations": ["Differentiate, find critical points (`f'(x) = 0`), optimize minima/maxima, integrate definite/indefinite curves."],
        "example": "For `f(x) = 3x² + 5x - 2`, the derivative is `f'(x) = 6x + 5`. At `x = 1`, the slope is `11`.",
        "code": (
            "# Numerical derivative approximation\n"
            "def deriv(f, x, h=1e-6):\n"
            "    return (f(x + h) - f(x - h)) / (2 * h)\n"
            "\n"
            "print(round(deriv(lambda x: 3*x**2 + 5*x - 2, 1.0), 4))  # 11.0"
        ),
        "misconception": "`f'(x) = 0` doesn't guarantee a minimum or maximum — it could be a **saddle/inflection point** (check `f''(x)`).",
        "interview_tip": "Connect **partial derivatives / gradients** directly to optimization and Gradient Descent in ML.",
        "revision": "Derivative = slope/rate | Integral = area | Power: n·xⁿ⁻¹ | Chain rule powers backprop.",
        "follow_ups": ["Explain gradient descent", "What is a partial derivative?", "Solve a quadratic equation"],
        "practice_question": "What is the derivative of `f(x) = 5x³ - 4x + 9`?",
    },
]

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def try_safe_math(prompt: str) -> Optional[Dict[str, Any]]:
    """Solves quadratic equations or evaluates safe pure-arithmetic expressions."""
    p = prompt.strip()

    # Quadratic pattern: ax^2 + bx + c = 0
    quad = re.search(
        r"([+-]?\s*\d*\.?\d*)\s*x\s*(?:\^2|\*\*2|²)\s*([+-]\s*\d*\.?\d*)\s*x\s*([+-]\s*\d+\.?\d*)\s*=\s*0",
        p.lower().replace("−", "-"),
    )
    if quad:
        def _coef(raw: str, default: float = 1.0) -> float:
            s = raw.replace(" ", "")
            if s in ("", "+"):
                return default
            if s == "-":
                return -default
            return float(s)

        a = _coef(quad.group(1), 1.0)
        b = _coef(quad.group(2), 1.0)
        c = _coef(quad.group(3), 0.0)
        if a != 0:
            disc = b * b - 4 * a * c
            r1 = (-b + cmath.sqrt(disc)) / (2 * a)
            r2 = (-b - cmath.sqrt(disc)) / (2 * a)
            fmt = lambda z: f"{z.real:.4g}" if abs(z.imag) < 1e-9 else f"{z.real:.4g} + {z.imag:.4g}i"
            root_type = "two distinct real roots" if disc > 0 else ("one repeated real root" if disc == 0 else "two complex conjugate roots")
            return {
                "content": (
                    f"### Quadratic Equation Solution\n\n"
                    f"Coefficients: `a = {a:g}`, `b = {b:g}`, `c = {c:g}`\n\n"
                    f"1. **Discriminant**: `D = b² - 4ac = ({b:g})² - 4({a:g})({c:g}) = {disc:g}` ({root_type})\n"
                    f"2. **Quadratic Formula**: `x = (-b ± √D) / (2a)`\n"
                    f"3. **Roots**: **`x₁ = {fmt(r1)}`**, **`x₂ = {fmt(r2)}`**"
                ),
                "code_snippet": f"# Check: a*x^2 + b*x + c\na, b, c = {a:g}, {b:g}, {c:g}\nd = b**2 - 4*a*c\nprint('D =', d)",
                "follow_ups": ["Explain the geometric meaning of the discriminant", "Try another quadratic equation", "Explain derivatives"],
                "practice_question": "What happens to the roots of a quadratic when `D < 0`?",
                "confidence_level": "verified_from_context",
            }

    # Pure arithmetic expression
    expr_candidate = re.sub(r"^(?:what is|calculate|compute|solve|evaluate)\s+", "", p.lower()).strip(" ?=")
    expr_candidate = expr_candidate.replace("^", "**").replace("×", "*").replace("÷", "/")
    if re.fullmatch(r"[\d\s+\-*/().%]+", expr_candidate) and any(ch in expr_candidate for ch in "+-*/%"):
        try:
            tree = ast.parse(expr_candidate, mode="eval")

            def _eval(node):
                if isinstance(node, ast.Expression):
                    return _eval(node.body)
                if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                    return node.value
                if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
                    return _SAFE_OPS[type(node.op)](_eval(node.operand))
                if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
                    right = _eval(node.right)
                    if isinstance(node.op, ast.Pow) and abs(right) > 100:
                        raise ValueError("Exponent too large")
                    return _SAFE_OPS[type(node.op)](_eval(node.left), right)
                raise ValueError("Unsupported syntax")

            val = _eval(tree)
            res_str = f"{val:g}" if isinstance(val, float) else str(val)
            return {
                "content": f"### Calculation\n\n`{expr_candidate.replace('**', '^')}` = **`{res_str}`**",
                "code_snippet": None,
                "follow_ups": ["Solve a quadratic equation", "Explain Big-O complexity", "Explain derivatives"],
                "practice_question": "Can you verify this result using mental estimation?",
                "confidence_level": "verified_from_context",
            }
        except Exception:
            return None
    return None


def _score_entry(entry: Dict[str, Any], text_lower: str) -> float:
    score = 0.0
    for alias in entry["aliases"]:
        if re.search(rf"\b{re.escape(alias)}\b", text_lower):
            score += 4.0 + len(alias.split()) * 1.5
        elif alias in text_lower and len(alias) >= 4:
            score += 1.5

    q_words = set(re.findall(r"[a-z0-9+#]{3,}", text_lower))
    body = (entry["title"] + " " + entry["definition"] + " " + " ".join(entry.get("operations", []))).lower()
    b_words = set(re.findall(r"[a-z0-9+#]{3,}", body))
    overlap = len(q_words & b_words)
    score += overlap * 0.4
    return score


def find_knowledge_entry(prompt: str, history: Optional[List[Dict[str, str]]] = None) -> Tuple[Optional[Dict[str, Any]], bool]:
    """Matches current prompt first; if it's a vague follow-up (e.g. 'what operations can be done'),
    anchors against the most recent topic in conversation history!
    Returns (entry, used_history_context).
    """
    p_lower = prompt.lower().strip()
    scored = sorted(((entry, _score_entry(entry, p_lower)) for entry in KNOWLEDGE_BASE), key=lambda x: x[1], reverse=True)
    if scored and scored[0][1] >= 4.0:
        return scored[0][0], False

    # Check if prompt is a follow-up referring to prior turn
    followup_cues = [
        "operation", "example", "code", "types", "advantage", "disadvantage",
        "deeper", "more", "simplify", "simple", "explain that", "explain it",
        "why", "how does it", "difference", "summary", "revise", "interview",
        "mistake", "pitfall", "application", "use case", "complexity", "quiz",
    ]
    if history and any(cue in p_lower for cue in followup_cues):
        recent_text = " ".join(
            m.get("content", "")[:240]
            for m in reversed(history[-6:])
        ).lower()
        h_scored = sorted(((entry, _score_entry(entry, recent_text)) for entry in KNOWLEDGE_BASE), key=lambda x: x[1], reverse=True)
        if h_scored and h_scored[0][1] >= 3.0:
            return h_scored[0][0], True

    if scored and scored[0][1] >= 2.2:
        return scored[0][0], False
    return None, False


def format_knowledge_answer(
    entry: Dict[str, Any],
    prompt: str,
    mode: str,
    used_history: bool = False,
) -> Dict[str, Any]:
    p_lower = prompt.lower()
    ctx_prefix = f"*(Continuing with **{entry['title']}** from our conversation)*\n\n" if used_history else ""

    # Detect targeted sub-question (operations / example / code / misconception / interview)
    asking_ops = any(k in p_lower for k in ["operation", "function", "what can", "tasks", "features", "roles", "responsibilit"])
    asking_code = any(k in p_lower for k in ["code", "implement", "python", "syntax", "snippet", "program"])
    asking_example = any(k in p_lower for k in ["example", "real world", "real-world", "use case", "where is"])
    asking_mistake = any(k in p_lower for k in ["mistake", "pitfall", "wrong", "error", "confus"])

    if asking_ops:
        ops_md = "\n".join(f"- {op}" for op in entry["operations"])
        content = f"{ctx_prefix}### Key Operations in {entry['title']}\n\n{ops_md}\n\n**Real-World Example**\n{entry['example']}"
        code = entry["code"]
    elif asking_code:
        content = f"{ctx_prefix}### {entry['title']} — Code Implementation\n\n{entry['definition']}\n\n**Watch out:** {entry['misconception']}"
        code = entry["code"]
    elif asking_example:
        content = f"{ctx_prefix}### {entry['title']} — Explanation & Example\n\n{entry['definition']}\n\n**Example**\n{entry['example']}\n\n**Operations involved**\n" + "\n".join(f"- {o}" for o in entry["operations"][:3])
        code = entry["code"]
    elif asking_mistake:
        content = f"{ctx_prefix}### Common Misconception — {entry['title']}\n\n{entry['misconception']}\n\n**Interview Tip:** {entry['interview_tip']}"
        code = None
    elif mode == "revision":
        content = (
            f"{ctx_prefix}### {entry['title']} — Revision Sheet\n\n"
            f"- **Summary**: {entry['revision']}\n"
            f"- **Key Pitfall**: {entry['misconception']}\n"
            f"- **Operations**: " + "; ".join(re.sub(r"\*\*|`", "", o.split("—")[0]).strip() for o in entry["operations"][:5])
        )
        code = None
    elif mode == "interview":
        content = (
            f"{ctx_prefix}### {entry['title']} — Interview Answer\n\n"
            f"{entry['definition']}\n\n"
            f"**High-signal tip:** {entry['interview_tip']}\n\n"
            f"**Common trap to avoid:** {entry['misconception']}"
        )
        code = entry["code"]
    elif mode == "socratic":
        content = (
            f"{ctx_prefix}### {entry['title']} — Guided Questions\n\n"
            f"Before I give the full answer, reason through these:\n"
            f"1. {entry['practice_question']}\n"
            f"2. Which operation in {entry['title']} do you think happens most frequently, and what cost would it have naively?\n"
            f"3. Hint: Think about *{entry['revision'].split('|')[0].strip()}*."
        )
        code = None
    elif mode == "practical":
        ops_md = "\n".join(f"- {o}" for o in entry["operations"][:4])
        content = (
            f"{ctx_prefix}### {entry['title']} — Practical Walkthrough\n\n"
            f"{entry['example']}\n\n**Operations you use in practice**\n{ops_md}"
        )
        code = entry["code"]
    elif mode == "advanced":
        concepts_md = "\n".join(f"- {c}" for c in entry["core_concepts"])
        ops_md = "\n".join(f"- {o}" for o in entry["operations"])
        content = (
            f"{ctx_prefix}### {entry['title']} — Deep Dive\n\n"
            f"{entry['definition']}\n\n"
            f"**Core Mechanics & Invariants**\n{concepts_md}\n\n"
            f"**Operations**\n{ops_md}\n\n"
            f"**Pitfalls & Edge Cases:** {entry['misconception']}\n\n"
            f"**Example:** {entry['example']}"
        )
        code = entry["code"]
    else:
        # Clear, genuinely helpful default Learn / Beginner / Intermediate answer
        concepts_md = "\n".join(f"- {c}" for c in entry["core_concepts"][:4])
        ops_md = "\n".join(f"- {o}" for o in entry["operations"][:5])
        content = (
            f"{ctx_prefix}### {entry['title']}\n\n"
            f"{entry['definition']}\n\n"
            f"**Core Concepts**\n{concepts_md}\n\n"
            f"**Main Operations**\n{ops_md}\n\n"
            f"**Example**\n{entry['example']}"
        )
        code = entry["code"]

    return {
        "content": content,
        "code_snippet": code,
        "follow_ups": entry["follow_ups"],
        "practice_question": entry["practice_question"],
        "confidence_level": "structured_curriculum",
    }
