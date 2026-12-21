"""Read-only projection of authored Cresnel drafts for explicit review environments.

Not a release resolver or a grading service. No private assessment payloads or
assessment IDs are returned. The caller must enforce preview/auth policy.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BATCHES = ("batch_001_java.json", "batch_002_golden_cross_domain.json", "batch_003_programming_foundations.json", "batch_004_dsa_patterns.json", "batch_005_aptitude_reasoning_verbal.json", "batch_006_core_cs.json", "batch_007_curriculum_depth.json", "batch_008_application_depth.json", "batch_009_language_dsa_sql.json", "batch_010_aptitude_reasoning_core.json", "batch_011_verbal_pseudocode_advanced_dsa.json", "batch_012_algorithm_patterns.json")
PHASES = ("feel", "discover", "predict", "build", "break", "transfer", "return")
THEMES = {"rose", "iris", "marigold", "hydrangea", "camellia"}
LAB_IDS = {
    "dsa.heap.ops.01",
    "dsa.linked_list.reversal.01",
    "pseudocode.nested.01",
    "sql.group_by_having.01",
    "sql.null_three_valued.01",
    "aptitude.mixtures.01",
    "dsa.sorting.bubble.01",
    "dsa.graph.dfs.01",
    "dsa.backtracking.01",
    "sql.normalization.01",
    "sql.indexes.01",
    "aptitude.averages.01",
    "reasoning.blood_relations.01",
    "java.jvm.architecture.01",
    "coding.variables.intro.01",
    "java.types_objects.01",
    "java.arrays.declaration.01",
    "java.methods.01",
    "c.pointers.dereference.01",
    "c.loops.for.01",
    "cpp.references.intro.01",
    "cpp.stl.vector.01",
    "python.aliasing.mutation.01",
    "python.loops.for_range.01",
    "dsa.binary_search.01",
    "dsa.sliding_window.max_sum.01",
    "sql.join.inner.01",
    "os.cpu_scheduling_round_robin.01",
    "networking.dns.01",
    "aptitude.percentage.successive.01",
    "aptitude.ratios.01",
    "reasoning.syllogisms.01",
    "verbal.vocabulary_context.01",
    "c.structs.definition.01",
    "cpp.stl.map.01",
    "python.variables.types.01",
    "python.collections.lists.01",
    "python.collections.dicts.01",
    "java.interfaces.01",
    "pseudocode.tracing.01",
    "dsa.arrays.traversal.01",
    "dsa.prefix_sum.01",
    "dsa.hashing.frequency.01",
    "dsa.recursion.factorial.01",
    "dsa.trees.traversal.01",
    "dsa.graph.bfs.01",
    "dsa.dp.fibonacci.01",
    "dsa.greedy.01",
    "aptitude.percentage.fundamentals.01",
    "aptitude.profit_loss.01",
    "aptitude.compound_interest.01",
    "aptitude.combined_work.01",
    "aptitude.relative_speed.01",
    "aptitude.probability.01",
    "aptitude.hcf_lcm.01",
    "reasoning.number_series.01",
    "reasoning.direction_sense.01",
    "verbal.sentence_correction.01",
    "sql.select.01",
    "sql.constraints.01",
    "sql.acid.01",
    "os.cpu_scheduling_fcfs.01",
    "os.virtual_memory_paging.01",
    "os.deadlocks.01",
    "networking.subnetting.01",
    "networking.http_https.01",
    "networking.routing.01",
    "software_engineering.testing_unit.01",
    "software_engineering.ci_cd.01",
}


def git_blob_hash(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def normalized_text(value):
    return " ".join(value.split()).casefold()


def distinct_options(options):
    return (isinstance(options, list) and 2 <= len(options) <= 6
            and all(nonblank(x) for x in options)
            and len({normalized_text(x) for x in options}) == len(options))


def prediction_options_valid(draft, options, key):
    if distinct_options(options):
        return True
    # Only literal output questions may distinguish case. Keep ordinary
    # prose and private grading keys under their existing stricter rules.
    example = draft.get("example")
    if not isinstance(example, dict) or not nonblank(example.get("code")):
        return False
    expected = example.get("expected_stdout")
    return (example.get("language") in ("java", "c", "cpp", "python")
            and nonblank(expected) and isinstance(options, list) and 2 <= len(options) <= 6
            and type(key) is int and 0 <= key < len(options)
            and all(nonblank(v) and v == v.strip() and v.isascii() and v.isalnum() for v in options)
            and len(set(options)) == len(options) and options[key] == expected.rstrip("\r\n"))


def project_draft(draft, package, blob_sha, *, quality=None):
    if not isinstance(draft, dict) or not isinstance(package, dict):
        return None
    if (draft.get("status") != "UNVERIFIED" or draft.get("publication_status") != "UNPUBLISHED"
            or draft.get("review_state") != "draft"
            or draft.get("base_lesson_id") != package.get("lesson_id")
            or draft.get("base_content_version") != package.get("content_version")
            or draft.get("skill_id") != package.get("skill_id")
            or draft.get("base_blob_sha") != blob_sha):
        return None
    scenes = draft.get("scenes", [])
    if not isinstance(scenes, list) or len(scenes) != len(PHASES) or any(not isinstance(s, dict) for s in scenes):
        return None
    if tuple(s.get("phase") for s in scenes) != PHASES:
        return None
    prediction = draft.get("formative_prediction", {})
    if not isinstance(prediction, dict) or prediction.get("scored") is not False:
        return None
    options = prediction.get("options")
    correct = prediction.get("correct_index")
    hints = prediction.get("hints")
    if (not prediction_options_valid(draft, options, correct)
            or type(correct) is not int or not 0 <= correct < len(options)
            or not isinstance(hints, list) or any(not nonblank(h) for h in hints)):
        return None
    if any(not isinstance(s.get("narration"), str) or not s["narration"].strip() for s in scenes):
        return None
    if any(not nonblank(draft.get(k)) for k in ("title", "objective")):
        return None
    if any(not nonblank(prediction.get(k)) for k in ("prompt", "explanation")):
        return None
    example = draft.get("example", {})
    transfer = draft.get("formative_transfer", {})
    if example is None:
        example = {}
    if transfer is None:
        transfer = {}
    if not isinstance(example, dict) or not isinstance(transfer, dict):
        return None
    # Only explicitly authored, unscored supported-language transfer programs are surfaced.
    transfer_code = transfer.get("code")
    if transfer_code is not None and (example.get("language") not in ("c", "cpp", "python", "java")
            or transfer.get("scored") is not False or not nonblank(transfer_code)
            or len(transfer_code) > 20000):
        return None
    def string(value):
        return value if isinstance(value, str) else None
    projected = {
        "lesson_id": package["lesson_id"], "version": package["content_version"],
        "title": draft["title"], "objective": draft["objective"],
        "theme": draft.get("theme") if draft.get("theme") in THEMES else "iris",
        "scenes": [{"phase": s["phase"], "narration": s["narration"],
                    "prompt": string(s.get("prompt"))} for s in scenes],
        "prediction": {"prompt": prediction["prompt"], "options": options,
                       "correct_index": correct, "hints": hints,
                       "explanation": prediction["explanation"]},
        "example": {"language": string(example.get("language")), "code": string(example.get("code")),
                    "expected": string(example.get("expected") or example.get("expected_stdout"))},
        "transfer": {"prompt": string(transfer.get("prompt")), "expected": string(transfer.get("expected") or transfer.get("stdout")),
                     "code": string(transfer_code)},
        "visual_lab_available": package["lesson_id"] in LAB_IDS,
        "review_only": True,
    }
    if quality is not None:
        projected["scenes"] = [{**scene, **enriched} for scene, enriched in zip(projected["scenes"], quality["scenes"])]
        if "example_trace" in quality:
            projected["example"]["authored_trace"] = quality["example_trace"]
        projected["prediction"]["hints"] = quality["scenes"][2]["hints"]
        if quality.get("transfer_program"):
            projected["transfer"].update(code=quality["transfer_program"]["code"],
                                         expected=quality["transfer_program"]["expected_stdout"])
        if "transfer_trace" in quality:
            projected["transfer"]["authored_trace"] = quality["transfer_trace"]
        projected["interview"] = quality["interview"]
    return projected


def load_review(slug: str, *, root=ROOT):
    # Select only exact authored IDs from known files. Never construct a path
    # from untrusted request input until identity is matched.
    matches = []
    try:
        for name in BATCHES:
            data = json.loads((root / "data/intake/cresnel_v1" / name).read_text(encoding="utf-8"))
            matches.extend(d for d in data["lessons"] if d.get("base_lesson_id") == slug)
        if len(matches) != 1 or not slug or not all(c.isascii() and (c.isalnum() or c in "._-") for c in slug) or ".." in slug:
            return None
        raw = (root / "content/lesson_packages" / (slug + ".json")).read_bytes()
        from app.content.cresnel_quality import quality_for
        return project_draft(matches[0], json.loads(raw), git_blob_hash(raw), quality=quality_for(root, matches[0]))
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None
