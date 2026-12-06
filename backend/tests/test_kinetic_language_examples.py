"""Compile and execute the authored C/C++ examples, never student-supplied code."""
import json
import os
import shutil
import subprocess

import pytest

from app.content.curriculum.kinetic_intake import INTAKE, load_kinetic_intake

PLAN = json.loads((INTAKE / "kinetic_curriculum_v2_plan.json").read_text(encoding="utf-8"))
LESSONS = load_kinetic_intake()
BATCH_IDS = PLAN["production_batches"][0]["lesson_ids"]


@pytest.mark.parametrize("slug", BATCH_IDS)
def test_language_worked_example(slug, tmp_path):
    row = LESSONS[slug]
    example = row["worked_example"]
    is_cpp = row["language"] == "cpp"
    compiler = shutil.which("g++" if is_cpp else "gcc")
    assert compiler, "The mandatory compiler verification requires GCC and G++"
    source = tmp_path / ("lesson.cpp" if is_cpp else "lesson.c")
    binary = tmp_path / "lesson"
    source.write_text(example["code"], encoding="utf-8")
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
    assert result.stdout == example["expected_stdout"]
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
