"""Export immutable curriculum design work packets for offline ChatGPT -> Codex handoff.

Operator tool only. No question bank, private assessment, runtime, review or DB
writes. The existing seven design ledgers remain authoritative design input.
Requires Python 3.10+ stdlib, no installed project packages or API keys.

Run from repository root:
  python frontend/scripts/export_curriculum_workpacks.py --out ../bountycode-packets --max-rows 100
  python frontend/scripts/export_curriculum_workpacks.py --out ../bountycode-code --recipe CODE --max-rows 500
  python frontend/scripts/export_curriculum_workpacks.py --validate PACKET.zip PROPOSALS.jsonl

A valid proposal is a draft handoff, NOT a source mapping, package, or release.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
import zipfile
from collections import defaultdict
from pathlib import Path

STREAMS = ("quant", "programming", "dsa", "reasoning", "verbal", "sql-dbms", "cs-career")
FIELDS = ("design_ref", "priority", "model", "recipe", "subgroup", "teaching_brief",
          "verification_or_trap", "mapping_status")
BEATS = ("feel", "discover", "predict", "build", "break", "transfer", "return")
STATUSES = {"REUSE_CANDIDATE", "NEEDS_CAPABILITY", "BLOCKED"}
BRIEF = """# BountyCode design work packet — candidate only

The TSV is a slice of the founder's existing curriculum design, not published lessons.
The recipe column is a suggested family, not a verified runtime binding. Do not rewrite
the PRD, build individual React pages, create an engine, or generate canonical questions,
answer keys, company attribution, private tests, mastery decisions or review approvals.

For this whole packet, identify shared behavior and presentation requirements first.
Reuse identical semantics through one capability; retain unique concept-specific
interactions and visual choreography. For every requested design_ref, provide one
JSONL object with these exact keys:
- design_ref, row_sha256: exactly as in outcomes.tsv
- status: REUSE_CANDIDATE, NEEDS_CAPABILITY, or BLOCKED
- capability: short proposed semantic operation/family (not an invented canonical ID)
- teaching_beats: object with feel, discover, predict, build, break, transfer, return;
  each a concrete, concise student action or explanation, or empty when BLOCKED
- visual: state, semantic transitions, and comparison; distinguish observed code traces
  from authored teaching. Light mature palettes, meaningful motion, 1.5x/replay,
  accessible/mobile, original Java notebook quality. No generic reskin.
- verification: concrete reference/parity and boundary checks; no claimed passing tests.
- dependencies: array of questions for the owner, missing evidence/contracts, or
  exact source references supplied in the packet. Do not guess source IDs.
  Include formative hints, reviewed independent family, discrimination/repair/fresh
  retest, revision/mind map, progression and placement links where relevant.
  Mark missing evidence honestly; never output grading keys.

Return PROPOSALS.jsonl only (one object per line). If limited, return a partial file
and let the local validator report remaining refs; never silently skip. Group common
operations in capability names so Codex can implement/reuse once. All outputs are
quarantined draft proposals. Local validation only checks handoff structure/coverage,
not pedagogy, actual runtime support, evidence, review or publication.
Codex must inspect exact source and existing registry/lesson-package schema, verify
semantics, integrate through the existing renderer and Jagadeesh's authoritative
contracts, run affected tests, and record the real mapping and review gates.
"""

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def read_rows(repo: Path):
    rows, source_hashes, seen = [], {}, set()
    for stream in STREAMS:
        rel = f"docs/final-sprint/module-design/{stream}.tsv"
        raw = (repo / rel).read_bytes()
        source_hashes[rel] = sha(raw)
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), delimiter="\t")
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f"{rel}: unexpected ledger columns")
        for record in reader:
            if None in record or any(record.get(k) is None for k in FIELDS):
                raise ValueError(f"{rel}: malformed row")
            ref, recipe = record["design_ref"], record["recipe"]
            if not ref or ref in seen or not re.fullmatch(r"[A-Z0-9_-]{1,32}", recipe):
                raise ValueError(f"{rel}: duplicate/invalid design reference or recipe: {ref!r}/{recipe!r}")
            seen.add(ref)
            rows.append(dict(record, stream=stream, row_sha256=sha(canonical(record))))
    return rows, source_hashes

def zip_entry(archive: zipfile.ZipFile, name: str, content: bytes):
    info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o600 << 16
    archive.writestr(info, content)

def export(repo: Path, out: Path, max_rows: int, recipe_filter: str | None, source_ref: str):
    if not 1 <= max_rows <= 500:
        raise ValueError("max-rows must be 1..500")
    rows, hashes = read_rows(repo)
    groups = defaultdict(list)
    for row in rows:
        if recipe_filter is None or row["recipe"] == recipe_filter:
            groups[row["recipe"]].append(row)
    if not groups:
        raise ValueError("no matching curriculum recipe")
    if out.exists() and any(out.iterdir()):
        raise ValueError("output directory must be empty; preserve prior packets")
    out.mkdir(parents=True, exist_ok=True)
    packets = []
    for recipe, members in sorted(groups.items()):
        for start in range(0, len(members), max_rows):
            batch = members[start:start + max_rows]
            manifest = {
                "format": 1, "kind": "design-work-packet", "release_status": "DRAFT_ONLY",
                "base_ref": source_ref, "recipe": recipe,
                "rows": [{"design_ref": r["design_ref"], "row_sha256": r["row_sha256"]} for r in batch],
                "source_files_sha256": {p: h for p, h in hashes.items()
                                        if any(p.endswith("/" + r["stream"] + ".tsv") for r in batch)},
            }
            packet_id = f"{recipe.lower()}-{start//max_rows+1:03d}-{sha(canonical(manifest))[:12]}"
            manifest["packet_id"] = packet_id
            buf = io.StringIO(newline="")
            writer = csv.DictWriter(buf, fieldnames=("stream", *FIELDS, "row_sha256"),
                                    delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(batch)
            path = out / (packet_id + ".zip")
            with zipfile.ZipFile(path, "x") as archive:
                zip_entry(archive, "manifest.json", canonical(manifest))
                zip_entry(archive, "outcomes.tsv", buf.getvalue().encode("utf-8"))
                zip_entry(archive, "TASK.md", BRIEF.encode("utf-8"))
            packets.append({"packet": path.name, "recipe": recipe, "rows": len(batch),
                            "sha256": sha(path.read_bytes()), "ids": [r["design_ref"] for r in batch]})
    index = {"format": 1, "base_ref": source_ref, "kind": "draft-input-index",
             "total_design_rows": len(rows), "selected_rows": sum(p["rows"] for p in packets),
             "packets": packets, "source_files_sha256": hashes}
    (out / "index.json").write_bytes(canonical(index) + b"\n")
    return index

def validate(packet: Path, proposals: Path):
    with zipfile.ZipFile(packet) as archive:
        # Never extract arbitrary paths. Only read our bounded manifest.
        info = archive.getinfo("manifest.json")
        if info.file_size > 300_000:
            raise ValueError("oversized manifest")
        manifest = json.loads(archive.read(info))
    if manifest.get("kind") != "design-work-packet" or manifest.get("release_status") != "DRAFT_ONLY":
        raise ValueError("not a draft design packet")
    expected = {r["design_ref"]: r["row_sha256"] for r in manifest["rows"]}
    if len(expected) != len(manifest["rows"]) or not 1 <= len(expected) <= 500:
        raise ValueError("invalid packet identities")
    allowed = {"design_ref", "row_sha256", "status", "capability", "teaching_beats",
               "visual", "verification", "dependencies"}
    if proposals.stat().st_size > 8_000_000:
        raise ValueError("oversized proposal file")
    seen, errors, statuses = set(), [], defaultdict(int)
    for i, line in enumerate(proposals.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
            if not isinstance(obj, dict) or set(obj) != allowed:
                raise ValueError("incorrect proposal keys")
            ref = obj["design_ref"]
            if not isinstance(ref, str) or ref not in expected or ref in seen:
                raise ValueError("unexpected or duplicate design_ref")
            if obj["row_sha256"] != expected[ref]:
                raise ValueError("stale or wrong source row hash")
            status = obj["status"]
            if status not in STATUSES:
                raise ValueError("invalid status")
            beats = obj["teaching_beats"]
            if not isinstance(beats, dict) or set(beats) != set(BEATS):
                raise ValueError("missing teaching beats")
            if any(not isinstance(v, str) or (status != "BLOCKED" and not v.strip()) for v in beats.values()):
                raise ValueError("invalid teaching beat")
            if any(not isinstance(obj[k], str) or not obj[k].strip() for k in ("capability", "visual", "verification")):
                raise ValueError("missing capability, visual or verification")
            deps = obj["dependencies"]
            if not isinstance(deps, list) or any(not isinstance(x, str) or not x.strip() for x in deps):
                raise ValueError("dependencies must be strings")
            if status == "BLOCKED" and not deps:
                raise ValueError("blocked proposal requires specific dependencies")
            seen.add(ref)
            statuses[status] += 1
        except (ValueError, TypeError, KeyError) as e:
            errors.append(f"line {i}: {e}")
    return {"packet_id": manifest["packet_id"], "valid_drafts": len(seen), "expected": len(expected),
            "missing": sorted(set(expected) - seen), "errors": errors, "draft_statuses": dict(statuses),
            "release_eligible": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--max-rows", type=int, default=100)
    parser.add_argument("--recipe")
    parser.add_argument("--source-ref", help="explicit source ref for a verified exported snapshot without Git")
    parser.add_argument("--validate", nargs=2, type=Path, metavar=("PACKET", "PROPOSALS"))
    args = parser.parse_args()
    try:
        if args.validate:
            result = validate(*args.validate)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 1 if result["errors"] or result["missing"] else 0
        if not args.out:
            parser.error("--out is required for export")
        if args.source_ref:
            ref = args.source_ref
        else:
            ref = subprocess.check_output(["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True).strip()
        result = export(args.repo, args.out, args.max_rows, args.recipe, ref)
        print(f"Exported {result['selected_rows']}/{result['total_design_rows']} design rows in {len(result['packets'])} draft packets. No release credit.")
        return 0
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile) as e:
        parser.exit(2, f"workpack: {e}\n")

if __name__ == "__main__":
    raise SystemExit(main())
