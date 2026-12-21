"""Source-bound private review packets for the existing 10,000 target slots.

Reuses existing authored drafts, reviewed-shape v1 models, deterministic
reasoning recipes and bounded pseudocode. No release flags, canonical keys,
skills, company labels or grading evidence are written. V2 is a review
candidate, not a release bank. Workbook fixtures remain private.
"""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from app.services.practice_visuals import validate_visual_bundle
from app.services.question_release import digest
from scripts.build_question_visual_drafts import chunks,pages
from scripts.question_visual_rollout import ROOT,records
from scripts.parametric_review_handoff import source_blob
from scripts.reasoning_visual_models import model,ModelMismatch
from scripts.explicit_pseudocode_models import explicit_model
from scripts.question_hint_recipes import proposed_hints
from app.services.source_analysis import inspect_structure
from scripts.build_dsa_teaching_traces import Unsupported,BreakLoop,ContinueLoop

DIR=Path("app/data/intake/cresnel_v1/question_visual_drafts")


def read_gzip(root,path):
    with gzip.open(root/path,"rt",encoding="utf-8") as file:return json.load(file)


def build(plan,root=ROOT):
    # Existing draft is immutable and is not regenerated into a second bank.
    prior=read_gzip(root,DIR/"rollout_v1.json.gz")
    draft_by_id={x["id"]:x for b in prior["batches"] for x in b["items"]}
    known={}
    for name in ("dsa_workbook_trace_v1.json.gz","pseudocode_trace_v1.json.gz"):
        for row in read_gzip(root,DIR/name)["items"]:
            known[row["id"]]=(name,row)
    sources={};used=set();totals=Counter();output=[]
    batches=plan["batches"]
    if len(batches)!=5 or any(len(b["slots"])!=2000 for b in batches):
        raise ValueError("expected five complete target allocations")
    for batch in batches:
        items=[];counts=Counter()
        for ref in batch["slots"]:
            identity={k:ref[k] for k in ("id","source","source_blob","source_index","source_sha256","domain")}
            if not ref["id"] or ref["id"] in used or ref["excluded"]:raise ValueError("invalid slot")
            used.add(ref["id"])
            name=ref["source"]
            if name not in sources:
                path=(root/name).resolve()
                if not path.is_relative_to(root.resolve()/"app/data"):raise ValueError("source outside intake")
                raw=path.read_bytes();document=json.loads(raw.decode("utf-8-sig"))
                sources[name]=(source_blob(raw),records(document),document.get("datasets",{}) if isinstance(document,dict) else {})
            blob,rows,datasets=sources[name];q=rows[ref["source_index"]]
            if blob!=ref["source_blob"] or digest(q)!=ref["source_sha256"] or q["id"]!=ref["id"]:
                raise ValueError("stale source binding")
            authored=q.get("hints",[])
            entry={**identity,"publication_authorized":False,"review_status":"UNVERIFIED","execution_verified":False}
            if ref["visual_frames_valid"]:
                existing=q.get("proposed_practice_visuals")
                if validate_visual_bundle(existing,authored,expected_status="UNVERIFIED") is None:
                    raise ValueError("invalid existing model "+q["id"])
                entry["visual_binding"]="existing_v1"
                counts["existing_v1"]+=1
            else:
                old=draft_by_id[q["id"]]
                if any(old[k]!=identity[k] for k in identity):raise ValueError("draft identity mismatch")
                neutral,solution=old["neutral_frames"],old["solution_frames"]
                kind=old["solution_kind"]
                issues=[]
                try:
                    calculated=model(q,datasets) if ref["domain"] in ("logical","quant","networking","pseudocode","c","cpp","python","verbal","sql_dbms","java") else None
                    if calculated:
                        kind,computed_neutral,solution=calculated
                        if kind!="literal_next_action_evidence":neutral=computed_neutral
                        counts["computed_reasoning"]+=1
                    elif ref["domain"]=="pseudocode":
                        trace=explicit_model(q)
                        if trace is not None:
                            entry["proposed_practice_walkthrough"]=trace
                            counts["explicit_pseudocode"]+=1
                            parsed=inspect_structure(trace["source"]["code"],"python")
                            if parsed.get("success") and parsed.get("source")=="static_ast":
                                entry["question_source_analysis"]=parsed
                                counts["static_ast_maps"]+=1
                except (ModelMismatch,Unsupported,ValueError,TypeError,ArithmeticError,IndexError,KeyError,RecursionError,BreakLoop,ContinueLoop) as error:
                    # Keep original authored reasoning for reviewer inspection,
                    # not a confirmed calculation or a fallback grading key.
                    issues.append(str(error) or type(error).__name__)
                    counts["model_blocked"]+=1
                effective=authored
                if not authored:
                    counts["missing_authored_hints"]+=1
                    proposed=proposed_hints(q)
                    if proposed:
                        entry["proposed_hints"]=proposed
                        effective=proposed
                        counts["topic_hint_proposals"]+=1
                hints=[pages("passage","Hint for review",chunks(h),"Hint detail") or None for h in effective]
                if any(h is not None and len(h)>16 for h in hints):raise ValueError("hint page bound")
                if any(h is None for h in hints):counts["unrendered_hint"]+=sum(h is None for h in hints)
                candidate={"version":"practice-visual-v2","review_status":"UNVERIFIED",
                           "neutral":neutral,"hints":hints,"solution":None,"solution_sequence":solution}
                if validate_visual_bundle(candidate,effective,expected_status="UNVERIFIED") is None:
                    raise ValueError("invalid candidate "+q["id"])
                # A behavioral response scaffold is not a canonical answer.
                entry.update(visual_binding="draft_v2",solution_kind=kind,
                             proposed_practice_visuals=candidate,issues=issues)
                counts["draft_v2"]+=1
                counts["neutral_frames"]+=len(neutral)
                counts["hint_frames"]+=sum(len(h) for h in hints if h)
                counts["solution_frames"]+=len(solution)
                counts["single_frame_solution"]+=len(solution)==1
                if len(solution)==1 and len(entry.get("proposed_practice_walkthrough",{}).get("frames",[]))>1:
                    counts["single_frame_with_multiframe_walkthrough"]+=1
            if q["id"] in known:
                file,trace=known[q["id"]]
                # Pseudocode source binding has no source_index; verify blob
                # and whole question hash against the same selected record.
                if trace["source"]!=name or trace["source_blob"]!=blob or trace["source_sha256"]!=identity["source_sha256"]:
                    raise ValueError("trace identity mismatch")
                entry["private_trace_reference"]={"archive":file,"id":q["id"],"source_sha256":trace["source_sha256"]}
                counts["private_trace_references"]+=1
            items.append(entry)
        totals.update(counts)
        output.append({"schema":2,"batch":batch["batch"],"publication_authorized":False,
                       "counts":dict(sorted(counts.items())),"items":items})
    if len(used)!=10000 or totals["draft_v2"]!=len(draft_by_id):raise ValueError("incomplete draft binding")
    return output,dict(sorted(totals.items()))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",required=True,type=Path)
    p.add_argument("--output-dir",required=True,type=Path)
    args=p.parse_args()
    batches,counts=build(json.loads(args.plan.read_text(encoding="utf-8")))
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for b in batches:
        with (args.output_dir/f"batch_{b['batch']:02}.json.gz").open("xb") as f:
            f.write(gzip.compress(json.dumps(b,ensure_ascii=False,separators=(",",":")).encode(),mtime=0))
    with (args.output_dir/"manifest.json").open("x",encoding="utf-8") as f:
        json.dump({"schema":2,"publication_authorized":False,"counts":counts,"batches":[{"batch":b["batch"],"count":len(b["items"]),"sha256":digest(b)} for b in batches]},f,indent=2)
    print(json.dumps(counts,indent=2))
if __name__=="__main__":main()
