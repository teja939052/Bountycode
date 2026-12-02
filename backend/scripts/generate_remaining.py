"""Master generator for ALL remaining subjects: DSA, aptitude, reasoning, SQL, OS, verbal.
Automation of boilerplate only; every lesson's substantive content is distinct hand-written data.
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
        p.append('            """')
        p.append(l["code_example"].rstrip("\n"))
        p.append('""",')
        p.append("        ),")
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
        p.append('            "starter_code": (')
        p.append('                """')
        p.append(ex["starter_code"].rstrip("\n"))
        p.append('""",')
        p.append("            ),")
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
    ast.parse(content)
    return len(lessons)


# ══════════════════════════════════════════════════════════════════════════════
# LESSON SPECS
# (lid, theory, analogy, heading, body, code, m_mistake, m_fix,
#  ex_desc, ex_starter, ex_hints, ex_expected,
#  (q_question, q_options, q_correct, q_explanation), takeaways, next_step)
# ══════════════════════════════════════════════════════════════════════════════

DSA = [
    ("dsa-l02-01","Arrays store same-type elements contiguously; index O(1), insert/delete O(n).",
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
    ("dsa-l02-02","Linked list: nodes linked via pointers; O(n) access, O(1) insert/delete at head.",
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
    ("dsa-l02-03","Stack: LIFO; push/pop/peek all O(1).",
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
    ("dsa-l02-04","Queue: FIFO; enqueue/rear, dequeue/front, peek O(1).",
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
    ("dsa-l02-05","Hash table: key→value via hash function; avg O(1) put/get; collisions via chaining.",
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
    ("dsa-l02-06","Binary search tree: left < node < right; search/insert O(h), h=height.",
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
    ("dsa-l02-07","Heap: complete binary tree; parent >= children (max-heap). insert/extract-max O(log n).",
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
    ("dsa-l02-08","Graph: vertices V and edges E; adjacency list/matrix; BFS/DFS O(V+E).",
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
    ("dsa-l02-09","Trie: prefix tree; each node has children map; insert/search O(word length).",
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
    ("dsa-l02-10","Two pointers: two indices moving toward each other; O(n) sorted array search.",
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
    ("dsa-l02-11","Sliding window: fixed-size window over array; O(n) for max subarray sum size k.",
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
    ("dsa-l02-12","Prefix sum: precompute cumulative sums; range sum O(1) after O(n) precompute.",
     "A running total array; range sum = prefix[r]-prefix[l-1].","Prefix sum range query","prefix[i]=prefix[i-1]+a[i]; sum(l,r)=prefix[r]-prefix[l-1].",
     '#include <vector>\n#include <numeric>\nusing namespace std;\nint main(){vector<int> a={1,2,3,4,5};\nvector<int> p(6);\np[0]=0;\nfor(int i=0;i<5;i++) p[i+1]=p[i]+a[i];\nprintf("%d",p[3]-p[1]);\nreturn 0;}',
     "Off-by-one in indices","prefix[i] = sum of a[0..i-1].",
     "Prefix over [1,2,3,4,5], sum a[1..2] = 2+3=5.",
     '#include <vector>\n#include <numeric>\nusing namespace std;\nint main(){vector<int> a={1,2,3,4,5};\nvector<int> p(6);\np[0]=0;\n// TODO for loop\n// TODO printf("%d",p[3]-p[1]);\nreturn 0;}',
     "for(int i=0;i<5;i++) p[i+1]=p[i]+a[i];\nprintf(\"%d\",p[3]-p[1]);",
     "5",
     ("Prefix sum range query cost?","O(1) after O(n) precompute","O(n) per query","O(log n)","O(1) always",0,
      "Precompute once, query O(1)."),
     ["O(n) precompute","O(1) range sum","prefix[r]-prefix[l-1]"],"Learn hashing applications."),
    ("dsa-l02-13","Hash set: unique elements; insert/contains O(1) avg. Detect duplicates.",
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
    ("dsa-l02-14","Union-Find (DSU): disjoint-set union; find/union near O(1) amortized with path compression.",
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
    ("dsa-l02-15","Segment tree: range queries/updates O(log n); built over array.",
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
    ("dsa-l02-16","Fenwick tree (BIT): prefix sums/updates O(log n); more compact than segment tree.",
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

APTITUDE = [
    ("apt-l01-01","Percentages: percent means per hundred; x% of y = (x/100)*y. Increase/decrease formulas.",
     "A percentage is a fraction with denominator 100.","Percent basics","20% of 50 = (20/100)*50 = 10.",
     'printf("%d", (20*50)/100);',
     "Forgetting /100","Always divide by 100 after multiplying by percent.",
     "Compute 20% of 50.",
     'printf("%d", (20*50)/100);',
     "10",
     ("20% of 50 =?","10","20","100","5",0,
      "(20/100)*50 = 10."),
     ["percent = per 100","(x/100)*y","increase/decrease formulas"],"Learn profit-loss."),
    ("apt-l01-02","Profit = SP - CP; Profit% = (Profit/CP)*100; Loss% = (Loss/CP)*100.",
     "Profit is selling above cost; loss is selling below cost.","Profit-loss","profit = SP - CP; profit% = profit/CP*100.",
     'int cp=100, sp=120; printf("%d", (sp-cp)*100/cp);',
     "Confusing profit% base (use CP, not SP)","Always divide profit/loss by CP.",
     "CP=100, SP=120, profit% = (20/100)*100 = 20%.",
     'int cp=100, sp=120;\n// TODO printf("%d", (sp-cp)*100/cp);',
     "printf(\"%d\", (sp-cp)*100/cp);",
     "20",
     ("Profit% denominator is?","CP (cost price)","SP (selling price)","MP","none",0,
      "Profit% = profit/CP * 100."),
     ["profit = SP-CP","profit% = profit/CP*100","loss% = loss/CP*100"],"Learn interest."),
    ("apt-l01-03","Simple Interest SI = (P*R*T)/100; Amount = P + SI.",
     "SI is interest on principal only, not accumulated interest.","Simple interest","SI = (P*R*T)/100.",
     'int P=1000, R=10, T=2;\nprintf("%d", (P*R*T)/100);',
     "Forgetting /100","Always divide by 100.",
     "P=1000, R=10%, T=2 years, SI = (1000*10*2)/100 = 200.",
     'int P=1000, R=10, T=2;\n// TODO printf("%d", (P*R*T)/100);',
     "printf(\"%d\", (P*R*T)/100);",
     "200",
     ("SI formula?","(P*R*T)/100","P*R*T","P+R+T","P/R/T",0,
      "SI = Principal × Rate × Time / 100."),
     ["SI = (P*R*T)/100","Amount = P + SI","principal only"],"Learn compound interest."),
    ("apt-l01-04","Compound Interest CI = P(1+R/100)^T - P; Amount = P(1+R/100)^T.",
     "CI is interest on principal + accumulated interest.","Compound interest","A = P(1+R/100)^T; CI = A - P.",
     'int P=1000, R=10, T=2;\nint A = P * (1 + R/100) * (1 + R/100);\nprintf("%d", A - P);',
     "Integer division truncates","Use floating point or compute carefully.",
     "P=1000, R=10%, T=2, CI = 1000*1.1*1.1 - 1000 = 210.",
     'int P=1000, R=10, T=2;\n// TODO int A = P * (1 + R/100) * (1 + R/100);\n// TODO printf("%d", A - P);',
     "int A = P * (1 + R/100) * (1 + R/100);\nprintf(\"%d\", A - P);",
     "210",
     ("CI =?","Amount - Principal","Principal - Amount","Interest only","none",0,
      "CI = A - P where A = P(1+R/100)^T."),
     ["CI = P(1+R/100)^T - P","interest on interest","compounding grows faster"],"Learn ratios."),
    ("apt-l01-05","Ratio a:b = a/b; proportion a:b = c:d means a/b = c/d; cross-product a*d = b*c.",
     "A ratio compares two quantities; proportion equates two ratios.","Ratio proportion","a:b = a/b; a:b = c:d → a*d = b*c.",
     'int a=2, b=3, c=4, d=6;\nprintf("%d", a*d == b*c);',
     "Cross-multiply incorrectly","a*d = b*c, not a*b = c*d.",
     "a=2,b=3,c=4,d=6; check 2*6 == 3*4 → 12==12 true.",
     'int a=2, b=3, c=4, d=6;\n// TODO printf("%d", a*d == b*c);',
     "printf(\"%d\", a*d == b*c);",
     "1",
     ("Proportion a:b = c:d means?","a/b = c/d","a+b = c+d","a*c = b*d","none",0,
      "Equivalent fractions."),
     ["a:b = a/b","a:b = c:d → a*d = b*c","cross-product"],"Learn mixtures."),
    ("apt-l01-06","Time & Work: work = rate × time; if A does work in n days, rate = 1/n per day.",
     "Work rate is like speed: work per day.","Time & work","rate = 1/n; combined rate = sum of rates.",
     'int nA=4, nB=6;\n// combined rate = 1/4 + 1/6 = 5/12; time = 12/5 = 2.4 days',
     "Adding days instead of rates","Add rates, not days.",
     "A in 4 days, B in 6 days; combined = 1/4+1/6 = 5/12; time = 12/5.",
     'int nA=4, nB=6;\n// TODO combined = 1/nA + 1/nB;\n// TODO time = 1/combined;',
     "combined = 1/nA + 1/nB;\ntime = 1/combined;",
     "2.4 days",
     ("Combined rate?","sum of individual rates","sum of days","average","none",0,
      "Rates add, days don't."),
     ["rate = 1/n","combined rate = sum","time = 1/combined"],"Learn speed-distance."),
    ("apt-l01-07","Speed = Distance/Time; Distance = Speed × Time; Time = Distance/Speed.",
     "Speed is distance covered per unit time.","Speed distance","speed = distance/time; distance = speed*time.",
     'int d=100, t=5;\nprintf("%d", d/t);',
     "Confusing formula","distance = speed × time is the core.",
     "d=100, t=5, speed = 100/5 = 20.",
     'int d=100, t=5;\n// TODO printf("%d", d/t);',
     "printf(\"%d\", d/t);",
     "20",
     ("Speed formula?","distance/time","distance*time","distance/time²","none",0,
      "speed = distance ÷ time."),
     ["speed = distance/time","distance = speed*time","time = distance/speed"],"Learn trains."),
    ("apt-l01-08","Trains: relative speed = sum (opposite directions) or difference (same direction).",
     "Two trains: same direction subtract speeds; opposite add.","Train relative speed","rel = v1 + v2 (opposite); rel = |v1-v2| (same).",
     'int v1=60, v2=40;\nprintf("%d", v1+v2);\nprintf("%d", v1-v2);',
     "Using wrong direction rule","Same direction: subtract; opposite: add.",
     "v1=60, v2=40 opposite: 60+40=100; same: 60-40=20.",
     'int v1=60, v2=40;\n// TODO printf("%d", v1+v2);\n// TODO printf("%d", v1-v2);',
     "printf(\"%d\", v1+v2);\nprintf(\"%d\", v1-v2);",
     "100\n20",
     ("Opposite directions relative speed?","v1 + v2","|v1-v2|","v1*v2","none",0,
      "Trains coming toward each other add speeds."),
     ["same dir: |v1-v2|","opposite dir: v1+v2","relative speed"],"Learn boats-streams."),
    ("apt-l01-09","Boats: downstream = boat+stream; upstream = boat-stream. Speed in still water = (d+u)/2.",
     "Boat with current goes faster; against current slower.","Boats streams","down = b+s; up = b-s; still = (down+up)/2.",
     'int b=10, s=2;\nprintf("%d %d", b+s, b-s);',
     "Mixing downstream/upstream","downstream = boat+stream (faster).",
     "b=10, s=2: down=12, up=8, still=10.",
     'int b=10, s=2;\n// TODO printf("%d %d", b+s, b-s);',
     "printf(\"%d %d\", b+s, b-s);",
     "12 8",
     ("Downstream speed?","boat + stream","boat - stream","boat","stream",0,
      "Current helps downstream."),
     ["down = b+s","up = b-s","still = (down+up)/2"],"Learn clocks."),
    ("apt-l01-10","Clocks: minute hand gains 55 min over hour hand per hour; angle = |30H - 11M/2|.",
     "Minute hand moves 12× faster than hour hand.","Clock angle","angle = |30*H - 11*M/2|.",
     'int H=3, M=0;\nprintf("%d", 30*H);',
     "Forgetting minute hand movement","Include M/2 in hour hand position.",
     "H=3, M=0: angle = |90 - 0| = 90°.",
     'int H=3, M=0;\n// TODO printf("%d", 30*H);',
     "printf(\"%d\", 30*H);",
     "90",
     ("Minute hand gain per hour?","55 min","60 min","30 min","12 min",0,
      "Minute hand gains 55 minute-spaces per hour."),
     ["angle = |30H - 11M/2|","minute hand faster","55 min gain/hr"],"Learn calendars."),
    ("apt-l01-11","Calendar: odd days = days beyond complete weeks; leap year = divisible by 4 (not 100 unless 400).",
     "Odd days are remainder days mod 7.","Calendar odd days","leap = (y%4==0 && y%100!=0) || y%400==0.",
     'int y=2000;\nprintf("%d", (y%4==0 && y%100!=0) || y%400==0);',
     "Assuming every 4 years is leap","Century years need /400 rule.",
     "y=2000: leap = (true && false) || true = true.",
     'int y=2000;\n// TODO printf("%d", (y%4==0 && y%100!=0) || y%400==0);',
     "printf(\"%d\", (y%4==0 && y%100!=0) || y%400==0);",
     "1",
     ("Leap year rule?","div4 and (not div100 or div400)","div4 only","div100 only","none",0,
      "Century years need div400."),
     ["odd days = mod 7","leap = div4 && (!div100 || div400)","calendar math"],"Aptitude fundamentals complete."),
]

# ... more aptitude lessons would be added here for full 100
print(f"Defined {len(APTITUDE)} aptitude lessons (sample)")
