"""Run from backend: python -m scripts.evaluate_cognitive_models --synthetic

Real evaluation: --train train.jsonl --test test.jsonl --cutoff ISO_DATETIME
JSONL fields match Observation; learner identifiers must be pseudonymous.
No production database, external AI calls, or model promotion.
"""
import argparse
import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from app.services.cognitive_models import Observation, Parameters, evaluate_holdout


def load(path):
    rows=[]
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                data=json.loads(line)
                data["at"]=datetime.fromisoformat(data["at"])
                rows.append(Observation(**data))
    return rows


def synthetic():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    cutoff=start+timedelta(days=30)
    train,test=[],[]
    for cohort,rows in (("train",train),("test",test)):
        for i in range(12):
            for j in range(12):
                # Deliberately synthetic learning sequence, NOT efficacy evidence.
                day=j*2 if cohort=="train" else 20+j*2
                rows.append(Observation(cohort+str(i),"dsa.binary_search",
                    "item-"+str(j),"1",str(j),start+timedelta(days=day),
                    (i+j*3)%7<min(6,2+j//2),"family-"+str(j),0))
    return train,test,cutoff


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthetic",action="store_true")
    parser.add_argument("--train")
    parser.add_argument("--test")
    parser.add_argument("--cutoff")
    args=parser.parse_args()
    if args.synthetic:
        train,test,cutoff=synthetic()
    elif args.train and args.test and args.cutoff:
        train,test,cutoff=load(args.train),load(args.test),datetime.fromisoformat(args.cutoff)
    else:
        parser.error("provide --synthetic or --train --test --cutoff")
    base=Parameters()
    grid=[replace(base,prior=p,learn=l,pfa_success=s,half_life_days=h)
          for p in (.15,.35,.55) for l in (.06,.15) for s in (.2,.5) for h in (1.,3.,7.)]
    result=evaluate_holdout(train,test,cutoff,grid)
    result["dataset"]="synthetic_fixture_not_learner_evidence" if args.synthetic else "operator_provided_unverified"
    result["parameter_candidates"]=len(grid)
    result["train_observations"]=len(train)
    result["test_observations"]=len(test)
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
