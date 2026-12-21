"""Cross-subject draft curriculum tests: coverage, identity and release boundary."""
import json
from collections import Counter
from app.content.curriculum.kinetic_intake import INTAKE, load_kinetic_intake
from app.content.lesson_access import lesson_available
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.services.lesson_service import _grade_step_answer
from app.services.skill_taxonomy import is_canonical


def test_draft_curriculum_identity_and_release_boundary():
    audit = json.loads((INTAKE / "gap_audit.json").read_text(encoding="utf-8"))
    expected = {row["planning_id"]: row for row in audit}
    assert len(expected) == len(audit) == 604
    expansion = json.loads((INTAKE / "kinetic_curriculum_v2_plan.json").read_text(encoding="utf-8"))
    assert expansion["status"] == "TARGET_LOCKED"
    assert expansion["lock"]["target_learning_units"] == 2050
    assert expansion["lock"]["pattern_families"] == 22
    assert len(expansion["patterns"]) == 22
    assert sum(expansion["targets"].values()) == 2050
    for group in expansion["foundations"]:
        for unit in group["units"]:
            assert unit["planning_id"] not in expected
            expected[unit["planning_id"]] = {"topic": unit["title"], "domain": "shared_programming"}
    ct = expansion["computational_thinking"]
    assert ct["target_units"] == expansion["targets"]["computational_thinking"] == 90
    ct_units = [u for group in ct["groups"] for u in group["units"]]
    assert len(ct_units) == len({u["planning_id"] for u in ct_units}) == 90
    for unit in ct_units:
        pid = unit["planning_id"]
        if pid in expected:
            assert expected[pid]["topic"] == unit["title"]
            assert expected[pid]["domain"] == "ct"
        else:
            expected[pid] = {"topic": unit["title"], "domain": "ct"}
    pseudo = expansion["pseudocode"]
    assert pseudo["target_units"] == expansion["targets"]["pseudocode"] == 90
    pseudo_units = [u for group in pseudo["groups"] for u in group["units"]]
    assert len(pseudo_units) == len({u["planning_id"] for u in pseudo_units}) == 90
    for unit in pseudo_units:
        pid = unit["planning_id"]
        if pid in expected:
            assert expected[pid]["topic"] == unit["title"]
            assert expected[pid]["domain"] == "pseudocode"
        else:
            expected[pid] = {"topic": unit["title"], "domain": "pseudocode"}
    assert expansion["lock"]["batch_target_new_units"] == 150
    language_units = {}
    for key, domain in (("c_language", "c"), ("cpp_language", "cpp"), ("python_language", "python"), ("java_language", "java")):
        language_units[domain] = [u for group in expansion[key]["groups"] for u in group["units"]]
        assert expansion[key]["target_units"] == expansion["targets"][domain]
        assert len(language_units[domain]) == len({u["planning_id"] for u in language_units[domain]})
        for unit in language_units[domain]:
            pid = unit["planning_id"]
            if pid in expected:
                assert expected[pid]["topic"] == unit["title"]
                assert expected[pid]["domain"] == domain
            else:
                expected[pid] = {"topic": unit["title"], "domain": domain}
    prereq = expansion["dsa_prerequisites"]
    prereq_units = [u for group in prereq["groups"] for u in group["units"]]
    assert prereq["target_units"] == expansion["targets"]["dsa_prerequisites"] == 90
    assert len(prereq_units) == len({u["planning_id"] for u in prereq_units}) == 90
    for unit in prereq_units:
        pid = unit["planning_id"]
        assert pid not in expected
        expected[pid] = {"topic": unit["title"], "domain": "dsa"}
    pattern_units = [u for group in expansion["patterns"] for u in group["units"]]
    assert len({u["planning_id"] for u in pattern_units}) == len(pattern_units)
    for unit in pattern_units:
        if unit["status"] == "DRAFT_AUTHORED":
            assert unit["planning_id"] not in expected
            expected[unit["planning_id"]] = {"topic": unit["title"], "domain": "dsa"}
    placement = expansion["placement_subjects"]["subjects"]
    for subject in placement:
        assert subject["target_units"] == expansion["targets"][subject["domain"]]
        assert subject["authored_units"] == len(subject["units"])
        assert len({u["planning_id"] for u in subject["units"]}) == len(subject["units"])
        for u in subject["units"]:
            pid = u["planning_id"]
            if pid in expected:
                assert expected[pid]["topic"] == u["title"]
                assert expected[pid]["domain"] == subject["domain"]
            else:
                assert subject["domain"] == "oop" or pid.startswith("expand." + subject["domain"] + ".")
                expected[pid] = {"topic": u["title"], "domain": subject["domain"]}
    lessons = load_kinetic_intake()
    supplemental = expansion["supplemental_batches"]
    assert len(supplemental) == 1 and supplemental[0]["batch_id"] == "batch09"
    extra_ids = supplemental[0]["lesson_ids"]
    assert len(extra_ids) == len(set(extra_ids)) == supplemental[0]["new_units"] == 150
    assert not (set(extra_ids) & {s for b in expansion["production_batches"] for s in b["lesson_ids"]})
    assert Counter(lessons[s]["domain"] for s in extra_ids) == supplemental[0]["by_domain"]
    for slug in extra_ids:
        row = lessons[slug]
        pid = row["planning_id"]
        assert pid.startswith("batch09.") and pid not in expected
        expected[pid] = {"topic": row["title"], "domain": row["domain"]}
    authored_patterns = [u for u in pattern_units if u["status"] == "DRAFT_AUTHORED"]
    assert len(authored_patterns) == expansion["progress"]["pattern_subskills_authored"] == 330
    assert len(pattern_units) == expansion["progress"]["pattern_subskills_planned"] == expansion["targets"]["dsa_patterns"] == 330
    assert expansion["targets"]["dsa_patterns"] == 330
    for unit in authored_patterns:
        row = lessons[unit["draft_lesson_id"]]
        assert row["planning_id"] == unit["planning_id"]
        assert row["title"] == unit["title"]
        assert row["teaching_mode"] == unit["teaching_mode"]
    assert len(lessons) >= 649
    assert len(language_units["c"]) == 100
    assert len(language_units["cpp"]) == 120
    assert all(u["status"] == "DRAFT_AUTHORED" for u in language_units["cpp"])
    assert len(language_units["python"]) == 110
    assert all(u["status"] == "DRAFT_AUTHORED" for u in language_units["python"])
    assert len(language_units["java"]) == 120
    assert all(u["status"] == "DRAFT_AUTHORED" for u in language_units["java"])
    for units in language_units.values():
        for unit in units:
            if unit["status"] == "DRAFT_AUTHORED":
                row = lessons[unit["draft_lesson_id"]]
                assert row["planning_id"] == unit["planning_id"]
                assert row["teaching_mode"] == unit["teaching_mode"]
    assert all(u["status"] == "DRAFT_AUTHORED" for u in language_units["c"])
    batch = expansion["production_batches"][0]
    assert batch["target_new_units"] == batch["new_units"] == 100
    assert len(batch["lesson_ids"]) == len(set(batch["lesson_ids"])) == 100
    assert Counter(lessons[slug]["domain"] for slug in batch["lesson_ids"]) == {"c": 96, "cpp": 4}
    for slug in batch["lesson_ids"]:
        row = lessons[slug]
        example = row["worked_example"]
        assert example["code"].strip() and example["expected_stdout"].endswith("\n")
        assert example["compile_standard"] == ("c17" if row["domain"] == "c" else "c++17")
        public = public_lesson_content(adapt_for_lesson_player(row, slug))
        assert public["language"] == row["language"]
        assert any(step.get("code") == example["code"] for step in public["steps"])
    batch2 = expansion["production_batches"][1]
    assert batch2["target_new_units"] == batch2["new_units"] == 100
    assert len(set(batch2["lesson_ids"])) == len(batch2["lesson_ids"]) == 100
    assert not (set(batch["lesson_ids"]) & set(batch2["lesson_ids"]))
    for slug in batch2["lesson_ids"]:
        row = lessons[slug]
        assert row["domain"] == row["language"] == "cpp"
        example = row["worked_example"]
        cases = example["teaching_cases"]
        assert len(cases) == 2
        assert cases[0]["code"] != cases[1]["code"]
        assert example["compile_standard"] in {"c++17", "c++20"}
        public = public_lesson_content(adapt_for_lesson_player(row, slug))
        step = next(s for s in public["steps"] if "teaching_cases" in s)
        assert step["step_type"] == "explain"
        assert step["teaching_cases"] == cases
        assert all(set(case) == {"label", "code", "illustrative_output", "reasoning"} for case in cases)
        assert all("teaching_cases" not in q for q in public["assessment"]["questions"])
    batch3 = expansion["production_batches"][2]
    assert batch3["target_new_units"] == batch3["new_units"] == 100
    assert len(set(batch3["lesson_ids"])) == len(batch3["lesson_ids"]) == 100
    assert not (set(batch3["lesson_ids"]) & (set(batch["lesson_ids"]) | set(batch2["lesson_ids"])))
    assert Counter(lessons[slug]["domain"] for slug in batch3["lesson_ids"]) == {"cpp": 12, "python": 88}
    for slug in batch3["lesson_ids"]:
        row = lessons[slug]
        example = row["worked_example"]
        cases = example["teaching_cases"]
        assert len(cases) == 2 and cases[0]["code"] != cases[1]["code"]
        assert example["compile_standard"] in {"c++17", "c++20", "python3"}
        public = public_lesson_content(adapt_for_lesson_player(row, slug))
        step = next(s for s in public["steps"] if "teaching_cases" in s)
        assert step["step_type"] == "explain" and step["teaching_cases"] == cases
        assert all("teaching_cases" not in q for q in public["assessment"]["questions"])
    batch4 = expansion["production_batches"][3]
    assert batch4["target_new_units"] == batch4["new_units"] == 100
    assert len(set(batch4["lesson_ids"])) == len(batch4["lesson_ids"]) == 100
    assert not (set(batch4["lesson_ids"]) & set(batch["lesson_ids"] + batch2["lesson_ids"] + batch3["lesson_ids"]))
    assert Counter(lessons[slug]["domain"] for slug in batch4["lesson_ids"]) == {"python": 18, "java": 82}
    for slug in batch4["lesson_ids"]:
        row = lessons[slug]
        example = row["worked_example"]
        cases = example["teaching_cases"]
        assert len(cases) == 2 and cases[0]["code"] != cases[1]["code"]
        assert example["compile_standard"] == ("java17" if row["language"] == "java" else "python3")
        public = public_lesson_content(adapt_for_lesson_player(row, slug))
        step = next(s for s in public["steps"] if "teaching_cases" in s)
        assert step["step_type"] == "explain" and step["teaching_cases"] == cases
        assert all("teaching_cases" not in q for q in public["assessment"]["questions"])
    batch5 = expansion["production_batches"][4]
    assert batch5["target_new_units"] == batch5["new_units"] == 100
    assert len(set(batch5["lesson_ids"])) == len(batch5["lesson_ids"]) == 100
    earlier_ids = {slug for prior in expansion["production_batches"][:4] for slug in prior["lesson_ids"]}
    assert not (set(batch5["lesson_ids"]) & earlier_ids)
    assert Counter(lessons[slug]["domain"] for slug in batch5["lesson_ids"]) == {"java": 34, "dsa": 66}
    authored_prereq = [u for u in prereq_units if u["status"] == "DRAFT_AUTHORED"]
    assert len(authored_prereq) == expansion["progress"]["dsa_prerequisite_units_authored"] == 90
    for unit in authored_prereq:
        row = lessons[unit["draft_lesson_id"]]
        assert row["planning_id"] == unit["planning_id"]
        assert row["teaching_mode"] == unit["teaching_mode"]
    for slug in batch5["lesson_ids"]:
        row = lessons[slug]
        example = row["worked_example"]
        cases = example["teaching_cases"]
        assert len(cases) == 2 and cases[0]["code"] != cases[1]["code"]
        assert example["compile_standard"] == ("java17" if row["domain"] == "java" else "python3")
        assert row["language"] == ("java" if row["domain"] == "java" else "python")
        public = public_lesson_content(adapt_for_lesson_player(row, slug))
        step = next(s for s in public["steps"] if "teaching_cases" in s)
        assert step["step_type"] == "explain" and step["teaching_cases"] == cases
        assert all("teaching_cases" not in q for q in public["assessment"]["questions"])
    batch6 = expansion["production_batches"][5]
    assert batch6["target_new_units"] == 150
    assert batch6["new_units"] == 150
    assert len(set(batch6["lesson_ids"])) == len(batch6["lesson_ids"]) == batch6["new_units"]
    assert not ({slug for b in expansion["production_batches"][:5] for slug in b["lesson_ids"]} & set(batch6["lesson_ids"]))
    assert Counter(lessons[slug]["domain"] for slug in batch6["lesson_ids"]) == {"dsa": 150}
    assert sum(lessons[slug]["planning_id"].startswith("expand.dsa.prereq.") for slug in batch6["lesson_ids"]) == 24
    assert sum(lessons[slug]["planning_id"].startswith("expand.pattern.") for slug in batch6["lesson_ids"]) == 126
    for slug in batch6["lesson_ids"]:
        row = lessons[slug]
        assert row["domain"] == "dsa"
        assert set(row["worked_example"]["language_lenses"]) == {"c", "cpp", "python", "java"}
    batch7 = expansion["production_batches"][6]
    assert batch7["target_new_units"] == batch7["new_units"] == 150
    assert len(set(batch7["lesson_ids"])) == len(batch7["lesson_ids"]) == 150
    assert not ({slug for b in expansion["production_batches"][:6] for slug in b["lesson_ids"]} & set(batch7["lesson_ids"]))
    assert Counter(lessons[slug]["domain"] for slug in batch7["lesson_ids"]) == {"dsa": 150}
    assert all(lessons[slug]["planning_id"].startswith("expand.pattern.") for slug in batch7["lesson_ids"])
    assert all(set(lessons[slug]["worked_example"]["language_lenses"]) == {"c", "cpp", "python", "java"} for slug in batch7["lesson_ids"])
    assert sum(len(lens["teaching_cases"]) for slug in batch7["lesson_ids"] for lens in lessons[slug]["worked_example"]["language_lenses"].values()) == 1200
    batch8 = expansion["production_batches"][7]
    assert batch8["target_new_units"] == batch8["new_units"] == 150
    assert len(set(batch8["lesson_ids"])) == len(batch8["lesson_ids"]) == 150
    assert not ({slug for b in expansion["production_batches"][:7] for slug in b["lesson_ids"]} & set(batch8["lesson_ids"]))
    assert Counter(lessons[s]["domain"] for s in batch8["lesson_ids"]) == {"quant": 32, "reasoning": 23, "verbal": 18, "interview": 17, "dbms": 10, "os": 10, "cn": 10, "sql": 10, "oop": 10, "git_se": 10}
    assert sum(len(lessons[s]["interactive_practice"]) + len(lessons[s]["assessment"]) for s in batch8["lesson_ids"]) == 300
    for subject in placement:
        for u in subject["units"]:
            row = lessons[u["draft_lesson_id"]]
            assert row["planning_id"] == u["planning_id"]
            assert row["title"] == u["title"]
            assert row["domain"] == subject["domain"]
    for slug in batch8["lesson_ids"]:
        row = lessons[slug]
        assert not row["worked_example"].get("code")
        assert row["worked_example"]["explanation"].strip()
        assert row["interactive_practice"][0]["question"] != row["assessment"][0]["question"]
        assert public_lesson_content(adapt_for_lesson_player(row, slug))["steps"][0]["step_type"] == "explain"
    pseudo_authored = [u for u in pseudo_units if u["status"] == "DRAFT_AUTHORED"]
    assert len(pseudo_authored) == expansion["progress"]["pseudocode_units_authored"]
    assert len(pseudo_authored) == 90
    assert pseudo["status"] == "DRAFT_AUTHORED"
    for unit in pseudo_authored:
        row = lessons[unit["draft_lesson_id"]]
        assert row["planning_id"] == unit["planning_id"]
        assert row["teaching_mode"] == unit["teaching_mode"]
    ct_authored = [u for u in ct_units if u["status"] == "DRAFT_AUTHORED"]
    assert len(ct_authored) == expansion["progress"]["ct_units_authored"]
    assert len(ct_authored) == 90
    assert ct["status"] == "DRAFT_AUTHORED"
    assert expansion["integration_gate"]["status"] == "REQUIRED_PER_BATCH"
    for unit in ct_authored:
        row = lessons[unit["draft_lesson_id"]]
        assert row["planning_id"] == unit["planning_id"]
        assert row["teaching_mode"] == unit["teaching_mode"]
    assert not ({u["legacy_planning_id"] for u in ct["legacy_overlap"]} & {u["planning_id"] for u in ct_units})
    assert all(u["related_foundation_id"] in lessons for u in ct["legacy_overlap"])
    authored = {r["planning_id"]: r["lesson_id"] for r in lessons.values()}
    for group in expansion["foundations"]:
        for unit in group["units"]:
            if unit["status"] == "DRAFT_AUTHORED":
                assert authored[unit["planning_id"]] == unit["draft_lesson_id"]
                assert unit.get("teaching_mode") == lessons[unit["draft_lesson_id"]]["teaching_mode"]
    extra = json.loads((INTAKE / "kinetic_expansion01_applied_gaps.json").read_text(encoding="utf-8"))
    assert len(extra) == 24
    extra2 = json.loads((INTAKE / "kinetic_expansion02_systems_and_reasoning.json").read_text(encoding="utf-8"))
    assert len(extra2) == 20
    extra.extend(extra2)
    closure = json.loads((INTAKE / "kinetic_rollout_closure_v1.json").read_text(encoding="utf-8"))
    assert len(closure) == 138
    assert Counter(row["domain"] for row in closure) == {
        "ct": 60, "pseudocode": 30, "quant": 2, "reasoning": 23, "interview": 13, "java": 10,
    }
    extra.extend(closure)
    for row in extra:
        assert row["planning_id"] not in expected
        expected[row["planning_id"]] = {"topic": row["title"], "domain": row["domain"]}
        assert lessons[row["slug"]] == row
    assert expansion["progress"]["combined_intake_drafts"] + len(extra) == len(lessons)
    assert sum(len(group["units"]) for group in expansion["foundations"]) == expansion["progress"]["expanded_foundation_units_planned"]
    assert all(unit["status"] == "DRAFT_AUTHORED" for group in expansion["foundations"] for unit in group["units"])
    assert expansion["progress"]["expanded_foundation_drafts"] == expansion["progress"]["expanded_foundation_units_planned"]
    assert len({r["planning_id"] for r in lessons.values()}) == len(lessons)
    assert {r["domain"] for r in lessons.values()} == {r["domain"] for r in audit} | {"shared_programming", "oop"}
    for slug, row in lessons.items():
        assert row["title"] == expected[row["planning_id"]]["topic"]
        assert row["domain"] == expected[row["planning_id"]]["domain"]
        assert is_canonical(row["skill_id"])
        assert not lesson_available(row, slug, preview=False)
        assert lesson_available(row, slug, preview=True)
        assert row["xp_reward"] == 0
        assert row["transfer_task"]["problem"].strip()
        adapted = adapt_for_lesson_player(row, slug)
        public = public_lesson_content(adapted)
        assert public["teaching_mode"] == row["teaching_mode"]
        assert public["teaching_mode"] in {"concise_explanation", "worked_example", "interactive_lab"}
        assert row["formative_acknowledgment"] == "feedback_only"
        assert public["steps"]
        assert public["assessment"]["questions"]
        for question in public["assessment"]["questions"]:
            assert "correct_index" not in question
            assert "explanation" not in question
            assert "hints" not in question
        for question in row["interactive_practice"] + row["assessment"]:
            # Original four-choice contract stays intact. New closure drafts use
            # explicit paired alternatives as low-stakes formative decisions.
            count = 2 if slug.startswith("kinetic.rollout-closure.") else 4
            assert len(question["options"]) == len(set(question["options"])) == count
            assert len(question["hints"]) >= 2
            assert all(h.strip() for h in question["hints"])
            for index in range(count):
                correct, _ = _grade_step_answer(question, str(index))
                assert correct is (index == question["correct_index"])


def test_draft_option_positions_are_not_constant():
    lessons = load_kinetic_intake()
    positions = Counter(q["correct_index"] for row in lessons.values()
                        for q in row["interactive_practice"] + row["assessment"])
    assert set(positions) == {0, 1, 2, 3}


def test_placement_expansion_batch12_contract():
    plan = json.loads((INTAKE / "kinetic_curriculum_v2_plan.json").read_text(encoding="utf-8"))
    batch = next(b for b in plan["placement_expansion_batches"] if b["batch_id"] == "placement-batch-12")
    lessons = load_kinetic_intake()
    ids = batch["lesson_ids"]
    assert len(ids) == len(set(ids)) == batch["new_units"] == 150
    assert Counter(lessons[s]["domain"] for s in ids) == {"quant":60,"reasoning":45,"verbal":45}
    for slug in ids:
        row = lessons[slug]
        prompts = [row["worked_example"]["problem"]] + [q["question"] for q in row["interactive_practice"] + row["assessment"]]
        assert len(prompts) == len(set(prompts)) == 3
        assert not lesson_available(row, slug, preview=False)
        for q in row["interactive_practice"] + row["assessment"]:
            assert len(q["options"]) == len(set(q["options"])) == 4
            assert len(q["hints"]) >= 2
            assert q["explanation"].strip()


def test_locked_2050_objective_mapping():
    plan = json.loads((INTAKE / "kinetic_curriculum_v2_plan.json").read_text(encoding="utf-8"))
    lessons = load_kinetic_intake()
    units = [u for g in plan["foundations"] for u in g["units"]]
    foundation_counts = Counter(g["allocation"] for g in plan["foundations"] for u in g["units"])
    assert foundation_counts == {"absolute_beginner": 40, "shared_programming": 150}
    for key in ("computational_thinking", "pseudocode", "c_language", "cpp_language", "python_language", "java_language", "dsa_prerequisites"):
        group_units = [u for g in plan[key]["groups"] for u in g["units"]]
        assert len(group_units) == plan[key]["target_units"]
        units.extend(group_units)
    units.extend(u for g in plan["patterns"] for u in g["units"])
    for subject in plan["placement_subjects"]["subjects"]:
        assert len(subject["units"]) == subject["target_units"]
        units.extend(subject["units"])
    assert len(units) == len({u["planning_id"] for u in units}) == len({u["draft_lesson_id"] for u in units}) == 2050
    for u in units:
        assert u["status"] == "DRAFT_AUTHORED"
        row = lessons[u["draft_lesson_id"]]
        assert row["planning_id"] == u["planning_id"]
        assert row["trust_status"] == "UNVERIFIED" and row["publication_status"] == "UNPUBLISHED"


def test_shared_programming_closure_executable_examples():
    import subprocess
    import sys
    rows = json.loads((INTAKE / "kinetic_shared_programming_v3_closure.json").read_text(encoding="utf-8"))
    assert len(rows) == 31
    prefix = "Predict the exact stdout of this Python 3 program (ignore final newline):\n"
    for row in rows:
        example = row["worked_example"]
        cases = [(example["code"], example["expected_stdout"].rstrip("\n"))]
        for question in row["interactive_practice"] + row["assessment"]:
            assert question["question"].startswith(prefix)
            source = question["question"][len(prefix):]
            assert source.strip() != example["code"].strip()
            cases.append((source, question["options"][question["correct_index"]]))
        for code, expected in cases:
            result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=5, check=True)
            assert result.stdout.rstrip("\n") == expected, row["lesson_id"]
