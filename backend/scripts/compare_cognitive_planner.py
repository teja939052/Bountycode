"""Operator-only command. Run against a staging database with a synthetic user.

python -m scripts.compare_cognitive_planner --user UUID --confirm-staging
This does not change assignments, write learner evidence, or train a model.
"""
import argparse
import asyncio
import json
from time import perf_counter
from uuid import UUID

async def run(uid):
    from app.services.daily_planner import daily_planner
    result={}
    started=perf_counter()
    plan=await daily_planner.generate_daily_plan(str(uid),shadow_result=result)
    return {"mode":"shadow_only","date":plan.date,"budget_minutes":plan.study_budget_minutes,
        "canonical_missions":len(result.get("baseline",[])),
        "alternative_missions":len(result["alternative"]) if result.get("alternative") is not None else None,
        **{k:result.get(k) for k in ("status","baseline_minutes","alternative_minutes","budget_remaining",
            "explored_states","same_first_action","truncated_search","authoritative")},
        "elapsed_ms":round((perf_counter()-started)*1000)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user",type=UUID,required=True)
    parser.add_argument("--confirm-staging",action="store_true",required=True)
    args=parser.parse_args()
    print(json.dumps(asyncio.run(run(args.user)),indent=2))

if __name__=="__main__":
    main()
