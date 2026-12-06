"""Stage existing company-bank MCQs into the canonical question-release format.

No automatic publication, no invented skills, no conversion of a validation result
into human review. Input mappings must bind exact source bank, id, SHA-256,
canonical skill, version, minutes, and assessment reservation decision.
The output remains an operator-only review bank until individual release records
are authorized by the existing question_release workflow.

Usage (from backend):
  python -m scripts.stage_company_bank --bindings bindings.json
  python -m scripts.stage_company_bank --bindings bindings.json --write
"""
import argparse
import json
from pathlib import Path
from app.services.question_store import BACKEND_ROOT
from app.services.question_release import digest, normalize_question
from app.services.skill_taxonomy import is_canonical
from scripts.company_bank_inventory import BANKS, records, normalized_choice

OUTPUT="app/data/releases/company_bank_candidates.json"

def convert(raw, binding):
    if raw.get("id")!=binding.get("id") or digest(raw)!=binding.get("source_sha256"):
        raise ValueError("Source identity/hash mismatch")
    skill=binding.get("skill_id")
    minutes=binding.get("estimated_minutes")
    version=binding.get("version")
    if not isinstance(skill,str) or not is_canonical(skill):
        raise ValueError("Canonical skill binding required")
    if type(minutes) is not int or not 1<=minutes<=120 or not isinstance(version,str) or not version.strip():
        raise ValueError("Explicit minutes and version required")
    if type(binding.get("assessment_only")) is not bool:
        raise ValueError("Explicit practice or assessment reservation required")
    if binding.get("assessment_only") and not isinstance(binding.get("family"),str):
        raise ValueError("Reserved checks require an explicit reviewed family candidate")
    q=normalized_choice(raw)
    if not isinstance(q.get("hints"),list) or not q["hints"]:
        raise ValueError("Progressive hints required")
    if not isinstance(q.get("explanation"),str) or not q["explanation"].strip():
        raise ValueError("Explanation required")
    # Preserve source identity and source provenance; never infer exam attribution.
    result={**q,"review_state":"unverified","assessment_only":binding["assessment_only"],
            "candidate_binding":{"skill_id":skill,"version":version,"estimated_minutes":minutes},
            "skill_id":skill,"estimated_minutes":minutes,
            "origin":{"bank":binding["bank"],"question_id":raw["id"],"source_sha256":digest(raw),
                      "provenance":raw.get("provenance"),"source_urls":raw.get("source_urls") or raw.get("source_url"),
                      "company_associations":raw.get("company_associations"),"attribution":"source_tags_not_verified_exam_claim"}}
    if binding.get("family"):result["family"]=binding["family"]
    if binding.get("language"):result["language"]=binding["language"]
    return result

def stage(bindings):
    indexes={}
    result=[]
    seen=set()
    for b in bindings:
        bank=b["bank"]
        if bank not in BANKS:raise ValueError("Bank not in reviewed inventory")
        if bank not in indexes:
            idx={}
            for q in records(json.loads((BACKEND_ROOT/bank).read_text(encoding="utf-8-sig"))):
                if not isinstance(q,dict) or not isinstance(q.get("id"),str):continue
                if q["id"] in idx:raise ValueError("Duplicate source id: "+q["id"])
                idx[q["id"]]=q
            indexes[bank]=idx
        q=convert(indexes[bank][b["id"]],b)
        if q["id"] in seen:raise ValueError("Cross-bank candidate id collision: "+q["id"])
        seen.add(q["id"]);result.append(q)
    return {"schema_version":1,"status":"UNVERIFIED_UNPUBLISHED","questions":result}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bindings",type=Path,required=True)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    payload=stage(json.loads(args.bindings.read_text(encoding="utf-8")))
    if args.write:
        path=BACKEND_ROOT/OUTPUT
        # Never replace a previously reviewed immutable bank.
        with path.open("x",encoding="utf-8") as f:json.dump(payload,f,indent=2,ensure_ascii=False)
    print(json.dumps({"candidates":len(payload["questions"]),"written":args.write,"published":0},indent=2))

if __name__=="__main__":main()
