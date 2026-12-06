"""Execute the authored C/C++/Python/Java examples, never student-supplied code."""
import json
import os
import shutil
import subprocess
import sys

import pytest

from app.content.curriculum.kinetic_intake import INTAKE, load_kinetic_intake

PLAN = json.loads((INTAKE / "kinetic_curriculum_v2_plan.json").read_text(encoding="utf-8"))
LESSONS = load_kinetic_intake()
BATCH_IDS = [slug for batch in PLAN["production_batches"] for slug in batch["lesson_ids"]]
EXAMPLES = [
    (slug, index, case["code"], case["illustrative_output"])
    for slug in BATCH_IDS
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
        result = subprocess.run([sys.executable, "-I", str(source)], capture_output=True,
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
        result = subprocess.run([java, "-ea", "-cp", str(tmp_path), "Main"], capture_output=True,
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
    assert len(coverage["first_enriched_lesson_ids"]) == 10
    assert len(LENS_EXAMPLES) >= 80
    for slug in coverage["first_enriched_lesson_ids"]:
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
