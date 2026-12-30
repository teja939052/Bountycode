#!/usr/bin/env python3
"""Export source review inventory and teaching-only notes for the ATLAS cohort.

Reuses the existing registry and player adapter. Never creates new skills,
question keys, approvals, official assessments or learner evidence.
The output is an engineering-review artifact, not a publication mechanism.
"""
from __future__ import annotations
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.content.curriculum.kinetic_intake import DRAFT_FILES, load_kinetic_intake
from app.content.curriculum.binary_search import BINARY_SEARCH_LESSON
from app.content.curriculum.cs_sql_basics import SQL_BASICS_LESSON
from app.content.lesson_access import lesson_available
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.content.lesson_release import lesson_digest

TARGETS = {"dsa":408,"sql":79,"dbms":57}

def build(output: Path) -> dict:
    output.mkdir(parents=True,exist_ok=True)
    source_paths={}
    for path in DRAFT_FILES:
        for raw in json.loads(path.read_text(encoding="utf8")):
            source_paths[raw["slug"]]=str(path.relative_to(BACKEND.parent))
    rows={slug:raw for slug,raw in load_kinetic_intake().items() if raw.get("domain") in TARGETS}
    counts=Counter(raw["domain"] for raw in rows.values())
    rows.update({"dsa_binary_search_01":BINARY_SEARCH_LESSON,"cs_sql_basics":SQL_BASICS_LESSON})
    source_paths.update({"dsa_binary_search_01":"backend/app/content/curriculum/binary_search.py","cs_sql_basics":"backend/app/content/curriculum/cs_sql_basics.py"})
    inventory=[]
    guide={domain:[f"# ATLAS {domain.upper()} — candidate teaching source review",
                  "Source-derived explanations and worked examples only. These are unverified/unpublished candidate records, not official independent questions, answers, or evidence. Source inventory exceeds the teaching-slot planning target; no count is a release claim."] for domain in TARGETS}
    for slug,raw in sorted(rows.items(),key=lambda pair:(pair[1]["domain"],pair[1]["skill_id"],pair[1]["title"],pair[0])):
        domain=raw["domain"]; public=public_lesson_content(adapt_for_lesson_player(raw,slug))
        if lesson_available(raw,slug,preview=False) or public["xp_reward"]!=0 or public.get("mode")!="formative":
            raise ValueError(f"Unexpected publication or gamification status: {slug}")
        example=raw["worked_example"]
        has_lenses=bool(example.get("language_lenses"))
        labs=[step for step in public["steps"] if step["step_type"]=="sql_lab"]
        inventory.append({"domain":domain,"lesson_id":slug,"planning_id":raw.get("planning_id",""),"skill_id":public["skill_id"],
            "title":raw["title"],"version":raw["version"],"path":source_paths[slug],"source_sha256":lesson_digest(raw),
            "formative_steps":len(public["steps"]),"four_language_lenses":has_lenses,"sqlite_labs":len(labs),
            "release_status":"UNPUBLISHED","independent_status":"NOT_VERIFIED"})
        notes=guide[domain]
        notes.extend([f"## {raw['title']}","",
                      f"**Source:** `{slug}` · `{public['skill_id']}` · v{raw['version']} · `{source_paths[slug]}`","",
                      "### Concept",raw["concept_explanation"]["text"],"",
                      "### Worked example",example.get("problem",""),"",example.get("explanation",""),"",
                      "### Transfer",raw.get("transfer_task",{}).get("problem",""),""])
        if has_lenses:
            for language,lens in example["language_lenses"].items():
                notes.extend([f"#### {language.upper()} implementation",lens["overview"],lens["library"],lens["complexity"],lens["pitfall"],""])
                for case in lens["teaching_cases"]:
                    notes.extend([f"**{case['label']}**",f"```{language}",case["code"].rstrip()," ```".lstrip(),"",
                                  "Authored teaching output:","```text",case["illustrative_output"].rstrip()," ```".lstrip(),case["reasoning"],""])
        elif example.get("teaching_cases"):
            for case in example["teaching_cases"]:
                notes.extend([f"**{case['label']}**",f"```{domain if domain=='sql' else 'text'}",case["code"].rstrip(),"```",
                              "Authored teaching output:","```text",case["illustrative_output"].rstrip(),"```",case["reasoning"],""])
        if labs:
            for step in labs:
                notes.extend([f"#### SQLite practice: {step['title']}",step["prompt"],step["schema_preview"],step["sample_data"],
                              "Run in the existing authenticated formative lesson player. Reference query intentionally not exported in this guide.",""])
        notes.append("---")
    with (output/"ATLAS_INVENTORY.csv").open("w",newline="",encoding="utf8") as f:
        writer=csv.DictWriter(f,fieldnames=list(inventory[0]));writer.writeheader();writer.writerows(inventory)
    for domain,sections in guide.items():
        (output/f"ATLAS_{domain.upper()}_LESSONS.md").write_text("\n\n".join(sections)+"\n",encoding="utf8")
    result={"design_targets":TARGETS,"registered_kinetic_drafts":dict(counts),"total_kinetic_drafts":sum(counts.values()),
            "additional_legacy_candidates":2,"total_projected":len(inventory),
            "four_language_candidates":sum(x["four_language_lenses"] for x in inventory),"sqlite_lab_steps":sum(x["sqlite_labs"] for x in inventory),
            "review_state":"CANDIDATE_UNPUBLISHED"}
    (output/"ATLAS_COVERAGE.json").write_text(json.dumps(result,indent=2)+"\n")
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--output",required=True,type=Path)
    print(json.dumps(build(p.parse_args().output),indent=2))
