"""Regression of recovered Dec 21 operator/teaching source, not release approval."""
import ast
import json
from pathlib import Path
import subprocess
import sys
import unittest

from scripts import assessment_closure_core, assessment_closure_programming, assessment_closure_quant
from scripts.question_hint_recipes import RECIPES, proposed_hints
from scripts.reasoning_visual_models import model, ModelMismatch
from app.content.rollout_activity import _bindings, activity_model
from app.services.source_analysis import inspect_source, inspect_structure

BASE = Path(__file__).resolve().parents[1] / "app/data/intake/cresnel_v1"

def rows():
    result = []
    for module in (assessment_closure_core, assessment_closure_programming, assessment_closure_quant):
        module.drafts(lambda *row: result.append(row))
    return result

def manifest_digests():
    paths = ["language_checkpoint_01", "java_dsa_checkpoint_02", "foundations_checkpoint_03",
             "systems_checkpoint_04", "placement_checkpoint_05"]
    return {entry["lesson_id"]: entry["source_sha256"] for name in paths
            for group in json.loads((BASE / ("rollout_400_" + name + ".json")).read_text())["groups"]
            for entry in group["modules"]}

class Dec21RecoveredModels(unittest.TestCase):
    def test_private_recipes_and_source_identifiers(self):
        records = rows()
        slugs = {r[0] for r in records}
        self.assertEqual(len(records), 374)
        self.assertEqual(len(slugs), 374)
        self.assertTrue(slugs <= set(manifest_digests()))
        for slug, prompt, answer, wrong, hints, rationale, level, method, *extra in records:
            self.assertEqual(len({s.strip().casefold() for s in [answer, *wrong]}), 4, slug)
            self.assertEqual(len(hints), 2, slug)
            self.assertTrue(prompt and rationale and all(hints), slug)
            self.assertIn(level, {"easy", "medium", "hard"})
    def test_fixed_authored_python_examples(self):
        traces = [r for r in rows() if r[7] == "python_trace"]
        self.assertEqual(len(traces), 59)
        for slug, _, answer, _, _, _, _, _, code in traces:
            # Only fixed recovered author-owned code, not learner or bank input.
            tree = ast.parse(code)
            allowed = {"json", "collections", "heapq", "bisect", "itertools", "dataclasses"}
            for n in ast.walk(tree):
                if isinstance(n, ast.Import):
                    self.assertTrue(all(a.name in allowed for a in n.names), slug)
                elif isinstance(n, ast.ImportFrom):
                    self.assertTrue(n.level == 0 and n.module in allowed, slug)
            self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in
                                 {"open","exec","eval","compile","__import__","input"} for n in ast.walk(tree)), slug)
            out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True,
                                 text=True, timeout=3, check=True)
            self.assertEqual(out.stdout.strip(), answer, slug)
    def test_hints_and_reasoning_oracles(self):
        self.assertTrue(RECIPES)
        self.assertTrue(all(len(h) == 2 and all(h) for h in RECIPES.values()))
        self.assertIsNone(proposed_hints({"topic":"unsupported topic"}))
        for prompt, answer, kind in [
            ("A monthly allowance of Rs 200 increases by 25%. What is the new allowance?", "250", "percentage_increase"),
            ("A shop lists a bag at Rs 120 and offers a 25% discount. Find the selling price.", "90", "percentage_discount"),
            ("Find the smaller angle between clock hands at 3:00.", "90°", "clock_angle"),
        ]:
            current = model({"question":prompt, "correct_answer":answer})
            self.assertEqual(current[0], kind)
            self.assertTrue(current[1] and current[2])
            with self.assertRaises(ModelMismatch):
                model({"question":prompt, "correct_answer":"wrong"})
        self.assertIsNone(model({"question":"unrecognized prompt", "correct_answer":"x"}))
    def test_source_bindings_and_no_false_approval(self):
        bindings = _bindings()
        self.assertEqual(len(bindings), 96)
        self.assertEqual(len({b["model_id"] for b in bindings.values()}), 96)
        manifest = manifest_digests()
        self.assertEqual(len(manifest), 2000)
        self.assertTrue(set(bindings) <= set(manifest))
        for slug, b in bindings.items():
            self.assertEqual(b["source_sha256"], manifest[slug], slug)
            self.assertIsNone(activity_model({"slug":slug,"lesson_id":slug}, slug))
    def test_static_source_is_never_execution(self):
        result = inspect_structure("if True: x=1; y=2", "python")
        self.assertTrue(result["success"])
        self.assertFalse(result["execution_verified"])
        self.assertTrue(all(not s["variables"] for s in result["steps"]))
        self.assertFalse(inspect_structure("if True\n x=1", "python")["success"])
        result = inspect_source("int f(){if(1){return 0;}}", "c")
        self.assertFalse(result["execution_verified"])
        self.assertFalse(inspect_source("x"*20001,"c")["success"])

if __name__ == "__main__":
    unittest.main()
