"""Hand-crafted lesson content for DSA batch 4 (lessons 21-30).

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


HAND_CRAFTED_DSA_BATCH4_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_DSA_BATCH4_LESSONS.update(dict([

    # =========================================================================
    # DSA BATCH 4 (lessons 21-30)
    # =========================================================================
    _lesson(
        lesson_id="dsa-l03-01",
        theory=(
            "Graph traversal: BFS (breadth-first search) uses queue, DFS (depth-first search) "
            "uses stack or recursion. Both O(V + E)."
        ),
        analogy=(
            "BFS is like exploring in circles from starting point. DFS is like going deep "
            "down one path before backtracking."
        ),
        sections=[
            {
                "heading": "BFS vs DFS",
                "body": "BFS uses queue, DFS uses stack/recursion. Both O(V + E).",
            },
        ],
        code_example=_code(
            "from collections import deque\ndef bfs(graph, start):\n    visited = set()\n    q = deque([start])\n    while q:\n        node = q.popleft()\n        if node not in visited:\n            visited.add(node)\n            q.extend(graph[node])\n    return visited"
        ),
        common_mistakes=[
            {"mistake": "Forgetting visited set", "fix": "Track visited to avoid cycles."},
        ],
        exercise={
            "description": "BFS from 'A' in graph {'A': ['B', 'C'], 'B': ['A', 'D'], 'C': ['A'], 'D': ['B']}.",
            "starter_code": "graph = {'A': ['B', 'C'], 'B': ['A', 'D'], 'C': ['A'], 'D': ['B']}\n# TODO bfs(graph, 'A')",
            "hints": "Use deque for queue, visited set to avoid cycles",
            "expected_output": "['A', 'B', 'C', 'D']",
        },
        quiz={
            "question": "BFS uses?",
            "options": ["queue", "stack", "array", "nothing"],
            "correct": 0,
            "explanation": "BFS uses queue (FIFO).",
        },
        key_takeaways=[
            "BFS uses queue",
            "DFS uses stack/recursion",
            "Both O(V + E)",
        ],
        next_steps="Learn topological sort.",
    ),
    _lesson(
        lesson_id="dsa-l03-02",
        theory=(
            "Topological sort: linear ordering of vertices in DAG such that for every directed "
            "edge u → v, u comes before v. Uses DFS or Kahn's algorithm."
        ),
        analogy=(
            "Topological sort is like task scheduling — some tasks must be done before others."
        ),
        sections=[
            {
                "heading": "Topological sort",
                "body": "Linear ordering of vertices in DAG such that for every directed edge u → v, u comes before v.",
            },
        ],
        code_example=_code(
            "from collections import deque\ndef topological_sort(graph):\n    in_degree = {u: 0 for u in graph}\n    for u in graph:\n        for v in graph[u]:\n            in_degree[v] += 1\n    q = deque([u for u in graph if in_degree[u] == 0])\n    result = []\n    while q:\n        u = q.popleft()\n        result.append(u)\n        for v in graph[u]:\n            in_degree[v] -= 1\n            if in_degree[v] == 0:\n                q.append(v)\n    return result"
        ),
        common_mistakes=[
            {"mistake": "Applying to graph with cycles", "fix": "Topological sort only works on DAGs."},
        ],
        exercise={
            "description": "Topological sort of graph {'A': ['B', 'C'], 'B': ['D'], 'C': ['D'], 'D': []}.",
            "starter_code": "graph = {'A': ['B', 'C'], 'B': ['D'], 'C': ['D'], 'D': []}\n# TODO topological_sort(graph)",
            "hints": "A → B → D, A → C → D. Order: A, B, C, D or A, C, B, D",
            "expected_output": "['A', 'B', 'C', 'D'] or ['A', 'C', 'B', 'D']",
        },
        quiz={
            "question": "Topological sort requires?",
            "options": ["DAG (no cycles)", "any graph", "undirected graph", "nothing"],
            "correct": 0,
            "explanation": "Topological sort only works on DAGs (no cycles).",
        },
        key_takeaways=[
            "Topological sort orders vertices linearly",
            "Requires DAG (no cycles)",
            "Uses DFS or Kahn's algorithm",
        ],
        next_steps="Learn minimum spanning tree.",
    ),
    _lesson(
        lesson_id="dsa-l03-03",
        theory=(
            "Minimum Spanning Tree (MST): connects all vertices with minimum total edge weight. "
            "Kruskal's and Prim's algorithms."
        ),
        analogy=(
            "MST is like connecting all cities with minimum total road length."
        ),
        sections=[
            {
                "heading": "MST",
                "body": "Kruskal's: sort edges by weight, add if no cycle. Prim's: grow tree from start.",
            },
        ],
        code_example=_code(
            "class UnionFind:\n    def __init__(self, n):\n        self.parent = list(range(n))\n    def find(self, x):\n        if self.parent[x] != x:\n            self.parent[x] = self.find(self.parent[x])\n        return self.parent[x]\n    def union(self, x, y):\n        self.parent[self.find(x)] = self.find(y)"
        ),
        common_mistakes=[
            {"mistake": "Adding edge that creates cycle", "fix": "Use Union-Find to detect cycles."},
        ],
        exercise={
            "description": "Kruskal's algorithm on graph edges (0,1,1), (1,2,2), (0,2,3).",
            "starter_code": "edges = [(0, 1, 1), (1, 2, 2), (0, 2, 3)]\n# TODO sort by weight, use Union-Find",
            "hints": "Sort edges by weight, add if no cycle. MST: (0,1,1) + (1,2,2) = 3.",
            "expected_output": "3",
        },
        quiz={
            "question": "Kruskal's algorithm?",
            "options": ["sort edges by weight, add if no cycle", "start from one vertex", "random", "nothing"],
            "correct": 0,
            "explanation": "Kruskal's sorts edges by weight, adds if no cycle.",
        },
        key_takeaways=[
            "Kruskal's sorts edges by weight",
            "Add if no cycle (Union-Find)",
            "Prim's grows tree from start vertex",
        ],
        next_steps="Learn shortest path.",
    ),
    _lesson(
        lesson_id="dsa-l03-04",
        theory=(
            "Shortest path: Dijkstra's algorithm finds shortest path from source to all nodes "
            "in graph with non-negative weights. O((V + E) log V) with heap."
        ),
        analogy=(
            "Dijkstra's is like finding shortest path on a map."
        ),
        sections=[
            {
                "heading": "Dijkstra's algorithm",
                "body": "Uses min-heap. Distances initialized to infinity except source = 0.",
            },
        ],
        code_example=_code(
            "import heapq\ndef dijkstra(graph, start):\n    dist = {u: float('inf') for u in graph}\n    dist[start] = 0\n    pq = [(0, start)]\n    while pq:\n        d, u = heapq.heappop(pq)\n        if d > dist[u]: continue\n        for v, w in graph[u].items():\n            if dist[u] + w < dist[v]:\n                dist[v] = dist[u] + w\n                heapq.heappush(pq, (dist[v], v))\n    return dist"
        ),
        common_mistakes=[
            {"mistake": "Using with negative weights", "fix": "Dijkstra doesn't work with negative weights."},
        ],
        exercise={
            "description": "Dijkstra's from 'A' in graph {'A': {'B': 1, 'C': 4}, 'B': {'C': 2}, 'C': {}}.",
            "starter_code": "graph = {'A': {'B': 1, 'C': 4}, 'B': {'C': 2}, 'C': {}}\n# TODO dijkstra(graph, 'A')",
            "hints": "dist['A'] = 0, dist['B'] = 1, dist['C'] = 3",
            "expected_output": "{'A': 0, 'B': 1, 'C': 3}",
        },
        quiz={
            "question": "Dijkstra's doesn't work with?",
            "options": ["negative weights", "positive weights", "zero weights", "nothing"],
            "correct": 0,
            "explanation": "Dijkstra's doesn't work with negative weights.",
        },
        key_takeaways=[
            "Dijkstra's finds shortest path from source",
            "Uses min-heap",
            "Doesn't work with negative weights",
        ],
        next_steps="DSA batch 3 complete.",
    ),
    _lesson(
        lesson_id="dsa-l03-05",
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
        lesson_id="dsa-l03-05",
        theory=(
            "Graph: vertices V and edges E. Adjacency list/matrix. BFS/DFS O(V + E)."
        ),
        analogy=(
            "Graph is like cities connected by roads."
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
        next_steps="DSA batch 3 complete.",
    ),
    _lesson(
        lesson_id="dsa-l03-05",
        theory=(
            "Heap: complete binary tree, parent >= children (max-heap). "
            "Insert/extract-max O(log n)."
        ),
        analogy=(
            "Heap is like tournament bracket — winner (max) at root."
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
        next_steps="DSA batch 3 complete.",
    ),
    _lesson(
        lesson_id="dsa-l03-05",
        theory=(
            "Graph: vertices V and edges E. Adjacency list/matrix. BFS/DFS O(V + E)."
        ),
        analogy=(
            "Graph is like cities connected by roads."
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
        next_steps="DSA batch 3 complete.",
    ),
]))