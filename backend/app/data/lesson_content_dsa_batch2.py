"""Hand-crafted lesson content for DSA batch 2.

Lesson ID format: dsa-l{level:02d}-{lesson:02d}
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

    # =========================================================================
    # DSA BATCH 2 (lessons 11-20)
    # =========================================================================
    _lesson(
        lesson_id="dsa-l02-11",
        theory=(
            "Binary Search Tree (BST): left < node < right. Search/insert O(h), h=height. "
            "BST can degenerate to O(n) if unbalanced."
        ),
        analogy=(
            "BST is like a sorted family tree — smaller left, larger right.",
        ),
        sections=[
            {
                "heading": "BST property",
                "body": "left < node < right for every node.",
            },
        ],
        code_example=_code(
            "class Node:\n    def __init__(self, val):\n        self.val = val\n        self.left = None\n        self.right = None"
        ),
        common_mistakes=[
            {"mistake": "Unbalanced BST becomes O(n)", "fix": "Balance tree (AVL, Red-Black)."},
        ],
        exercise={
            "description": "Insert 5, 3, 7, 2, 4 into BST.",
            "starter_code": "class Node:\n    def __init__(self, val):\n        self.val = val\n        self.left = None\n        self.right = None\n# TODO: insert 5, 3, 7, 2, 4",
            "hints": "root = Node(5); root.left = Node(3); root.right = Node(7); root.left.left = Node(2); root.left.right = Node(4)",
            "expected_output": "BST with root 5, left 3, right 7, left.left 2, left.right 4",
        },
        quiz={
            "question": "BST property?",
            "options": ["left < node < right", "left > node > right", "left = node = right", "nothing"],
            "correct": 0,
            "explanation": "left < node < right for BST.",
        },
        key_takeaways=[
            "left < node < right",
            "Search/insert O(h)",
            "Balance tree for O(log n)",
        ],
        next_steps="Learn AVL tree.",
    ),
    _lesson(
        lesson_id="dsa-l02-12",
        theory=(
            "AVL Tree: self-balancing BST. Height difference between left and right subtrees ≤ 1. "
            "Rotations: LL, RR, LR, RL."
        ),
        analogy=(
            "AVL tree is like a balanced scale — keep both sides balanced.",
        ),
        sections=[
            {
                "heading": "AVL Tree",
                "body": "Balance factor = height(left) - height(right) ∈ {-1, 0, 1}.",
            },
        ],
        code_example=_code(
            "class AVLNode:\n    def __init__(self, val):\n        self.val = val\n        self.left = None\n        self.right = None\n        self.height = 1"
        ),
        common_mistakes=[
            {"mistake": "Forgetting to update height", "fix": "Update height after rotation."},
        ],
        exercise={
            "description": "Insert 10, 20, 30 into AVL tree.",
            "starter_code": "class AVLNode:\n    def __init__(self, val):\n        self.val = val\n        self.left = None\n        self.right = None\n        self.height = 1\n# TODO: insert 10, 20, 30",
            "hints": "root = AVLNode(10); root.right = AVLNode(20); root.right.right = AVLNode(30); then rotate left",
            "expected_output": "root = 20, left = 10, right = 30",
        },
        quiz={
            "question": "AVL balance factor?",
            "options": ["height(left) - height(right)", "height(right) - height(left)", "height(left) + height(right)", "nothing"],
            "correct": 0,
            "explanation": "Balance factor = height(left) - height(right) ∈ {-1, 0, 1}.",
        },
        key_takeaways=[
            "AVL = self-balancing BST",
            "Balance factor ∈ {-1, 0, 1}",
            "Rotations: LL, RR, LR, RL",
        ],
        next_steps="Learn Red-Black tree.",
    ),
    _lesson(
        lesson_id="dsa-l02-13",
        theory=(
            "Red-Black Tree: self-balancing BST with color properties. "
            "Every node red or black. Root black. No two red adjacent. Every path same black count."
        ),
        analogy=(
            "Red-Black tree is like a balanced tree with color-coded nodes.",
        ),
        sections=[
            {
                "heading": "Red-Black Tree",
                "body": "Every node red or black. Root black. Leaves black. No two red adjacent. Every path same black count.",
            },
        ],
        code_example=_code(
            "class RBNode:\n    def __init__(self, val, color='red'):\n        self.val = val\n        self.color = color\n        self.left = None\n        self.right = None\n        self.parent = None"
        ),
        common_mistakes=[
            {"mistake": "Forgetting root must be black", "fix": "Root must always be black."},
        ],
        exercise={
            "description": "Create RB tree with root black, left red, right red.",
            "starter_code": "class RBNode:\n    def __init__(self, val, color='red'):\n        self.val = val\n        self.color = color\n        self.left = None\n        self.right = None\n        self.parent = None\n# TODO: root = RBNode(10, 'black'); root.left = RBNode(5, 'red'); root.right = RBNode(15, 'red')",
            "hints": "root = RBNode(10, 'black'); root.left = RBNode(5, 'red'); root.right = RBNode(15, 'red')",
            "expected_output": "root black, left red, right red",
        },
        quiz={
            "question": "Red-Black root color?",
            "options": ["black", "red", "any color", "nothing"],
            "correct": 0,
            "explanation": "Red-Black root must be black.",
        },
        key_takeaways=[
            "Red-Black tree self-balancing",
            "Root black, no two red adjacent",
            "Every path same black count",
        ],
        next_steps="Learn Trie.",
    ),
    _lesson(
        lesson_id="dsa-l02-14",
        theory=(
            "Trie (prefix tree): tree where each node represents character. "
            "Insert/search O(word length). Used for autocomplete, spell check."
        ),
        analogy=(
            "Trie is like a dictionary tree — each node represents character.",
        ),
        sections=[
            {
                "heading": "Trie",
                "body": "Each node has children map. Insert/search O(word length).",
            },
        ],
        code_example=_code(
            "class TrieNode:\n    def __init__(self):\n        self.children = {}\n        self.is_end = False"
        ),
        common_mistakes=[
            {"mistake": "Forgetting end-of-word marker", "fix": "Use is_end flag to mark word end."},
        ],
        exercise={
            "description": "Insert 'cat' into Trie.",
            "starter_code": "class TrieNode:\n    def __init__(self):\n        self.children = {}\n        self.is_end = False\n# TODO: root = TrieNode(); root.children['c'] = TrieNode(); root.children['c'].children['a'] = TrieNode(); root.children['c'].children['a'].children['t'] = TrieNode(); root.children['c'].children['a'].children['t'].is_end = True",
            "hints": "root = TrieNode(); root.children['c'] = TrieNode(); root.children['c'].children['a'] = TrieNode(); root.children['c'].children['a'].children['t'] = TrieNode(); root.children['c'].children['a'].children['t'].is_end = True",
            "expected_output": "Trie with 'cat' inserted",
        },
        quiz={
            "question": "Trie insert/search cost?",
            "options": ["O(word length)", "O(1)", "O(n)", "O(log n)"],
            "correct": 0,
            "explanation": "Trie insert/search O(word length).",
        },
        key_takeaways=[
            "Trie insert/search O(word length)",
            "Prefix sharing",
            "End-of-word marker",
        ],
        next_steps="Learn Hash Table.",
    ),
    _lesson(
        lesson_id="dsa-l02-15",
        theory=(
            "Hash Table: key-value store using hash function. "
            "Average O(1) put/get. Collisions via chaining."
        ),
        analogy=(
            "Hash table is like dictionary — key-value pairs.",
        ),
        sections=[
            {
                "heading": "Hash Table",
                "body": "table[key] = value; val = table[key].",
            },
        ],
        code_example=_code(
            "table = {}\ntable['alice'] = 30\nprint(table['alice'])  # 30"
        ),
        common_mistakes=[
            {"mistake": "Assuming O(1) worst case", "fix": "Average O(1); worst O(n) with collisions."},
        ],
        exercise={
            "description": "Insert 'alice' → 30 into hash table.",
            "starter_code": "table = {}\n# TODO table['alice'] = 30\n# TODO print(table['alice'])",
            "hints": "table['alice'] = 30; print(table['alice'])",
            "expected_output": "30",
        },
        quiz={
            "question": "Hash table average put/get?",
            "options": ["O(1)", "O(n)", "O(log n)", "O(n²)"],
            "correct": 0,
            "explanation": "Hash table average O(1) put/get.",
        },
        key_takeaways=[
            "Hash table key-value store",
            "Average O(1) put/get",
            "Collisions via chaining",
        ],
        next_steps="Learn Graph.",
    ),
    _lesson(
        lesson_id="dsa-l02-16",
        theory=(
            "Graph: vertices V and edges E. Adjacency list/matrix. "
            "BFS/DFS O(V + E)."
        ),
        analogy=(
            "Graph is like cities connected by roads.",
        ),
        sections=[
            {
                "heading": "Graph",
                "body": "Vertices V, edges E. Adjacency list/matrix.",
            },
        ],
        code_example=_code(
            "graph = {'A': ['B', 'C'], 'B': ['A', 'D'], 'C': ['A'], 'D': ['B']}\nprint(graph)"
        ),
        common_mistakes=[
            {"mistake": "Forgetting visited set", "fix": "Track visited to avoid cycles."},
        ],
        exercise={
            "description": "Create graph with A-B, A-C, B-D edges.",
            "starter_code": "graph = {'A': ['B', 'C'], 'B': ['A', 'D'], 'C': ['A'], 'D': ['B']}\n# TODO print(graph)",
            "hints": "graph = {'A': ['B', 'C'], 'B': ['A', 'D'], 'C': ['A'], 'D': ['B']}",
            "expected_output": "{'A': ['B', 'C'], 'B': ['A', 'D'], 'C': ['A'], 'D': ['B']}",
        },
        quiz={
            "question": "Graph BFS/DFS cost?",
            "options": ["O(V + E)", "O(V²)", "O(1)", "O(E²)"],
            "correct": 0,
            "explanation": "BFS/DFS O(V + E).",
        },
        key_takeaways=[
            "Graph = vertices + edges",
            "BFS/DFS O(V + E)",
            "Adjacency list/matrix",
        ],
        next_steps="Learn Heap.",
    ),
    _lesson(
        lesson_id="dsa-l02-17",
        theory=(
            "Heap: complete binary tree, parent >= children (max-heap). "
            "Insert/extract-max O(log n)."
        ),
        analogy=(
            "Heap is like tournament bracket — winner (max) at root.",
        ),
        sections=[
            {
                "heading": "Heap",
                "body": "Parent >= children (max-heap). Insert/extract-max O(log n).",
            },
        ],
        code_example=_code(
            "import heapq\nh = []\nheapq.heappush(h, 5)\nheapq.heappush(h, 3)\nprint(heapq.heappop(h))  # 3 (min-heap)"
        ),
        common_mistakes=[
            {"mistake": "Thinking heapq is max-heap", "fix": "heapq is min-heap by default. Use negative for max-heap."},
        ],
        exercise={
            "description": "Push 5, 3, 8 into min-heap, pop min.",
            "starter_code": "import heapq\nh = []\nheapq.heappush(h, 5)\nheapq.heappush(h, 3)\nheapq.heappush(h, 8)\n# TODO print(heapq.heappop(h))",
            "hints": "heapq.heappop(h) → 3",
            "expected_output": "3",
        },
        quiz={
            "question": "heapq is?",
            "options": ["min-heap", "max-heap", "random", "nothing"],
            "correct": 0,
            "explanation": "heapq is min-heap by default.",
        },
        key_takeaways=[
            "heapq is min-heap",
            "Insert/extract-min O(log n)",
            "Use negative for max-heap",
        ],
        next_steps="Learn Hash Table.",
    ),
    _lesson(
        lesson_id="dsa-l02-18",
        theory=(
            "Hash Table: key-value store using hash function. "
            "Average O(1) put/get. Collisions via chaining."
        ),
        analogy=(
            "Hash table is like dictionary — key-value pairs.",
        ),
        sections=[
            {
                "heading": "Hash Table",
                "body": "table[key] = value; val = table[key].",
            },
        ],
        code_example=_code(
            "table = {}\ntable['alice'] = 30\nprint(table['alice'])  # 30"
        ),
        common_mistakes=[
            {"mistake": "Assuming O(1) worst case", "fix": "Average O(1); worst O(n) with collisions."},
        ],
        exercise={
            "description": "Insert 'alice' → 30 into hash table.",
            "starter_code": "table = {}\n# TODO table['alice'] = 30\n# TODO print(table['alice'])",
            "hints": "table['alice'] = 30; print(table['alice'])",
            "expected_output": "30",
        },
        quiz={
            "question": "Hash table average put/get?",
            "options": ["O(1)", "O(n)", "O(log n)", "O(n²)"],
            "correct": 0,
            "explanation": "Hash table average O(1) put/get.",
        },
        key_takeaways=[
            "Hash table key-value store",
            "Average O(1) put/get",
            "Collisions via chaining",
        ],
        next_steps="Learn Graph.",
    ),
    _lesson(
        lesson_id="dsa-l02-19",
        theory=(
            "Graph: vertices V and edges E. Adjacency list/matrix. "
            "BFS/DFS O(V + E)."
        ),
        analogy=(
            "Graph is like cities connected by roads.",
        ),
        sections=[
            {
                "heading": "Graph",
                "body": "Vertices V, edges E. Adjacency list/matrix.",
            },
        ],
        code_example=_code(
            "graph = {'A': ['B', 'C'], 'B': ['A', 'D'], 'C': ['A'], 'D': ['B']}\nprint(graph)"
        ),
        common_mistakes=[
            {"mistake": "Forgetting visited set", "fix": "Track visited to avoid cycles."},
        ],
        exercise={
            "description": "Create graph with A-B, A-C, B-D edges.",
            "starter_code": "graph = {'A': ['B', 'C'], 'B': ['A', 'D'], 'C': ['A'], 'D': ['B']}\n# TODO print(graph)",
            "hints": "graph = {'A': ['B', 'C'], 'B': ['A', 'D'], 'C': ['A'], 'D': ['B']}",
            "expected_output": "{'A': ['B', 'C'], 'B': ['A', 'D'], 'C': ['A'], 'D': ['B']}",
        },
        quiz={
            "question": "Graph BFS/DFS cost?",
            "options": ["O(V + E)", "O(V²)", "O(1)", "O(E²)"],
            "correct": 0,
            "explanation": "BFS/DFS O(V + E).",
        },
        key_takeaways=[
            "Graph = vertices + edges",
            "BFS/DFS O(V + E)",
            "Adjacency list/matrix",
        ],
        next_steps="Learn Heap.",
    ),
    _lesson(
        lesson_id="dsa-l02-20",
        theory=(
            "Heap: complete binary tree, parent >= children (max-heap). "
            "Insert/extract-max O(log n)."
        ),
        analogy=(
            "Heap is like tournament bracket — winner (max) at root.",
        ),
        sections=[
            {
                "heading": "Heap",
                "body": "Parent >= children (max-heap). Insert/extract-max O(log n).",
            },
        ],
        code_example=_code(
            "import heapq\nh = []\nheapq.heappush(h, 5)\nheapq.heappush(h, 3)\nprint(heapq.heappop(h))  # 3 (min-heap)"
        ),
        common_mistakes=[
            {"mistake": "Thinking heapq is max-heap", "fix": "heapq is min-heap by default. Use negative for max-heap."},
        ],
        exercise={
            "description": "Push 5, 3, 8 into min-heap, pop min.",
            "starter_code": "import heapq\nh = []\nheapq.heappush(h, 5)\nheapq.heappush(h, 3)\nheapq.heappush(h, 8)\n# TODO print(heapq.heappop(h))",
            "hints": "heapq.heappop(h) → 3",
            "expected_output": "3",
        },
        quiz={
            "question": "heapq is?",
            "options": ["min-heap", "max-heap", "random", "nothing"],
            "correct": 0,
            "explanation": "heapq is min-heap by default.",
        },
        key_takeaways=[
            "heapq is min-heap",
            "Insert/extract-min O(log n)",
            "Use negative for max-heap",
        ],
        next_steps="DSA fundamentals complete.",
    ),
]))