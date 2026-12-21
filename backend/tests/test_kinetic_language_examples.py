"""Execute the authored C/C++/Python/Java examples, never student-supplied code."""
import json
import os
import shutil
import subprocess
import sys

import pytest

from app.content.curriculum.kinetic_intake import INTAKE, load_kinetic_intake

PLAN = json.loads((INTAKE / "kinetic_curriculum_v2_plan.json").read_text(encoding="utf-8"))
ALL_LESSONS = load_kinetic_intake()
SUPPLEMENTAL_IDS = {slug for batch in PLAN.get("supplemental_batches", []) for slug in batch["lesson_ids"]}
LESSONS = {slug: row for slug, row in ALL_LESSONS.items() if slug not in SUPPLEMENTAL_IDS}
BATCH_IDS = [slug for batch in PLAN["production_batches"] for slug in batch["lesson_ids"]]
EXAMPLES = [
    (slug, index, case["code"], case["illustrative_output"])
    for slug in BATCH_IDS
    if LESSONS[slug]["worked_example"].get("code")
    for index, case in enumerate(LESSONS[slug]["worked_example"].get("teaching_cases") or [
        {"code": LESSONS[slug]["worked_example"]["code"],
         "illustrative_output": LESSONS[slug]["worked_example"]["expected_stdout"]}
    ])
]


@pytest.mark.parametrize("slug,index,code,expected", EXAMPLES, ids=[f"{s}-case{i}" for s,i,_,_ in EXAMPLES])
def test_language_worked_example(slug, index, code, expected, tmp_path):
    row = LESSONS[slug]
    example = row["worked_example"]
    run_language_example(row["language"], example["compile_standard"], code, expected, tmp_path, example.get("stdin", ""))


def run_language_example(language, standard, code, expected, tmp_path, stdin=""):
    if language == "python":
        source = tmp_path / "lesson.py"
        source.write_text(code, encoding="utf-8")
        result = subprocess.run([sys.executable, "-I", str(source)], input=stdin, capture_output=True,
                                text=True, timeout=5, cwd=tmp_path,
                                env={**os.environ, "LC_ALL": "C"})
        assert result.returncode == 0, result.stderr
        assert result.stdout == expected
        assert not result.stderr
        return
    if language == "java":
        javac = shutil.which("javac")
        java = shutil.which("java")
        assert javac and java, "JDK 17 is required for authored Java verification"
        source = tmp_path / "Main.java"
        source.write_text(code, encoding="utf-8")
        built = subprocess.run([javac, "--release", "17", "-encoding", "UTF-8", "-d", str(tmp_path), str(source)],
                               capture_output=True, text=True, timeout=20, cwd=tmp_path)
        assert built.returncode == 0, built.stderr
        result = subprocess.run([java, "-ea", "-cp", str(tmp_path), "Main"], input=stdin, capture_output=True,
                                text=True, timeout=5, cwd=tmp_path,
                                env={**os.environ, "LC_ALL": "C.UTF-8"})
        assert result.returncode == 0, result.stderr
        assert result.stdout == expected
        assert not result.stderr
        return
    assert language in {"c", "cpp"}, language
    is_cpp = language == "cpp"
    compiler = shutil.which("g++" if is_cpp else "gcc")
    assert compiler, "The mandatory compiler verification requires GCC and G++"
    source = tmp_path / ("lesson.cpp" if is_cpp else "lesson.c")
    binary = tmp_path / "lesson"
    source.write_text(code, encoding="utf-8")
    flags = ["-std=" + standard, "-Wall", "-Wextra", "-Wpedantic",
             "-Werror=format"]
    if not is_cpp:
        flags.extend(["-Werror=implicit-function-declaration", "-Werror=incompatible-pointer-types"])
    built = subprocess.run([compiler, *flags, str(source), "-o", str(binary)],
                           capture_output=True, text=True, timeout=15)
    assert built.returncode == 0, built.stderr
    result = subprocess.run([str(binary)], input=stdin,
                            capture_output=True, text=True, timeout=3,
                            cwd=tmp_path, env={**os.environ, "LC_ALL": "C"})
    assert result.returncode == 0, result.stderr
    assert result.stdout == expected
    assert not result.stderr


def test_c_separate_translation_unit_example(tmp_path):
    """Exercise the separate compilation transfer from the toolchain lessons."""
    cc = shutil.which("gcc")
    assert cc, "GCC is required"
    (tmp_path / "add.h").write_text("#ifndef ADD_H\n#define ADD_H\nint add(int, int);\n#endif\n")
    (tmp_path / "add.c").write_text('#include "add.h"\nint add(int a, int b) { return a+b; }\n')
    (tmp_path / "main.c").write_text('#include <stdio.h>\n#include "add.h"\nint main(void) { printf("%d\\n",add(3,8)); return 0; }\n')
    for name in ("add", "main"):
        subprocess.run([cc, "-std=c17", "-Wall", "-Wextra", "-Werror", "-c", name+".c",
                        "-o", name+".o"], cwd=tmp_path, check=True, capture_output=True, timeout=15)
    subprocess.run([cc, "main.o", "add.o", "-o", "linked"], cwd=tmp_path,
                   check=True, capture_output=True, timeout=15)
    result = subprocess.run([str(tmp_path / "linked")], cwd=tmp_path, check=True,
                            capture_output=True, text=True, timeout=3)
    assert result.stdout == "11\n"

# Lenses are not counted as newly authored units. Execute all variants independently.
LENS_EXAMPLES = [
    (slug, lang, lens["compile_standard"], index, case["code"], case["illustrative_output"])
    for slug, row in LESSONS.items()
    for lang, lens in row.get("worked_example", {}).get("language_lenses", {}).items()
    for index, case in enumerate(lens["teaching_cases"])
]


@pytest.mark.parametrize("slug,language,standard,index,code,expected", LENS_EXAMPLES,
                         ids=[f"{s}-{lang}-{i}" for s,lang,_,i,_,_ in LENS_EXAMPLES])
def test_multilingual_dsa_case(slug, language, standard, index, code, expected, tmp_path):
    run_language_example(language, standard, code, expected, tmp_path)


def test_multilingual_dsa_coverage_and_parity():
    coverage = json.loads((INTAKE / "kinetic_dsa_50_family_coverage.json").read_text(encoding="utf-8"))
    assert len(coverage["families"]) == len({f["family_id"] for f in coverage["families"]}) == 50
    assert all(set(f["existing_groups"]) <= {p["id"] for p in PLAN["patterns"]} for f in coverage["families"])
    from app.content.lesson_player_adapter import adapt_for_lesson_player
    from app.content.lesson_public import public_lesson_content
    from app.content.lesson_access import lesson_available
    assert len(coverage["language_contract"]["first_enriched_lesson_ids"]) == 10
    assert len(LENS_EXAMPLES) == 3360 + 32
    all_lens_ids = {slug for slug, row in LESSONS.items() if row.get("worked_example", {}).get("language_lenses")}
    assert set(coverage["language_contract"]["first_enriched_lesson_ids"]) <= all_lens_ids
    base_count = PLAN["progress"]["dsa_prerequisite_four_language_lessons"] + PLAN["progress"]["dsa_pattern_four_language_lessons"]
    closure_ids = {"kinetic.dsa.007.v1", "kinetic.dsa.009.v1", "kinetic.dsa.047.v1", "kinetic.dsa.051.v1"}
    assert closure_ids <= all_lens_ids
    assert len(all_lens_ids - closure_ids) == base_count == 420
    assert len(all_lens_ids) == 424
    for slug in sorted(all_lens_ids):
        row = LESSONS[slug]
        lenses = row["worked_example"]["language_lenses"]
        assert set(lenses) == {"c", "cpp", "python", "java"}
        reference = [(c["label"], c["illustrative_output"]) for c in lenses["python"]["teaching_cases"]]
        assert all([(c["label"], c["illustrative_output"]) for c in v["teaching_cases"]] == reference
                   for v in lenses.values())
        public = public_lesson_content(adapt_for_lesson_player(row, slug))
        step = next(s for s in public["steps"] if "language_lenses" in s)
        assert step["language_lenses"] == lenses
        assert not lesson_available(row, slug, preview=False)
        assert public["xp_reward"] == 0
        assert all("correct_index" not in q for q in public["assessment"]["questions"])
        assert all("language_lenses" not in q for q in public["assessment"]["questions"])
        # The generic formative question must agree with the common result in every language.
        q = row["interactive_practice"][0]
        assert q["options"][q["correct_index"]] == reference[1][1].rstrip("\n")


def test_language_lens_projection_rejects_missing_or_divergent_variants():
    from copy import deepcopy
    from app.content.lesson_player_adapter import project_language_lenses
    original = next(row["worked_example"]["language_lenses"] for row in LESSONS.values()
                    if row.get("worked_example", {}).get("language_lenses"))
    missing = deepcopy(original)
    del missing["java"]
    with pytest.raises(ValueError):
        project_language_lenses(missing)
    divergent = deepcopy(original)
    divergent["c"]["teaching_cases"][0]["illustrative_output"] = "wrong\n"
    with pytest.raises(ValueError):
        project_language_lenses(divergent)
    extra = deepcopy(original)
    extra["java"]["correct_index"] = 0
    extra["java"]["teaching_cases"][0]["hidden_tests"] = ["private"]
    projected = project_language_lenses(extra)
    assert "correct_index" not in projected["java"]
    assert "hidden_tests" not in projected["java"]["teaching_cases"][0]


@pytest.mark.parametrize("language,standard", [("c","c17"),("cpp","c++17"),("python","python3"),("java","java17")])
def test_bounded_fifo_against_independent_oracle(language, standard, tmp_path):
    """Regression fixture for the underlying FIFO contract, not student evidence."""
    import random
    rng = random.Random(2605)
    # Nonnegative values enqueue; -1 dequeues; -2 peeks. The first part forces
    # underflow, overflow, wraparound, then drains. Later operations vary state.
    ops = [-1, -2, 1, 2, 3, 4, 5, -1, -1, 6, 7, -2, -1, -1, -1, -1, -1]
    ops += [rng.choice([-2, -1, 0, 1, 2, 3, 4, 5, 6]) for _ in range(100)]
    expected_lines = []
    queue = []
    for op in ops:
        if op >= 0:
            if len(queue) == 4:
                expected_lines.append("full")
            else:
                queue.append(op)
                expected_lines.append("ok")
        elif not queue:
            expected_lines.append("empty")
        elif op == -1:
            expected_lines.append(str(queue.pop(0)))
        else:
            expected_lines.append(str(queue[0]))
    expected = "\n".join(expected_lines) + "\n"
    values = ",".join(map(str, ops))
    programs = {
        "c": r"""#include <stdio.h>
struct Queue {int a[4], head, size;};
static void step(struct Queue *q,int op){
 if(op>=0){if(q->size==4){puts("full");return;}
 q->a[(q->head+q->size)%4]=op;q->size++;puts("ok");return;}
 if(q->size==0){puts("empty");return;}
 printf("%d\n",q->a[q->head]);
 if(op==-1){q->head=(q->head+1)%4;q->size--;}
}
int main(void){struct Queue q={{0},0,0};int ops[]={VALUES};
 for(size_t i=0;i<sizeof ops/sizeof ops[0];i++)step(&q,ops[i]);return 0;}
""",
        "cpp": r"""#include <iostream>
#include <queue>
int main(){std::queue<int> q;int ops[]={VALUES};for(int op:ops){
 if(op>=0){if(q.size()==4)std::cout<<"full\n";else{q.push(op);std::cout<<"ok\n";}}
 else if(q.empty())std::cout<<"empty\n";
 else{std::cout<<q.front()<<"\n";if(op==-1)q.pop();}
}}
""",
        "python": """from collections import deque
q=deque()
for op in [VALUES]:
    if op>=0:
        if len(q)==4: print("full")
        else: q.append(op); print("ok")
    elif not q: print("empty")
    elif op==-1: print(q.popleft())
    else: print(q[0])
""",
        "java": """import java.util.*;
public class Main {public static void main(String[] args){
 Queue<Integer> q=new ArrayDeque<>();int[] ops={VALUES};
 for(int op:ops){if(op>=0){if(q.size()==4)System.out.println("full");
 else{q.add(op);System.out.println("ok");}}
 else if(q.isEmpty())System.out.println("empty");
 else System.out.println(op==-1?q.remove():q.element());}
}}
""",
    }
    # Preserve the escaped newline in C/C++ source literals.
    code = programs[language].replace("VALUES", values)
    run_language_example(language, standard, code, expected, tmp_path)


@pytest.mark.parametrize("language,standard", [("c","c17"),("cpp","c++17"),("python","python3"),("java","java17")])
def test_min_priority_queue_against_sorted_oracle(language, standard, tmp_path):
    """Exercise empty input, duplicate priorities, negatives and deterministic variation."""
    import random
    rng = random.Random(2606)
    arrays = [[], [7], [4,4,1,1], [-3,0,-3,2], list(range(12,0,-1))]
    arrays += [[rng.randint(-9,9) for _ in range(rng.randrange(1,21))] for _ in range(12)]
    expected = "".join(" ".join(map(str, sorted(a))) + "\n" for a in arrays)
    # The generic runner intentionally does not pipe stdin to Python or Java
    # examples. Embed the same authored data as source literals instead.
    values = ",".join("{"+",".join(map(str,a))+"}" for a in arrays)
    c_values = ",".join("{"+str(len(a))+",{"+(",".join(map(str,a)) if a else "0")+"}}" for a in arrays)
    py_values = repr(arrays)
    programs = {
        "c": r"""#include <stdio.h>
struct Input {int n;int a[20];};
static void down(int *a,int n,int i){for(;;){int s=i,l=2*i+1,r=l+1;
 if(l<n&&a[l]<a[s])s=l;if(r<n&&a[r]<a[s])s=r;if(s==i)return;
 int t=a[i];a[i]=a[s];a[s]=t;i=s;}}
int main(void){struct Input inputs[]={CVALUES};for(size_t k=0;k<sizeof inputs/sizeof inputs[0];k++){
 int *a=inputs[k].a,n=inputs[k].n;for(int i=n/2-1;i>=0;i--)down(a,n,i);
 int first=1;while(n){if(!first)putchar(' ');first=0;printf("%d",a[0]);
 a[0]=a[--n];if(n)down(a,n,0);}putchar('\n');}return 0;}
""",
        "cpp": r"""#include <iostream>
#include <queue>
#include <vector>
#include <functional>
int main(){std::vector<std::vector<int>> inputs={VALUES};for(auto a:inputs){
 std::priority_queue<int,std::vector<int>,std::greater<int>> q(a.begin(),a.end());
 bool first=true;while(!q.empty()){if(!first)std::cout<<" ";first=false;std::cout<<q.top();q.pop();}
 std::cout<<"\n";}}
""",
        "python": """import heapq
for a in PYVALUES:
    heapq.heapify(a)
    out=[]
    while a: out.append(str(heapq.heappop(a)))
    print(" ".join(out))
""",
        "java": """import java.util.*;
public class Main{public static void main(String[] args){
 int[][] inputs={VALUES};for(int[] a:inputs){Queue<Integer> q=new PriorityQueue<>();
 for(int v:a)q.add(v);StringJoiner out=new StringJoiner(" ");
 while(!q.isEmpty())out.add(q.remove().toString());System.out.println(out);}
}}
""",
    }
    code = programs[language].replace("CVALUES", c_values).replace("PYVALUES", py_values).replace("VALUES", values)
    run_language_example(language, standard, code, expected, tmp_path)


@pytest.mark.parametrize("language,standard,code", [
    ("python", "python3", "print(int(input()) + 1)\n"),
    ("java", "java17", "import java.util.Scanner; public class Main { public static void main(String[] a) { System.out.println(new Scanner(System.in).nextInt()+1); } }"),
    ("c", "c17", '#include <stdio.h>\nint main(void){int n;if(scanf("%d",&n)!=1)return 1;printf("%d\\n",n+1);return 0;}'),
    ("cpp", "c++17", '#include <iostream>\nint main(){int n;if(!(std::cin>>n))return 1;std::cout<<n+1<<"\\n";}'),
])
def test_authored_runner_delivers_stdin_in_every_language(language, standard, code, tmp_path):
    run_language_example(language, standard, code, "42\n", tmp_path, "41\n")


CLOSURE_JAVA_EXAMPLES = [
    (slug, i, case["code"], case["illustrative_output"])
    for slug, row in ALL_LESSONS.items() if slug.startswith("kinetic.rollout-closure.java.")
    for i, case in enumerate(row["worked_example"]["teaching_cases"])
]


@pytest.mark.parametrize("slug,index,code,expected", CLOSURE_JAVA_EXAMPLES,
                         ids=[f"{s}-case{i}" for s,i,_,_ in CLOSURE_JAVA_EXAMPLES])
def test_closure_java_example(slug, index, code, expected, tmp_path):
    assert len(CLOSURE_JAVA_EXAMPLES) == 20
    run_language_example("java", "java17", code, expected, tmp_path)
