"""Plan all 10,000 review slots and extract existing source-backed visual assets.

This is an operator-only audit. No bank, grades, skills, release metadata, or
student DTOs are written. Input/output illustrations are not algorithm traces.
Run the founder inventory --review-queue first, then this script.
"""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
from app.services.practice_visuals import frame
from app.services.question_release import digest
from scripts.parametric_review_handoff import read_sources, packet, source_blob

ROOT = Path(__file__).resolve().parents[1]
BATCH_SIZE = 2000


def records(doc):
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict) and isinstance(doc.get("questions"), list):
        return doc["questions"]
    if isinstance(doc, dict) and isinstance(doc.get("sections"), dict):
        return [q for section in doc["sections"].values() for q in records(section)]
    raise ValueError("Unsupported bank envelope")


def extract_examples(q):
    """Copy explicitly authored public inputs, never hidden fixtures or outputs."""
    examples = q.get("public_examples")
    if not isinstance(examples, list):
        return []
    result = []
    for i, example in enumerate(examples):
        if not isinstance(example, dict) or example.get("format") != "illustrative_not_stdin":
            continue
        model = {"layout": "relation", "caption": f"Illustrative input {i+1}",
                 "cells": [{"label": "Input", "value": example.get("input_display")}]}
        # Render explicitly supplied JSON arrays as indexed input cells when possible.
        # The exact input string is retained for other formats; never parse prose.
        try:
            values = json.loads(example["input_display"])
        except (KeyError, TypeError, ValueError):
            values = None
        if isinstance(values, list) and 1 <= len(values) <= 12 and all(
                type(value) in (int, float, str, bool) or value is None for value in values):
            array = {**model, "layout":"array", "cells":[
                {"label":str(j), "value":json.dumps(value, ensure_ascii=False)}
                for j,value in enumerate(values)]}
            if frame(array) is not None:
                model = array
        if frame(model) is not None:
            result.append(model)
    return result


def extract_cpu_timeline(q):
    """Replay only explicit scheduled intervals, not recomputed scheduling answers."""
    trace = q.get("solution_trace")
    if not isinstance(trace, dict) or trace.get("kind") != "cpu_timeline":
        return []
    intervals = trace.get("intervals")
    if not isinstance(intervals, list) or not 2 <= len(intervals) <= 80:
        return []
    frames = []
    previous_end = None
    for interval in intervals:
        if not isinstance(interval, dict):
            return []
        start, end, process = interval.get("start"), interval.get("end"), interval.get("process")
        if (type(start) is not int or type(end) is not int or not 0 <= start < end
                or previous_end is not None and start < previous_end):
            return []
        model = {"layout": "timeline", "caption": "Authored CPU scheduling interval",
                 "cells": [{"label": "Process", "value": process},
                           {"label": "Start", "value": str(start)},
                           {"label": "End", "value": str(end)}]}
        if frame(model) is None:
            return []
        frames.append(model)
        previous_end = end
    return frames


def extract_system_trace(q):
    """Copy structured OS traces with bounded value cells; no computed outcomes."""
    trace = q.get("solution_trace")
    if not isinstance(trace, dict):
        return []
    kind = trace.get("kind")
    if kind == "cpu_timeline":
        return extract_cpu_timeline(q)
    if kind == "disk_head_path":
        values = trace.get("cylinders")
        if not isinstance(values,list) or not 2 <= len(values) <= 80 or any(
                type(v) is not int or v < 0 for v in values):
            return []
        return [{"layout":"timeline", "caption":"Authored disk head position",
                 "cells":[{"label":"Cylinder","value":str(value)}]} for value in values]
    if kind not in ("allocation_trace", "page_trace"):
        return []
    steps = trace.get("steps")
    if not isinstance(steps,list) or not 2 <= len(steps) <= 80:
        return []
    output = []
    for step in steps:
        if not isinstance(step,dict):
            return []
        if kind == "page_trace":
            keys = {"reference","resident_pages","fault","evicted"}
            sequence = step.get("resident_pages")
            scalar_keys = ["reference","evicted"]
            label = "Page fault" if step.get("fault") is True else "Page hit"
            if type(step.get("fault")) is not bool:
                return []
        else:
            keys = {"request_kb","hole","remaining_kb"}
            sequence = step.get("remaining_kb")
            scalar_keys = ["request_kb","hole"]
            label = "Authored allocation state"
        if (set(step) != keys or not isinstance(sequence,list) or not 1 <= len(sequence) <= 10
                or any(type(v) is not int or v < 0 for v in sequence)
                or any(step[k] is not None and type(step[k]) is not int for k in scalar_keys)):
            return []
        cells = [{"label":k,"value":str(step[k]) if step[k] is not None else "None"} for k in scalar_keys]
        cells.extend({"label":("Frame " if kind=="page_trace" else "Hole ")+str(i+1),
                      "value":str(value)} for i,value in enumerate(sequence))
        model = {"layout":"array","caption":label,"cells":cells}
        if frame(model) is None:
            return []
        output.append(model)
    return output


def allocate(targets, rows, batch_size=BATCH_SIZE):
    """Exactly target-sized slots; missing supply is explicit, not substituted."""
    groups = defaultdict(list)
    for row in rows:
        groups[row["domain"]].append(row)
    slots, overflow = [], []
    for domain, count in targets.items():
        candidates = groups.pop(domain, [])
        candidates.sort(key=lambda r: (
            not r["visual_frames_valid"], not r["walkthrough_valid"],
            "grading_key_review" in r["actions"],
            "format_and_independent_judge_review" in r["actions"],
            r["source"], r["source_index"]))
        eligible = [r for r in candidates if not r["excluded"]]
        chosen = eligible[:count]
        chosen_ids = {r["id"] for r in chosen}
        slots.extend(chosen)
        slots.extend({"domain": domain, "id": None, "status": "MISSING_SOURCE",
                      "actions": ["human_source_authoring"]} for _ in range(count-len(chosen)))
        overflow.extend(r for r in candidates if r["id"] not in chosen_ids or r["excluded"])
    overflow.extend(r for group in groups.values() for r in group)
    return [{"batch": i//batch_size+1, "slots": slots[i:i+batch_size]}
            for i in range(0, len(slots), batch_size)], overflow


def build(inventory, root=ROOT):
    if (inventory.get("failed_sources") or inventory.get("parametric_discovery_failed")
            or inventory.get("missing_parametric_batches") or inventory.get("release_count") is not None):
        raise ValueError("Complete offline inventory required")
    rejected = []
    source_rows = read_sources(root / "app/data/intake/cresnel_v1", rejected=rejected)
    review = {r["id"]: r for r in packet(source_rows, rejected)["items"]}
    quarantined = {r["id"]: r for r in rejected}
    sources, rows, assets, positions = {}, [], [], set()
    for ref in inventory["review_queue"]:
        name, index, identity = ref["source"], ref["source_index"], ref["id"]
        if (name, index) in positions:
            raise ValueError("Duplicate source position")
        positions.add((name, index))
        if name not in sources:
            path = (root / name).resolve()
            if not path.is_relative_to(root.resolve() / "app/data"):
                raise ValueError("Source outside versioned data")
            raw = path.read_bytes()
            sources[name] = (source_blob(raw), records(json.loads(raw.decode("utf-8-sig"))))
        blob, items = sources[name]
        if blob != ref["source_blob"] or type(index) is not int or not 0 <= index < len(items):
            raise ValueError("Stale inventory binding")
        q = items[index]
        if not isinstance(q, dict) or q.get("id") != identity:
            raise ValueError("Stale inventory identity")
        v = review.get(identity, {}) if name.startswith("app/data/intake/cresnel_v1/parametric/") else {}
        if v and (v["source_sha256"] != digest(q) or v["batch"] != Path(name).name):
            raise ValueError("Stale visual source binding")
        excluded = (identity in quarantined or not identity or
                    any(a in ref["actions"] for a in ("duplicate_id_review", "duplicate_prompt_review",
                                                     "identity_or_prompt_review", "grading_key_review")))
        examples, timeline = extract_examples(q), extract_system_trace(q)
        if examples or timeline:
            assets.append({"id":identity, "source":name, "source_blob":blob, "source_index":index,
                           "source_sha256":digest(q), "review_status":"UNVERIFIED",
                           "neutral_examples":examples, "post_answer_timeline":timeline})
        rows.append({**ref, "status":"QUARANTINED" if excluded else "PENDING_HUMAN_REVIEW",
                     "excluded":bool(excluded), "source_sha256":digest(q),
                     "visual_frames_valid":bool(v.get("visual_frames_valid")),
                     "walkthrough_valid":bool(v.get("walkthrough_valid")),
                     "guided_lab_valid":bool(v.get("guided_lab_valid")),
                     "source_example_frames":len(examples), "source_timeline_frames":len(timeline),
                     "production_ready":False})
    if len(rows) != inventory["totals"]["raw"]:
        raise ValueError("Inventory is incomplete")
    # No implicit assignment of missing interview supply to unrelated domains.
    batches, overflow = allocate(inventory["targets"], rows)
    for batch in batches:
        selected = [r for r in batch["slots"] if r["id"] is not None]
        batch["summary"] = {"planned":len(batch["slots"]), "source_bound":len(selected),
                            "missing_source":len(batch["slots"])-len(selected),
                            "valid_visual_frames":sum(r["visual_frames_valid"] for r in selected),
                            "valid_walkthroughs":sum(r["walkthrough_valid"] for r in selected),
                            "valid_guided_labs":sum(r["guided_lab_valid"] for r in selected),
                            "production_ready":0}
    return {"schema":1, "publication_authorized":False, "batches":batches,
            "overflow":overflow, "quarantined_parametric":rejected}, assets


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inventory", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--assets", type=Path, required=True)
    p.add_argument("--checkpoint", type=Path, help="Compact resumable, source-bound summary")
    args = p.parse_args()
    plan, assets = build(json.loads(args.inventory.read_text(encoding="utf-8")))
    outputs = [(args.output,plan),(args.assets,{"publication_authorized":False,"items":assets})]
    if args.checkpoint:
        rows = [r for b in plan["batches"] for r in b["slots"] if r["id"] is not None]
        checkpoint = {
            "schema":1, "publication_authorized":False,
            "target":sum(len(b["slots"]) for b in plan["batches"]),
            "batches":[{"batch":b["batch"],"status":"AUDITED_BLOCKED",
                        "slot_manifest_sha256":digest(b["slots"]),**b["summary"]}
                       for b in plan["batches"]],
            "source_bound":len(rows), "overflow":len(plan["overflow"]),
            "selected_review_actions":dict(sorted(Counter(a for r in rows for a in r["actions"]).items())),
            "source_assets":{"records":len(assets),
                             "neutral_input_frames":sum(len(a["neutral_examples"]) for a in assets),
                             "authored_system_trace_frames":sum(len(a["post_answer_timeline"]) for a in assets)},
            "release_eligibility_verified":0,
            "next_action":"Independent author/reviewer resolves missing sources, visual and solution drafts, and release gates. Re-run all five batches on source changes."}
        outputs.append((args.checkpoint,checkpoint))
    for path, doc in outputs:
        with path.open("x", encoding="utf-8") as handle:
            json.dump(doc, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"batches":[b["summary"] for b in plan["batches"]],
                      "overflow":len(plan["overflow"]), "source_assets":len(assets)}, indent=2))


if __name__ == "__main__":
    main()
