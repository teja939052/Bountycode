"""Inventory merged company-preparation banks, without publication or data mutation.

Run from backend: python -m scripts.company_bank_inventory --output company-bank-inventory.json
Original files remain immutable. Existing validation is recorded, not converted into
human review. Explicit binding, format compatibility and provenance remain gates.
"""
import argparse
from collections import Counter, defaultdict
import json
import re
from pathlib import Path
from app.services.question_store import BACKEND_ROOT
from app.services.question_release import digest, normalize_question
from app.services.skill_taxonomy import graph_skill_id
from app.services.company_lens import company_id

BANKS = [
    "app/data/intake/questions _json_files/BountyCode_Aptitude_1000.json",
    "app/data/intake/questions _json_files/BountyCode_CN_200.json",
    "app/data/intake/questions _json_files/BountyCode_CPP_300 (1).json",
    "app/data/intake/questions _json_files/BountyCode_C_300.json",
    "app/data/intake/questions _json_files/BountyCode_DBMS_250.json",
    "app/data/intake/questions _json_files/BountyCode_DSA_500_Complete_Code_Draft.json",
    "app/data/intake/questions _json_files/BountyCode_Java_300.json",
    "app/data/intake/questions _json_files/BountyCode_OOP_150.json",
    "app/data/intake/questions _json_files/BountyCode_OS_200.json",
    "app/data/intake/questions _json_files/BountyCode_Pseudocode_300.json",
    "app/data/intake/questions _json_files/BountyCode_Python_300.json",
    "app/data/intake/questions _json_files/BountyCode_SQL_300_Rebuilt.json",
    "app/data/intake/questions _json_files/BountyCode_Software_Engineering_100.json",
    "app/data/intake/questions _json_files/pseudocode_generated_v2.json",
    "app/data/intake/New folder/BountyCode_CN_Additional_150.json",
    "app/data/intake/New folder/BountyCode_CPP_Additional_100.json",
    "app/data/intake/New folder/BountyCode_C_Additional_100.json",
    "app/data/intake/New folder/BountyCode_DBMS_Additional_50.json",
    "app/data/intake/New folder/BountyCode_Java_Additional_100.json",
    "app/data/intake/New folder/BountyCode_LR_351_1200.json",
    "app/data/intake/New folder/BountyCode_OS_Additional_150.json",
    "app/data/intake/New folder/BountyCode_Python_Additional_100.json",
    "app/data/intake/New folder/BountyCode_QA_451_1000.json",
    "app/data/intake/New folder/BountyCode_SE_Additional_200.json",
    "app/data/intake/New folder/BountyCode_SQL_Additional_100.json",
    "app/data/intake/New folder/BountyCode_VA_201_700.json"
]

def records(payload):
    if isinstance(payload,list):
        return payload
    if isinstance(payload,dict) and isinstance(payload.get("questions"),list):
        return payload["questions"]
    if isinstance(payload,dict) and isinstance(payload.get("sections"),dict):
        result=[]
        for section in payload["sections"].values():
            result.extend(records(section))
        return result
    raise ValueError("unsupported bank envelope")

def source_tags(raw):
    tags=raw.get("companies") or raw.get("company") or raw.get("company_tags") or []
    tags=[tags] if isinstance(tags,str) else list(tags) if isinstance(tags,list) else []
    associations=raw.get("company_associations") or []
    if isinstance(associations,list):
        tags += [a.get("company") for a in associations if isinstance(a,dict)]
    return sorted({company_id(t) for t in tags if isinstance(t,str) and t.strip()})


def normalized_choice(raw):
    """Reconcile explicit letter, numeric-index and exact-text keys only."""
    kind=raw.get("type") or raw.get("question_type") or raw.get("format")
    if kind and kind not in {"single_choice","mcq","multiple_choice","aptitude","logical","reasoning","verbal","pseudocode","cs_fundamentals"}:
        raise ValueError("format requires dedicated runtime or editorial adapter")
    options=raw.get("options")
    if isinstance(options,dict):
        options=[{"id":k,"text":v} for k,v in sorted(options.items())]
    if not isinstance(options,list) or len(options)<2:
        raise ValueError("no explicit options")
    labels=[v.get("id") if isinstance(v,dict) else chr(65+i) for i,v in enumerate(options)]
    values=[v.get("text") if isinstance(v,dict) else v for v in options]
    keys=[]
    for name in ("correct_option_id","answer_key"):
        if raw.get(name) is not None:
            match=[i for i,v in enumerate(labels) if v==raw[name]]
            if len(match)!=1:raise ValueError("invalid option identifier")
            keys.extend(match)
    if raw.get("correct_index") is not None:
        ix=raw["correct_index"]
        if type(ix) is not int or not 0<=ix<len(values):raise ValueError("invalid index")
        keys.append(ix)
    for name in ("correct_answer","answer","answer_text"):
        if raw.get(name) is not None:
            val=raw[name]
            # Some banks explicitly store the letter in answer and text in answer_text.
            text_matches=[i for i,v in enumerate(values) if v==val]
            label_matches=[i for i,v in enumerate(labels) if v==val] if name=="answer" else []
            if label_matches and text_matches and label_matches!=text_matches:
                # A literal letter can also be an option label. Only an explicit,
                # consistent answer_key can disambiguate the literal answer text.
                if (raw.get("answer_key") is None or len(text_matches)!=1
                        or not keys or any(k!=text_matches[0] for k in keys)):
                    raise ValueError("ambiguous answer label and text")
                match=text_matches
            else:
                match=label_matches or text_matches
            if len(match)!=1:raise ValueError("ambiguous or unmatched answer")
            keys.extend(match)
    keys.extend(i for i,v in enumerate(options) if isinstance(v,dict) and v.get("is_correct") is True)
    if not keys or len(set(keys))!=1:raise ValueError("missing or conflicting answer key")
    q={"id":raw.get("id"),"type":"mcq","question":raw.get("question") or raw.get("prompt") or raw.get("text"),
       "topic":raw.get("topic"),"difficulty":str(raw.get("difficulty","")).lower(),
       "options":values,"correct_index":keys[0],"companies":source_tags(raw),
       "hints":raw.get("hints") or [],"explanation":raw.get("explanation") or raw.get("solution")}
    return normalize_question(q)


def build():
    result=[];ids=defaultdict(list);stems=defaultdict(list)
    for name in BANKS:
        try:
            payload=json.loads((BACKEND_ROOT/name).read_text(encoding="utf-8-sig"))
            items=records(payload)
        except (OSError,ValueError,TypeError) as exc:
            result.append({"bank":name,"error":str(exc),"items":[]})
            continue
        report=[]
        for raw in items:
            if not isinstance(raw,dict):
                report.append({"error":"non-object item"});continue
            key=raw.get("id")
            prompt=raw.get("question") or raw.get("prompt") or raw.get("text")
            tags=raw.get("companies") or raw.get("company") or raw.get("company_tags") or []
            tags=[tags] if isinstance(tags,str) else tags if isinstance(tags,list) else []
            row={"id":key,"source_sha256":digest(raw),"format":raw.get("question_type") or raw.get("type") or raw.get("format"),
                 "skill_id":next((s for k in ("canonical_skill_id","skill_id","canonical_skill") if (s:=graph_skill_id(raw.get(k)))),None),
                 "company_tags":source_tags(raw),
                 "review_state":raw.get("trust_status") or raw.get("trust_state") or raw.get("review_status"),
                 "publication_authorized":False}
            if isinstance(key,str):ids[key].append(name)
            if isinstance(prompt,str):stems[re.sub(r"\s+"," ",prompt.casefold()).strip()].append((name,key))
            try:
                normalized_choice(raw)
                row["choice_adapter"]="structurally_compatible"
            except (ValueError,TypeError,KeyError) as exc:
                row["choice_adapter"]="blocked"
                row["adapter_reason"]=str(exc)
            report.append(row)
        result.append({"bank":name,"raw_count":len(items),"items":report})
    duplicate_ids={k:v for k,v in ids.items() if len(v)>1}
    repeated_stems=sum(len(v)-1 for v in stems.values() if len(v)>1)
    for bank in result:
        for row in bank["items"]:
            row["duplicate_id"]=isinstance(row.get("id"),str) and row["id"] in duplicate_ids
        bank["summary"]={"raw_count":bank.get("raw_count",0),"choice_compatible":sum(r.get("choice_adapter")=="structurally_compatible" for r in bank["items"]),
                         "missing_skill":sum(not r.get("skill_id") for r in bank["items"]),
                         "duplicate_ids":sum(r.get("duplicate_id",False) for r in bank["items"]),
                         "formats":dict(Counter(str(r.get("format")) for r in bank["items"]))}
    return {"mode":"read_only","banks":result,"raw_count":sum(b.get("raw_count",0) for b in result),
            "duplicate_ids":duplicate_ids,"repeated_exact_stems":repeated_stems,"published":0}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    report=build()
    if args.output:args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({**report,"banks":[{k:v for k,v in b.items() if k!="items"} for b in report["banks"]]},indent=2))
