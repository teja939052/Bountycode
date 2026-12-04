"""Server-side draft scenario runtime. No canonical evidence or arbitrary code execution."""
import json,random
from pathlib import Path
from copy import deepcopy
LESSONS={x['id']:x for x in json.loads(Path(__file__).with_name('lessons.json').read_text())}
def start(lesson,seed):
 if lesson not in LESSONS: raise ValueError('Unknown lesson')
 rng=random.Random(seed); orders=[rng.sample(range(3),3) for _ in range(2)]
 return dict(lesson=lesson,phase='discover',orders=orders,hints=0,wrong=0,revision=0,message='Inspect the example. Then predict what happens.')
def act(state,action,value=None):
 s=deepcopy(state); l=LESSONS[s['lesson']]; p=s['phase']
 if action=='begin' and p=='discover': s.update(phase='predict',message='Commit to a prediction before seeing the explanation.')
 elif action=='hint' and p in ('predict','transfer') and s['hints']==0: s.update(hints=1,message=l['principle'])
 elif action=='answer' and p in ('predict','transfer') and type(value) is int and 0<=value<3:
  idx=0 if p=='predict' else 1; correct=s['orders'][idx][value]==l['questions'][idx]['correct']
  if correct: s.update(phase='transfer' if idx==0 else 'review',hints=0,message=l['repair'] if idx==0 else 'Practice complete. Explain the principle in your own words; this is not mastery evidence.')
  else: s.update(phase='repair' if idx==0 else 'transfer_repair',wrong=s['wrong']+1,message=l['repair'])
 elif action=='continue' and p in ('repair','transfer_repair'): s.update(phase='predict' if p=='repair' else 'transfer',hints=0,message='Apply the principle to the question again. This retry is assisted.')
 else: raise ValueError('Action unavailable')
 s['revision']+=1;return s
def view(s):
 l=LESSONS[s['lesson']];p=s['phase'];idx=0 if p=='predict' else 1
 q=l['questions'][idx] if p in ('predict','transfer') else None
 return dict(id=l['id'],title=l['title'],domain=l['domain'],phase=p,principle=l['principle'] if p in ('discover','repair','transfer_repair','review') else None,example=l['example'] if p in ('discover','repair','review') else None,prompt=q['prompt'] if q else None,choices=[q['choices'][i] for i in s['orders'][idx]] if q else [],message=s['message'],hints=s['hints'],revision=s['revision'],practice_only=True)
