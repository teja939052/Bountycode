"""Pure, bounded teaching models. No database, network, AI or grading authority side effects."""
from __future__ import annotations
from copy import deepcopy
from collections import deque
import random
from . import patterns

FAMILIES = {
 'stack': ('Stack', 'Last in, first out', 'dsa.stack'),
 'queue': ('Queue', 'First in, first out', 'dsa.queue'),
 'binary': ('Binary search', 'Eliminate half of a sorted search space', 'dsa.binary_search'),
 'insertion': ('Insertion sort', 'Maintain a sorted prefix', 'dsa.sorting'),
 'bfs': ('Breadth-first search', 'Explore by distance from the source', 'dsa.graph_traversal'),
 'percentage': ('Successive percentages', 'The base changes after each operation', 'aptitude.percentage'),
}

from . import advanced, domains
FAMILIES.update(patterns.PATTERNS)
FAMILIES.update(advanced.META)
FAMILIES.update(domains.META)

def require(condition, message):
    if not condition: raise ValueError(message)

def integer(x, lo, hi):
    require(type(x) is int and lo <= x <= hi, f'Expected integer {lo}–{hi}')
    return x

def initial(family, seed=0):
    require(family in FAMILIES, 'Unknown family')
    if family in domains.META: return domains.initial(family,seed)
    if family in advanced.META: return advanced.initial(family,seed)
    if family in patterns.PATTERNS: return patterns.initial(family,seed)
    r=random.Random(seed)
    s={'family':family,'seed':seed,'message':'Explore the model, then predict an outcome.','done':False,'tick':0}
    if family in ('stack','queue'): s.update(items=[{'id':i,'value':v} for i,v in enumerate(r.sample(range(1,40),3))],next_id=3,last=None)
    elif family=='binary':
        a=sorted(r.sample(range(1,100),9)); s.update(items=a,target=r.choice(a),lo=0,hi=len(a)-1,mid=None,found=None,comparisons=0)
    elif family=='insertion': s.update(items=r.sample(range(1,50),7),i=1,j=1,comparisons=0,swaps=0,active=None)
    elif family=='bfs':
        edges=[[0,1],[0,2],[1,3],[1,4],[2,4],[3,5],[4,5]]
        if r.randrange(2): edges.append([2,5])
        s.update(edges=edges,queue=[0],seen=[0],order=[],distance={'0':0},active=None)
    else: s.update(base=100*r.randint(5,20),up=r.randint(1,5)*10,down=r.randint(1,5)*10,stage=0)
    return s

def amounts(s):
    # Exact integer paise for integer rupees and integer percentages.
    base=s['base']*100; after=base*(100+s['up'])//100; final=after*(100-s['down'])//100
    return [base,after,final]

def transition(state, action, value=None):
    if state['family'] in domains.META: return domains.transition(state,action,value)
    if state['family'] in advanced.META: return advanced.transition(state,action,value)
    if state['family'] in patterns.PATTERNS: return patterns.transition(state,action,value)
    s=deepcopy(state); f=s['family']; s['tick']+=1
    if action=='reset': return initial(f,s['seed'])
    if f in ('stack','queue'):
        if action=='add':
            v=integer(value,-99,99); require(len(s['items'])<8,'Capacity is eight in this visual model')
            s['items'].append({'id':s['next_id'],'value':v});s['next_id']+=1;s['message']=f'Added {v} at the '+('top.' if f=='stack' else 'rear.')
        elif action=='remove':
            require(s['items'],'Nothing to remove'); s['last']=s['items'].pop(-1 if f=='stack' else 0)['value'];s['message']=f"Removed {s['last']} from the "+('top.' if f=='stack' else 'front.')
        else: raise ValueError('Unsupported action')
    elif f=='binary':
        if action=='target':
            s.update(target=integer(value,0,100),lo=0,hi=len(s['items'])-1,mid=None,found=None,comparisons=0,done=False,message='Search interval reset.')
        elif action=='step':
            require(not s['done'],'Search complete'); lo,hi=s['lo'],s['hi']; m=(lo+hi)//2; s['mid']=m;s['comparisons']+=1; v=s['items'][m];t=s['target']
            if v==t: s.update(found=m,done=True,message=f'Found {t} at index {m}.')
            elif v<t: s.update(lo=m+1,message=f'{v} < {t}: eliminate indices through {m}.')
            else: s.update(hi=m-1,message=f'{v} > {t}: eliminate indices from {m} onward.')
            if s['lo']>s['hi']: s.update(done=True,message='The interval is empty. Target not present.')
        else: raise ValueError('Unsupported action')
    elif f=='insertion':
        if action=='array':
            require(isinstance(value,list) and 2<=len(value)<=9,'Enter 2–9 values'); a=[integer(v,-99,99) for v in value];s.update(items=a,i=1,j=1,comparisons=0,swaps=0,active=None,done=False,message='Start with a sorted prefix of length one.')
        elif action=='step':
            require(not s['done'],'Sort complete');a=s['items'];j=s['j'];s['active']=[j-1,j] if j>0 else None
            if j>0:
                s['comparisons']+=1
                if a[j-1]>a[j]: a[j-1],a[j]=a[j],a[j-1];s['swaps']+=1;s['j']-=1;s['message']='Adjacent inversion: swap and move left.';return s
            s['i']+=1;s['j']=s['i'];s['message']='Insertion complete; extend the sorted prefix.'
            if s['i']>=len(a):s.update(done=True,active=None,message='All elements are sorted.')
        else: raise ValueError('Unsupported action')
    elif f=='bfs':
        if action=='source':
            v=integer(value,0,5);s.update(queue=[v],seen=[v],order=[],distance={str(v):0},active=None,done=False,message=f'Start at vertex {v}.')
        elif action=='step':
            require(not s['done'],'Traversal complete');v=s['queue'].pop(0);s['active']=v;s['order'].append(v);new=[]
            for u in sorted(b if a==v else a for a,b in s['edges'] if v in (a,b)):
                if u not in s['seen']:s['seen'].append(u);s['queue'].append(u);s['distance'][str(u)]=s['distance'][str(v)]+1;new.append(u)
            s['message']=f'Visit {v}; discover {new or "no new vertices"}. Mark on enqueue.';s['done']=not s['queue']
        else: raise ValueError('Unsupported action')
    else:
        if action in ('base','up','down'):
            s[action]=integer(value,100 if action=='base' else 1,10000 if action=='base' else 90);s.update(stage=0,done=False,message='New experiment. Apply the changes in order.')
        elif action=='step':
            require(s['stage']<2,'Experiment complete');s['stage']+=1;s['done']=s['stage']==2; a=amounts(s);s['message']=f"Change {s['stage']}: ₹{a[s['stage']-1]/100:.2f} → ₹{a[s['stage']]/100:.2f}."
        else: raise ValueError('Unsupported action')
    return s

def public(state):
    if state['family'] in domains.META: return domains.public(state)
    if state['family'] in advanced.META: return advanced.public(state)
    if state['family'] in patterns.PATTERNS: return patterns.public(state)
    s=deepcopy(state);s.pop('seed',None)
    if s['family']=='percentage':s['amounts']=amounts(s)[:s['stage']+1]
    return s

def task(family, seed, level=0):
    """A separate unseen activity; never derive assessment from a revealed scene."""
    if family in domains.META: return domains.task(family,seed,integer(level,0,2))
    if family in advanced.META: return advanced.task(family,seed,integer(level,0,2))
    if family in patterns.PATTERNS: return patterns.task(family,seed,integer(level,0,2))
    r=random.Random(seed); level=integer(level,0,2); a=r.sample(range(1,90),3+level); hypotheses={}; unit='integer'
    if family in ('stack','queue'):
        add=r.randint(91,99); ops=['add '+str(add),'remove']+(['remove'] if level else [])+(['add 100','remove'] if level==2 else [])
        def run(lifo):
            q=a[:];last=None
            for op in ops:
                if op.startswith('add'):q.append(int(op.split()[1]))
                else:last=q.pop(-1 if lifo else 0)
            return last
        answer=run(family=='stack');hypotheses['opposite_order']=run(family!='stack');hypotheses['ignores_operations']=a[-1 if family=='stack' else 0]
        prompt=f'Initial {family} (left to right: {"bottom → top" if family=="stack" else "front → rear"}): {a}. Execute {", ".join(ops)}. What is the LAST removed value?'; hint=f'Track the {"top" if family=="stack" else "front"} after each operation.'; explanation=f'{family.title()} removes from the {"most recently added end" if family=="stack" else "oldest end"}. Replay {ops}; the last removal is {answer}.'
    elif family=='binary':
        a=sorted(r.sample(range(1,100),7+2*level));lo=r.randint(0,1);hi=len(a)-1;m=(lo+hi)//2;t=a[m]+1
        if level==2:t=a[m]-1
        answer=m+1 if t>a[m] else m-1;hypotheses={'keeps_mid':m,'wrong_half':lo if t>a[m] else hi};bound='lower' if t>a[m] else 'upper';prompt=f'Sorted array {a}, target {t}, inclusive interval [{lo}, {hi}]. After comparing midpoint, what is the new {bound} index?';hint=f'Compute floor(({lo}+{hi})/2), compare its value with {t}, and exclude the midpoint.';explanation=f'Midpoint {m} contains {a[m]}; update the {bound} bound to {answer}.'
    elif family=='insertion':
        a=sorted(a[:-1])+[a[-1]];answer=sum(x>a[-1] for x in a[:-1]);hypotheses={'counts_all_prefix':len(a)-1,'counts_smaller':sum(x<a[-1] for x in a[:-1])};prompt=f'Insertion sort has sorted the prefix of {a}. How many adjacent swaps insert the last value into that prefix?';hint=f'Only prefix elements greater than {a[-1]} must move right.';explanation=f'The greater prefix values are {[x for x in a[:-1] if x>a[-1]]}; {answer} swaps.'
    elif family=='bfs':
        s=initial('bfs',seed);source=r.randrange(6);target=(source+r.randint(1,5))%6;s=transition(s,'source',source)
        while not s['done']:s=transition(s,'step')
        answer=s['distance'][str(target)];hypotheses={'counts_vertices':answer+1,'uses_visit_index':s['order'].index(target)};prompt=f'Undirected, unweighted edges {s["edges"]}. Starting at {source}, what is the shortest distance in edges to {target}?';hint=f'Place {source} in layer zero; each new BFS layer adds one edge.';explanation=f'BFS distances from {source}: {s["distance"]}. Vertex {target} is at distance {answer}.'
    elif family=='percentage':
        base=r.randint(5,50)*100;up=r.randint(1,5)*10;down=r.randint(1,5)*10 if level else up;after=base*(100+up)//100;answer=after*(100-down)//100;hypotheses={'original_base_twice':base*(100+up-down)//100,'ignores_second':after};prompt=f'₹{base} increases by {up}% and then decreases by {down}%. Final amount in rupees?';hint=f'The second percentage uses the amount after the {up}% increase, not ₹{base}.';explanation=f'₹{base} → ₹{after} → ₹{answer}. The decrease is ₹{after-answer}.'
    else:raise ValueError('Unknown family')
    return {'id':f'{family}-{seed}-{level}','family':family,'level':level,'prompt':prompt,'answer':answer,'hint':hint,'explanation':explanation,'hypotheses':{k:v for k,v in hypotheses.items() if v!=answer},'unit':unit}

def public_task(t):
    out={k:t[k] for k in ('family','level','prompt','unit')}
    if t['family'] in ('syllogism','db_keys','testing_boundary','git_ancestry'):out['choices']=[{'label':'No','value':0},{'label':'Yes','value':1}]
    if t['family']=='verbal_agreement':out['choices']=[{'label':'is','value':0},{'label':'are','value':1}]
    return out

def feedback(t, response):
    integer(response,-10000000,10000000);correct=response==t['answer'];matches=[k for k,v in t['hypotheses'].items() if v==response]
    return {'correct':correct,'hypotheses':matches,'message':t['explanation'] if correct else ('This answer is consistent with '+', '.join(x.replace('_',' ') for x in matches)+'. That is a hypothesis, not a diagnosis.' if matches else 'This response does not match the modeled errors. Try a simpler example.'),'next':'transfer' if correct else 'probe'}

def probe(t, seed, candidates):
    """Choose a simpler variant that separates modeled errors from the correct model."""
    for i in range(128):
        q=task(t['family'],seed+i,0); predictions=[q['hypotheses'].get(c) for c in candidates]
        if candidates and all(x is not None for x in predictions) and len(set(predictions+[q['answer']]))==len(predictions)+1:return q
    return task(t['family'],seed+128,0)
