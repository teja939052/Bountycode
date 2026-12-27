"""Bounded educational simulations; generated frames, not scripted animations.
Only trusted server-owned parameters. Pure functions, no arbitrary code execution.
"""
from collections import deque
from fractions import Fraction
from copy import deepcopy


def bfs_frames(graph, start):
    if not isinstance(graph,dict) or not 1<=len(graph)<=32 or start not in graph: raise ValueError('invalid graph')
    if any(not isinstance(k,str) or not k or len(k)>30 or not isinstance(v,list) or len(v)>32 or any(not isinstance(n,str) or n not in graph for n in v) for k,v in graph.items()): raise ValueError('invalid adjacency')
    queue=deque([start]); seen={start}; order=[]; parent={start:None}; distance={start:0}; frames=[]
    def frame(event,node=None): frames.append({'event':event,'node':node,'queue':list(queue),'visited':list(order),'discovered':sorted(seen),'parent':dict(parent),'distance':dict(distance)})
    frame('initialize',start)
    while queue:
        node=queue.popleft(); order.append(node); frame('visit',node)
        for neighbor in graph[node]:
            if neighbor not in seen:
                seen.add(neighbor); parent[neighbor]=node; distance[neighbor]=distance[node]+1; queue.append(neighbor); frame('discover',neighbor)
    frame('complete'); return frames


def round_robin_frames(processes, quantum):
    """Integer arrival/burst, FIFO; arrivals at slice boundary enqueue before requeue."""
    if type(quantum) is not int or not 1<=quantum<=100 or not 1<=len(processes)<=20: raise ValueError('invalid scheduler parameters')
    if any(not isinstance(p,(list,tuple)) or len(p)!=3 or not isinstance(p[0],str) or not p[0] or type(p[1]) is not int or not 0<=p[1]<=500 or type(p[2]) is not int or not 1<=p[2]<=100 for p in processes): raise ValueError('invalid process')
    if len({p[0] for p in processes})!=len(processes) or sum(p[2] for p in processes)>500: raise ValueError('duplicate or oversized process set')
    pending=deque(sorted(processes,key=lambda p:(p[1],p[0]))); ready=deque(); remaining={p[0]:p[2] for p in processes}; finish={}; time=0; frames=[]
    def arrivals():
        while pending and pending[0][1]<=time: ready.append(pending.popleft()[0])
    while pending or ready:
        arrivals()
        if not ready:
            end=pending[0][1]; frames.append({'event':'idle','start':time,'end':end,'queue':[],'remaining':dict(remaining)}); time=end; arrivals()
        pid=ready.popleft(); start=time; used=min(quantum,remaining[pid]); time+=used; remaining[pid]-=used; arrivals()
        if remaining[pid]: ready.append(pid)
        else: finish[pid]=time
        frames.append({'event':'run','process':pid,'start':start,'end':time,'queue':list(ready),'remaining':dict(remaining)})
    metrics={pid:{'completion':finish[pid],'turnaround':finish[pid]-arrival,'waiting':finish[pid]-arrival-burst} for pid,arrival,burst in processes}
    return {'frames':frames,'metrics':metrics}


def join_frames(left,right, left_key,right_key, *, kind='inner'):
    """Equality join, SQL NULL never equals NULL, duplicate rows preserved.
    Supports integer/string keys only, no collation/coercion, no SQL parser.
    """
    if (
        kind not in {'inner', 'left'}
        or not isinstance(left, list)
        or not isinstance(right, list)
        or not isinstance(left_key, str)
        or not left_key.strip()
        or not isinstance(right_key, str)
        or not right_key.strip()
        or len(left) > 16
        or len(right) > 16
    ):
        raise ValueError('invalid join')
    for rows, key in ((left, left_key), (right, right_key)):
        for row in rows:
            if not isinstance(row, dict) or key not in row:
                raise ValueError('invalid join key')
            value = row[key]
            if value is not None and type(value) not in (int, str):
                raise ValueError('invalid join key')
    result=[]; frames=[]
    for i,l in enumerate(left):
        found=False
        for j,r in enumerate(right):
            a,b=l[left_key],r[right_key]; match=a is not None and b is not None and type(a) is type(b) and a==b
            if match: found=True; result.append([i,j])
            frames.append({'event':'compare','left_index':i,'right_index':j,'match':match,'pairs':deepcopy(result)})
        if not found and kind=='left':
            result.append([i,None]); frames.append({'event':'unmatched','left_index':i,'right_index':None,'pairs':deepcopy(result)})
    return {'frames':frames,'pairs':result}


def percentage_frames(base, changes):
    """Successive signed percent changes, exact rational arithmetic."""
    if type(base) is not int or not 0<=base<=10**9 or not isinstance(changes,list) or len(changes)>12 or any(type(x) is not int or not -100<=x<=1000 for x in changes): raise ValueError('invalid percentage experiment')
    amount=Fraction(base); frames=[{'step':0,'amount':str(amount),'decimal':float(amount)}]
    for i,p in enumerate(changes,1):
        before=amount; amount*=Fraction(100+p,100)
        frames.append({'step':i,'percent':p,'before':str(before),'delta':str(amount-before),'amount':str(amount),'decimal':float(amount)})
    return frames


def laboratory_view(kind, parameters, cursor):
    """Recompute deterministic teaching frames from bounded trusted parameters.
    Return only the current frame and past timeline. No independent assessment keys.
    Store cursor in the existing lesson session, not in client authority.
    """
    extra={}
    if kind=='bfs':
        frames=bfs_frames(parameters['graph'],parameters['start']); extra={'graph':parameters['graph']}
    elif kind=='round_robin': frames=round_robin_frames(parameters['processes'],parameters['quantum'])['frames']
    elif kind=='join':
        frames=join_frames(parameters['left'],parameters['right'],parameters['left_key'],parameters['right_key'],kind=parameters.get('join_kind','inner'))['frames']; extra={'left':parameters['left'],'right':parameters['right']}
    elif kind=='percentage': frames=percentage_frames(parameters['base'],parameters['changes']); extra={'initial':parameters['base']}
    else: raise ValueError('unknown lab')
    if not frames: raise ValueError('empty experiment; choose nonempty input')
    if type(cursor) is not int or not 0<=cursor<len(frames): raise ValueError('invalid cursor')
    if kind=='round_robin': extra['timeline']=frames[:cursor+1]
    return deepcopy({'kind':kind,'cursor':cursor,'total':len(frames),'frame':frames[cursor],'allowed_actions':['reset']+(['step_backward'] if cursor else [])+(['step_forward'] if cursor+1<len(frames) else []),**extra})


def laboratory_action(kind, parameters, cursor, action):
    view=laboratory_view(kind,parameters,cursor)
    if action not in view['allowed_actions']: raise ValueError('action not allowed')
    return laboratory_view(kind,parameters,0 if action=='reset' else cursor+(1 if action=='step_forward' else -1))
