"""Build explicit, reviewable coverage map. No generated filler or implicit aliases."""
import json, re
from pathlib import Path
from backend.engine import FAMILIES
from backend.workshop import LESSONS as WORKSHOPS
ROOT=Path(__file__).resolve().parent
C=ROOT/'content'
def parse(name):
    domain=None; out={}
    for i,line in enumerate((C/name).read_text().splitlines(),1):
        line=line.strip()
        if not line or line.startswith('#'):continue
        if line.startswith('[') and line.endswith(']'):domain=line[1:-1];continue
        parts=[x.strip() for x in line.split('|')]; key=(domain,parts[0]);assert key not in out,(name,i,key);out[key]=parts[1:]
    return out

def slug(s):return re.sub(r'[^a-z0-9]+','-',s.lower().replace('++','pp')).strip('-')

def build():
    mapping=parse('map.txt');new=parse('new_lessons.txt');targets=json.loads((C/'targets.json').read_text());keys={(x['domain'],x['topic']) for x in targets}
    assert len(keys)==len(targets)==327 and not mapping.keys()&new.keys() and keys==mapping.keys()|new.keys()
    lessons=json.loads((C/'original_scenarios.json').read_text())
    for (domain,topic),a in new.items():
        assert len(a)==10,(domain,topic,a)
        principle,example,q1,a1,b1,c1,q2,a2,b2,c2=a
        lid='final.'+slug(domain)+'.'+slug(topic)+'.v1'
        questions=[dict(prompt=q,choices=[a,b,c],correct=0) for q,a,b,c in [(q1,a1,b1,c1),(q2,a2,b2,c2)]]
        lessons.append(dict(id=lid,domain=domain,title=topic[0].upper()+topic[1:],principle=principle,example=example,repair=principle,questions=questions,trust_status='UNVERIFIED',publication_status='UNPUBLISHED',canonical_skill_id=None))
        mapping[(domain,topic)]=['s:'+lid]
    # Include the six previously unbound models/workshops in semantically relevant topics.
    extras={('Computational thinking','assignment'):['m:c_copy'],('C++','templates'):['m:cpp_overload'],('DSA','trees'):[],('DSA','BFS'):['m:dsa_complete_edges'],('Logical reasoning','syllogisms'):['m:reason_set_union'],('SQL and DBMS','SELECT'):['m:sql_offset'],('Python','functions'):['w:python.defaults.workshop.v1']}
    extras.update({('DSA','MST'):['m:deep_mst'],('DSA','LCS'):['m:deep_lcs'],('DSA','edit distance'):['m:deep_edit'],('DSA','trie'):['m:deep_trie'],('DSA','range queries'):['m:deep_range'],('DSA','modular arithmetic'):['m:deep_modpow'],('DSA','monotonic deque'):['m:deep_deque'],('DSA','binary search on answer'):['m:deep_answer_search'],('DSA','permutations'):['m:deep_permutations'],('OS','synchronization'):['m:deep_race'],('SQL and DBMS','isolation'):['m:deep_isolation']})
    S={x['id']:x for x in lessons}; assert len(S)==len(lessons)==209
    refs={'m:'+x for x in FAMILIES}|{'w:'+x for x in WORKSHOPS}|{'s:'+x for x in S}
    records=[]
    for t in targets:
        d,q=t['domain'],t['topic'];a=mapping[d,q][0].split(',')+extras.get((d,q),[])
        # Model and workshop are different practice formats, not proof of topic completeness.
        assert len(set(a))==len(a) and all(x in refs for x in a),(d,q,a)
        records.append(dict(id=slug(d)+':'+slug(q),domain=d,topic=q,activities=a,coverage='draft_activity_available',canonical_skill_id=None,trust_status='UNVERIFIED',publication_status='UNPUBLISHED'))
    assert len({x['id'] for x in records})==327
    for l in lessons:
        assert l['trust_status']=='UNVERIFIED' and l['publication_status']=='UNPUBLISHED'
        assert len(l['questions'])==2 and len({q['prompt'] for q in l['questions']})==2, l
        for q in l['questions']:assert len(q['choices'])==len(set(q['choices']))==3 and 0<=q['correct']<3 and all(q['choices'])
    (ROOT/'backend'/'lessons.json').write_text(json.dumps(lessons,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'backend'/'curriculum.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    print('targets',len(records),'new scenarios',len(new),'total scenarios',len(lessons),'model families',len(FAMILIES),'workshops',len(WORKSHOPS),'unmapped',sorted(refs-{a for r in records for a in r['activities']}))
if __name__=='__main__':build()
