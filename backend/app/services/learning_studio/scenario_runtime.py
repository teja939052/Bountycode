"""Draft scenario runtime: shuffled responses, assisted retries, contextual teaching. No mastery authority."""
import json,random
from pathlib import Path
from copy import deepcopy
LESSONS={x['id']:x for x in json.loads(Path(__file__).with_name('lessons.json').read_text(encoding='utf-8'))}

def start(lesson,seed):
    if lesson not in LESSONS:raise ValueError('Unknown lesson')
    rng=random.Random(seed)
    return dict(lesson=lesson,phase='discover',orders=[rng.sample(range(3),3) for _ in range(2)],hints=0,wrong=0,revision=0,attempted=[False,False],assisted=[False,False],results=[],message='Inspect the example. Predict the outcome before checking your understanding.')

def act(state,action,value=None):
    s=deepcopy(state);l=LESSONS[s['lesson']];p=s['phase'];idx=0 if p in ('predict','repair') else 1
    if action=='begin' and p=='discover':s.update(phase='predict',message='Commit to your reasoning. We can investigate mistakes together.')
    elif action=='hint' and p in ('predict','transfer') and s['hints']<2:
        s['hints']+=1;s['assisted'][idx]=True;s['message']=l['principle'] if s['hints']==1 else 'Worked example: '+l['example']+' Apply the same principle to the question.'
    elif action=='answer' and p in ('predict','transfer') and type(value) is int and 0<=value<3:
        q=l['questions'][idx];choice=s['orders'][idx][value];correct=choice==q['correct'];independent=not s['attempted'][idx] and not s['assisted'][idx]
        s['attempted'][idx]=True;s['results'].append(dict(question=idx,correct=correct,independent=independent));s['results']=s['results'][-40:]
        if correct:s.update(phase='transfer' if idx==0 else 'review',hints=0,message='Correct: '+q['choices'][q['correct']]+'. '+l['principle']+(' Apply it to a different question.' if idx==0 else ' Review complete; this is practice, not certified mastery.'))
        else:s['assisted'][idx]=True;s.update(phase='repair' if idx==0 else 'transfer_repair',wrong=s['wrong']+1,message='Your choice: '+q['choices'][choice]+'. The expected answer is '+q['choices'][q['correct']]+'. '+l['repair']+' Revisit the worked example. The retry will be assisted.')
    elif action=='continue' and p in ('repair','transfer_repair'):s.update(phase='predict' if p=='repair' else 'transfer',hints=0,message='Apply the principle again. This retry is assisted, not new independent evidence.')
    else:raise ValueError('Action unavailable')
    s['revision']+=1;return s

def view(s):
    l=LESSONS[s['lesson']];p=s['phase'];idx=0 if p=='predict' else 1;q=l['questions'][idx] if p in ('predict','transfer') else None
    return dict(id=l['id'],title=l['title'],domain=l['domain'],phase=p,principle=l['principle'] if p in ('discover','repair','transfer_repair','review') else None,example=l['example'] if p in ('discover','repair','transfer_repair','review') else None,prompt=q['prompt'] if q else None,choices=[q['choices'][i] for i in s['orders'][idx]] if q else [],message=s['message'],hints=s['hints'],revision=s['revision'],practice_only=True,assisted=s['assisted'][idx] if q else None,independent_correct=sum(r['correct'] and r['independent'] for r in s['results']) if p=='review' else None)
