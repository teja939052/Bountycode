"""Read-only coaching advisory; does not write mastery, readiness, SRS or rewards."""
from collections import defaultdict
from .transfer_i import FAMILIES, generate

MISSION_FAMILIES={'g.dsa.012':'lower_bound','g.dsa.006':'range_sum','g.dsa.009':'exact_sum','g.dsa.010':'exact_sum','g.dsa.023':'stack_depth','g.dsa.047':'dag_ready','g.c.027':'pointer_offset','g.python.021':'mutable_alias','g.sql.011':'join_count','g.os.014':'lost_update','g.quant.019':'work_rate','g.quant.034':'conditional_probability','g.pseudocode.010':'loop_count'}

def coaching_summary(sessions, owner):
    """Only server-loaded session objects; preview and production must stay separated by host."""
    seen=set(); counts=defaultdict(lambda:{'exposures':0,'first_unassisted':0,'assisted':0,'wrong':0}); signals=defaultdict(set)
    for s in sessions:
        if s.user_id!=owner or s.id in seen: continue
        seen.add(s.id)
        for o in s.observations:
            k=(s.mission_id,o['stage']); c=counts[k]
            if o['attempt']==1: c['exposures']+=1
            if o['correct'] and o['attempt']==1 and o['hints']==0: c['first_unassisted']+=1
            if o['correct'] and (o['attempt']>1 or o['hints']): c['assisted']+=1
            if not o['correct']:
                c['wrong']+=1
                if o.get('candidate_signal'): signals[(s.mission_id,o['candidate_signal'])].add(s.id)
    return {'stages':[{'mission':m,'stage':i,**v} for (m,i),v in sorted(counts.items())], 'repeated_candidates':[{'mission':m,'signal':x,'distinct_sessions':len(ids)} for (m,x),ids in sorted(signals.items()) if len(ids)>=2], 'scope':'coaching_only'}

def offer_repair(summary, mission):
    family=MISSION_FAMILIES.get(mission)
    if not family: return None
    rows=[x for x in summary['stages'] if x['mission']==mission]
    if any(x['wrong'] or x['assisted'] for x in rows):
        return {'family':family,'reason':'Practise the concept in a changed scenario after observed difficulty.','scope':'optional_coaching'}
    if rows and any(x['first_unassisted'] for x in rows):
        return {'family':family,'reason':'Try a changed scenario without hints.','scope':'optional_transfer'}
    return None

def tutor_context(view, summary):
    fields=('title','purpose','stage_number','feedback','captain_byte','hints_used','attempts','complete')
    return {'lesson':{k:view[k] for k in fields if k in view},'observed': [x for x in summary['stages'] if x['mission']==view.get('mission_id')], 'instruction':'Explain the current idea; do not grade, claim mastery, reveal private answers, or choose canonical next action.'}
