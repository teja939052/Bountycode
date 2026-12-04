"""Untimed mixed original practice. No company provenance or canonical evidence."""
from random import Random
from copy import deepcopy
from .engine import task,public_task,feedback
GROUPS=[('ratio','work_rate','speed','profit'),('number_series','directions','ranking'),('binary','fixed_window','hash_pair'),('pseudo_nested','pseudo_branch','boolean_logic'),('sql_filter','sql_join','sql_group'),('os_fcfs','cn_subnet','c_integer')]
def create(seed):
    r=Random(seed);tasks=[task(r.choice(group),r.randrange(2**31),1) for group in GROUPS]
    return dict(tasks=tasks,responses=[],done=False)
def answer(state,value):
    if state['done']:raise ValueError('Mock complete')
    s=deepcopy(state);t=s['tasks'][len(s['responses'])];result=feedback(t,value);s['responses'].append(dict(value=value,correct=result['correct']));s['done']=len(s['responses'])==len(s['tasks']);return s
def public(s):
    n=len(s['responses']);out=dict(position=n+1 if not s['done'] else n,total=len(s['tasks']),done=s['done'])
    if not s['done']:out['task']=public_task(s['tasks'][n])
    else:
        out['score']=sum(r['correct'] for r in s['responses']);out['review']=[dict(prompt=t['prompt'],response=r['value'],correct=r['correct'],answer=t['answer'],explanation=t['explanation'],family=t['family']) for t,r in zip(s['tasks'],s['responses'])]
    return out
