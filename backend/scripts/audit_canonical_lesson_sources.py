"""Read-only canonical lesson recovery audit; never a serving registry.

Run from any directory:
  python backend/scripts/audit_canonical_lesson_sources.py --output /tmp/lesson-census.json
  python backend/scripts/audit_canonical_lesson_sources.py --verify-generated --output /tmp/lesson-census.json

--verify-generated requires the existing backend dependencies; it runs the real
draft converter and compares JSON structurally. No mutation or publication.
"""
from __future__ import annotations
import argparse
import ast
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "backend" / "app"
INTAKE = APP / "data/intake/experience_v1/consolidated"
DRAFTS = APP / "data/drafts/lesson_packages/kinetic"
PACKAGES = APP / "content/lesson_packages"
SOURCE = APP / "content/curriculum/kinetic_intake.py"

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def normalized(value):
    if isinstance(value, str):
        return " ".join(value.casefold().split())
    if isinstance(value, list):
        return [normalized(v) for v in value]
    if isinstance(value, dict):
        return {k: normalized(v) for k,v in sorted(value.items()) if k not in {
            "id", "slug", "lesson_id", "planning_id", "source_provenance",
            "review_state", "trust_status", "publication_status"}}
    return value

def title_key(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").casefold()).strip()

def fingerprint(value):
    return hashlib.sha256(json.dumps(normalized(value), sort_keys=True,
                                    ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()

def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def registered_files(source=SOURCE):
    tree = ast.parse(source.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "DRAFT_FILES" for t in node.targets):
            if not isinstance(node.value, (ast.Tuple, ast.List)):
                raise ValueError("Unexpected DRAFT_FILES registry")
            result = []
            for entry in node.value.elts:
                if not (isinstance(entry, ast.BinOp) and isinstance(entry.op, ast.Div)
                        and isinstance(entry.left, ast.Name) and entry.left.id == "INTAKE"
                        and isinstance(entry.right, ast.Constant) and isinstance(entry.right.value, str)):
                    raise ValueError("Unsupported DRAFT_FILES expression; inspect existing registry")
                name = entry.right.value
                if Path(name).name != name or not name.endswith(".json"):
                    raise ValueError(f"Unsafe registry filename: {name}")
                result.append(name)
            if len(set(result)) != len(result):
                raise ValueError("Duplicate source file registration")
            return result
    raise ValueError("DRAFT_FILES registry not found")

def group_duplicates(records, key):
    groups = defaultdict(list)
    for row in records:
        groups[key(row)].append(row["id"])
    return [{"key": k, "ids": ids} for k,ids in sorted(groups.items()) if len(ids)>1]

def census(verify_generated=False):
    inputs, rows, packets, errors = [], {}, [], []
    seen_plan = {}
    for name in registered_files(SOURCE):
        path = INTAKE / name
        batch = load(path)
        if not isinstance(batch, list):
            raise ValueError(f"Expected list at {path}")
        inputs.append({"file": str(path.relative_to(ROOT)), "sha256": file_sha(path), "records": len(batch)})
        for row in batch:
            ident, plan = row["lesson_id"], row["planning_id"]
            if ident in rows or plan in seen_plan:
                raise ValueError(f"Duplicate registered identity or planning id: {ident}/{plan}")
            if Path(ident).name != ident or not ident.startswith("kinetic."):
                raise ValueError(f"Unsafe lesson identity: {ident}")
            rows[ident] = row
            seen_plan[plan] = ident
            public = {k:row.get(k) for k in ("domain","language","skill_id","title","description",
                      "learning_objectives","concept_explanation","worked_example","interactive_practice",
                      "assessment","transfer_task")}
            draft = DRAFTS / f"{ident}.json"
            packets.append({"id":ident,"planning_id":plan,"domain":row.get("domain"),
                "skill_id":row.get("skill_id"),"title":row.get("title"),"language":row.get("language"),
                "source_file":name,"content_fingerprint":fingerprint(public),
                "generated_present":draft.is_file(),"generated_sha256":file_sha(draft) if draft.is_file() else None,
                "trust_status":row.get("trust_status"),"publication_status":row.get("publication_status")})
    generated = {p.stem:p for p in DRAFTS.glob("*.json")}
    authored = []
    for path in sorted(PACKAGES.glob("*.json")):
        try:
            row = load(path)
            activities = row.get("activities") or []
            authored.append({"id":row["lesson_id"],"file":str(path.relative_to(ROOT)),
                "title":row.get("title"),"skill_id":row.get("skill_id"),"sha256":file_sha(path),
                "content_version":row.get("content_version"),
                "activity_count":len(activities),
                "missing_program_ir":[a.get("id") for a in activities
                    if a.get("simulation_engine_id")=="programming_state_v1"
                    and not (a.get("parameters") or {}).get("program")],
                "scored_ref_missing_version":[a.get("id") for a in activities
                    if a.get("scored") and not (a.get("parameters") or {}).get("assessment_version")]})
        except (OSError,ValueError,TypeError,KeyError) as exc:
            errors.append({"file":str(path.relative_to(ROOT)),"error":type(exc).__name__})
    sidecars=[]
    for batch in ("a","b"):
        manifest=INTAKE.parent / f"content_enrichment_v2_{batch}/manifest.json"
        for candidate in load(manifest)["inventory"]:
            id_=seen_plan.get(candidate["planning_id"])
            row=rows.get(id_,{})
            exact=bool(id_ and candidate["domain"]==row.get("domain") and title_key(candidate["topic"])==title_key(row.get("title")))
            sidecars.append({"planning_id":candidate["planning_id"],"domain":candidate["domain"],
                "topic":candidate["topic"],"source_id":id_ if exact else None,
                "decision":"attach_after_review" if exact else "unmatched_or_conflicting_review"})
    parity={"status":"not_run","matches":[],"differs":[],"not_present":[]}
    if verify_generated:
        sys.path.insert(0,str(ROOT/"backend"))
        from app.content.curriculum.kinetic_package_drafts import draft_to_package
        parity["status"]="checked"
        for ident,row in sorted(rows.items()):
            path=generated.get(ident)
            if not path:
                parity["not_present"].append(ident)
                continue
            try:
                expected=draft_to_package(row)
                if load(path)==expected:
                    parity["matches"].append(ident)
                else:
                    parity["differs"].append(ident)
            except (ValueError,KeyError,TypeError,OSError) as exc:
                parity["differs"].append(ident)
                errors.append({"id":ident,"error":type(exc).__name__})
    return {"scope":"audit-only; no publication or deletion",
            "registered_sources":inputs,"source_records":len(rows),
            "source_domain_counts":dict(Counter(r["domain"] for r in packets)),
            "generated_count":len(generated),
            "generated_missing":sorted(set(rows)-set(generated)),
            "generated_orphans":sorted(set(generated)-set(rows)),
            "source_records_with_generated":len(set(rows)&set(generated)),
            "source_exact_payload_duplicate_groups":group_duplicates(packets,lambda r:r["content_fingerprint"]),
            "source_title_review_groups":group_duplicates(packets,lambda r:(str(r["domain"])+"|"+title_key(r["title"]))),
            "existing_package_file_count":len(list(PACKAGES.glob("*.json"))),
            "authored_package_duplicate_ids":group_duplicates(authored,lambda r:r["id"]),
            "authored_package_same_skill_title_review_groups":group_duplicates(authored,lambda r:str(r["skill_id"])+"|"+title_key(r["title"])),
            "sidecar_rows":len(sidecars),"exact_sidecar_joins":sum(bool(r["source_id"]) for r in sidecars),
            "generated_conversion_parity":parity,"errors":errors,
            "source_inventory":packets,"existing_packages":authored,"sidecar_inventory":sidecars}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--verify-generated",action="store_true")
    args=parser.parse_args()
    result=census(args.verify_generated)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("source_records","source_records_with_generated","generated_count",
        "existing_package_file_count","sidecar_rows","exact_sidecar_joins")},indent=2))
    print("Generated parity:",result["generated_conversion_parity"]["status"],
          "matches",len(result["generated_conversion_parity"]["matches"]),
          "differs",len(result["generated_conversion_parity"]["differs"]))
    print("Errors:",len(result["errors"]),"Report:",args.output)
    return int(bool(result["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
