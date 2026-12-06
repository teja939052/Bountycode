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
    if row["language"] == "python":
        source = tmp_path / "lesson.py"
        source.write_text(code, encoding="utf-8")
        result = subprocess.run([sys.executable, "-I", str(source)], capture_output=True,
                                text=True, timeout=5, cwd=tmp_path,
                                env={**os.environ, "LC_ALL": "C"})
        assert result.returncode == 0, result.stderr
        assert result.stdout == expected
        assert not result.stderr
        return
    if row["language"] == "java":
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
    is_cpp = row["language"] == "cpp"
    compiler = shutil.which("g++" if is_cpp else "gcc")
    assert compiler, "The mandatory compiler verification requires GCC and G++"
    source = tmp_path / ("lesson.cpp" if is_cpp else "lesson.c")
    binary = tmp_path / "lesson"
    source.write_text(code, encoding="utf-8")
    flags = ["-std=" + example["compile_standard"], "-Wall", "-Wextra", "-Wpedantic",
             "-Werror=format"]
    if not is_cpp:
        flags.extend(["-Werror=implicit-function-declaration", "-Werror=incompatible-pointer-types"])
    built = subprocess.run([compiler, *flags, str(source), "-o", str(binary)],
                           capture_output=True, text=True, timeout=15)
    assert built.returncode == 0, built.stderr
    result = subprocess.run([str(binary)], input=example.get("stdin", ""),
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
