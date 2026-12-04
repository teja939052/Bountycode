"""Pure advisory policies; canonical services retain all write authority."""
from math import isfinite, ceil
from datetime import timedelta

def probability(x):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not isfinite(x) or not 0<=x<=1: raise ValueError('probability')
    return x

def bkt(p,correct,*,learn=.12,guess=.20,slip=.10):
    p,learn,guess,slip=map(probability,(p,learn,guess,slip))
    if type(correct) is not bool: raise ValueError('correct')
    a=p*((1-slip) if correct else slip); b=(1-p)*(guess if correct else 1-guess)
    if a+b==0: raise ValueError('impossible observation')
    posterior=a/(a+b)
    return posterior+(1-posterior)*learn

def topo(graph):
    marks={}; order=[]
    def visit(k):
        if k not in graph: raise ValueError('unknown prerequisite')
        if marks.get(k)==1: raise ValueError('cycle')
        if marks.get(k)==2:return
        marks[k]=1
        for p in graph[k]:visit(p)
        marks[k]=2;order.append(k)
    for k in sorted(graph):visit(k)
    return order

def readiness(dimensions):
    weights={'mastery':.30,'assessment':.25,'transfer':.20,'retention':.15,'consistency':.10}
    missing=[k for k in weights if dimensions.get(k) is None]
    for k in weights:
        if dimensions.get(k) is not None:probability(dimensions[k])
    return {'status':'insufficient_evidence','missing':missing,'score':None} if missing else {'status':'measured','missing':[],'score':round(100*sum(weights[k]*dimensions[k] for k in weights),2)}

def mastery(seen, independent, correct, weighted, transfer, delayed):
    if any(type(x)!=int or x<0 for x in (seen,independent,correct,transfer,delayed)) or not 0<=correct<=independent<=seen or transfer>independent or delayed>independent or not isfinite(weighted) or weighted<0:raise ValueError('evidence aggregates')
    accuracy=correct/independent if independent else 0
    for level,n,a,w in [(5,20,.9,20),(4,11,.75,11),(3,6,.5,6)]:
        if seen>=n and independent and accuracy>=a and weighted>=w and (level!=5 or transfer>=5 and delayed>=3):return level
    return 2 if seen>=3 else 1 if seen else 0

def review(previous_days,ease,success,now):
    if type(previous_days)!=int or not 0<=previous_days<=365 or not isfinite(ease) or not 1.3<=ease<=5 or type(success)!=bool or now.utcoffset() is None:raise ValueError('review state')
    e=min(5,ease+.1) if success else max(1.3,ease-.2)
    days=min(365,max(1,ceil(previous_days*e))) if success else 1
    return {'days':days,'ease':e,'due_at':now+timedelta(days=days)}

def prioritize(candidates):
    """Advisory order; caller must supply canonical eligibility, never client flags."""
    ranked=[]
    for c in candidates:
        if not c.get('eligible'):continue
        u,n,g=(probability(c[k]) for k in ('urgency','learning_need','goal'))
        score=.4*u+.4*n+.2*g
        if c.get('overdue') or c.get('repair'):score=max(.9,score)
        ranked.append((c,score))
    backlog=sum(bool(c.get('overdue')) for c,s in ranked)
    return [c['id'] for c,s in sorted(ranked,key=lambda x:(-int(backlog>=20 and bool(x[0].get('overdue'))),-x[1],x[0]['id']))]

def company_coverage(requirements, skills):
    """Only reviewed requirement weights; no hiring probability or inferred requirements."""
    result={}
    for company,req in requirements.items():
        if not req or any(not isfinite(w) or w<=0 for w in req.values()):raise ValueError('requirements')
        missing=[k for k in req if skills.get(k) is None]
        for k in req:
            if skills.get(k) is not None:probability(skills[k])
        result[company]={'unknown':missing,'coverage':None if missing else sum(w*skills[k] for k,w in req.items())/sum(req.values())}
    return result

def retests(items, seen_ids, seen_families, skill):
    return sorted((q['id'] for q in items if q.get('trust_status')=='TRUSTED' and q.get('publication_status')=='PUBLISHED' and q.get('skill_id')==skill and q['id'] not in seen_ids and q.get('family') and q['family'] not in seen_families))

def hint_at(hints, persisted_count):
    if type(persisted_count)!=int or persisted_count<0:raise ValueError('hint count')
    return hints[persisted_count] if persisted_count<len(hints) else None

def diagnosis(signals, responses):
    """Exact reviewed discriminator matches; ambiguity is explicit, not a diagnosis."""
    matches=[s['id'] for s in signals if s['conditions'] and all(k in responses and responses[k]==v for k,v in s['conditions'].items())]
    return {'status':'candidate' if len(matches)==1 else 'ambiguous' if matches else 'unknown','candidates':sorted(matches)}
