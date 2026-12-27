"""One read-only launch inventory across question banks, lessons and local Git refs.

Run from a full repository checkout:
    git fetch --all
    python -m scripts.audit_consolidated_content --output /tmp/bc-content-audit.json
(run the Python command from backend). No content is published, changed, or
classified as independently reviewed by this command. Fetch is separate.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from app.services.question_governance import BANK_OWNERSHIP
from app.services.question_release import normalize_question
from app.services.skill_taxonomy import all_canonical_ids
from app.content.curriculum.kinetic_intake import load_kinetic_intake

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
RAW = BACKEND / "app/data/questions_bank.json"
PROPOSALS = BACKEND / "app/data/intake/legacy_bank_mapping_proposals_v1.json"
PARAMETRIC = BACKEND / "app/data/intake/cresnel_v1/parametric"
INTAKE = BACKEND / "app/data/intake/experience_v1/consolidated"


def normalize_label(value):
    value = unicodedata.normalize("NFKC", str(value or "")).lower()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def group_key(row):
    return tuple(normalize_label(row.get(k)) for k in ("type", "topic", "sub_topic"))


def read_rows(path):
    document = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(document, list):
        return document
    if isinstance(document, dict) and isinstance(document.get("questions"), list):
        return document["questions"]
    raise ValueError("Unsupported bank envelope")


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def legacy_mapping(canonical):
    document = json.loads(PROPOSALS.read_text(encoding="utf-8"))
    if document.get("status") != "UNVERIFIED_MAPPING_PROPOSALS_ONLY":
        raise ValueError("Unexpected proposal state")
    if git_blob(RAW.read_bytes()) != document["source_blob"]:
        raise ValueError("Legacy bank changed; mapping proposals need regeneration")
    rules = {}
    for row in document["rules"]:
        key = (row["type"], row["topic"], row["subtopic"])
        if key in rules or row["proposed_skill_id"] not in canonical:
            raise ValueError("Invalid or duplicate mapping rule")
        rules[key] = row["proposed_skill_id"]
    counts, accepted, blocked = Counter(), Counter(), Counter()
    gaps = Counter()
    rows = read_rows(RAW)
    for row in rows:
        key = group_key(row)
        skill = rules.get(key)
        if not skill:
            gaps[key] += 1
            continue
        counts[skill] += 1
        try:
            normalized = normalize_question(row)
            accepted[normalized["format"]] += 1
        except (ValueError, TypeError, KeyError) as exc:
            blocked[str(exc)] += 1
    if (len(rows) != document["source_records"]
            or sum(counts.values()) != document["proposed_records"]
            or dict(counts) != document["counts_by_skill"]):
        raise ValueError("Mapping proposal inventory changed")
    return {
        "records": len(rows), "proposed_skill_records": sum(counts.values()),
        "unmapped_records": sum(gaps.values()),
        "proposed_by_skill": dict(sorted(counts.items())),
        "normalization_pass_by_format": dict(accepted),
        "normalization_blockers": dict(blocked),
        "unmapped_groups": [{"type": t, "topic": k, "subtopic": s, "records": n}
                            for (t, k, s), n in gaps.most_common()],
        "reviewed": False,
    }


def question_inventory(canonical):
    paths = {BACKEND / entry["bank"] for entry in BANK_OWNERSHIP}
    paths.update(PARAMETRIC.glob("batch_*.json"))
    paths.update(BACKEND / "app/data" / name for name in (
        "debugging_bank.json", "system_design_bank.json", "parametric_practice_bank.json"))
    by_id, by_prompt = defaultdict(set), defaultdict(set)
    per_skill, formats, sources = Counter(), Counter(), []
    missing, invalid = [], []
    seen_pairs = set()
    for path in sorted(paths):
        relative = str(path.relative_to(BACKEND))
        if not path.is_file():
            missing.append(relative)
            continue
        try:
            rows = read_rows(path)
        except (OSError, ValueError) as exc:
            invalid.append({"path": relative, "reason": str(exc)})
            continue
        source_count = 0
        for row in rows:
            if not isinstance(row, dict):
                continue
            identity = row.get("id")
            prompt = row.get("question") or row.get("prompt") or row.get("text")
            if not isinstance(identity, str) or not isinstance(prompt, str):
                continue
            # Preserve code case and line boundaries. This is exact identity,
            # not a claim of semantic novelty.
            prompt_hash = hashlib.sha256(prompt.strip().encode()).hexdigest()
            source_count += 1
            by_id[identity].add(prompt_hash)
            by_prompt[prompt_hash].add(identity)
            if (identity, prompt_hash) in seen_pairs:
                continue
            seen_pairs.add((identity, prompt_hash))
            skill = row.get("skill_id")
            if isinstance(skill, str) and skill in canonical:
                per_skill[skill] += 1
            try:
                formats[normalize_question(row)["format"]] += 1
            except (ValueError, TypeError, KeyError):
                formats["requires_review"] += 1
        sources.append({"path": relative, "records": len(rows),
                        "identified_records": source_count})
    return {"sources": sources, "missing_registered_or_historical_paths": missing,
            "unsupported_sources": invalid, "distinct_ids": len(by_id),
            "distinct_exact_prompts": len(by_prompt),
            "id_prompt_pairs": len(seen_pairs),
            "conflicting_ids": sorted(k for k, v in by_id.items() if len(v) > 1),
            "same_prompt_multiple_ids": sum(len(v) > 1 for v in by_prompt.values()),
            "format_counts": dict(formats), "explicit_skill_counts": dict(sorted(per_skill.items()))}


def curriculum_inventory(canonical):
    lessons = load_kinetic_intake()
    plan = json.loads((INTAKE / "kinetic_curriculum_v2_plan.json").read_text(encoding="utf-8"))
    units = [u for g in plan["foundations"] for u in g["units"]]
    for key in ("computational_thinking", "pseudocode", "c_language", "cpp_language",
                "python_language", "java_language", "dsa_prerequisites"):
        units.extend(u for g in plan[key]["groups"] for u in g["units"])
    units.extend(u for g in plan["patterns"] for u in g["units"])
    units.extend(u for g in plan["placement_subjects"]["subjects"] for u in g["units"])
    missing = [u["planning_id"] for u in units if u.get("draft_lesson_id") not in lessons
               or lessons[u["draft_lesson_id"]]["planning_id"] != u["planning_id"]]
    skills = Counter(row["skill_id"] for row in lessons.values())
    return {"drafts": len(lessons), "locked_target": plan["lock"]["target_learning_units"],
            "locked_units": len(units), "missing_locked_units": missing,
            "embedded_formative_checks": sum(len(r.get("interactive_practice", [])) +
                                             len(r.get("assessment", [])) for r in lessons.values()),
            "by_domain": dict(Counter(r["domain"] for r in lessons.values())),
            "by_skill": dict(sorted(skills.items())),
            "skills_without_kinetic_draft": sorted(set(canonical) - set(skills)),
            "production_certified": False}


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args], timeout=120)


def content_tree(ref):
    result = {}
    for record in git("ls-tree", "-r", "-z", ref).split(b"\0"):
        if not record:
            continue
        head, path = record.split(b"\t", 1)
        mode, kind, oid = head.decode().split()
        name = path.decode("utf-8", errors="surrogateescape")
        # Only regular JSON content assets. Never restore scripts, configuration,
        # public answer exports, or arbitrary files from an old branch.
        if kind != "blob" or mode not in {"100644", "100755"} or not name.endswith(".json"):
            continue
        if (name.startswith(("backend/app/data/", "backend/app/content/"))
                or "/source/backend/app/data/intake/" in name
                or name.startswith("patched-preview-batchC/")):
            result[name] = oid
    return result


def branch_inventory():
    current = content_tree("HEAD")
    current_blobs = set(current.values())
    refs = git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").decode().splitlines()
    reports = []
    for ref in refs:
        if ref.endswith("/HEAD"):
            continue
        source = content_tree(ref)
        unique = []
        for path, blob in sorted(source.items()):
            if blob in current_blobs:
                continue
            unique.append({"path": path, "blob": blob,
                           "status": "different_version" if path in current else "missing_path"})
        reports.append({"ref": ref, "content_files": len(source), "unique_content_blobs": unique})
    return {"refs_scanned": len(reports), "target_content_files": len(current),
            "refs": reports, "scope": "locally available refs; fetch all remotes separately"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--skip-git", action="store_true")
    args = parser.parse_args()
    canonical = set(all_canonical_ids())
    report = {"mode": "inventory_only", "canonical_skills": len(canonical),
              "certified_for_launch": False, "errors": {}}
    for name, fn in (("legacy_mapping", lambda: legacy_mapping(canonical)),
                     ("questions", lambda: question_inventory(canonical)),
                     ("curriculum", lambda: curriculum_inventory(canonical)),
                     ("branches", branch_inventory)):
        if name == "branches" and args.skip_git:
            continue
        try:
            report[name] = fn()
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            report["errors"][name] = str(exc)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=True, indent=2)
    print(json.dumps({"report": str(args.output), "sections": sorted(report),
                      "errors": report["errors"], "certified_for_launch": False}, indent=2))
    if report["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
