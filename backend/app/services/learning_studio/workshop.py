"""Draft workshop preview. Never emits canonical evidence or executes arbitrary code."""
from copy import deepcopy
from random import Random
from .content import catalog
LESSONS=catalog()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def start(lesson,seed):
    require(lesson in LESSONS,'Unknown workshop')
    l=LESSONS[lesson]; r=Random(seed); ids=r.sample(range(10000,99999),len(l['parts'])+1); mapping=dict(zip(ids,range(len(ids))));r.shuffle(ids)
    return dict(lesson=lesson,seed=seed,phase='discover',tiles=ids,mapping=mapping,selected=[],hints=0,attempts=0,revision=0,message='Read the principle and inspect the worked example.')
def act(state,action,value=None):
    s=deepcopy(state);l=LESSONS[s['lesson']];p=s['phase'];n=len(l['parts'])
    if action=='begin' and p=='discover':s.update(phase='construct',message='Reconstruct the authored sequence. Some equivalent programs may use a different order.')
    elif action=='select' and p=='construct':
        require(type(value) is int and value in s['tiles'] and value not in s['selected'],'Invalid tile');s['selected'].append(value)
    elif action=='undo' and p=='construct':
        require(s['selected'],'Nothing to undo');s['selected'].pop()
    elif action=='clear' and p=='construct':s['selected']=[]
    elif action=='hint' and p in ('construct','debug'):
        require(s['hints']<2,'Hint limit');s['hints']+=1;s['message']=l['principle'] if s['hints']==1 else l['repair']
    elif action=='submit' and p=='construct':
        s['attempts']+=1
        if [s['mapping'][i] for i in s['selected']]==list(range(n)):s.update(phase='debug',hints=0,message='Sequence matches the worked model. Now investigate a related error.')
        else:
            k=next((i for i,x in enumerate(s['selected']) if i>=n or s['mapping'][x]!=i),len(s['selected']))
            s['message']=f'Inspect position {k+1}. '+l['principle'] if k<n else 'Remove the extra fragment.'
    elif action=='answer' and p=='debug':
        require(type(value) is int and 0<=value<len(l['choices']),'Invalid choice');s['attempts']+=1
        if value==l['correct']:s.update(phase='review',message=l['repair']+' Workshop complete (practice only).')
        else:s['message']='Not quite. '+l['repair']+' Try again.'
    else:raise ValueError('Action unavailable in this phase')
    s['revision']+=1;return s
def view(s):
    l=LESSONS[s['lesson']];p=s['phase'];parts=l['parts']+[l['distractor']]
    return dict(lesson=s['lesson'],title=l['title'],domain=l['domain'],phase=p,principle=l['principle'],example=l['example'] if p in ('discover','review') else None,prompt=l['prompt'] if p=='construct' else l['debug'] if p=='debug' else None,tiles=[dict(id=i,text=parts[s['mapping'][i]]) for i in s['tiles']] if p=='construct' else [],selected=s['selected'] if p=='construct' else [],choices=l['choices'] if p=='debug' else [],message=s['message'],hints=s['hints'],revision=s['revision'],practice_only=True)
def inventory():return [{k:l[k] for k in ('id','title','domain','trust_status','publication_status','canonical_skill_id')} for l in LESSONS.values()]
