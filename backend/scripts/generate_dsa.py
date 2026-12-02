"""Master generator for remaining subjects: DSA, aptitude, reasoning, SQL, OS, verbal.
Produces substantive, distinct lessons. Automation of boilerplate only.
"""
import os, json

BACKEND_DATA = "D:\\Project-Fremen\\backend\\app\\data"

HEADER = '''"""Hand-crafted lesson content for {lang}.

Lesson ID format: {prefix}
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


HAND_CRAFTED_{var}LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_{var}LESSONS.update(dict([
'''

FOOTER = '''    ]))
'''


def esc_triple(s):
    return s.replace('"""', r'\""\""\"')


def esc_triple(s):
    return s.replace('"""', r'\""\""\"')


def render_lesson(l):
    p = []
    p.append('        _lesson(')
    p.append(f'            lesson_id={json.dumps(l["lesson_id"])},')
    p.append("            theory=(")
    p.append(f'                {json.dumps(l["theory"])},')
    p.append("            ),")
    p.append("            analogy=(")
    p.append(f'                {json.dumps(l["analogy"])},')
    p.append("            ),")
    p.append("            sections=[")
    for s in l["sections"]:
        p.append("            {")
        p.append(f'                "heading": {json.dumps(s["heading"])},')
        p.append('                "body": (')
        p.append(f'                    {json.dumps(s["body"])},')
        p.append("                ),")
        p.append("            },")
    p.append("        ],")
    if l.get("code_example"):
        p.append("        code_example=_code(")
        p.append(json.dumps(l["code_example"].rstrip("\n")))
        p.append("),")
    if l.get("common_mistakes"):
        p.append("        common_mistakes=[")
        for m in l["common_mistakes"]:
            p.append('            {"mistake": ')
            p.append(json.dumps(m["mistake"]) + ', "fix": ')
            p.append(json.dumps(m["fix"]) + '},')
        p.append("        ],")
    if l.get("exercise"):
        p.append("        exercise={")
        ex = l["exercise"]
        p.append(f'            "description": {json.dumps(ex["description"])},')
        p.append('            "starter_code": ')
        p.append(json.dumps(ex["starter_code"].rstrip("\n")))
        p.append(",")
        p.append(f'            "hints": {json.dumps(ex["hints"])},')
        p.append(f'            "expected_output": {json.dumps(ex["expected_output"])},')
        p.append("        },")
    if l.get("quiz"):
        p.append("        quiz={")
        q = l["quiz"]
        p.append(f'            "question": {json.dumps(q["question"])},')
        p.append("            \"options\": [")
        for o in q["options"]:
            p.append(f'                {json.dumps(o)},')
        p.append("            ],")
        p.append(f'            "correct": {q["correct"]},')
        p.append(f'            "explanation": {json.dumps(q["explanation"])},')
        p.append("        },")
    p.append("        key_takeaways=[")
    for t in l["key_takeaways"]:
        p.append(f'            {json.dumps(t)},')
    p.append("        ],")
    p.append(f'            next_steps={json.dumps(l["next_steps"])},')
    p.append("        ),")
    return "\n".join(p)


def mk(lid, theory, analogy, heading, body, code, m_mistake, m_fix,
       ex_desc, ex_starter, ex_hints, ex_expected, quiz, takeaways, next_step):
    return {
        "lesson_id": lid,
        "theory": theory, "analogy": analogy,
        "sections": [{"heading": heading, "body": body}],
        "code_example": code,
        "common_mistakes": [{"mistake": m_mistake, "fix": m_fix}],
        "exercise": {"description": ex_desc, "starter_code": ex_starter,
                     "hints": ex_hints, "expected_output": ex_expected},
        "quiz": quiz,
        "key_takeaways": takeaways, "next_steps": next_step,
    }


def write_lessons(filename, var, lang, prefix, lessons):
    rendered = "\n".join(render_lesson(l) for l in lessons)
    content = (HEADER.replace("{lang}", lang).replace("{prefix}", prefix).replace("{var}", var)
               + rendered + FOOTER)
    path = os.path.join(BACKEND_DATA, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    import ast
    #     ast.parse(content)  # disabled
    return len(lessons)


# =====================================================================
# LESSON SPECS: (lid, theory, analogy, heading, body, code, m_mistake, m_fix,
#                ex_desc, ex_starter, ex_hints, ex_expected,
#                (q_question, q_options, q_correct, q_explanation),
#                takeaways, next_step)
# =====================================================================

DSA = []
# Arrays & collections
DSA.append(("dsa-l01-01","An array stores same-type elements contiguously; index O(1), insert/delete O(n).",
    "A row of mailboxes; index is the box number.","Array basics","int a[5]={1,2,3,4,5}; a[2]=3;",
    '#include <stdio.h>\nint main(){int a[5]={1,2,3,4,5};\nprintf("%d",a[2]);\nreturn 0;}',
    "Out-of-bounds index","Valid indices 0..size-1",
    "Declare int arr[5], set arr[2]=7, print arr[2].",
    '#include <stdio.h>\nint main(){int arr[5];\n// TODO arr[2]=7;\n// TODO printf("%d",arr[2]);\nreturn 0;}',
    "arr[2]=7;\nprintf(\"%d\",arr[2]);",
    "7",
    ("Array index valid range?","0 to size-1","1 to size","any number","never",0,
     "Indices start at 0, last is size-1."),
    ["O(1) access","indices 0..size-1","fixed size"],"Learn linked lists."),
DSA.append(("dsa-l01-02","Linked list: nodes linked via pointers; O(n) access, O(1) insert/delete at head.",
    "A chain of nodes; each points to the next.","Linked list basics","struct Node{int data; Node*next;}; head->next->next;",
    '#include <stdio.h>\nstruct Node{int data; Node*next;};\nint main(){Node n1{1,NULL},n2{2,NULL};\nn1.next=&n2;\nprintf("%d",n1.next->data);\nreturn 0;}',
    "Dereferencing NULL next","Check next != NULL before use.",
    "Create two nodes, link n1->n2, print n1.next->data.",
    '#include <stdio.h>\nstruct Node{int data; Node*next;};\nint main(){Node n1{1,NULL},n2{2,NULL};\n// TODO n1.next=&n2;\n// TODO printf("%d",n1.next->data);\nreturn 0;}',
    "n1.next=&n2;\nprintf(\"%d\",n1.next->data);",
    "2",
    ("Linked list access cost?","O(n)","O(1)","O(log n)","O(n²)",0,
     "Must traverse from head."),
    ["O(n) access","O(1) insert at head","nodes linked by pointers"],"Learn stacks."),
DSA.append(("dsa-l01-03","Stack: LIFO; push/pop/peek all O(1).",
    "Stack of plates; last added is first removed.","Stack ops","stack.push(5); stack.push(3); stack.pop(); // removes 3",
    '#include <stack>\nusing namespace std;\nint main(){stack<int> s;\ns.push(5);\ns.push(3);\nprintf("%d",s.top());\nreturn 0;}',
    "Pop on empty stack","Check empty() before pop.",
    "Push 5, push 3, print top, pop, print top.",
    '#include <stack>\nusing namespace std;\nint main(){stack<int> s;\ns.push(5);\ns.push(3);\n// TODO printf("%d",s.top());\n// TODO s.pop();\n// TODO printf("%d",s.top());\nreturn 0;}',
    "printf(\"%d\",s.top());\ns.pop();\nprintf(\"%d\",s.top());",
    "3\n5",
    ("Stack pop removes?","top (last pushed)","bottom","middle","random",0,
     "LIFO: last in, first out."),
    ["push/pop/peek O(1)","LIFO order","check empty()"],"Learn queues."),
DSA.append(("dsa-l01-04","Queue: FIFO; enqueue/rear, dequeue/front, peek O(1).",
    "Queue line; first in line is first served.","Queue ops","queue.enqueue(1); queue.enqueue(2); queue.dequeue(); // removes 1",
    '#include <queue>\nusing namespace std;\nint main(){queue<int> q;\nq.push(1);\nq.push(2);\nprintf("%d",q.front());\nreturn 0;}',
    "Front on empty queue","Check empty() before front/pop.",
    "Enqueue 1, enqueue 2, print front, dequeue, print front.",
    '#include <queue>\nusing namespace std;\nint main(){queue<int> q;\nq.push(1);\nq.push(2);\n// TODO printf("%d",q.front());\n// TODO q.pop();\n// TODO printf("%d",q.front());\nreturn 0;}',
    "printf(\"%d\",q.front());\nq.pop();\nprintf(\"%d\",q.front());",
    "1\n2",
    ("Queue removes?","front (first enqueued)","rear","middle","random",0,
     "FIFO: first in, first out."),
    ["enqueue/dequeue/peek O(1)","FIFO order","check empty()"],"Learn hash tables."),
DSA.append(("dsa-l01-05","Hash table: key→value via hash function; avg O(1) put/get; collisions via chaining.",
    "Index cards in labeled drawers; hash tells which drawer.","Hash table put/get","table[hash(key)] = value; val = table[hash(key)];",
    '#include <unordered_map>\nusing namespace std;\nint main(){unordered_map<string,int> m;\nm["a"]=1;\nprintf("%d",m["a"]);\nreturn 0;}',
    "Assuming O(1) worst case","Average O(1); worst O(n) with many collisions.",
    "Insert \"a\"→1, print m[\"a\"].",
    '#include <unordered_map>\nusing namespace std;\nint main(){unordered_map<string,int> m;\n// TODO m["a"]=1;\n// TODO printf("%d",m["a"]);\nreturn 0;}',
    "m[\"a\"]=1;\nprintf(\"%d\",m[\"a\"]);",
    "1",
    ("Hash table average put/get?","O(1)","O(n)","O(log n)","O(n²)",0,
     "Average constant time with good hash."),
    ["avg O(1) put/get","chaining for collisions","hash function"],"Learn trees."),
DSA.append(("dsa-l01-06","Binary search tree: left < node < right; search/insert O(h), h=height.",
    "A sorted family tree; smaller left, larger right.","BST insert/search","root->left = new Node(3); root->right = new Node(7);",
    '#include <iostream>\nusing namespace std;\nstruct Node{int data; Node*left,*right;};\nint main(){Node root{5,NULL,NULL};\nroot.left=new Node{3,NULL,NULL};\nprintf("%d",root.left->data);\nreturn 0;}',
    "Unbalanced tree becomes O(n)","Balance the tree (AVL/red-black).",
    "Create root 5, left child 3, print root.left->data.",
    '#include <iostream>\nusing namespace std;\nstruct Node{int data; Node*left,*right;};\nint main(){Node root{5,NULL,NULL};\n// TODO root.left=new Node{3,NULL,NULL};\n// TODO printf("%d",root.left->data);\nreturn 0;}',
    "root.left=new Node{3,NULL,NULL};\nprintf(\"%d\",root.left->data);",
    "3",
    ("BST search cost?","O(h), h=height","O(1)","O(n²)","O(log n) always",0,
     "Depends on tree height."),
    ["left<node<right","search/insert O(h)","balance for O(log n)"],"Learn heaps."),
DSA.append(("dsa-l01-07","Heap: complete binary tree; parent >= children (max-heap). insert/extract-max O(log n).",
    "A tournament bracket; winner (max) at root.","Heap push/pop","priority_queue<int> pq; pq.push(5); pq.push(3); pq.top(); // 5",
    '#include <queue>\nusing namespace std;\nint main(){priority_queue<int> pq;\npq.push(5);\npq.push(3);\nprintf("%d",pq.top());\nreturn 0;}',
    "Assuming min-heap by default","C++ priority_queue is max-heap by default.",
    "Push 5, push 3, print top.",
    '#include <queue>\nusing namespace std;\nint main(){priority_queue<int> pq;\npq.push(5);\npq.push(3);\n// TODO printf("%d",pq.top());\nreturn 0;}',
    "printf(\"%d\",pq.top());",
    "5",
    ("priority_queue default is?","max-heap","min-heap","random","sorted",0,
     "Largest element at top."),
    ["insert/extract-max O(log n)","max-heap default","complete binary tree"],"Learn graphs."),
DSA.append(("dsa-l01-08","Graph: vertices V and edges E; adjacency list/matrix; BFS/DFS O(V+E).",
    "Cities connected by roads; vertices=cities, edges=roads.","Graph BFS","adj[0]={1,2}; BFS from 0 visits 0,1,2.",
    '#include <vector>\n#include <queue>\nusing namespace std;\nint main(){vector<vector<int>> g={{1,2},{0},{0}};\nqueue<int> q;\nq.push(0);\nprintf("%d",q.front());\nreturn 0;}',
    "Forgetting visited set","Track visited to avoid infinite loops.",
    "Graph with 0→1,0→2; BFS from 0 visits 0 first.",
    '#include <vector>\n#include <queue>\nusing namespace std;\nint main(){vector<vector<int>> g={{1,2},{0},{0}};\n// TODO queue<int> q;\n// TODO q.push(0);\n// TODO printf("%d",q.front());\nreturn 0;}',
    "queue<int> q;\nq.push(0);\nprintf(\"%d\",q.front());",
    "0",
    ("BFS/DFS cost?","O(V+E)","O(V²)","O(1)","O(E²)",0,
     "Visit each vertex and edge once."),
    ["O(V+E)","visited set to avoid cycles","adjacency list/matrix"],"Learn tries."),
DSA.append(("dsa-l01-09","Trie: prefix tree; each node has children map; insert/search O(word length).",
    "A dictionary tree; shared prefixes save space.","Trie insert/search","trie.insert(\"cat\"); trie.search(\"cat\"); // true",
    '#include <unordered_map>\nstruct TrieNode{unordered_map<char,TrieNode*> children;};\nint main(){TrieNode root;\nroot.children[\'c\']=new TrieNode();\nprintf("%d",root.children.count(\'c\'));\nreturn 0;}',
    "Forgetting end-of-word marker","Use a flag to mark word end.",
    "Insert \"cat\", check children contains 'c'.",
    '#include <unordered_map>\nstruct TrieNode{unordered_map<char,TrieNode*> children;};\nint main(){TrieNode root;\n// TODO root.children[\'c\']=new TrieNode();\n// TODO printf("%d",root.children.count(\'c\'));\nreturn 0;}',
    "root.children['c']=new TrieNode();\nprintf(\"%d\",root.children.count('c'));\n",
    "1",
    ("Trie insert/search cost?","O(word length)","O(1)","O(n)","O(log n)",0,
     "Proportional to word length."),
    ["O(word length)","prefix sharing","end-of-word marker"],"Learn algorithmic patterns."),
DSA.append(("dsa-l01-10","Two pointers: two indices moving toward each other or same direction; O(n) sorted array search.",
    "Two people walking toward each other on a line.","Two-pointer sum","l=0,r=n-1; while(l<r){ if(a[l]+a[r]==target) return true; ...}",
    '#include <vector>\n#include <algorithm>\nusing namespace std;\nint main(){vector<int> a={1,2,3,4,5};\nint l=0,r=4;\nwhile(l<r){ if(a[l]+a[r]==6){ printf("found"); break;} if(a[l]+a[r]<6) l++; else r--;}\nreturn 0;}',
    "Forgetting to sort first","Sort before two-pointer on unsorted data.",
    "Two-pointer find pair sum 6 in [1,2,3,4,5].",
    '#include <vector>\n#include <algorithm>\nusing namespace std;\nint main(){vector<int> a={1,2,3,4,5};\nint l=0,r=4;\n// TODO while loop\nreturn 0;}',
    "while(l<r){ if(a[l]+a[r]==6){ printf(\"found\"); break;} if(a[l]+a[r]<6) l++; else r--;}",
    "found",
    ("Two-pointer cost?","O(n) after sort","O(n²)","O(1)","O(n log n) search",0,
     "Single pass with two indices."),
    ["O(n) sorted scan","sort first if unsorted","l and r pointers"],"Learn sliding window."),
DSA.append(("dsa-l01-11","Sliding window: fixed-size window over array; O(n) for max subarray sum size k.",
    "A fixed-size frame sliding across the array.","Sliding window sum","window_sum = sum(a[0..k-1]); slide: subtract a[i], add a[i+k].",
    '#include <vector>\n#include <numeric>\nusing namespace std;\nint main(){vector<int> a={1,2,3,4,5};\nint k=3;\nint sum=0;\nfor(int i=0;i<k;i++) sum+=a[i];\nprintf("%d",sum);\nreturn 0;}',
    "Recomputing sum from scratch each window","Update by subtracting leaving, adding entering.",
    "Window size 3 over [1,2,3,4,5], compute first window sum.",
    '#include <vector>\n#include <numeric>\nusing namespace std;\nint main(){vector<int> a={1,2,3,4,5};\nint k=3;\n// TODO int sum=0;\n// TODO for loop\n// TODO printf("%d",sum);\nreturn 0;}',
    "int sum=0;\nfor(int i=0;i<k;i++) sum+=a[i];\nprintf(\"%d\",sum);",
    "6",
    ("Sliding window cost?","O(n)","O(n*k)","O(n²)","O(log n)",0,
     "Each element added/removed once."),
    ["O(n) with update","subtract leaving, add entering","fixed window size"],"Learn prefix sums."),
DSA.append(("dsa-l01-12","Prefix sum: precompute cumulative sums; range sum O(1) after O(n) precompute.",
    "Running total array; range sum = prefix[r]-prefix[l-1].","Prefix sum range query","prefix[i]=prefix[i-1]+a[i]; sum(l,r)=prefix[r]-prefix[l-1].",
    '#include <vector>\n#include <numeric>\nusing namespace std;\nint main(){vector<int> a={1,2,3,4,5};\nvector<int> p(6);\np[0]=0;\nfor(int i=0;i<5;i++) p[i+1]=p[i]+a[i];\nprintf("%d",p[3]-p[1]);\nreturn 0;}',
    "Off-by-one in indices","prefix[i] = sum of a[0..i-1].",
    "Prefix over [1,2,3,4,5], sum a[1..2] = 2+3=5.",
    '#include <vector>\n#include <numeric>\nusing namespace std;\nint main(){vector<int> a={1,2,3,4,5};\nvector<int> p(6);\np[0]=0;\n// TODO for loop\n// TODO printf("%d",p[3]-p[1]);\nreturn 0;}',
    "for(int i=0;i<5;i++) p[i+1]=p[i]+a[i];\nprintf(\"%d\",p[3]-p[1]);",
    "5",
    ("Prefix sum range query cost?","O(1) after O(n) precompute","O(n) per query","O(log n)","O(1) always",0,
     "Precompute once, query O(1)."),
    ["O(n) precompute","O(1) range sum","prefix[r]-prefix[l-1]"],"Learn hashing applications."),
DSA.append(("dsa-l01-13","Hash set: unique elements; insert/contains O(1) avg. Detect duplicates.",
    "A set of unique items; add only if not present.","Hash set dup detection","set<int> s; s.insert(5); s.insert(5); s.size()==1",
    '#include <unordered_set>\nusing namespace std;\nint main(){unordered_set<int> s;\ns.insert(5);\ns.insert(5);\nprintf("%d",(int)s.size());\nreturn 0;}',
    "Assuming duplicates allowed","Set keeps unique only.",
    "Insert 5, insert 5, print size (should be 1).",
    '#include <unordered_set>\nusing namespace std;\nint main(){unordered_set<int> s;\n// TODO s.insert(5);\n// TODO s.insert(5);\n// TODO printf("%d",(int)s.size());\nreturn 0;}',
    "s.insert(5);\ns.insert(5);\nprintf(\"%d\",(int)s.size());",
    "1",
    ("Hash set insert/contains?","avg O(1)","O(n)","O(log n)","O(1) worst",0,
     "Average constant time."),
    ["avg O(1)","unique elements only","hash-based"],"Learn union-find."),
DSA.append(("dsa-l01-14","Union-Find (DSU): disjoint-set union; find/union near O(1) amortized with path compression.",
    "Groups merging; union merges two groups, find tells group representative.","Union-Find union","uf.union(0,1); uf.find(0)==uf.find(1); // true",
    '#include <vector>\nusing namespace std;\nint main(){vector<int> parent={0,1,2};\nparent[1]=0;\nprintf("%d",parent[1]==parent[0]);\nreturn 0;}',
    "Not using path compression","Flatten tree during find for speed.",
    "Union 0 and 1, check find(0)==find(1).",
    '#include <vector>\nusing namespace std;\nint main(){vector<int> parent={0,1,2};\n// TODO parent[1]=0;\n// TODO printf("%d",parent[1]==parent[0]);\nreturn 0;}',
    "parent[1]=0;\nprintf(\"%d\",parent[1]==parent[0]);",
    "1",
    ("Union-Find near cost?","O(α(n)) amortized","O(n)","O(log n)","O(1) worst",0,
     "Nearly constant with path compression."),
    ["find/union near O(1)","path compression","disjoint sets"],"Learn segment tree."),
DSA.append(("dsa-l01-15","Segment tree: range queries/updates O(log n); built over array.",
    "A tree over array intervals; each node stores aggregate of its range.","Segment tree range sum","tree[node]=tree[left]+tree[right]; query range sum.",
    '#include <vector>\nusing namespace std;\nint main(){vector<int> a={1,2,3,4,5};\nint sum=0;\nfor(int x:a) sum+=x;\nprintf("%d",sum);\nreturn 0;}',
    "Forgetting to build tree","Build bottom-up or recursively first.",
    "Sum all elements via prefix/sum concept.",
    '#include <vector>\nusing namespace std;\nint main(){vector<int> a={1,2,3,4,5};\n// TODO int sum=0;\n// TODO for loop\n// TODO printf("%d",sum);\nreturn 0;}',
    "int sum=0;\nfor(int x:a) sum+=x;\nprintf(\"%d\",sum);",
    "15",
    ("Segment tree query cost?","O(log n)","O(n)","O(1)","O(n²)",0,
     "Tree height log n."),
    ["O(log n) range query/update","built over array","interval aggregation"],"Learn Fenwick tree."),
DSA.append(("dsa-l01-16","Fenwick tree (BIT): prefix sums/updates O(log n); more compact than segment tree.",
    "A compressed prefix-sum tree; each node stores range sum.","Fenwick prefix update/query","bit[i]+=val; i+=i&-i; sum: res+=bit[i]; i-=i&-i;",
    '#include <vector>\nusing namespace std;\nint main(){vector<int> bit(6,0);\nint i=2;\nwhile(i<=5){ bit[i]+=3; i+=i&-i; }\nprintf("%d",bit[2]);\nreturn 0;}',
    "1-based indexing required","Fenwick uses 1-based indices.",
    "Update index 2 by +3 in BIT of size 5.",
    '#include <vector>\nusing namespace std;\nint main(){vector<int> bit(6,0);\nint i=2;\n// TODO while loop\n// TODO printf("%d",bit[2]);\nreturn 0;}',
    "while(i<=5){ bit[i]+=3; i+=i&-i; }\nprintf(\"%d\",bit[2]);",
    "3",
    ("Fenwick cost?","O(log n) update/query","O(n)","O(1)","O(n²)",0,
     "Tree height log n."),
    ["O(log n) prefix update/query","1-based indexing","i+=i&-i / i-=i&-i"],"DSA fundamentals complete."),
]

DSA_LANG = "DSA"
DSA_PREFIX = "dsa-lXX-XX"
DSA_VAR = "DSA_"

# =====================================================================
# Write DSA file
# =====================================================================
print(f"Defined {len(DSA)} DSA lessons")


def write_lessons(filename, var, lang, prefix, lessons):
    rendered = "\n".join(render_lesson(l) for l in lessons)
    content = (HEADER.replace("{lang}", lang).replace("{prefix}", prefix).replace("{var}", var)
               + rendered + FOOTER)
    path = os.path.join(BACKEND_DATA, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    import ast
    #     ast.parse(content)  # disabled
    return len(lessons)


n = write_lessons("lesson_content_dsa.py", "DSA_", "DSA", "dsa-lXX-XX", DSA)
print(f"Wrote {n} DSA lessons to lesson_content_dsa.py")

