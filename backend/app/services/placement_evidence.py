"""Company blueprint readiness projection + constrained mock assembly.
No question generation, no claims of authentic past interview questions.
"""
from dataclasses import dataclass
from math import isfinite
from collections import defaultdict

@dataclass(frozen=True)
class Blueprint:
    company: str
    role: str
    version: str
    source_urls: tuple[str,...]
    skill_weights: dict[str,float]
    verified: bool
    def __post_init__(self):
        if not all((self.company,self.role,self.version)) or not self.skill_weights or any(type(v) not in (int,float) or not isfinite(v) or v<=0 for v in self.skill_weights.values()): raise ValueError('invalid blueprint')
        if self.verified and (not self.source_urls or any(not u.startswith('https://') for u in self.source_urls)): raise ValueError('verified blueprint needs source URLs')

DIMENSIONS={'mastery':.30,'assessment':.25,'transfer':.20,'retention':.15,'consistency':.10}

def readiness(blueprint, evidence):
    """evidence[skill][dimension] = (normalized score, independent sample count).
    Unknown dimensions remain unknown; no readiness percentage until every required
    dimension has minimum evidence. Bounds express missing-data uncertainty, not CI.
    Consistency comes from canonical study history, not a mastery proxy.
    """
    if not blueprint.verified: return {'status':'blueprint_unverified','score':None}
    total=sum(blueprint.skill_weights.values()); covered=lower=0.; missing=[]
    for skill,w in sorted(blueprint.skill_weights.items()):
        for dim,dw in DIMENSIONS.items():
            weight=w/total*dw; value=evidence.get(skill,{}).get(dim)
            if value is None: missing.append((skill,dim)); continue
            score,n=value
            if type(score) not in (int,float) or not isfinite(score) or not 0<=score<=1 or type(n) is not int or n<0: raise ValueError('invalid readiness evidence')
            if n<3: missing.append((skill,dim)); continue
            covered+=weight; lower+=weight*score
    return {'status':'insufficient_evidence' if missing else 'estimated','score':None if missing else round(100*lower,1),'coverage':round(100*covered,1),'missing':missing,'bounds':[round(100*lower,1),round(100*min(1,lower+1-covered),1)],'policy':'readiness-v1-uncalibrated'}

@dataclass(frozen=True)
class Question:
    id: str
    version: str
    section: str
    skill: str
    difficulty: str
    seconds: int
    trust: str
    publication: str
    provenance: str  # original_pattern, official_sample, reported
    company_ids: tuple[str,...]=()
    source_urls: tuple[str,...]=()
    exposure: int=0
    def __post_init__(self):
        if not all((self.id,self.version,self.section,self.skill)) or self.difficulty not in {'easy','medium','hard'} or type(self.seconds) is not int or not 1<=self.seconds<=7200 or type(self.exposure) is not int or self.exposure<0: raise ValueError('invalid question')
        if self.provenance not in {'original_pattern','official_sample','reported'}: raise ValueError('invalid provenance')
        if self.provenance!='original_pattern' and not self.source_urls: raise ValueError('source required')

@dataclass(frozen=True)
class Section:
    id: str
    difficulty: str
    count: int
    seconds: int
    def __post_init__(self):
        if not self.id or self.difficulty not in {'easy','medium','hard'} or type(self.count) is not int or not 1<=self.count<=100 or type(self.seconds) is not int or not 1<=self.seconds<=14400: raise ValueError('invalid section')


def assemble_mock(blueprint, sections, questions, *, excluded_ids=(), max_seconds):
    """Exact quotas, no repeats, no untrusted items. DP chooses high-value subsets
    under each bucket's time limit. Buckets must be disjoint (section,difficulty).
    No generated questions or hidden answers in returned DTO. Caller owns session.
    """
    if not blueprint.verified: return {'status':'unverified_blueprint','items':[]}
    if type(max_seconds) is not int or max_seconds<=0 or not sections or sum(s.seconds for s in sections)>max_seconds: raise ValueError('invalid mock budget')
    keys=[(s.id,s.difficulty) for s in sections]
    if len(keys)!=len(set(keys)): raise ValueError('duplicate section bucket')
    seen=set(); excluded=set(excluded_ids); pools=defaultdict(list)
    for q in questions:
        if q.id in seen: raise ValueError('duplicate question identity')
        seen.add(q.id)
        if q.id in excluded or q.trust!='TRUSTED' or q.publication!='PUBLISHED' or blueprint.company not in q.company_ids or q.skill not in blueprint.skill_weights: continue
        pools[(q.section,q.difficulty)].append(q)
    items=[]; gaps=[]; operations=0
    for s in sections:
        pool=sorted(pools[(s.id,s.difficulty)],key=lambda q:q.id)
        # Pareto frontier by (count,time), bounded by bucket duration. Integer score
        # prefers blueprint relevance and less repeated exposure; not calibrated.
        dp=[{} for _ in range(s.count+1)]; dp[0][0]=(0,())
        for q in pool:
            value=round(1000*blueprint.skill_weights[q.skill]/(1+q.exposure))
            for k in range(s.count,0,-1):
                for t,(v,ids) in list(dp[k-1].items()):
                    operations+=1
                    if operations>2_000_000: return {'status':'selection_limit','items':[]}
                    nt=t+q.seconds; nv=v+value; ni=ids+(q.id,)
                    if nt>s.seconds: continue
                    old=dp[k].get(nt)
                    if old is None or nv>old[0] or (nv==old[0] and ni<old[1]): dp[k][nt]=(nv,ni)
        if not dp[s.count]: gaps.append({'section':s.id,'difficulty':s.difficulty,'required':s.count,'eligible':len(pool)}); continue
        _,(_,ids)=min(dp[s.count].items(),key=lambda kv:(-kv[1][0],kv[0],kv[1][1]))
        by_id={q.id:q for q in pool}
        items.extend({'id':i,'version':by_id[i].version,'section':s.id,'difficulty':s.difficulty,'estimated_seconds':by_id[i].seconds} for i in ids)
    if gaps: return {'status':'insufficient_content','items':[],'gaps':gaps}
    return {'status':'ready_to_create_session','items':items,'time_limit_seconds':max_seconds,'blueprint_version':blueprint.version}
