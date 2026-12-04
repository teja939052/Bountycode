"""Additional bounded labs with computed intermediate frames. Pure, no IO or execution of learner code."""
from itertools import permutations
from math import comb
from collections import deque
SPECS={}
RULES={}
CASES={}
def register(key,title,objective,domain,fields,case,answer):
    SPECS[key]=(title,objective,domain,fields);CASES[key]=(case,answer)
    def decorator(fn): RULES[key]=fn;return fn
    return decorator

def frame(message,headers,rows):return dict(message=message,headers=headers,rows=rows)
def result(prompt,answer,hint,frames,wrong=None,unit='integer'):
    return dict(prompt=prompt,answer=answer,hint=hint,frames=frames,explanation=' '.join(f['message'] for f in frames),hypotheses={k:v for k,v in (wrong or {}).items() if v!=answer},unit=unit)
def nums(*names,lo=0,hi=12):return [(n,lo,hi) for n in names]

@register('deep_mst','Minimum spanning tree','Choose safe edges without creating a cycle','dsa.mst',nums('Weight 0–1','Weight 0–2','Weight 1–2','Weight 1–3','Weight 2–3',lo=1,hi=20),[1,5,2,4,3],6)
def mst(p):
    edges=list(zip([(0,1),(0,2),(1,2),(1,3),(2,3)],p));parent=list(range(4));total=0;frames=[];rows=[]
    def root(x):
        while parent[x]!=x:x=parent[x]
        return x
    for (u,v),w in sorted(edges,key=lambda x:(x[1],x[0])):
        a,b=root(u),root(v);take=a!=b
        if take:parent[b]=a;total+=w
        rows.append([u,v,w,'Take' if take else 'Cycle: skip',total]);frames.append(frame(f'Edge {u}–{v}, weight {w}: '+('joins distinct components.' if take else 'endpoints are already connected.'),['u','v','Weight','Decision','Total'],[r[:] for r in rows]))
    return result(f'Undirected graph edges {edges}. What is the minimum spanning tree weight?',total,'Sort edges by weight. Add only edges joining different components.',frames,{'adds_all_edges':sum(p)})

@register('deep_lcs','Longest common subsequence','Compare matching characters and previous DP cells','dsa.lcs',nums('First 3-digit string','Second 3-digit string',lo=100,hi=999),[123,132],2)
def lcs(p):
    a,b=map(str,p);D=[[0]*4 for _ in range(4)];frames=[]
    for i,x in enumerate(a,1):
        for j,y in enumerate(b,1):D[i][j]=D[i-1][j-1]+1 if x==y else max(D[i-1][j],D[i][j-1])
        frames.append(frame(f'After processing prefix {a[:i]}, matching characters extend the diagonal; mismatches take the larger neighbour.',['Prefix']+['∅']+list(b),[['∅']+D[0][:]]+[[a[:k]]+D[k][:] for k in range(1,i+1)]))
    return result(f'Find LCS length of digit strings {a} and {b}.',D[3][3],'Use prefix lengths; subsequences need not be contiguous.',frames,{'counts_same_positions':sum(x==y for x,y in zip(a,b))})

@register('deep_edit','Edit distance','Compute minimum insertions, deletions and substitutions','dsa.edit_distance',nums('First 3-digit string','Second 3-digit string',lo=100,hi=999),[123,312],2)
def edit(p):
    a,b=map(str,p);D=[list(range(4))]+[[i,0,0,0] for i in range(1,4)];frames=[]
    for i,x in enumerate(a,1):
        for j,y in enumerate(b,1):D[i][j]=min(D[i-1][j]+1,D[i][j-1]+1,D[i-1][j-1]+int(x!=y))
        frames.append(frame(f'Prefix {a[:i]}: take the minimum cost among deleting, inserting and matching/substituting.',['Prefix','∅']+list(b),[['∅']+D[0][:]]+[[a[:k]]+D[k][:] for k in range(1,i+1)]))
    return result(f'Unit-cost Levenshtein distance between {a} and {b}?',D[3][3],'Initialize empty-prefix distances before filling the grid.',frames,{'hamming_only':sum(x!=y for x,y in zip(a,b))})

@register('deep_trie','Trie prefix search','Follow shared prefixes and distinguish full words','dsa.trie',nums('First word','Second word','Third word',lo=100,hi=999)+nums('Prefix',lo=1,hi=9),[123,124,231,1],2)
def trie(p):
    words=sorted(set(map(str,p[:3])));prefix=str(p[3]);nodes={'':{'children':set(),'terminal':False}};frames=[]
    for word in words:
        for i,c in enumerate(word):
            parent=word[:i];child=word[:i+1];nodes[parent]['children'].add(c);nodes.setdefault(child,{'children':set(),'terminal':False})
        nodes[word]['terminal']=True
        frames.append(frame(f'Insert {word}. Reuse existing prefix nodes.',['Prefix','Outgoing digits','Full word'],[[k or 'root',','.join(sorted(v['children'])),v['terminal']] for k,v in sorted(nodes.items())]))
    count=sum(w.startswith(prefix) for w in words);frames.append(frame(f'The subtree at {prefix} contains {count} distinct complete words.',['Word','Matches prefix'],[[w,w.startswith(prefix)] for w in words]))
    return result(f'Insert distinct words from {p[:3]}. How many begin with {prefix}?',count,'Shared prefix nodes do not themselves imply a complete word.',frames,{'all_words':len(words)})

@register('deep_range','Fenwick tree','Update prefix aggregates and use low bits','dsa.range_query',nums('A1','A2','A3','A4',lo=-5,hi=20)+nums('Left index',lo=1,hi=2)+nums('Right index',lo=3,hi=4),[2,4,6,8,2,4],18)
def fenwick(p):
    values=p[:4];l,r=p[4:];bit=[0]*5;frames=[]
    for i,x in enumerate(values,1):
        j=i;visited=[]
        while j<=4:bit[j]+=x;visited.append(j);j+=j&-j
        frames.append(frame(f'Add A[{i}]={x}; propagate to BIT indices {visited}.',['Index','Tree value','Covered range'],[[k,bit[k],f'{k-(k&-k)+1}..{k}'] for k in range(1,5)]))
    def prefix(i):
        path=[];total=0
        while i:total+=bit[i];path.append(i);i-=i&-i
        return total,path
    a,pa=prefix(r);b,pb=prefix(l-1);frames.append(frame(f'Prefix({r}) − Prefix({l-1}) = {a} − {b} = {a-b}.',['Query','BIT nodes','Sum'],[[r,str(pa),a],[l-1,str(pb),b]]))
    return result(f'1-indexed array {values}; find inclusive sum [{l},{r}].',a-b,'Use prefix(right) minus prefix(left−1).',frames,{'uses_prefix_only':a})

@register('deep_modpow','Modular exponentiation','Square and multiply using exponent bits','dsa.modular',nums('Base',lo=0,hi=20)+nums('Exponent',lo=0,hi=12)+nums('Modulus',lo=2,hi=20),[3,5,7],5)
def modpow(p):
    a,n,m=p;base=a%m;acc=1%m;e=n;frames=[]
    while e:
        before=acc
        if e&1:acc=acc*base%m
        frames.append(frame('An odd exponent includes the current base. Square the base and halve the exponent.',['Exponent','Base','Accumulator before','Accumulator after'],[[e,base,before,acc]]));base=base*base%m;e//=2
    frames.append(frame(f'Exponent exhausted; residue is {acc}.',['Result'],[[acc]]))
    return result(f'Compute {a}^{n} modulo {m}.',acc,'Initialize accumulator to 1 modulo m; process the binary exponent.',frames,{'base_only':a%m})

@register('deep_deque','Monotonic deque','Expire indices and keep decreasing candidates','dsa.monotonic_deque',nums('A0','A1','A2','A3','A4',lo=-9,hi=20)+nums('Window',lo=2,hi=4),[1,5,2,4,3,3],4)
def mono(p):
    a=p[:5];k=p[5];q=deque();out=[];frames=[]
    for i,x in enumerate(a):
        while q and q[0]<=i-k:q.popleft()
        while q and a[q[-1]]<=x:q.pop()
        q.append(i)
        if i>=k-1:out.append(a[q[0]])
        frames.append(frame(f'Process index {i}. Expire old indices, remove dominated tail entries, append {i}.',['Index','Value','Candidate indices','Window maxima so far'],[[i,x,str(list(q)),str(out)]]))
    return result(f'Array {a}, window size {k}. What is the maximum of the last complete window?',out[-1],'The deque front is the largest candidate still within the window.',frames,{'global_max':max(a)})

@register('deep_answer_search','Binary search on the answer','Search a monotone feasibility predicate','dsa.binary_search',nums('Job 1','Job 2','Job 3','Job 4',lo=1,hi=20),[2,7,3,4],9)
def search_answer(p):
    lo=max(p);hi=sum(p);frames=[]
    def groups(limit):
        g=1;load=0
        for v in p:
            if load+v>limit:g+=1;load=0
            load+=v
        return g
    while lo<hi:
        mid=(lo+hi)//2;g=groups(mid);frames.append(frame(f'Capacity {mid} requires {g} contiguous groups. '+('Feasible; search lower.' if g<=2 else 'Infeasible; search higher.'),['Low','High','Capacity','Groups'],[[lo,hi,mid,g]]))
        if g<=2:hi=mid
        else:lo=mid+1
    frames.append(frame(f'Minimum feasible maximum group sum is {lo}.',['Capacity'],[[lo]]))
    return result(f'Split positive jobs {p} into at most two nonempty contiguous groups. Minimize the maximum group sum. What is it?',lo,'Test a candidate capacity by greedily filling each group.',frames,{'largest_job_only':max(p)})

@register('deep_permutations','Permutation backtracking','Choose unused values and undo choices','dsa.backtracking',nums('Number of distinct symbols',lo=2,hi=4)+nums('Length',lo=1,hi=2),[4,2],12)
def permute(p):
    n,k=p;out=[];frames=[]
    def dfs(path):
        if len(path)==k:out.append(tuple(path));return
        for v in range(1,n+1):
            if v not in path:dfs(path+[v])
    dfs([])
    for i,v in enumerate(out,1):frames.append(frame(f'Emit {list(v)}; return and undo the final choice.',['Arrangement','Count so far'],[[str(v),i]]))
    return result(f'How many length-{k} arrangements of {n} distinct symbols exist without repetition?',len(out),'Every recursive level chooses a symbol not already in the path.',frames,{'unordered_only':comb(n,k)})

@register('deep_race','Lost update and locking','Compare interleaved read–modify–write operations','os.synchronization',nums('Initial counter',lo=0,hi=20)+nums('Lock: 0 off, 1 on',lo=0,hi=1)+nums('A increment','B increment',lo=1,hi=5),[0,0,1,1],1)
def race(p):
    init,lock,a,b=p;counter=init;frames=[];ra=counter;rb=None
    def emit(msg):frames.append(frame(msg,['Thread A local','Thread B local','Shared counter'],[[ra,rb if rb is not None else 'Waiting',counter]]))
    emit(f'A reads {ra}.')
    if lock:
        counter=ra+a;emit(f'A writes {counter} and releases its lock.');rb=counter;emit(f'B acquires the lock and reads {rb}.')
    else:
        rb=counter;emit(f'B reads {rb} before A writes.');counter=ra+a;emit(f'A writes {counter}.')
    counter=rb+b;emit(f'B writes {counter}. '+('Both updates retained.' if lock else 'A’s update is overwritten in this schedule.'))
    return result(f'Initial {init}, A adds {a}, B adds {b}. Lock {"enabled: A then B" if lock else "disabled: A reads, B reads, A writes, B writes"}. Final counter?',counter,'Record each thread’s local read separately from the shared counter.',frames,{'assumes_atomic':init+a+b})

@register('deep_isolation','Read committed isolation','Distinguish committed from uncommitted changes','dbms.isolation',nums('Committed balance','Proposed balance',lo=0,hi=100)+nums('Writer commits: 0 no, 1 yes',lo=0,hi=1),[30,80,0],30)
def isolation(p):
    old,new,commit=p;visible=new if commit else old
    frames=[frame('Writer changes its private transaction; reader cannot see an uncommitted value.',['Committed','Uncommitted','Reader'],[[old,new,old]]),frame('Writer '+('commits.' if commit else 'rolls back.')+' A new read-committed statement sees the committed state.',['Committed','Reader'],[[visible,visible]])]
    return result(f'Committed value {old}; writer changes it to {new} and {"commits" if commit else "rolls back"}. What does a later read-committed statement see?',visible,'Track transaction commit status separately from the writer’s tentative value.',frames,{'dirty_read':new})

def model(f,p):return RULES[f](p)
