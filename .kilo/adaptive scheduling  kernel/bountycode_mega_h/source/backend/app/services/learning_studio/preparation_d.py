"""Read-only preparation projection. Never writes evidence or picks next action.
Host must authenticate and supply user-scoped canonical records; intake is not a serving source.
"""
from math import isfinite

LANGUAGES = {'c','cpp','python','java'}

def project_pathways(pathways, canonical_mapping, published_skills, progress):
    """Only canonical published skill IDs are returned; absent mappings fail closed.
    Progress is a host-supplied projection, not computed mastery.
    """
    result=[]
    for p in pathways:
        if p.get('trust_status')!='TRUSTED' or p.get('publication_status')!='PUBLISHED': continue
        ids=list(dict.fromkeys(canonical_mapping.get(i) for i in p['planning_ids']))
        ids=[i for i in ids if i and i in published_skills and published_skills[i].get('trust_status')=='TRUSTED' and published_skills[i].get('publication_status')=='PUBLISHED']
        if not ids: continue
        measured={i:progress[i] for i in ids if i in progress and type(progress[i]) is int and 0<=progress[i]<=5}
        result.append({'id':p['id'],'title':p['title'],'description':p['description'],'skill_ids':ids,'measured_count':len(measured),'mastery_counts':[sum(v==n for v in measured.values()) for n in range(6)],'unmapped_or_unavailable':sum(1 for i in p['planning_ids'] if canonical_mapping.get(i) not in ids)})
    return result

def company_projection(company, verified_requirements, published_skills, readiness):
    """Returns coverage of measured requirements, not hiring odds or new readiness.
    No requirement is inferred from a company name or generic practice lens.
    """
    base={'company':company,'status':'RESEARCH_REQUIRED','requirements':[],'measured_count':0,'total_count':0,'coverage':None}
    if not verified_requirements: return base
    seen=set(); entries=[]; total=0.; measured=0.
    for r in verified_requirements:
        if r.get('company')!=company or r.get('trust_status')!='TRUSTED' or r.get('publication_status')!='PUBLISHED' or not r.get('source_url') or not r.get('reviewed_at') or not r.get('role') or not r.get('cycle'): return base
        sid=r.get('skill_id'); w=r.get('weight'); skill=published_skills.get(sid,{})
        if not sid or sid in seen or type(w) not in (int,float) or not isfinite(w) or w<=0 or skill.get('trust_status')!='TRUSTED' or skill.get('publication_status')!='PUBLISHED': return base
        seen.add(sid); total+=w
        score=readiness.get(sid); valid=type(score) in (int,float) and isfinite(score) and 0<=score<=100
        if valid: measured+=w
        entries.append({'skill_id':sid,'role':r['role'],'cycle':r['cycle'],'weight':w,'readiness':score if valid else None})
    if not isfinite(total) or len({(r['role'],r['cycle']) for r in entries})!=1: return base
    return {'company':company,'status':'VERIFIED_REQUIREMENTS','requirements':entries,'measured_count':sum(r['readiness'] is not None for r in entries),'total_count':len(entries),'coverage':round(100*measured/total,2)}

def filter_catalog(pathways, language, query=''):
    if language not in LANGUAGES: raise ValueError('unsupported language')
    if not isinstance(query,str) or len(query)>120: raise ValueError('invalid query')
    q=query.casefold().strip()
    return [p for p in pathways if (not p['id'].startswith('language-') or p['id']=='language-'+language) and (not q or q in (p['title']+' '+p.get('description','')).casefold())]

def practice_candidates(items, allowed_skills, seen_families, limit=10):
    """Eligible candidate list for canonical scheduler; no scheduling or grading."""
    if type(limit) is not int or not 1<=limit<=50: raise ValueError('limit')
    families=set(seen_families); result=[]; ids=set()
    for q in sorted(items,key=lambda x:x['id']):
        if q.get('trust_status')!='TRUSTED' or q.get('publication_status')!='PUBLISHED' or q.get('skill_id') not in allowed_skills or not q.get('family_id') or q['family_id'] in families or q['id'] in ids: continue
        ids.add(q['id']); families.add(q['family_id']); result.append(q['id'])
        if len(result)==limit: break
    return result
