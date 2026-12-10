"""Shadow optimizer. The serving scheduler remains the authority.

Search uses the same eligible candidates and budget as the greedy policy.
Utility is a heuristic; a higher score is not a proven learning gain.
"""
from collections import Counter
from dataclasses import dataclass
from .preparation_schedule import eligible_pool, schedule_day

@dataclass(frozen=True)
class State:
    ids: tuple[str,...]
    minutes: int
    utility: float
    urgent: int
    content: frozenset
    obligations: frozenset
    taught_unknown: frozenset
    skills: tuple[str,...]
    domains: tuple[str,...]


def _rank(state):
    return (-state.urgent,-round(state.utility,10),state.minutes,state.ids)


def compare(context, candidates, *, score_action, width=12, branch_limit=16, depth=24):
    """Bounded deterministic search; reports a counterfactual, never assigns it."""
    if not all(type(v) is int and 1<=v<=64 for v in (width,branch_limit,depth)):
        raise ValueError("invalid search bound")
    candidates=list(candidates)
    baseline=schedule_day(context,candidates,score_action=score_action)
    pool,excluded=eligible_pool(context,candidates,score_action=score_action)
    budget=max(0,context.budget_minutes-baseline.accounted_minutes)
    if any(m.status=="in_progress" for m in context.existing):
        return {"mode":"shadow","status":"active_mission_preserved",
                "baseline":[m.action_id for m in baseline.missions],"alternative":None}
    empty=State((),0,0.,0,frozenset(m.content_id for m in context.existing),
        frozenset(m.obligation_id for m in context.existing if m.obligation_id),
        frozenset(),tuple(m.skill_id for m in context.existing),tuple(m.domain for m in context.existing))
    beam=[empty]
    best=empty
    explored=0
    for _ in range(depth):
        expanded=[]
        for state in beam:
            choices=[]
            skill_count,domain_count=Counter(state.skills),Counter(state.domains)
            for c,utility,reasons,obligation in pool:
                if c.action_id in state.ids or c.content_key in state.content or state.minutes+c.estimated_minutes>budget:
                    continue
                if c.obligation_id and c.obligation_id in state.obligations:
                    continue
                evidence=context.evidence.get(c.skill_id)
                unknown=evidence is None or evidence.mastery_probability is None
                if c.kind=="lesson" and unknown and c.skill_id in state.taught_unknown:
                    continue
                # Preserve cold-start ordering from the canonical kernel.
                followup=unknown and c.skill_id in context.taught_skills and c.kind in {"practice","assessment"}
                phase=2 if followup and c.kind=="assessment" and c.skill_id in context.practiced_skills else int(followup)
                continuation=bool(state.skills and state.skills[-1]==c.skill_id and c.kind in {"practice","assessment","transfer"}
                                  and not (len(state.skills)>=2 and state.skills[-2:]==(c.skill_id,c.skill_id)))
                gain=utility*(1.35 if continuation else 1.)/(1+.18*domain_count[c.domain]+.55*skill_count[c.skill_id])
                choices.append((c,gain,obligation,phase,unknown))
            # Urgent obligations and canonical cold-start phase dominate utility.
            if not choices:
                continue
            tier=max((int(ob>=.8),phase) for _,_,ob,phase,_ in choices)
            choices=[x for x in choices if (int(x[2]>=.8),x[3])==tier]
            choices.sort(key=lambda x:(-x[1],x[0].action_id))
            for c,gain,obligation,phase,unknown in choices[:branch_limit]:
                nxt=State(state.ids+(c.action_id,),state.minutes+c.estimated_minutes,
                    state.utility+gain,state.urgent+int(obligation>=.8),
                    state.content|{c.content_key},state.obligations|({c.obligation_id} if c.obligation_id else set()),
                    state.taught_unknown|({c.skill_id} if c.kind=="lesson" and unknown else set()),
                    state.skills+(c.skill_id,),state.domains+(c.domain,))
                explored+=1
                expanded.append(nxt)
                if _rank(nxt)<_rank(best):
                    best=nxt
        if not expanded:
            break
        beam=sorted(expanded,key=_rank)[:width]
    return {"mode":"shadow","status":"uncalibrated_heuristic_comparison",
            "baseline":[m.action_id for m in baseline.missions],
            "baseline_minutes":baseline.scheduled_minutes,
            "alternative":list(best.ids),"alternative_minutes":best.minutes,
            "budget_remaining":budget,"explored_states":explored,
            "same_first_action":(baseline.missions[0].action_id if baseline.missions else None)==(best.ids[0] if best.ids else None),
            "truncated_search":True,"authoritative":False}
