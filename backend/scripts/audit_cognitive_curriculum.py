"""Run from backend: python -m scripts.audit_cognitive_curriculum --output cognitive_curriculum_review.json

Scans registered Kinetic intake files and question governance source inventory.
With --include-registry it also scans other registered/world lessons. Never
publishes, writes database rows, changes source files or exports answer keys.
"""
import argparse
import json
from pathlib import Path
from app.content.curriculum.kinetic_intake import DRAFT_FILES
from app.services.question_governance import BANK_OWNERSHIP
from app.services.cognitive_curriculum import inventory, read_source

ROOT=Path(__file__).resolve().parents[1]
CATALOGUE=ROOT/"app/data/research/cognitive_lesson_bindings_v1.json"


def build(*,include_registry=False):
    catalogue=json.loads(CATALOGUE.read_text(encoding="utf-8"))
    lesson_sources, question_sources, errors=[],[],[]
    for paths,target in (
        (sorted({p.relative_to(ROOT).as_posix() for p in DRAFT_FILES}),lesson_sources),
        (sorted({r["bank"] for r in BANK_OWNERSHIP}),question_sources)):
        for name in paths:
            try:
                target.append(read_source(ROOT,name))
            except (OSError,ValueError,TypeError) as exc:
                errors.append({"source":name,"error":str(exc)})
    if include_registry:
        # Registry import can fail when required intake files are missing.
        # Keep that failure explicit rather than reporting a complete audit.
        try:
            from app.content.curriculum.registry import LESSON_SLUGS,get_lesson_dict
            seen={r.get("slug") for _,_,rows in lesson_sources for r in rows if isinstance(r,dict)}
            other=[]
            for slug in sorted(set(LESSON_SLUGS)-seen):
                row=get_lesson_dict(slug)
                if isinstance(row,dict):
                    other.append({**row,"slug":slug})
                else:
                    errors.append({"source":"registry:"+slug,"error":"lesson not resolved"})
            lesson_sources.append(("registry_non_intake",None,other))
        except Exception as exc:
            errors.append({"source":"registry_non_intake","error":str(exc)})
    report=inventory(catalogue,lesson_sources,question_sources)
    report.update(source_errors=errors,scope={"registered_intake_sources":len(DRAFT_FILES),
        "question_governance_sources":len({r["bank"] for r in BANK_OWNERSHIP}),
        "includes_non_intake_registry":include_registry,
        "excludes_unregistered_files":True})
    report["complete_for_scope"]=not errors and not report["summary"]["drifted_or_missing_catalogue_sources"]
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--include-registry",action="store_true")
    args=parser.parse_args()
    report=build(include_registry=args.include_registry)
    out=args.output.resolve()
    if out.is_relative_to((ROOT/"app").resolve()):
        parser.error("report output must not overwrite application content")
    with out.open("x",encoding="utf-8") as handle:
        json.dump(report,handle,indent=2,ensure_ascii=False)
        handle.write("\n")
    print(json.dumps({"summary":report["summary"],"scope":report["scope"],
        "source_errors":report["source_errors"],"complete_for_scope":report["complete_for_scope"]},indent=2))
    if not report["complete_for_scope"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
