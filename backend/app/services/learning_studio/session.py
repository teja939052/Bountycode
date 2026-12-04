"""Reference teaching policy. Store this state inside existing durable lesson sessions in production."""
from copy import deepcopy
from .guidance import decision,public_decision
from .engine import initial,transition,public,task,public_task,feedback,probe,require

def start(family,seed):
    return {'scene':initial(family,seed),'history':[],'task':None,'seed':seed,'serial':0,'level':0,'phase':'explore','hint_count':0,'attempts':0,'candidates':[],'evidence':[],'message':'Manipulate the model. Then test your understanding.'}

def new_task(s,level=None):
    s['serial']+=1;s['task']=task(s['scene']['family'],s['seed']+s['serial']*137, s['level'] if level is None else level);s['hint_count']=0;s['attempts']=0

def act(state,action,value=None):
    s=deepcopy(state)
    if action=='explore':s.update(phase='explore',task=None,message='Experiment with the model.');return s
    if action=='challenge':
        require(s['phase'] in ('explore','review'),'Finish the current activity first');new_task(s);s.update(phase='challenge',message='Solve without using the visual model.');return s
    if s['phase']=='explore':
        if action=='predict':
            d=decision(s['scene']);require(d is not None and type(value) is int and 0<=value<len(d['choices']),'No valid prediction');s['message']=('Correct. ' if value==d['correct'] else 'Not quite. ')+d['why']+' Step forward to observe the result.';return s
        if action=='back':
            require(s['history'],'No previous state');s['scene']=s['history'].pop()
        else:
            prev=s['scene'];s['scene']=transition(prev,action,value);s['history']=(s['history']+[prev])[-100:]
        s['message']=s['scene']['message'];return s
    if action=='hint':
        require(s['phase'] in ('challenge','probe','repair'),'No active activity');require(s['hint_count']<2,'No further hints available');s['hint_count']+=1;s['message']=s['task']['hint'] if s['hint_count']==1 else s['task']['explanation'];return s
    if action=='answer':
        require(s['phase'] in ('challenge','probe','repair'),'No active activity');t=s['task'];r=feedback(t,value);s['attempts']+=1
        s['evidence'].append({'task_id':t['id'],'correct':r['correct'],'assisted':s['hint_count']>0,'phase':s['phase'],'response':value,'hypotheses':r['hypotheses']});s['evidence']=s['evidence'][-100:]
        if r['correct']:
            if s['phase'] in ('probe','repair') or s['hint_count']:
                s['message']=r['message']+' Now prove it on a fresh unassisted variant.';new_task(s);s['phase']='challenge';s['candidates']=[]
            else:
                s['level']=min(2,s['level']+1);s['phase']='review';s['message']=r['message']+' Independent success recorded in this preview; try a harder variant.';s['candidates']=[]
        elif s['phase']=='probe':
            overlap=sorted(set(s['candidates']) & set(r['hypotheses']));s['candidates']=overlap;s['message']=('Repeated evidence supports '+', '.join(x.replace('_',' ') for x in overlap)+'. ' if overlap else 'The cause is still uncertain. ')+t['explanation']+' Try a simpler fresh example.';new_task(s,0);s['phase']='repair'
        elif s['phase']=='repair':
            s['message']=t['explanation']+' Try another example.';new_task(s,0)
        else:
            s['candidates']=r['hypotheses'];s['message']=r['message']+' A simpler probe will help distinguish the cause.';s['serial']+=1;s['task']=probe(t,s['seed']+s['serial']*137,s['candidates']);s['hint_count']=0;s['attempts']=0;s['phase']='probe'
        return s
    raise ValueError('Unsupported action for current phase')

def view(s):
    return {'decision':public_decision(s['scene']) if s['phase']=='explore' else None,'phase':s['phase'],'scene':public(s['scene']) if s['phase']=='explore' else None,'can_back':bool(s['history']),'task':public_task(s['task']) if s['task'] and s['phase']!='review' else None,'message':s['message'],'level':s['level'],'hints':s['hint_count'],'evidence_count':len(s['evidence']),'independent_successes':sum(e['correct'] and not e['assisted'] and e['phase']=='challenge' for e in s['evidence'])}
