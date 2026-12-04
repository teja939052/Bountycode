"""Bounded executable pattern traces. Each frame is a semantic operation, not a scripted slide."""
from copy import deepcopy
from random import Random

PATTERNS={
 'two_sum_sorted':('Two pointers','Eliminate impossible pairs in a sorted array','dsa.two_pointers'),
 'fixed_window':('Sliding window','Reuse the previous window sum','dsa.sliding_window'),
 'prefix_sum':('Prefix sums','Precompute cumulative sums for range queries','dsa.prefix_sum'),
 'hash_pair':('Hash lookup','Find a complement among previously seen values','dsa.hashing'),
 'next_greater':('Monotonic stack','Resolve waiting indices when a greater value arrives','dsa.monotonic_stack'),
 'kadane':('Maximum subarray','Choose whether to extend or restart a subarray','dsa.kadane'),
}

def check(ok,msg):
    if not ok: raise ValueError(msg)

def number(v,lo,hi):
    check(type(v) is int and lo<=v<=hi,f'Enter an integer between {lo} and {hi}')
    return v

def array(v):
    check(isinstance(v,list) and 2<=len(v)<=10,'Enter 2–10 integers')
    return [number(x,-30,30) for x in v]

def trace(f,a,p):
    """Compute frames from actual inputs; no expected-answer lookup tables."""
    frames=[]
    def emit(message,active=(),window=(),aux=(),result=None,**kw):
        frames.append(dict(message=message,active=list(active),window=list(window),aux=list(aux),result=result,**kw))
    n=len(a)
    if f=='two_sum_sorted':
        check(a==sorted(a),'Two pointers requires a sorted array')
        l,r=0,n-1; emit(f'Find two distinct indices whose values sum to {p}.', [l,r],range(l,r+1),['L = 0',f'R = {r}'])
        while l<r:
            total=a[l]+a[r]; pair=[l,r]
            if total==p:
                emit(f'{a[l]} + {a[r]} = {p}. Pair found.',pair,range(l,r+1),[f'Sum = {total}'],pair);break
            if total<p:
                l+=1; msg=f'{total} < {p}. Even the largest available partner is too small for index {l-1}; move L right.'
            else:
                r-=1; msg=f'{total} > {p}. Even the smallest available partner is too large for index {r+1}; move R left.'
            emit(msg,[l,r],range(l,r+1),[f'Compared sum = {total}',f'L = {l}',f'R = {r}'])
        else: emit('Pointers met. No pair of distinct indices exists.',[],[],['Search exhausted'],[])
    elif f=='fixed_window':
        k=number(p,1,n); total=0; best=None
        emit(f'Build the first window of length {k}.',[],[],['Sum = 0'])
        for i in range(k):
            total+=a[i];emit(f'Add {a[i]} to the running sum.',[i],range(i+1),[f'Sum = {total}'])
        best=total;emit('First complete window establishes the best sum.',[],range(k),[f'Sum = {total}',f'Best = {best}'],best)
        for i in range(k,n):
            old=total;total+=a[i]-a[i-k];best=max(best,total)
            emit(f'{old} − ({a[i-k]}) + ({a[i]}) = {total}. Remove the outgoing value and add the incoming value.',[i-k,i],range(i-k+1,i+1),[f'Sum = {total}',f'Best = {best}'],best)
    elif f=='prefix_sum':
        l,r=p;number(l,0,n-1);number(r,l,n-1);prefix=[0]
        emit('P[0] = 0: the empty prefix contains no values.',[],[],prefix)
        for i,v in enumerate(a):
            prefix.append(prefix[-1]+v);emit(f'P[{i+1}] = P[{i}] + {v} = {prefix[-1]}.',[i],range(i+1),prefix)
        result=prefix[r+1]-prefix[l];emit(f'Inclusive range [{l}, {r}]: P[{r+1}] − P[{l}] = {result}.',[l,r],range(l,r+1),prefix,result)
    elif f=='hash_pair':
        seen={};emit(f'Find two distinct indices with sum {p}. Look up the complement before inserting.',[],[],[])
        for i,v in enumerate(a):
            c=p-v
            if c in seen:
                emit(f'{p} − ({v}) = {c}, already seen at index {seen[c]}.',[seen[c],i],[],[f'{x} → {j}' for x,j in seen.items()],[seen[c],i]);break
            seen.setdefault(v,i);emit(f'Complement {c} not seen. Store {v} at its first index.',[i],[],[f'{x} → {j}' for x,j in seen.items()])
        else:emit('Every index checked; no pair exists.',[],[],[f'{x} → {j}' for x,j in seen.items()],[])
    elif f=='next_greater':
        waiting=[];ans=[None]*n;emit('Find the first strictly greater value to the right of each index.',[],[],[],answers=ans[:])
        for i,v in enumerate(a):
            while waiting and a[waiting[-1]]<v:
                j=waiting.pop();ans[j]=i;emit(f'{v} > {a[j]}. Index {j} resolves to index {i}.',[j,i],[],waiting[:],answers=ans[:])
            waiting.append(i);emit(f'Push index {i}. Waiting values are non-increasing from bottom to top.',[i],[],waiting[:],answers=ans[:])
        for j in waiting:ans[j]=-1
        emit('Remaining indices have no strictly greater value to their right.',[],[],waiting[:],ans[:],answers=ans[:])
    elif f=='kadane':
        end=best=a[0];start=0;emit(f'Initialize with {a[0]}, not zero: the subarray must be nonempty.',[0],[0],[f'Ending here = {end}',f'Best = {best}'],best)
        for i in range(1,n):
            extend=end+a[i];restart=a[i]
            if restart>extend:start=i
            end=max(extend,restart);best=max(best,end)
            emit(f'Compare extend ({extend}) with restart ({restart}). Choose {end}; global best is {best}.',[i],range(start,i+1),[f'Ending here = {end}',f'Best = {best}'],best)
    else:raise ValueError('Unknown pattern')
    return frames

def initial(f,seed):
    r=Random(seed);a=[r.randint(-9,15) for _ in range(7)]
    if f=='two_sum_sorted':a.sort()
    p=a[0]+a[-1] if f in ('two_sum_sorted','hash_pair') else 3 if f=='fixed_window' else [1,4] if f=='prefix_sum' else None
    return build(f,seed,a,p)

def build(f,seed,a,p):
    frames=trace(f,a,p);return dict(family=f,seed=seed,items=a,parameter=p,frames=frames,tick=0,done=len(frames)==1,message=frames[0]['message'])

def transition(s,action,value=None):
    f=s['family'];a=s['items'];p=s['parameter']
    if action=='reset':return initial(f,s['seed'])
    if action=='array':
        a=array(value)
        if f=='fixed_window':p=min(p,len(a))
        if f=='prefix_sum':p=[min(p[0],len(a)-1),min(p[1],len(a)-1)]
        return build(f,s['seed'],a,p)
    if action=='parameter':
        if f in ('two_sum_sorted','hash_pair'):p=number(value,-60,60)
        elif f=='fixed_window':p=number(value,1,len(a))
        elif f=='prefix_sum':
            check(isinstance(value,list) and len(value)==2,'Enter two inclusive indices');p=[number(value[0],0,len(a)-1),number(value[1],value[0],len(a)-1)]
        else:raise ValueError('No parameter for this pattern')
        return build(f,s['seed'],a,p)
    check(action=='step' and not s['done'],'No next operation');s=deepcopy(s);s['tick']+=1;s['done']=s['tick']==len(s['frames'])-1;s['message']=s['frames'][s['tick']]['message'];return s

def public(s):
    return {**{k:deepcopy(s[k]) for k in ('family','items','parameter','tick','done','message')},'frame':deepcopy(s['frames'][s['tick']]),'total_steps':len(s['frames'])-1}

def task(f,seed,level):
    r=Random(seed);n=4+2*level;a=[r.randint(-12,15) for _ in range(n)];h={}
    if f=='two_sum_sorted':
        a.sort();l=r.randrange(n-1);rr=r.randrange(l+1,n);total=a[l]+a[rr];p=total+r.choice([-2,-1,1,2]);answer=l+1 if total<p else rr-1;bound='left' if total<p else 'right';prompt=f'Sorted array {a}; target {p}; L={l}, R={rr}. After comparing their sum, what is the new {bound} index?';hint=f'Compare {a[l]} + {a[rr]} with {p}. Which end can be safely eliminated?';explanation=f'Sum {total} is {"smaller" if total<p else "larger"} than {p}; move {bound} inward to {answer}.';h={'moves_wrong_end':rr-1 if total<p else l+1,'keeps_pointer':l if total<p else rr}
    elif f=='fixed_window':
        k=r.randint(2,n-1);sums=[sum(a[i:i+k]) for i in range(n-k+1)];answer=max(sums);prompt=f'Array {a}. What is the maximum sum of exactly {k} consecutive elements?';hint=f'Start with {k} elements. Slide by removing one value and adding the next.';explanation=f'Window sums in order: {sums}. Maximum = {answer}.';h={'chooses_noncontiguous':sum(sorted(a)[-k:]),'only_first_window':sums[0],'allows_empty':max(0,answer)}
    elif f=='prefix_sum':
        l=r.randrange(n-1);rr=r.randrange(l+1,n);answer=sum(a[l:rr+1]);p=[0]
        for v in a:p.append(p[-1]+v)
        prompt=f'Array {a}. P[0]=0 and P[i+1]=P[i]+a[i]. What is the sum of the inclusive zero-based range [{l}, {rr}]?';hint='Subtract the prefix before the range from the prefix ending immediately after the range.';explanation=f'P={p}; P[{rr+1}] − P[{l}] = {answer}.';h={'excludes_right':sum(a[l:rr]),'excludes_left':sum(a[l+1:rr+1]),'ignores_left':sum(a[:rr+1])}
    elif f=='hash_pair':
        i=r.randrange(1,n);p=r.randint(-20,20);answer=p-a[i];prompt=f'Array {a}, target {p}. At index {i}, what complement VALUE should be looked up before inserting the current value?';hint=f'The current value is {a[i]}. Find x such that x + ({a[i]}) = {p}.';explanation=f'Complement = {p} − ({a[i]}) = {answer}.';h={'adds_instead':p+a[i],'reverses_subtraction':a[i]-p,'uses_index':p-i}
    elif f=='next_greater':
        i=r.randrange(n-1);answer=next((j for j in range(i+1,n) if a[j]>a[i]),-1);prompt=f'Array {a}. What is the zero-based index of the FIRST strictly greater value to the right of index {i}? Use -1 if none.';hint=f'Compare later values with {a[i]}; stop at the first strict increase over that value.';explanation=f'Checking indices {list(range(i+1,n))} in order gives {answer}.';h={'returns_value':a[answer] if answer>=0 else -1,'uses_adjacent':i+1,'allows_equal':next((j for j in range(i+1,n) if a[j]>=a[i]),-1)}
    elif f=='kadane':
        sums=[sum(a[i:j]) for i in range(n) for j in range(i+1,n+1)];answer=max(sums);prompt=f'Array {a}. Find the maximum sum of a NONEMPTY contiguous subarray.';hint='At each index compare starting fresh with extending the best subarray ending at the previous index.';explanation=f'Best ending-here values: {[max(sum(a[j:i+1]) for j in range(i+1)) for i in range(n)]}. Maximum = {answer}.';h={'allows_empty':max(0,answer),'chooses_noncontiguous':sum(v for v in a if v>0),'whole_array':sum(a)}
    else:raise ValueError('Unknown pattern')
    return dict(id=f'{f}-{seed}-{level}',family=f,level=level,prompt=prompt,answer=answer,hint=hint,explanation=explanation,hypotheses={k:v for k,v in h.items() if v!=answer},unit='integer')
