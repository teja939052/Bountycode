"""Prevent resurrection of retired fake learning and evidence paths."""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class FounderConsolidationLock(unittest.TestCase):
    def test_retired_mission_implementation_is_absent(self):
        paths = (
            "backend/app/services/mission_engine.py",
            "frontend/src/engine/missionEngine.ts",
            "frontend/src/engine/MissionStepRenderer.tsx",
            "frontend/src/engine/missionTypes.ts",
            "frontend/src/engine/progressStore.ts",
            "frontend/src/engine/novaGuide.ts",
            "frontend/src/data/missions/loops.tsx",
            "frontend/src/data/missions/world1.ts",
        )
        for path in paths:
            with self.subTest(path=path):
                self.assertFalse((ROOT / path).exists())

    def test_legacy_evidence_projection_has_no_direct_write(self):
        path = ROOT / "backend/app/services/evidence_aggregator.py"
        if not path.exists():
            return  # Retiring the entire legacy projection is allowed.
        tree = ast.parse(path.read_bytes())
        self.assertFalse(any(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == "record_evidence" for node in ast.walk(tree)
        ))
        self.assertFalse(any(
            isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr in {"add", "add_all", "commit", "flush", "delete"}
            for node in ast.walk(tree)
        ))
