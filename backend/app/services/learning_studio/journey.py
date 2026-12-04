"""Unified draft journey. A preview coordinator, NOT the canonical learner/orchestrator/evidence system."""
import json,random,time
from pathlib import Path
from copy import deepcopy
from . import engine,session,workshop,scenario_runtime
from .career import PROJECTS,INTERVIEWS
from .code_practice import catalog as code_catalog
from .company_lenses import catalog as company_catalog
TOPICS={x['id']:x for x in json.loads(Path(__file__).with_name('curriculum.json').read_text(encoding='utf-8'))}
RUNTIMES={'m':session,'w':workshop,'s':scenario_runtime}

def require(ok,message):
    if not ok:raise ValueError(message)

def resource(ref):
    kind,key=ref.split(':',1)
    if kind=='m':title,description,domain=engine.FAMILIES[key]
    else:
        l=RUNTIMES[kind].LESSONS[key];title=l['title'];description=l['principle'];domain=l['domain']
    return dict(ref=ref,kind=kind,id=key,title=title,description=description,domain=domain)

def catalog():
    return dict(topics=[{**t,'activities':[resource(ref) for ref in t['activities']]} for t in TOPICS.values()],domains=list(dict.fromkeys(t['domain'] for t in TOPICS.values())),models=len(engine.FAMILIES),workshops=len(workshop.LESSONS),scenarios=len(scenario_runtime.LESSONS),projects=[dict(id=k,title=v['title'],goal=v['goal']) for k,v in PROJECTS.items()],interviews=[dict(id=str(i),title=x[0]) for i,x in enumerate(INTERVIEWS)],code=code_catalog(),companies=company_catalog(),practice_only=True)

def child_start(s):
    ref=s['refs'][s['index']];kind,key=ref.split(':',1);s['child']=RUNTIMES[kind].start(key,s['seed']+s['index']*1009);s['activity_done']=False;s['phase']='activity'

def assessment(seed,domain='all',count=12):
    r=random.Random(seed);pool=[]
    for t in TOPICS.values():
        if domain!='all' and t['domain']!=domain:continue
        for ref in t['activities']:
            kind,key=ref.split(':',1)
            if kind in ('m','s'):pool.append((t['domain'],ref))
    require(pool,'No assessment questions for this domain')
    # Deduplicate exact resource references and prefer broad coverage by domain.
    by_domain={};seen=set()
    for d,ref in pool:
        if ref not in seen:by_domain.setdefault(d,[]).append(ref);seen.add(ref)
    for items in by_domain.values():r.shuffle(items)
    selected=[];groups=list(by_domain);r.shuffle(groups)
    while len(selected)<min(count,len(seen)):
        for d in groups:
            if by_domain[d] and len(selected)<count:selected.append((d,by_domain[d].pop()))
    questions=[]
    for d,ref in selected:
        kind,key=ref.split(':',1)
        if kind=='m':
            q=engine.task(key,r.randrange(2**31),1);pub=engine.public_task(q);questions.append(dict(domain=d,ref=ref,prompt=q['prompt'],answer=q['answer'],choices=pub.get('choices',[]),unit=q['unit'],explanation=q['explanation'],kind='number'))
        else:
            l=scenario_runtime.LESSONS[key];q=r.choice(l['questions']);order=r.sample(range(3),3);questions.append(dict(domain=d,ref=ref,prompt=q['prompt'],answer=order.index(q['correct']),choices=[dict(value=i,label=q['choices'][j]) for i,j in enumerate(order)],unit='choice',explanation=l['principle'],kind='choice'))
    return questions

def start(selection,seed):
    s=dict(selection=selection,seed=seed,revision=0,practice_only=True)
    if selection in TOPICS:
        t=TOPICS[selection];s.update(mode='topic',refs=t['activities'],index=0,completed=[],phase='activity');child_start(s)
    elif selection.startswith('assessment:'):
        domain=selection.split(':',1)[1];qs=assessment(seed,domain);s.update(mode='assessment',phase='assessment',questions=qs,responses=[],deadline=time.time()+90*len(qs))
    elif selection.startswith('project:'):
        key=selection.split(':',1)[1];require(key in PROJECTS,'Unknown project');s.update(mode='project',phase='project',project=key,checked=[])
    elif selection.startswith('interview:'):
        key=selection.split(':',1)[1];require(key.isdigit() and 0<=int(key)<len(INTERVIEWS),'Unknown interview');s.update(mode='interview',phase='respond',interview=int(key),response='',followup='',checked=[])
    else:raise ValueError('Unknown journey selection')
    return s

def act(state,action,value=None):
    # The store fingerprints the complete action including this expected revision before invoking us.
    require(isinstance(value,dict) and type(value.get('revision')) is int and value['revision']==state['revision'],'Revision conflict; reload the current session')
    s=deepcopy(state);v=value.get('value');mode=s['mode'];p=s['phase']
    if mode=='topic':
        require(p=='activity','Topic already complete')
        if action=='advance':
            require(s['activity_done'],'Finish the current practice activity before continuing');s['completed'].append(s['refs'][s['index']]);s['index']+=1
            if s['index']==len(s['refs']):s['phase']='review';s['child']=None
            else:child_start(s)
        elif action=='activity':
            require(not s['activity_done'],'Use Continue to proceed');require(isinstance(v,dict) and isinstance(v.get('action'),str),'Invalid activity command');kind,key=s['refs'][s['index']].split(':',1);a=v['action']
            if kind=='m':require(a not in ('mock_start','mock_answer'),'Mixed practice is a separate activity')
            s['child']=RUNTIMES[kind].act(s['child'],a,v.get('value'));s['activity_done']=s['child']['phase']=='review'
        else:raise ValueError('Unknown topic action')
    elif mode=='assessment':
        require(p=='assessment','Assessment already finished')
        if action=='finish' or time.time()>=s['deadline']:s['phase']='review'
        elif action in ('answer','skip'):
            q=s['questions'][len(s['responses'])]
            if action=='answer':
                require(type(v) is int and -10_000_000<=v<=10_000_000,'Expected a bounded integer or choice')
                if q['choices']:require(v in {c['value'] for c in q['choices']},'Invalid choice')
            else:v=None
            s['responses'].append(v)
            if len(s['responses'])==len(s['questions']):s['phase']='review'
        else:raise ValueError('No hints or answer reveals during timed practice')
    elif mode=='project':
        require(p=='project','Project review complete')
        if action=='toggle':
            require(type(v) is int and 0<=v<len(PROJECTS[s['project']]['checks']),'Invalid checklist item');s['checked']=sorted(set(s['checked'])^{v})
        elif action=='finish':require(len(s['checked'])==len(PROJECTS[s['project']]['checks']),'Complete the self-checks first');s['phase']='review'
        else:raise ValueError('Unknown project action')
    elif mode=='interview':
        if action=='respond' and p in ('respond','followup'):
            require(isinstance(v,str) and 10<=len(v.strip())<=2000,'Write 10–2000 characters without private information');s['response' if p=='respond' else 'followup']=v.strip();s['phase']='followup' if p=='respond' else 'rubric'
        elif action=='toggle' and p=='rubric':require(type(v) is int and 0<=v<len(INTERVIEWS[s['interview']][3]),'Invalid rubric item');s['checked']=sorted(set(s['checked'])^{v})
        elif action=='finish' and p=='rubric':s['phase']='review'
        else:raise ValueError('Interview action unavailable')
    s['revision']+=1;return s

def view(s):
    out={k:s[k] for k in ('selection','revision','mode','phase','practice_only')};mode=s['mode'];p=s['phase']
    if mode=='topic':
        out.update(topic=TOPICS[s['selection']]['topic'],domain=TOPICS[s['selection']]['domain'],resources=[resource(ref) for ref in s['refs']],index=s['index'],completed=s['completed'],activity_done=s['activity_done'])
        if p=='activity':
            kind,key=s['refs'][s['index']].split(':',1);out['activity']=RUNTIMES[kind].view(s['child']);out['kind']=kind
    elif mode=='assessment':
        qs=s['questions'];responses=s['responses'];out.update(total=len(qs),position=len(responses),deadline=s['deadline'],remaining_seconds=max(0,int(s['deadline']-time.time())))
        if p=='assessment':q=qs[len(responses)];out['question']={k:q[k] for k in ('domain','prompt','choices','unit')}
        else:
            all_responses=responses+[None]*(len(qs)-len(responses));out['review']=[dict(domain=q['domain'],prompt=q['prompt'],choices=q['choices'],response=v,answer=q['answer'],correct=v==q['answer'],explanation=q['explanation']) for q,v in zip(qs,all_responses)];out['score']=sum(x['correct'] for x in out['review'])
    elif mode=='project':out.update(**PROJECTS[s['project']],checked=s['checked'],manual_review=True)
    elif mode=='interview':
        title,question,followup,rubric=INTERVIEWS[s['interview']];out.update(title=title,prompt=question if p=='respond' else followup if p=='followup' else None,checked=s['checked'],self_assessed=True)
        if p in ('rubric','review'):out.update(rubric=rubric,response=s['response'],followup=s['followup'])
    return out
