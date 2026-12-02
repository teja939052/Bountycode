"""Hand-crafted lesson content for DSA.

Data structures and algorithms: arrays, linked lists, stacks, queues, hash tables,
trees, heaps, graphs, tries, sorting, searching, two pointers, sliding window,
prefix sums, union-find, segment trees, Fenwick trees. Lesson ID format: dsa-l{level:02d}-{lesson:02d}
"""

from typing import Any


def _lesson(
    lesson_id: str,
    theory: str,
    analogy: str,
    sections: list[dict[str, Any]],
    code_example: dict[str, Any] | None = None,
    common_mistakes: list[dict[str, Any]] | None = None,
    exercise: dict[str, Any] | None = None,
    quiz: dict[str, Any] | None = None,
    key_takeaways: list[str] | None = None,
    next_steps: str = "",
) -> tuple[str, dict[str, Any]]:
    content: dict[str, Any] = {
        "theory": theory,
        "analogy": analogy,
        "sections": sections,
    }
    if code_example:
        content["code_example"] = code_example
    if common_mistakes:
        content["common_mistakes"] = common_mistakes
    if exercise:
        content["exercise"] = exercise
    if quiz:
        content["quiz"] = quiz
    if key_takeaways:
        content["key_takeaways"] = key_takeaways
    if next_steps:
        content["next_steps"] = next_steps
    return lesson_id, content


def _code(code: str, annotations: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"code": code}
    if annotations:
        result["annotations"] = annotations
    return result


HAND_CRAFTED_DSA_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_DSA_LESSONS.update(dict([
    _lesson(
        lesson_id="dsa-l01-01",
        theory=(
            "An array stores same-type elements contiguously in memory. Index-based access "
            "is O(1), but insert/delete is O(n) because elements must shift."
        ),
        analogy=(
            "A row of mailboxes: each box has a number (index), and you can reach any box "
            "directly by its number."
        ),
        sections=[
            {
                "heading": "Array basics",
                "body": "int a[5] = {1, 2, 3, 4, 5};\na[2] = 3;  // O(1) access"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int a[5] = {1, 2, 3, 4, 5};\n'
            '    printf("%d\\n", a[2]);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Accessing out-of-bounds index", "fix": "Valid indices are 0 to size-1."},
        ],
        exercise={
            "description": "Declare int arr[5], set arr[2] = 7, print arr[2].",
            "starter_code": '#include <stdio.h>\nint main() {\n    int arr[5];\n    // TODO: arr[2] = 7;\n    // TODO: printf("%d", arr[2]);\n    return 0;\n}',
            "hints": "arr[2] = 7; printf(\"%d\\n\", arr[2]);",
            "expected_output": "7",
        },
        quiz={
            "question": "Array index valid range?",
            "options": ["0 to size-1", "1 to size", "any number", "never"],
            "correct": 0,
            "explanation": "Indices start at 0; last valid index is size-1.",
        },
        key_takeaways=[
            "O(1) index access",
            "Indices 0 to size-1",
            "Fixed size after creation",
        ],
        next_steps="Learn linked lists.",
    ),
    _lesson(
        lesson_id="dsa-l01-02",
        theory=(
            "A linked list is a chain of nodes where each node contains data and a pointer "
            "to the next node. Access is O(n) (must traverse from head), but insert/delete "
            "at head is O(1)."
        ),
        analogy=(
            "A chain of nodes: each person holds data and points to the next person in line."
        ),
        sections=[
            {
                "heading": "Node structure",
                "body": "struct Node { int data; Node* next; };"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'struct Node { int data; struct Node* next; };\n'
            'int main() {\n'
            '    struct Node n1 = {1, NULL}, n2 = {2, NULL};\n'
            '    n1.next = &n2;\n'
            '    printf("%d\\n", n1.next->data);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Dereferencing NULL next", "fix": "Check next != NULL before use."},
        ],
        exercise={
            "description": "Create two nodes, link n1->n2, print n1.next->data.",
            "starter_code": '#include <stdio.h>\nstruct Node { int data; struct Node* next; };\nint main() {\n    struct Node n1 = {1, NULL}, n2 = {2, NULL};\n    // TODO: n1.next = &n2;\n    // TODO: printf("%d", n1.next->data);\n    return 0;\n}',
            "hints": "n1.next = &n2; printf(\"%d\\n\", n1.next->data);",
            "expected_output": "2",
        },
        quiz={
            "question": "Linked list access cost?",
            "options": ["O(n)", "O(1)", "O(log n)", "O(n²)"],
            "correct": 0,
            "explanation": "Must traverse from head to reach index i.",
        },
        key_takeaways=[
            "O(n) access",
            "O(1) insert/delete at head",
            "Nodes linked by pointers",
        ],
        next_steps="Learn stacks.",
    ),
    _lesson(
        lesson_id="dsa-l01-03",
        theory=(
            "A stack is LIFO (last-in, first-out). Push adds to top, pop removes from top, "
            "peek reads top without removing. All operations are O(1)."
        ),
        analogy=(
            "A stack of plates: the last plate placed on top is the first one removed."
        ),
        sections=[
            {
                "heading": "Stack operations",
                "body": "push(5), push(3), pop() removes 3, top() reads 5."
            },
        ],
        code_example=_code(
            '#include <stack>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    stack<int> s;\n'
            '    s.push(5);\n'
            '    s.push(3);\n'
            '    printf("%d\\n", s.top());\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Pop on empty stack", "fix": "Check empty() before pop."},
        ],
        exercise={
            "description": "Push 5, push 3, print top, pop, print top.",
            "starter_code": '#include <stack>\nusing namespace std;\nint main() {\n    stack<int> s;\n    s.push(5);\n    s.push(3);\n    // TODO: printf("%d", s.top());\n    // TODO: s.pop();\n    // TODO: printf("%d", s.top());\n    return 0;\n}',
            "hints": "printf(\"%d\\n\", s.top()); s.pop(); printf(\"%d\\n\", s.top());",
            "expected_output": "3\n5",
        },
        quiz={
            "question": "Stack pop removes?",
            "options": ["top (last pushed)", "bottom", "middle", "random"],
            "correct": 0,
            "explanation": "LIFO: last in, first out.",
        },
        key_takeaways=[
            "push/pop/peek O(1)",
            "LIFO order",
            "Check empty() before pop",
        ],
        next_steps="Learn queues.",
    ),
    _lesson(
        lesson_id="dsa-l01-04",
        theory=(
            "A queue is FIFO (first-in, first-out). Enqueue adds to rear, dequeue removes "
            "from front, peek reads front. All operations are O(1)."
        ),
        analogy=(
            "A queue line: the first person in line is the first one served."
        ),
        sections=[
            {
                "heading": "Queue operations",
                "body": "enqueue(1), enqueue(2), dequeue() removes 1, front() reads 2."
            },
        ],
        code_example=_code(
            '#include <queue>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    queue<int> q;\n'
            '    q.push(1);\n'
            '    q.push(2);\n'
            '    printf("%d\\n", q.front());\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Front on empty queue", "fix": "Check empty() before front/pop."},
        ],
        exercise={
            "description": "Enqueue 1, enqueue 2, print front, dequeue, print front.",
            "starter_code": '#include <queue>\nusing namespace std;\nint main() {\n    queue<int> q;\n    q.push(1);\n    q.push(2);\n    // TODO: printf("%d", q.front());\n    // TODO: q.pop();\n    // TODO: printf("%d", q.front());\n    return 0;\n}',
            "hints": "printf(\"%d\\n\", q.front()); q.pop(); printf(\"%d\\n\", q.front());",
            "expected_output": "1\n2",
        },
        quiz={
            "question": "Queue removes?",
            "options": ["front (first enqueued)", "rear", "middle", "random"],
            "correct": 0,
            "explanation": "FIFO: first in, first out.",
        },
        key_takeaways=[
            "enqueue/dequeue/peek O(1)",
            "FIFO order",
            "Check empty() before front/pop",
        ],
        next_steps="Learn hash tables.",
    ),
    _lesson(
        lesson_id="dsa-l01-05",
        theory=(
            "A hash table maps keys to values using a hash function. Average O(1) put/get; "
            "collisions resolved by chaining. Worst case O(n) with many collisions."
        ),
        analogy=(
            "Index cards in labeled drawers: the hash tells which drawer to look in."
        ),
        sections=[
            {
                "heading": "Hash table put/get",
                "body": "table[hash(key)] = value; val = table[hash(key)];"
            },
        ],
        code_example=_code(
            '#include <unordered_map>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    unordered_map<string, int> m;\n'
            '    m["a"] = 1;\n'
            '    printf("%d\\n", m["a"]);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Assuming O(1) worst case", "fix": "Average O(1); worst O(n) with collisions."},
        ],
        exercise={
            "description": "Insert \"a\" -> 1, print m[\"a\"].",
            "starter_code": '#include <unordered_map>\nusing namespace std;\nint main() {\n    unordered_map<string, int> m;\n    // TODO: m["a"] = 1;\n    // TODO: printf("%d", m["a"]);\n    return 0;\n}',
            "hints": "m[\"a\"] = 1; printf(\"%d\\n\", m[\"a\"]);",
            "expected_output": "1",
        },
        quiz={
            "question": "Hash table average put/get?",
            "options": ["O(1)", "O(n)", "O(log n)", "O(n²)"],
            "correct": 0,
            "explanation": "Average constant time with a good hash function.",
        },
        key_takeaways=[
            "avg O(1) put/get",
            "Chaining for collisions",
            "Hash function quality matters",
        ],
        next_steps="Learn trees.",
    ),
    _lesson(
        lesson_id="dsa-l01-06",
        theory=(
            "A binary search tree (BST) has left < node < right for every node. Search/insert "
            "are O(h) where h is tree height; O(log n) if balanced, O(n) if skewed."
        ),
        analogy=(
            "A sorted family tree: smaller values go left, larger values go right."
        ),
        sections=[
            {
                "heading": "BST property",
                "body": "root->left = new Node(3); root->right = new Node(7);"
            },
        ],
        code_example=_code(
            '#include <iostream>\n'
            'using namespace std;\n'
            'struct Node { int data; Node* left, *right; };\n'
            'int main() {\n'
            '    Node root{5, NULL, NULL};\n'
            '    root.left = new Node{3, NULL, NULL};\n'
            '    printf("%d\\n", root.left->data);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Unbalanced tree becomes O(n)", "fix": "Balance the tree (AVL/red-black)."},
        ],
        exercise={
            "description": "Create root 5, left child 3, print root.left->data.",
            "starter_code": '#include <iostream>\nusing namespace std;\nstruct Node { int data; Node* left, *right; };\nint main() {\n    Node root{5, NULL, NULL};\n    // TODO: root.left = new Node{3, NULL, NULL};\n    // TODO: printf("%d", root.left->data);\n    return 0;\n}',
            "hints": "root.left = new Node{3, NULL, NULL}; printf(\"%d\\n\", root.left->data);",
            "expected_output": "3",
        },
        quiz={
            "question": "BST search cost?",
            "options": ["O(h), h=height", "O(1)", "O(n²)", "O(log n) always"],
            "correct": 0,
            "explanation": "Cost depends on tree height h.",
        },
        key_takeaways=[
            "left < node < right",
            "Search/insert O(h)",
            "Balance for O(log n)",
        ],
        next_steps="Learn heaps.",
    ),
    _lesson(
        lesson_id="dsa-l01-07",
        theory=(
            "A heap is a complete binary tree where parent >= children (max-heap). "
            "Insert and extract-max are O(log n)."
        ),
        analogy=(
            "A tournament bracket: the winner (max) is always at the root."
        ),
        sections=[
            {
                "heading": "Heap push/pop",
                "body": "priority_queue<int> pq; pq.push(5); pq.push(3); pq.top() == 5;"
            },
        ],
        code_example=_code(
            '#include <queue>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    priority_queue<int> pq;\n'
            '    pq.push(5);\n'
            '    pq.push(3);\n'
            '    printf("%d\\n", pq.top());\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Assuming min-heap by default", "fix": "C++ priority_queue is max-heap."},
        ],
        exercise={
            "description": "Push 5, push 3, print top.",
            "starter_code": '#include <queue>\nusing namespace std;\nint main() {\n    priority_queue<int> pq;\n    pq.push(5);\n    pq.push(3);\n    // TODO: printf("%d", pq.top());\n    return 0;\n}',
            "hints": "printf(\"%d\\n\", pq.top());",
            "expected_output": "5",
        },
        quiz={
            "question": "priority_queue default is?",
            "options": ["max-heap", "min-heap", "random", "sorted"],
            "correct": 0,
            "explanation": "Largest element at top.",
        },
        key_takeaways=[
            "insert/extract-max O(log n)",
            "Max-heap default",
            "Complete binary tree",
        ],
        next_steps="Learn graphs.",
    ),
    _lesson(
        lesson_id="dsa-l01-08",
        theory=(
            "A graph has vertices V and edges E. Adjacency list or matrix representation. "
            "BFS and DFS both run in O(V + E)."
        ),
        analogy=(
            "Cities connected by roads: vertices are cities, edges are roads."
        ),
        sections=[
            {
                "heading": "BFS traversal",
                "body": "adj[0] = {1, 2}; BFS from 0 visits 0, 1, 2."
            },
        ],
        code_example=_code(
            '#include <vector>\n'
            '#include <queue>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    vector<vector<int>> g = {{1, 2}, {0}, {0}};\n'
            '    queue<int> q;\n'
            '    q.push(0);\n'
            '    printf("%d\\n", q.front());\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting visited set", "fix": "Track visited to avoid infinite loops."},
        ],
        exercise={
            "description": "Graph with 0->1, 0->2; BFS from 0 visits 0 first.",
            "starter_code": '#include <vector>\n#include <queue>\nusing namespace std;\nint main() {\n    vector<vector<int>> g = {{1, 2}, {0}, {0}};\n    // TODO: queue<int> q;\n    // TODO: q.push(0);\n    // TODO: printf("%d", q.front());\n    return 0;\n}',
            "hints": "queue<int> q; q.push(0); printf(\"%d\\n\", q.front());",
            "expected_output": "0",
        },
        quiz={
            "question": "BFS/DFS cost?",
            "options": ["O(V + E)", "O(V²)", "O(1)", "O(E²)"],
            "correct": 0,
            "explanation": "Visit each vertex and edge once.",
        },
        key_takeaways=[
            "O(V + E)",
            "Visited set avoids cycles",
            "Adjacency list or matrix",
        ],
        next_steps="Learn tries.",
    ),
    _lesson(
        lesson_id="dsa-l01-09",
        theory=(
            "A trie is a prefix tree where each node has a children map. Insert/search run "
            "in O(word length). Shared prefixes save space."
        ),
        analogy=(
            "A dictionary tree: words sharing prefixes share tree nodes."
        ),
        sections=[
            {
                "heading": "Trie insert/search",
                "body": "trie.insert(\"cat\"); trie.search(\"cat\"); // true"
            },
        ],
        code_example=_code(
            '#include <unordered_map>\n'
            'struct TrieNode { unordered_map<char, TrieNode*> children; };\n'
            'int main() {\n'
            '    TrieNode root;\n'
            '    root.children[\'c\'] = new TrieNode();\n'
            '    printf("%d\\n", root.children.count(\'c\'));\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting end-of-word marker", "fix": "Use a flag to mark word end."},
        ],
        exercise={
            "description": "Insert \"cat\", check children contains 'c'.",
            "starter_code": '#include <unordered_map>\nstruct TrieNode { unordered_map<char, TrieNode*> children; };\nint main() {\n    TrieNode root;\n    // TODO: root.children[\'c\'] = new TrieNode();\n    // TODO: printf("%d", root.children.count(\'c\'));\n    return 0;\n}',
            "hints": "root.children['c'] = new TrieNode(); printf(\"%d\\n\", root.children.count('c'));",
            "expected_output": "1",
        },
        quiz={
            "question": "Trie insert/search cost?",
            "options": ["O(word length)", "O(1)", "O(n)", "O(log n)"],
            "correct": 0,
            "explanation": "Proportional to word length.",
        },
        key_takeaways=[
            "O(word length)",
            "Prefix sharing",
            "End-of-word marker",
        ],
        next_steps="Learn algorithmic patterns.",
    ),
    _lesson(
        lesson_id="dsa-l01-10",
        theory=(
            "Two pointers: two indices moving toward each other (or same direction) on a "
            "sorted array. O(n) for pair-sum search after sorting."
        ),
        analogy=(
            "Two people walking toward each other on a line until they meet."
        ),
        sections=[
            {
                "heading": "Two-pointer sum",
                "body": "l = 0, r = n-1; while (l < r) { if (a[l] + a[r] == target) return true; ... }"
            },
        ],
        code_example=_code(
            '#include <vector>\n'
            '#include <algorithm>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    vector<int> a = {1, 2, 3, 4, 5};\n'
            '    int l = 0, r = 4;\n'
            '    while (l < r) {\n'
            '        if (a[l] + a[r] == 6) { printf("found"); break; }\n'
            '        if (a[l] + a[r] < 6) l++;\n'
            '        else r--;\n'
            '    }\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting to sort first", "fix": "Sort before two-pointer on unsorted data."},
        ],
        exercise={
            "description": "Two-pointer find pair sum 6 in [1, 2, 3, 4, 5].",
            "starter_code": '#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> a = {1, 2, 3, 4, 5};\n    int l = 0, r = 4;\n    // TODO: while loop\n    return 0;\n}',
            "hints": "while (l < r) { if (a[l] + a[r] == 6) { printf(\"found\"); break; } if (a[l] + a[r] < 6) l++; else r--; }",
            "expected_output": "found",
        },
        quiz={
            "question": "Two-pointer cost?",
            "options": ["O(n) after sort", "O(n²)", "O(1)", "O(n log n) search"],
            "correct": 0,
            "explanation": "Single pass with two indices after sorting.",
        },
        key_takeaways=[
            "O(n) sorted scan",
            "Sort first if unsorted",
            "l and r pointers",
        ],
        next_steps="Learn sliding window.",
    ),
    _lesson(
        lesson_id="dsa-l01-11",
        theory=(
            "Sliding window: a fixed-size window slides over an array. O(n) for max subarray "
            "sum of size k by updating the sum incrementally."
        ),
        analogy=(
            "A fixed-size frame sliding across the array, adding new and removing old."
        ),
        sections=[
            {
                "heading": "Sliding window sum",
                "body": "window_sum = sum(a[0..k-1]); slide: subtract a[i], add a[i+k]."
            },
        ],
        code_example=_code(
            '#include <vector>\n'
            '#include <numeric>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    vector<int> a = {1, 2, 3, 4, 5};\n'
            '    int k = 3;\n'
            '    int sum = 0;\n'
            '    for (int i = 0; i < k; i++) sum += a[i];\n'
            '    printf("%d\\n", sum);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Recomputing sum from scratch each window", "fix": "Update by subtracting leaving, adding entering."},
        ],
        exercise={
            "description": "Window size 3 over [1, 2, 3, 4, 5], compute first window sum.",
            "starter_code": '#include <vector>\n#include <numeric>\nusing namespace std;\nint main() {\n    vector<int> a = {1, 2, 3, 4, 5};\n    int k = 3;\n    // TODO: int sum = 0;\n    // TODO: for loop\n    // TODO: printf("%d", sum);\n    return 0;\n}',
            "hints": "int sum = 0; for (int i = 0; i < k; i++) sum += a[i]; printf(\"%d\\n\", sum);",
            "expected_output": "6",
        },
        quiz={
            "question": "Sliding window cost?",
            "options": ["O(n)", "O(n*k)", "O(n²)", "O(log n)"],
            "correct": 0,
            "explanation": "Each element added/removed once.",
        },
        key_takeaways=[
            "O(n) with update",
            "Subtract leaving, add entering",
            "Fixed window size",
        ],
        next_steps="Learn prefix sums.",
    ),
    _lesson(
        lesson_id="dsa-l01-12",
        theory=(
            "Prefix sum: precompute cumulative sums so range queries are O(1) after O(n) "
            "precomputation. sum(l, r) = prefix[r] - prefix[l-1]."
        ),
        analogy=(
            "A running total array: range sum is the difference of two prefix sums."
        ),
        sections=[
            {
                "heading": "Prefix sum range query",
                "body": "prefix[i] = prefix[i-1] + a[i]; sum(l, r) = prefix[r] - prefix[l-1]."
            },
        ],
        code_example=_code(
            '#include <vector>\n'
            '#include <numeric>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    vector<int> a = {1, 2, 3, 4, 5};\n'
            '    vector<int> p(6);\n'
            '    p[0] = 0;\n'
            '    for (int i = 0; i < 5; i++) p[i+1] = p[i] + a[i];\n'
            '    printf("%d\\n", p[3] - p[1]);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Off-by-one in indices", "fix": "prefix[i] = sum of a[0..i-1]."},
        ],
        exercise={
            "description": "Prefix over [1,2,3,4,5], sum a[1..2] = 2+3 = 5.",
            "starter_code": '#include <vector>\n#include <numeric>\nusing namespace std;\nint main() {\n    vector<int> a = {1, 2, 3, 4, 5};\n    vector<int> p(6);\n    p[0] = 0;\n    // TODO: for loop\n    // TODO: printf("%d", p[3] - p[1]);\n    return 0;\n}',
            "hints": "for (int i = 0; i < 5; i++) p[i+1] = p[i] + a[i]; printf(\"%d\\n\", p[3] - p[1]);",
            "expected_output": "5",
        },
        quiz={
            "question": "Prefix sum range query cost?",
            "options": ["O(1) after O(n) precompute", "O(n) per query", "O(log n)", "O(1) always"],
            "correct": 0,
            "explanation": "Precompute once, query O(1).",
        },
        key_takeaways=[
            "O(n) precompute",
            "O(1) range sum",
            "prefix[r] - prefix[l-1]",
        ],
        next_steps="Learn hashing applications.",
    ),
    _lesson(
        lesson_id="dsa-l01-13",
        theory=(
            "A hash set stores unique elements. Insert and contains are O(1) average. "
            "Useful for duplicate detection."
        ),
        analogy=(
            "A set of unique items: add only if not already present."
        ),
        sections=[
            {
                "heading": "Hash set duplicate detection",
                "body": "set<int> s; s.insert(5); s.insert(5); s.size() == 1;"
            },
        ],
        code_example=_code(
            '#include <unordered_set>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    unordered_set<int> s;\n'
            '    s.insert(5);\n'
            '    s.insert(5);\n'
            '    printf("%d\\n", (int)s.size());\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Assuming duplicates allowed", "fix": "Set keeps unique only."},
        ],
        exercise={
            "description": "Insert 5, insert 5, print size (should be 1).",
            "starter_code": '#include <unordered_set>\nusing namespace std;\nint main() {\n    unordered_set<int> s;\n    // TODO: s.insert(5);\n    // TODO: s.insert(5);\n    // TODO: printf("%d", (int)s.size());\n    return 0;\n}',
            "hints": "s.insert(5); s.insert(5); printf(\"%d\\n\", (int)s.size());",
            "expected_output": "1",
        },
        quiz={
            "question": "Hash set insert/contains?",
            "options": ["avg O(1)", "O(n)", "O(log n)", "O(1) worst"],
            "correct": 0,
            "explanation": "Average constant time.",
        },
        key_takeaways=[
            "avg O(1)",
            "Unique elements only",
            "Hash-based",
        ],
        next_steps="Learn union-find.",
    ),
    _lesson(
        lesson_id="dsa-l01-14",
        theory=(
            "Union-Find (disjoint-set union): find returns group representative, union merges "
            "two groups. Near O(1) amortized with path compression."
        ),
        analogy=(
            "Groups merging: union merges two groups, find tells which group an element belongs to."
        ),
        sections=[
            {
                "heading": "Union-Find union",
                "body": "uf.union(0, 1); uf.find(0) == uf.find(1); // true"
            },
        ],
        code_example=_code(
            '#include <vector>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    vector<int> parent = {0, 1, 2};\n'
            '    parent[1] = 0;\n'
            '    printf("%d\\n", parent[1] == parent[0]);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Not using path compression", "fix": "Flatten tree during find for speed."},
        ],
        exercise={
            "description": "Union 0 and 1, check find(0) == find(1).",
            "starter_code": '#include <vector>\nusing namespace std;\nint main() {\n    vector<int> parent = {0, 1, 2};\n    // TODO: parent[1] = 0;\n    // TODO: printf("%d", parent[1] == parent[0]);\n    return 0;\n}',
            "hints": "parent[1] = 0; printf(\"%d\\n\", parent[1] == parent[0]);",
            "expected_output": "1",
        },
        quiz={
            "question": "Union-Find near cost?",
            "options": ["O(α(n)) amortized", "O(n)", "O(log n)", "O(1) worst"],
            "correct": 0,
            "explanation": "Nearly constant with path compression.",
        },
        key_takeaways=[
            "find/union near O(1)",
            "Path compression",
            "Disjoint sets",
        ],
        next_steps="Learn segment tree.",
    ),
    _lesson(
        lesson_id="dsa-l01-15",
        theory=(
            "A segment tree supports range queries and point updates in O(log n). Built "
            "over an array; each node stores the aggregate of its range."
        ),
        analogy=(
            "A tree over array intervals; each node knows the aggregate of its segment."
        ),
        sections=[
            {
                "heading": "Segment tree range sum",
                "body": "tree[node] = tree[left] + tree[right]; query range sum."
            },
        ],
        code_example=_code(
            '#include <vector>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    vector<int> a = {1, 2, 3, 4, 5};\n'
            '    int sum = 0;\n'
            '    for (int x : a) sum += x;\n'
            '    printf("%d\\n", sum);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting to build tree", "fix": "Build bottom-up or recursively first."},
        ],
        exercise={
            "description": "Sum all elements via prefix/sum concept.",
            "starter_code": '#include <vector>\nusing namespace std;\nint main() {\n    vector<int> a = {1, 2, 3, 4, 5};\n    // TODO: int sum = 0;\n    // TODO: for loop\n    // TODO: printf("%d", sum);\n    return 0;\n}',
            "hints": "int sum = 0; for (int x : a) sum += x; printf(\"%d\\n\", sum);",
            "expected_output": "15",
        },
        quiz={
            "question": "Segment tree query cost?",
            "options": ["O(log n)", "O(n)", "O(1)", "O(n²)"],
            "correct": 0,
            "explanation": "Tree height is log n.",
        },
        key_takeaways=[
            "O(log n) range query/update",
            "Built over array",
            "Interval aggregation",
        ],
        next_steps="Learn Fenwick tree.",
    ),
    _lesson(
        lesson_id="dsa-l01-16",
        theory=(
            "A Fenwick tree (Binary Indexed Tree) supports prefix sums and updates in "
            "O(log n). More compact than a segment tree."
        ),
        analogy=(
            "A compressed prefix-sum tree; each node stores a range sum."
        ),
        sections=[
            {
                "heading": "Fenwick prefix update/query",
                "body": "bit[i] += val; i += i & -i; sum: res += bit[i]; i -= i & -i;"
            },
        ],
        code_example=_code(
            '#include <vector>\n'
            'using namespace std;\n'
            'int main() {\n'
            '    vector<int> bit(6, 0);\n'
            '    int i = 2;\n'
            '    while (i <= 5) { bit[i] += 3; i += i & -i; }\n'
            '    printf("%d\\n", bit[2]);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "1-based indexing required", "fix": "Fenwick uses 1-based indices."},
        ],
        exercise={
            "description": "Update index 2 by +3 in BIT of size 5.",
            "starter_code": '#include <vector>\nusing namespace std;\nint main() {\n    vector<int> bit(6, 0);\n    int i = 2;\n    // TODO: while loop\n    // TODO: printf("%d", bit[2]);\n    return 0;\n}',
            "hints": "while (i <= 5) { bit[i] += 3; i += i & -i; } printf(\"%d\\n\", bit[2]);",
            "expected_output": "3",
        },
        quiz={
            "question": "Fenwick cost?",
            "options": ["O(log n) update/query", "O(n)", "O(1)", "O(n²)"],
            "correct": 0,
            "explanation": "Tree height is log n.",
        },
        key_takeaways=[
            "O(log n) prefix update/query",
            "1-based indexing",
            "i += i & -i / i -= i & -i",
        ],
        next_steps="DSA fundamentals complete.",
    ),
]))