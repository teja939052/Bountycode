"""Executable bounded educational models. Shared trace protocol; no eval or arbitrary code."""
from random import Random
from copy import deepcopy
from heapq import heappush, heappop
from bisect import bisect_left
from .patterns import check, number, array

# Each family has a distinct learning objective, not just a renamed widget.
META={
 'bubble':('Bubble sort','Move larger values right through adjacent comparisons','dsa.sorting'),
 'selection':('Selection sort','Select the minimum of the unsorted suffix','dsa.sorting'),
 'merge_sort':('Merge sort','Divide and merge sorted runs','dsa.sorting'),
 'quick_sort':('Quick sort','Partition around a pivot','dsa.sorting'),
 'heap':('Min heap','Maintain parent-child ordering','dsa.heap'),
 'linked_reverse':('Linked list reversal','Reverse links without losing the remaining chain','dsa.linked_list'),
 'lower_bound':('Lower bound','Find the first position not smaller than target','dsa.binary_search'),
 'variable_window':('Variable sliding window','Shrink a positive window until it satisfies a bound','dsa.sliding_window'),
 'difference':('Difference array','Encode range updates at their boundaries','dsa.prefix_sum'),
 'recursion':('Recursive sum','Separate suspended calls from returned values','dsa.recursion'),
 'subsets':('Backtracking subsets','Explore include and exclude branches','dsa.backtracking'),
 'lis':('Longest increasing subsequence','Extend compatible earlier subsequences','dsa.dp'),
 'coin_change':('Minimum coin change','Reuse solved smaller amounts','dsa.dp'),
 'intervals':('Interval scheduling','Choose earliest finishing compatible intervals','dsa.greedy'),
 'gcd':('Euclidean algorithm','Preserve the gcd while reducing remainders','dsa.math'),
 'bits':('Bit counting','Clear the lowest set bit','dsa.bit_manipulation'),
 'dfs':('Depth-first search','Explore a branch before returning','dsa.graph'),
 'dijkstra':('Dijkstra shortest paths','Relax edges from the nearest unsettled vertex','dsa.graph'),
 'topological':('Topological ordering','Remove vertices with no remaining prerequisites','dsa.graph'),
 'dsu':('Disjoint sets','Merge components by their roots','dsa.graph'),
 'bst':('Binary search tree','Insert by comparing with the current node','dsa.tree'),
 'loop_state':('Loop and accumulator','Track the changing state of a loop','ct.iteration'),
 'c_copy':('C scalar assignment','Copy a scalar value into separate storage','c.variables'),
 'cpp_reference':('C++ reference','Bind an alias to an existing integer','cpp.references'),
 'python_alias':('Python list aliasing','Distinguish shared list mutation from copying','python.object_references'),
 'java_alias':('Java array references','Distinguish array reference assignment from cloning','java.classes_objects_java'),
}
GRAPH={'dfs','dijkstra','topological','dsu'}
SORT={'bubble','selection','merge_sort','quick_sort'}
LANG={'c_copy','cpp_reference','python_alias','java_alias'}

def trace(f,a,p):
    a=list(a); n=len(a); frames=[]
    def emit(msg,active=(),aux=(),result=None,**kw):
        frames.append(dict(message=msg,active=list(active),window=[],aux=deepcopy(list(aux)),result=deepcopy(result),values=a[:],**deepcopy(kw)))
    emit(META[f][1]+'.')
    if f in SORT:
        comparisons=0
        def compare(i,j):
            nonlocal comparisons
            comparisons+=1;emit(f'Compare {a[i]} and {a[j]}.',[i,j],[f'Comparisons: {comparisons}'])
        def swap(i,j):
            a[i],a[j]=a[j],a[i];emit(f'Exchange indices {i} and {j}.',[i,j],[f'Comparisons: {comparisons}'])
        if f=='bubble':
            for end in range(n-1,0,-1):
                changed=False
                for j in range(end):
                    compare(j,j+1)
                    if a[j]>a[j+1]:swap(j,j+1);changed=True
                if not changed:break
        elif f=='selection':
            for i in range(n-1):
                m=i
                for j in range(i+1,n):
                    compare(m,j)
                    if a[j]<a[m]:m=j
                if m!=i:swap(i,m)
        elif f=='merge_sort':
            def sort(l,r):
                if r-l<2:return
                m=(l+r)//2;emit(f'Split [{l}, {r}) at {m}.',range(l,r));sort(l,m);sort(m,r)
                left,right=a[l:m],a[m:r];i=j=0;out=[]
                while i<len(left) and j<len(right):
                    if left[i]<=right[j]:out.append(left[i]);i+=1
                    else:out.append(right[j]);j+=1
                    emit('Take the smaller front value.',range(l,r),out)
                out+=left[i:]+right[j:];a[l:r]=out;emit('Write the merged sorted run.',range(l,r),out)
            sort(0,n)
        else:
            def sort(l,r):
                if l>=r:return
                pivot=a[r];i=l;emit(f'Partition around pivot {pivot}.',[r])
                for j in range(l,r):
                    compare(j,r)
                    if a[j]<=pivot:swap(i,j);i+=1
                swap(i,r);sort(l,i-1);sort(i+1,r)
            sort(0,n-1)
        emit('All values are sorted.',result=a)
    elif f=='heap':
        h=[]
        for v in a:
            h.append(v);i=len(h)-1;emit(f'Append {v} at the next leaf.',aux=h,tree=h)
            while i and h[(i-1)//2]>h[i]:
                j=(i-1)//2;h[i],h[j]=h[j],h[i];emit('Swap with larger parent.',aux=h,tree=h);i=j
        emit('Every parent is no larger than its children.',aux=h,result=h[0],tree=h)
    elif f=='linked_reverse':
        links=list(range(1,n))+[-1];prev=-1;cur=0
        emit('Start at head index 0.',[0],links,links=links,head=0)
        while cur!=-1:
            nxt=links[cur];links[cur]=prev;emit(f'Save next={nxt}; point node {cur} to {prev}.',[cur],links,links=links,head=cur);prev,cur=cur,nxt
        emit(f'New head is index {prev}.',aux=links,result=prev,links=links,head=prev)
    elif f=='lower_bound':
        check(a==sorted(a),'Use a sorted array');lo,hi=0,n
        while lo<hi:
            m=(lo+hi)//2
            if a[m]<p:lo=m+1;msg=f'{a[m]} < {p}; discard through midpoint.'
            else:hi=m;msg=f'{a[m]} ≥ {p}; keep midpoint as a possible answer.'
            emit(msg,[m],[f'lo={lo}',f'hi={hi}'])
        emit(f'First eligible index is {lo} (length means absent).',result=lo)
    elif f=='variable_window':
        check(all(v>0 for v in a),'This shrinking rule requires positive values');l=total=best=0
        for r,v in enumerate(a):
            total+=v;emit(f'Add {v}.',[r],[f'Sum={total}',f'Left={l}'])
            while total>p:
                total-=a[l];emit(f'Remove {a[l]} to satisfy the limit {p}.',[l],[f'Sum={total}']);l+=1
            best=max(best,r-l+1);emit('Record the longest valid window.',range(l,r+1),[f'Best={best}'])
        emit('Every right boundary processed.',result=best)
    elif f=='difference':
        l,r,delta=p;d=[a[0]]+[a[i]-a[i-1] for i in range(1,n)]+[0];emit('Construct differences between neighbors.',aux=d)
        d[l]+=delta;d[r+1]-=delta;emit(f'Add {delta} at {l}; subtract at {r+1}.',[l,r],d)
        total=0
        for i in range(n):total+=d[i];a[i]=total;emit('Recover value by accumulating differences.',[i],d)
        emit('Range update complete.',result=a)
    elif f=='recursion':
        stack=[]
        def go(i):
            stack.append(i);emit(f'Call sum({i}).',aux=stack,stack=stack)
            v=0 if i==n else a[i]+go(i+1)
            stack.pop();emit(f'Return {v} from sum({i}).',aux=stack,stack=stack);return v
        result=go(0);emit('All calls returned.',result=result)
    elif f=='subsets':
        path=[];count=0
        def go(i):
            nonlocal count
            if i==n:count+=1;emit('A complete subset.',aux=path);return
            path.append(a[i]);emit(f'Include index {i}.',[i],path);go(i+1);path.pop();emit(f'Undo inclusion; exclude index {i}.',[i],path);go(i+1)
        check(n<=6,'Use at most six values');go(0);emit('All index subsets explored.',result=count)
    elif f=='lis':
        dp=[1]*n
        for i in range(n):
            for j in range(i):
                if a[j]<a[i]:dp[i]=max(dp[i],dp[j]+1)
                emit(f'Check whether index {j} can precede {i} in a strictly increasing subsequence.',[j,i],dp)
        emit('Maximum over all ending positions.',aux=dp,result=max(dp))
    elif f=='coin_change':
        check(all(v>0 for v in a),'Coin values must be positive');dp=[0]+[None]*p
        for x in range(1,p+1):
            for c in a:
                if c<=x and dp[x-c] is not None:dp[x]=min(dp[x] if dp[x] is not None else p+1,dp[x-c]+1)
            emit(f'Best number of coins for amount {x}.',aux=[f'{i}:{v if v is not None else "∞"}' for i,v in enumerate(dp[max(0,x-7):x+1],max(0,x-7))])
        emit('Unreachable amount returns -1.',result=dp[p] if dp[p] is not None else -1)
    elif f=='intervals':
        intervals=sorted([(i,i+abs(v)+1) for i,v in enumerate(a)],key=lambda x:x[1]);chosen=[];end=-1
        for l,r in intervals:
            if l>=end:chosen.append((l,r));end=r;msg='Accept compatible earliest finish.'
            else:msg='Reject overlapping interval.'
            emit(f'{msg} [{l},{r}).',aux=[str(x) for x in chosen],intervals=intervals,chosen=chosen)
        emit('Maximum compatible count.',result=len(chosen),intervals=intervals,chosen=chosen)
    elif f=='gcd':
        x,y=abs(a[0]),abs(a[1]);check(x or y,'At least one value must be nonzero')
        while y:rem=x%y;emit(f'{x} mod {y} = {rem}.',aux=[x,y,rem]);x,y=y,rem
        emit('Second operand is zero.',result=x)
    elif f=='bits':
        x=abs(a[0]);count=0
        while x:
            nxt=x&(x-1);count+=1;emit(f'{x:b} AND {x-1:b} = {nxt:b}.',aux=[f'Count={count}',f'Bits={nxt:b}']);x=nxt
        emit('No set bits remain.',result=count)
    elif f in GRAPH:
        # Values encode positive weights on a fixed six-vertex topology. All edges are visible.
        edges=[(0,1),(0,2),(1,3),(2,3),(2,4),(3,5),(4,5)];weights=[abs(a[i%n])+1 for i in range(len(edges))];adj=[[] for _ in range(6)]
        for (u,v),w in zip(edges,weights):adj[u].append((v,w))
        def graph(msg,active=(),aux=(),result=None,**kw):emit(msg,active,aux,result,edges=edges,weights=weights if f=='dijkstra' else [],graph=True,**kw)
        if f=='dfs':
            seen=set();order=[];stack=[]
            def visit(u):
                seen.add(u);order.append(u);stack.append(u);graph(f'Enter vertex {u}.',[u],stack,visited=order)
                for v,_ in adj[u]:
                    if v not in seen:visit(v)
                stack.pop();graph(f'Return from vertex {u}.',[u],stack,visited=order)
            visit(p);graph('Reachable vertices visited.',result=len(order),visited=order)
        elif f=='dijkstra':
            dist=[None]*6;dist[p]=0;heap=[(0,p)];done=[]
            while heap:
                d,u=heappop(heap)
                if d!=dist[u]:continue
                done.append(u);graph(f'Settle vertex {u} at distance {d}.',[u],dist,visited=done)
                for v,w in adj[u]:
                    if dist[v] is None or d+w<dist[v]:dist[v]=d+w;heappush(heap,(d+w,v));graph(f'Relax {u}→{v}: distance {d+w}.',[u,v],dist,visited=done)
            graph('Shortest distances finalized; -1 means unreachable.',aux=dist,result=dist[5] if dist[5] is not None else -1,visited=done)
        elif f=='topological':
            deg=[0]*6
            for u,v in edges:deg[v]+=1
            q=[i for i in range(6) if deg[i]==0];order=[]
            while q:
                u=q.pop(0);order.append(u);graph(f'Remove zero-indegree vertex {u}.',[u],deg,visited=order)
                for v,_ in adj[u]:
                    deg[v]-=1
                    if deg[v]==0:q.append(v)
            graph('All prerequisites respected.',result=order.index(p),visited=order)
        else:
            parent=list(range(6));count=6
            def root(x):
                while parent[x]!=x:x=parent[x]
                return x
            for u,v in edges[:p]:
                x,y=root(u),root(v)
                if x!=y:parent[y]=x;count-=1
                graph(f'Union {u} and {v}; {count} components.',[u,v],parent)
            graph('Component count after requested unions.',aux=parent,result=count)
    elif f=='bst':
        nodes=[];depth=0
        for v in a:
            if not nodes:nodes.append([v,-1,-1]);continue
            i=0;d=0
            while True:
                side=1 if v<nodes[i][0] else 2;d+=1
                if nodes[i][side]==-1:nodes[i][side]=len(nodes);nodes.append([v,-1,-1]);depth=max(depth,d);emit(f'Insert {v} at depth {d}.',aux=[str(x) for x in nodes],nodes=nodes);break
                i=nodes[i][side]
        emit('Duplicates go right. Height counts edges.',result=depth,nodes=nodes)
    elif f=='loop_state':
        total=0
        for i,v in enumerate(a):total+=v;emit(f'Iteration {i}: total += {v}.',[i],[f'i={i}',f'total={total}'])
        emit('Loop terminates.',result=total)
    elif f in LANG:
        x,y=a[:2];alias=f!='c_copy' and p==1
        if f in ('c_copy','cpp_reference'):
            code=['int a = '+str(x)+';',('int& b = a;' if alias else 'int b = a;'),f'b = {y};','read a'];obj=[x];b=x
        elif f=='python_alias':code=[f'a = [{x}]','b = a' if alias else 'b = a.copy()',f'b[0] = {y}','print(a[0])'];obj=[x];b=x
        else:code=[f'int[] a = {{{x}}};','int[] b = a;' if alias else 'int[] b = a.clone();',f'b[0] = {y};','System.out.println(a[0]);'];obj=[x];b=x
        emit('Initialize a.',aux=[f'a={x}'],code=code,line=0,memory=[x],alias=False)
        emit('Bind b to the same storage/object.' if alias else 'Create independent storage/object for b.',aux=[f'a={x}',f'b={b}'],code=code,line=1,memory=[x] if alias else [x,b],alias=alias)
        emit('Write through b.',aux=[f'a={y if alias else x}',f'b={y}'],code=code,line=2,memory=[y] if alias else [x,y],alias=alias)
        emit('Read a after the write.',result=y if alias else x,code=code,line=3,memory=[y] if alias else [x,y],alias=alias)
    else:raise ValueError('Unknown family')
    return frames

def build(f,seed,a,p):
    frames=trace(f,a,p);return dict(family=f,seed=seed,items=a,parameter=p,frames=frames,tick=0,done=False,message=frames[0]['message'])
def initial(f,seed):
    r=Random(seed);a=[r.randint(1,9) for _ in range(5)];p=None
    if f=='lower_bound':a.sort();p=5
    elif f=='variable_window':p=10
    elif f=='difference':p=[1,3,2]
    elif f=='coin_change':p=12
    elif f in GRAPH:p=4 if f=='dsu' else 0
    elif f in LANG:p=0 if f=='c_copy' else 1
    return build(f,seed,a,p)
def transition(s,action,value=None):
    f=s['family'];a=s['items'];p=s['parameter']
    if action=='reset':return initial(f,s['seed'])
    if action=='array':
        a=array(value)
        if f=='difference':p=[min(p[0],len(a)-1),min(p[1],len(a)-1),p[2]]
        return build(f,s['seed'],a,p)
    if action=='parameter':
        if f=='difference':
            check(isinstance(value,list) and len(value)==3,'Enter L,R,delta');p=[number(value[0],0,len(a)-1),number(value[1],value[0],len(a)-1),number(value[2],-30,30)]
        elif f=='lower_bound':p=number(value,-30,30)
        elif f in ('variable_window','coin_change'):p=number(value,1,30)
        elif f in GRAPH:p=number(value,0,7 if f=='dsu' else 5)
        elif f in LANG:p=number(value,0,0 if f=='c_copy' else 1)
        else:raise ValueError('No parameter')
        return build(f,s['seed'],a,p)
    check(action=='step' and not s['done'],'No next operation');s=deepcopy(s);s['tick']+=1;s['done']=s['tick']==len(s['frames'])-1;s['message']=s['frames'][s['tick']]['message'];return s

def public(s):
    f=deepcopy(s['frames'][s['tick']]);return dict(family=s['family'],items=f['values'],input_items=s['items'][:],parameter=s['parameter'],tick=s['tick'],done=s['done'],message=s['message'],frame=f,total_steps=len(s['frames'])-1)

def task(f,seed,level):
    r=Random(seed);n=3+level;a=[r.randint(1,9) for _ in range(n)];p=None;h={}
    if f in SORT:
        a=[r.randint(-9,9) for _ in range(n+1)];k=r.randrange(len(a));answer=sorted(a)[k];prompt=f'After ascending {META[f][0].lower()} of {a}, what value occupies index {k}?';hint='The final order is nondecreasing; keep duplicate values.';h={'keeps_original':a[k],'descending':sorted(a,reverse=True)[k]}
    elif f=='heap':
        answer=min(a);prompt=f'Insert {a} into an initially empty min heap. What is the root value?';hint='A min heap keeps the smallest value at the root.';h={'max_heap':max(a),'first_inserted':a[0]}
    elif f=='linked_reverse':
        k=r.randrange(n);answer=k-1;prompt=f'List has node indices 0 through {n-1} linked in increasing order. After reversing all links, what is node {k} next index? Use -1 for null.';hint='Each original forward link becomes a backward link.';h={'original_next':k+1 if k+1<n else -1,'new_head':n-1}
    elif f=='lower_bound':
        a.sort();p=r.randint(0,10);answer=bisect_left(a,p);prompt=f'In sorted {a}, find the first index with value ≥ {p}. Return length if absent.';hint='Equality is eligible; continue searching left.';h={'strictly_greater':sum(x<=p for x in a),'last_index':len(a)-1}
    elif f=='variable_window':
        p=r.randint(3,18);answer=max([0]+[j-i for i in range(n) for j in range(i+1,n+1) if sum(a[i:j])<=p]);prompt=f'Positive array {a}. Longest contiguous window with sum ≤ {p}: give its length (0 if none).';hint='Expand right, then shrink left while sum exceeds the bound.';h={'strict_limit':max([0]+[j-i for i in range(n) for j in range(i+1,n+1) if sum(a[i:j])<p]),'whole_array':n}
    elif f=='difference':
        l=r.randrange(n);rr=r.randrange(l,n);d=r.randint(1,6);k=r.randrange(n);answer=a[k]+(d if l<=k<=rr else 0);prompt=f'Array {a}. Add {d} to inclusive range [{l},{rr}]. What is value at index {k}?';hint='The update starts at L and stops after R.';h={'exclusive_right':a[k]+(d if l<=k<rr else 0),'updates_everywhere':a[k]+d}
    elif f=='recursion':
        k=r.randrange(n);answer=sum(a[k:]);prompt=f'For a={a}, define S(i)=0 if i=={n}, otherwise a[i]+S(i+1). What is S({k})?';hint='Reach the base case, then add values as calls return.';h={'stops_immediately':a[k],'ignores_start':sum(a)}
    elif f=='subsets':
        answer=2**n;prompt=f'How many subsets of {n} distinct index positions exist, including the empty subset?';hint='Every position has two independent choices.';h={'excludes_empty':answer-1,'linear_choices':2*n}
    elif f=='lis':
        from itertools import combinations
        answer=max(len(c) for k in range(1,n+1) for c in combinations(a,k) if all(x<y for x,y in zip(c,c[1:])));prompt=f'Array {a}. Length of longest strictly increasing subsequence (not necessarily contiguous)?';hint='Keep index order; you may skip values.';h={'allows_equal':max(len(c) for k in range(1,n+1) for c in combinations(a,k) if all(x<=y for x,y in zip(c,c[1:]))),'counts_distinct':len(set(a))}
    elif f=='coin_change':
        p=r.randint(3,15);front={0};answer=-1
        for count in range(1,p+1):
            front={x+c for x in front for c in a if x+c<=p}
            if p in front:answer=count;break
        prompt=f'Unlimited coins of values {a}. Minimum coins to make {p} exactly, or -1 if impossible?';hint='Consider all eligible last coins, not only the largest.';h={'rounds_up':(p+max(a)-1)//max(a),'uses_amount':p}
    elif f=='intervals':
        from itertools import combinations
        iv=[(i,i+v) for i,v in enumerate(a)];answer=max(len(c) for k in range(n+1) for c in combinations(iv,k) if all(x[1]<=y[0] for x,y in zip(c,c[1:])));prompt=f'Half-open intervals {iv}. Maximum number of nonoverlapping intervals?';hint='Pick earliest finishing compatible interval; touching endpoints are allowed.';h={'takes_all':n,'strict_endpoint':max(len(c) for k in range(n+1) for c in combinations(iv,k) if all(x[1]<y[0] for x,y in zip(c,c[1:])))}
    elif f=='gcd':
        from math import gcd
        x,y=r.randint(2,90),r.randint(2,90);answer=gcd(x,y);prompt=f'Compute gcd({x},{y}).';hint='Replace (x,y) with (y,x mod y) until y is zero.';h={'first_remainder':x%y,'minimum':min(x,y)}
    elif f=='bits':
        x=r.randint(1,2**(5+level)-1);answer=x.bit_count();prompt=f'How many set bits are in the unsigned binary representation of {x}?';hint='Repeatedly clear the lowest set bit until zero.';h={'bit_length':x.bit_length(),'zero_bits':x.bit_length()-answer}
    elif f in GRAPH:
        p=r.randrange(6) if f!='dsu' else r.randrange(8);a=[r.randint(1,9) for _ in range(5)];edges=[(0,1),(0,2),(1,3),(2,3),(2,4),(3,5),(4,5)];weights=[a[i%len(a)]+1 for i in range(7)]
        if f=='dfs':prompt=f'Directed edges {edges}. Starting at {p}, how many distinct vertices are reachable including source?';hint='Follow outgoing edges and mark each visited vertex once.';h={'excludes_source':trace(f,a,p)[-1]['result']-1,'all_vertices':6}
        elif f=='dijkstra':prompt=f'Directed weighted edges {[(u,v,w) for (u,v),w in zip(edges,weights)]}. Shortest distance from {p} to 5, or -1 if unreachable?';hint='Compare total path weights, not the number of edges.';h={'direct_weight':next((w for (u,v),w in zip(edges,weights) if u==p and v==5),-1)}
        elif f=='topological':prompt=f'Directed edges {edges}. Kahn algorithm uses FIFO queue, starts with ascending zero-indegree vertices and processes outgoing edges in listed order. Zero-based position of vertex {p}?';hint='Only enqueue a vertex when all incoming edges are removed.';h={'one_based':trace(f,a,p)[-1]['result']+1}
        else:prompt=f'Six isolated vertices 0–5. Union endpoints of first {p} edges in {edges}. How many components remain?';hint='Decrease count only when roots differ.';h={'subtract_every_union':6-p,'counts_vertices':6}
        answer=trace(f,a,p)[-1]['result']
    elif f=='bst':
        answer=trace(f,a,None)[-1]['result'];prompt=f'Insert {a} into empty BST in order; duplicates go right. Height in edges?';hint='Follow left for smaller, right otherwise. Root depth is zero.';h={'counts_nodes':answer+1,'assumes_balanced':n.bit_length()-1}
    elif f=='loop_state':
        answer=sum(a);prompt=f'Accumulator starts at 0. For each value in {a}, add it to accumulator. Final accumulator?';hint='Keep previous total across iterations.';h={'resets_each_iteration':a[-1],'counts_iterations':n}
    elif f in LANG:
        p=0 if f=='c_copy' else r.randrange(2);a[1]=a[0]+r.randint(1,9);end=trace(f,a,p)[-1];answer=end['result'];prompt='Execute: '+ ' '.join(end['code'])+'. What integer is read from a (or a[0]) at the end?';hint='Determine whether b shares storage with a before applying the write.';h={'assumes_copy':a[0],'assumes_alias':a[1]}
    else:raise ValueError('Unknown family')
    # Derive a worked explanation from the actual inputs where possible.
    if f in SORT: explanation=f'Sorted order: {sorted(a)}. Index {k} contains {answer}.'
    elif f=='heap': explanation=f'Each insertion bubbles upward while its parent is larger. The smallest of {a} is {answer}.'
    elif f=='linked_reverse': explanation=f'Original next indices: {list(range(1,n))+[-1]}. Reversed next indices: {list(range(-1,n-1))}. Node {k} points to {answer}.'
    elif f=='lower_bound': explanation=f'Values strictly below {p}: {[v for v in a if v<p]}. There are {answer}; that is the first eligible index.'
    elif f=='variable_window': explanation=f'Valid windows of maximum length: {[a[i:i+answer] for i in range(n-answer+1) if answer and sum(a[i:i+answer])<=p]}. Maximum length is {answer}.'
    elif f=='difference': explanation=f'Index {k} is {"inside" if l<=k<=rr else "outside"} [{l},{rr}]. Start with {a[k]} and add {d if l<=k<=rr else 0}: {answer}.'
    elif f=='recursion': explanation=f'S({n})=0. Unwind from index {n-1} to {k}: '+', '.join(f'S({i})={sum(a[i:])}' for i in range(n-1,k-1,-1))+'.'
    elif f=='subsets': explanation=f'{n} positions each have include/exclude choices: 2^{n} = {answer}. The empty subset is the all-exclude path.'
    elif f=='lis': explanation=f'One optimal subsequence is {next(c for c in combinations(a,answer) if all(x<y for x,y in zip(c,c[1:])))}; it preserves index order and strict increases.'
    elif f=='coin_change': explanation=f'Breadth by coin count reaches {p} first at count {answer}.' if answer!=-1 else f'No sum of coins {a} reaches {p} exactly.'
    elif f=='intervals': explanation=f'Process intervals by increasing finish time: {sorted(iv,key=lambda x:x[1])}. Accept only if start is at least the last finish. Maximum count {answer}.'
    elif f=='gcd':
        steps=[];u,v=x,y
        while v:steps.append(f'{u} mod {v} = {u%v}');u,v=v,u%v
        explanation='; '.join(steps)+f'. Last nonzero divisor: {answer}.'
    elif f=='bits': explanation=f'{x} in binary is {x:b}; count the ones: {answer}.'
    elif f in GRAPH or f=='bst': explanation=' '.join(z['message'] for z in trace(f,a,p)[1:][-8:])+f' Answer: {answer}.'
    elif f=='loop_state': explanation=f'Running totals: {[sum(a[:i]) for i in range(1,n+1)]}. Final total {answer}.'
    elif f in LANG: explanation=' '.join(z['message'] for z in trace(f,a,p)[1:])+f' a reads {answer}.'
    else: explanation=f'{hint} For these inputs the result is {answer}.' 
    return dict(id=f'{f}-{seed}-{level}',family=f,level=level,prompt=prompt,answer=answer,hint=hint,explanation=explanation,hypotheses={k:v for k,v in h.items() if v!=answer},unit='integer')
