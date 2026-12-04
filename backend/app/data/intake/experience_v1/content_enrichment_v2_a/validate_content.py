from pathlib import Path
import json, collections
root=Path(__file__).resolve().parent
m=json.loads((root/'manifest.json').read_text())
rows=[x for p in (root/'lessons').glob('*.json') for x in json.loads(p.read_text())]
keys=[x for p in (root/'private').glob('*.assessments.json') for x in json.loads(p.read_text())]
expected={x['planning_id']:x['topic'] for x in m['inventory']}
assert len(rows)==len(keys)==m['topic_count']==len(expected)
assert len({x['planning_id'] for x in rows})==len(rows)
assert len({x['assessment_id'] for x in rows})==len(rows)
assert len({x['assessment_id'] for x in keys})==len(keys)
assert {x['planning_id']:x['topic'] for x in rows}==expected
assert dict(collections.Counter(x['domain'] for x in rows))==m['domains']
full=json.loads((root/'navigation/full-inventory.json').read_text())
assert len(full)==604==len({x['planning_id'] for x in full})
s='\n'.join(sorted(f'{x["planning_id"]}|{x["topic"]}' for x in full));h=2166136261
for c in s:h=((h^ord(c))*16777619)&0xffffffff
assert h==4169890713
lookup={x['assessment_id']:x for x in keys}
for x in rows:
    p=lookup[x['assessment_id']]
    assert p['planning_id']==x['planning_id'] and x['check']['id']==x['assessment_id']
    assert x['canonical_skill_id'] is None and x['trust_status']==p['trust_status']=='UNVERIFIED' and x['publication_status']==p['publication_status']=='UNPUBLISHED'
    assert len(x['trace'])>=2 and all(isinstance(t,str) and t.strip() for t in x['trace'])
    assert [h['level'] for h in p['progressive_hints']]==[1,2] and p['reference_answer'].strip()
    assert all(k not in x for k in ('reference_answer','progressive_hints','accepted_variants'))
    assert x['interaction']['scored_client_interactions'] is False
assert sum('lab' in x for x in rows)==m['editable_simulation_count']
print(f"PASS Batch {m['batch']}: {len(rows)} lessons, {len(keys)} private keys, {2*len(keys)} hints, {m['editable_simulation_count']} editable-lab associations; inventory fingerprint {h}. Structural validation only.")
