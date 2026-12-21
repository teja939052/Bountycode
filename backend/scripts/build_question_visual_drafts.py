"""Construct private visual draft scenes from exact authored source content.

No question text, answer keys, skill labels, employer claims or trust flags are
changed. This is not a runtime/public projection. The candidate's teaching
depth and correctness require independent review before canonical release.
"""
import argparse
import json
import gzip
import re
from collections import Counter
from pathlib import Path
from app.services.practice_visuals import frame
from app.services.question_release import digest
from scripts.question_visual_rollout import ROOT, records, extract_examples, extract_system_trace
from scripts.parametric_review_handoff import source_blob

# Only exact source fragments; no arithmetic result inference and no exec.
NUMBER = re.compile(r"(?<![\w.])[-+]?\d+(?:,\d{3})*(?:\.\d+)?(?:\s*%|\s*(?:km/h|km|kg|ms|seconds?|minutes?|hours?|days?|litres?|meters?|bytes?|bits?)(?!\w))?")
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z])|\n+|;\s*")


def chunks(text, limit=180):
    """Preserve words and punctuation; split only for display cell boundaries."""
    if not isinstance(text,str) or not text.strip():
        return []
    result=[]
    for part in SENTENCE.split(text.strip()):
        while len(part)>limit:
            ix=part.rfind(" ",0,limit+1)
            if ix<=0:
                return []  # unsupported token, not silent truncation
            result.append(part[:ix])
            part=part[ix+1:]
        if part.strip():
            result.append(part)
    return result


def pages(layout, caption, parts, label):
    """Group authored fragments in order. No added intermediate conclusions."""
    if not parts or len(parts)>80:
        return []
    out=[]
    for i in range(0,len(parts),6):
        model={"layout":layout,"caption":caption,
               "cells":[{"label":f"{label} {j+1}","value":v}
                        for j,v in enumerate(parts[i:i+6],i)]}
        if frame(model) is None:
            return []
        out.append(model)
    return out


def neutral(q,domain):
    existing=extract_examples(q)
    if existing:
        return "authored_example",existing
    prompt=q.get("question") or q.get("prompt") or q.get("text")
    if not isinstance(prompt,str):
        return "unsupported",[]
    code=q.get("question_code")
    if not isinstance(code,str) or not code.strip():
        # A code block explicitly included in the question. Never use solution code.
        code=prompt.split("\n\n",1)[1] if "\n\n" in prompt else ""
        if not re.search(r"\b(?:print|for|while|return|if|SELECT)\b|[{};]",code):
            code=""
    if code.strip():
        lines=[line for line in code.splitlines() if line.strip()]
        if lines and len(lines)<=80 and all(len(line)<=180 for line in lines):
            return "authored_code",pages("flow","Read the supplied code",lines,"Line")
    if domain=="verbal":
        return "text_evidence",pages("passage","Inspect the original passage",chunks(prompt),"Text")
    # A sequence of at least three comma-separated literals from the prompt.
    seq=re.search(r"(?<!\w)-?\d+(?:\s*,\s*-?\d+){2,}",prompt)
    if seq and not re.search(r"\d,\d{3}(?:\D|$)",seq.group()):
        parts=[x.strip() for x in seq.group().split(",")]
        if 3<=len(parts)<=12:
            model={"layout":"array","caption":"Given sequence",
                   "cells":[{"label":str(i+1),"value":v} for i,v in enumerate(parts)]}
            if frame(model):
                return "authored_sequence",[model]
    facts=[m.group().strip() for m in NUMBER.finditer(prompt)]
    if domain in ("quant","logical","os","networking","pseudocode") and 2<=len(facts)<=12:
        # Include the surrounding clause; a list of naked numbers loses units/context.
        clauses=chunks(prompt)
        fact_clauses=[part for part in clauses if NUMBER.search(part)]
        if fact_clauses:
            return "given_quantities",pages("relation","Read the stated quantities and constraints",fact_clauses,"Given")
    return "source_passage",pages("passage","Read the original question in context",chunks(prompt),"Text")


def solution(q,domain):
    system=extract_system_trace(q)
    if system:
        return "authored_system_trace",system
    # Exact authored reasoning, not a new answer. Keep source prose distinct
    # from a verified algorithm execution or formal worked trace.
    raw=next((v for v in (q.get("solution_trace"),q.get("explanation"),q.get("solution"),
                        q.get("reference_approach")) if isinstance(v,str) and v.strip()),None)
    if raw is None and isinstance(q.get("solution"),dict):
        raw=q["solution"].get("explanation")
    if not isinstance(raw,str):
        if domain=="interview" and q.get("id","").startswith("bc-interview-recovery-"):
            hints=q.get("hints",[])
            if isinstance(hints,list) and all(isinstance(h,str) for h in hints):
                return "interview_response_scaffold",pages("flow","Unscored response planning (not a reference answer)",hints,"Reflection")
        return "unsupported",[]
    steps=chunks(raw)
    if not steps:
        return "unsupported",[]
    answer=next((v for v in (q.get("correct_answer"),q.get("answer_text"),q.get("answer"))
                 if isinstance(v,str) and v.strip()),None)
    # Do not use answer IDs as textual conclusions.
    if answer and len(answer)==1 and answer in "ABCD" and q.get("options"):
        answer=None
    conclusions=chunks(answer) if answer and answer.strip()!=raw.strip() else []
    layout="flow" if len(steps)>1 else "relation"
    if domain=="verbal":
        layout="passage"
    result=[]
    for part in steps:
        result.extend(pages(layout,"Authored explanation",[part],"Reasoning"))
    if conclusions and not all(c in raw for c in conclusions):
        result.extend(pages("relation","Authored reference answer",conclusions,"Reference"))
    if len(result)>80 or any(frame(x) is None for x in result):
        return "unsupported",[]
    return ("authored_reasoning_sequence" if len(steps)>1 else "authored_explanation"),result


def build(plan, root=ROOT):
    sources={}
    counts=Counter()
    result=[]
    for batch in plan["batches"]:
        rows=[]
        for ref in batch["slots"]:
            if not ref["id"] or ref["visual_frames_valid"]:
                continue
            name=ref["source"]
            if name not in sources:
                path=(root/name).resolve()
                if not path.is_relative_to(root.resolve()/"app/data"):
                    raise ValueError("Invalid source")
                raw=path.read_bytes()
                sources[name]=(source_blob(raw),records(json.loads(raw.decode("utf-8-sig"))))
            blob,items=sources[name]
            q=items[ref["source_index"]]
            if blob!=ref["source_blob"] or digest(q)!=ref["source_sha256"] or q["id"]!=ref["id"]:
                raise ValueError("Stale source binding")
            nk,n=neutral(q,ref["domain"])
            sk,s=solution(q,ref["domain"])
            counts["records"]+=1
            counts["neutral_"+nk]+=1
            counts["solution_"+sk]+=1
            counts["neutral_frames"]+=len(n)
            counts["solution_frames"]+=len(s)
            counts["both_present"]+=bool(n and s)
            counts["multi_step_solution"]+=len(s)>=2
            rows.append({"id":ref["id"],"source":name,"source_blob":blob,
                         "source_index":ref["source_index"],"source_sha256":digest(q),
                         "domain":ref["domain"],"review_status":"UNVERIFIED",
                         "neutral_kind":nk,"neutral_frames":n,"solution_kind":sk,"solution_frames":s,
                         "execution_verified":False,"publication_authorized":False})
        result.append({"batch":batch["batch"],"items":rows})
    return {"schema":1,"publication_authorized":False,"batches":result,"counts":dict(sorted(counts.items()))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--checkpoint",type=Path)
    args=p.parse_args()
    output=build(json.loads(args.plan.read_text(encoding="utf-8")))
    raw=json.dumps(output,ensure_ascii=False,separators=(",",":")).encode("utf-8")
    with args.output.open("xb") as f:
        f.write(gzip.compress(raw,compresslevel=9,mtime=0) if args.output.suffix==".gz" else raw)
    if args.checkpoint:
        checkpoint={"schema":1,"publication_authorized":False,"counts":output["counts"],
                    "batches":[{"batch":b["batch"],"items":len(b["items"]),"sha256":digest(b["items"])}
                               for b in output["batches"]]}
        with args.checkpoint.open("x",encoding="utf-8") as f:
            json.dump(checkpoint,f,indent=2)
    print(json.dumps(output["counts"],indent=2))


if __name__=="__main__":
    main()
