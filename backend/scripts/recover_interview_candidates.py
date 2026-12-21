"""Recover source-bound original-practice interview prompts for human review.

Do not use the legacy employer claims or duplicate '-v2' variants. This file
creates quarantined intake only; no grading keys or canonical skill mapping.
"""
from collections import defaultdict
import argparse
import json
import re
from pathlib import Path
from app.data.interview_question_bank import COMPANY_QUESTIONS
from scripts.parametric_review_handoff import source_blob
from scripts.question_visual_rollout import ROOT,records

QUOTAS={"behavioral":70,"technical":40,"coding":35,"system_design":35,"hr":25,"sql":25,"oop":25}
SOURCE="app/data/interview_question_bank.py"
# Unscored talking points, not technical answers or employer rubrics.
GUIDANCE={
 "behavioral": ["Describe a real situation and your responsibility.", "Explain your decisions and their actual outcome."],
 "hr": ["Use a specific truthful experience.", "Explain why it matters for the role."],
 "technical": ["State assumptions and explain the relevant mechanism.", "Discuss a limitation or failure case."],
 "coding": ["Clarify the input, output and edge cases.", "Explain an approach, its complexity and a test."],
 "system_design": ["Clarify requirements and constraints first.", "Explain tradeoffs, failure handling and how to verify the design."],
 "sql": ["Clarify schema and assumptions about nulls and duplicates.", "Explain how you would test the query."],
 "oop": ["Identify responsibilities and invariants.", "Explain how objects collaborate and which changes the design should support."],
}

def normalized(prompt):
    return " ".join(prompt.casefold().split())

def recover(existing, root=ROOT):
    seen={normalized(q["question"]) for q in existing if isinstance(q.get("question"),str)}
    groups=defaultdict(list)
    blob=source_blob((root/SOURCE).read_bytes())
    # Round-robin the legacy source groups to avoid selecting one employer's
    # entire synthetic prompt grid. Employer fields are never copied.
    sources=list(COMPANY_QUESTIONS.values())
    for category,target in QUOTAS.items():
        pools=[c["questions"].get(category,[]) for c in sources]
        poolsize=max(map(len,pools))
        for i in range(poolsize):
            for pool in pools:
                if i>=len(pool):
                    continue
                q=pool[i]; prompt=q["question"]; key=normalized(prompt)
                if q["id"].endswith("-v2") or key in seen:
                    continue
                # No claim of an actual employer interview in any selected prompt.
                if re.search(r"\b(?:asked (?:at|by)|actual interview question|previous year question)\b",prompt,re.I):
                    continue
                seen.add(key)
                groups[category].append({"id":"bc-interview-recovery-"+q["id"].replace("-","_"),
                    "type":"interview","topic":"interview","sub_topic":category,
                    "question":prompt,"hints":GUIDANCE[category],
                    "options":[],"companies":[],"assessment_only":False,
                    "trust_status":"UNVERIFIED","serving_status":"UNPUBLISHED",
                    "review_state":"unverified",
                    "source_provenance":{"source_file":SOURCE,"source_blob":blob,"source_item_id":q["id"],
                       "attribution":"legacy_prompt_recovered_for_original_practice_not_employer_verified"},
                    "review_required":["semantic_distinctness","prompt_correctness","difficulty","canonical_skill",
                                       "reference_approach","question_and_solution_visuals","independent_human_review"]})
                if len(groups[category])==target:
                    break
            if len(groups[category])==target:
                break
        if len(groups[category])!=target:
            raise ValueError("Insufficient distinct source prompts: "+category)
    return [q for category in QUOTAS for q in groups[category]]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    existing=[]
    for name in ("app/data/interview_practice_bank.json","app/data/intake/interview_depth_batch_01.json"):
        existing.extend(records(json.loads((ROOT/name).read_text(encoding="utf-8"))))
    rows=recover(existing)
    with args.output.open("x",encoding="utf-8") as f:
        json.dump({"schema_version":1,"release_status":"UNVERIFIED_UNPUBLISHED","questions":rows},f,ensure_ascii=False,indent=2)
    print(len(rows))

if __name__=="__main__":
    main()
