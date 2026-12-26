// Source-bound authored DSA reasoning models for existing parametric families.
// These are teaching simulations, not captured program executions.
export const DSA_FAMILIES=Object.freeze([
 "binary-interval","stack-pop","palindrome-mismatch","fifo-dequeue","recursive-product","tree-inorder","bfs-distance","greedy-intervals","queen-diagonal-conflict","heap-second-minimum","linked-list-reverse-prefix","array-product-except-self","array-missing-number","string-anagram-deletions","string-longest-run","list-cycle-entry-distance","tree-level-width","bst-range-count","trie-prefix-count","heap-top-k-sum","graph-component-count","graph-topological-indegree","greedy-min-platforms","backtracking-subset-target","bit-hamming-distance"
]);
export function modelDSA(family,{data,n,a,push,cost}){
 const fmt=x=>x.join(", ")||"empty";
 const sum=x=>x.reduce((p,v)=>p+v,0);
 const mult=x=>x.reduce((p,v)=>p*v,1);
 let answer,edge;
 switch(family){
 case "binary-interval":{
  let lo=n("lo"),hi=n("hi"),mid=Math.floor((lo+hi)/2),v=n("mid value"),t=n("target");
  push("Compare the middle value with the target.",{lo,hi,mid,value:v,target:t});
  if(v===t)throw Error("This family requires a nonmatching midpoint");
  if(v<t)lo=mid+1;else hi=mid-1;
  answer=lo+".."+hi;push("Discard the half that cannot contain the target.",{lo,hi,interval:answer});
  cost("O(1) per comparison; O(log n) full search","O(1)","Inclusive bounds and sorted input.");edge="If the middle value equals the target, stop instead of discarding either half.";break;
 }
 case "stack-pop":{
  const s=[];for(const k of ["Bottom","Middle","Top"]){s.push(n(k));push("Push onto the top.",{value:n(k),stack:fmt(s)});}
  answer=s.pop();push("POP removes and returns the most recently pushed value.",{returned:answer,stack:fmt(s)});
  cost("O(1) per pop","O(n)","Stack with n stored elements.");edge="An empty stack cannot return a valid top element; check before popping.";break;
 }
 case "palindrome-mismatch":{
  const s=data.String;let l=0,r=s.length-1,ok=true;
  while(l<r){ok=s[l]===s[r];push(ok?"Matching ends; move inward.":"Different ends; stop.",{left:l,right:r,"left char":s[l],"right char":s[r],match:ok});if(!ok)break;l++;r--;}
  answer=ok?"Palindrome":"Not a palindrome";push("Return the comparison result.",{result:answer});
  cost("O(n)","O(1)","Case-sensitive characters in the supplied ASCII strings.");edge="A single character or empty string is a palindrome; case is not normalized.";break;
 }
 case "fifo-dequeue":{
  const queue=[];for(const v of a("Front to rear")){queue.push(v);push("Enqueue at the rear.",{value:v,queue:fmt(queue)});}
  for(let i=1;i<=2;i++){answer=queue.shift();push("Remove the oldest remaining item.",{operation:i,returned:answer,queue:fmt(queue)});}
  cost("O(1) per dequeue","O(n)","Queue with a head pointer or circular buffer, not array shift.");edge="Do not dequeue an empty queue; FIFO differs from a stack.";break;
 }
 case "recursive-product":{
  let k=n("n"),v=n("Base");
  for(let i=k;i>0;i--)push("Defer multiplication until the smaller call returns.",{call:"f("+i+")",pending:i,child:"f("+(i-1)+")"});
  push("The base case returns its specified value.",{call:"f(0)",returned:v});
  for(let i=1;i<=k;i++){const prior=v;v*=i;push("Unwind one recursive call.",{call:"f("+i+")",previous:prior,multiplier:i,returned:v});}
  answer=v;cost("O(n)","O(n)","Recursive call stack; arithmetic treated as constant time.");edge="At n=0 return the given base, which need not equal 1.";break;
 }
 case "tree-inorder":{
  const out=[];for(const label of ["Left","Root","Right"]){out.push(n(label));push("Visit "+label.toLowerCase()+" in left-root-right order.",{node:n(label),order:fmt(out)});}
  answer=fmt(out);cost("O(n)","O(h)","Recursive traversal, excluding output; h is tree height.");edge="An absent child contributes no visit; inorder is sorted only for a valid BST.";break;
 }
 case "bfs-distance":{
  const last=n("Chain length"),shortcut=Number(data.Shortcut.split("—")[1]),adj=Array.from({length:last+1},()=>[]);
  function link(x,y){adj[x].push(y);adj[y].push(x);}
  for(let i=0;i<last;i++)link(i,i+1);link(0,shortcut);
  const d=Array(last+1).fill(-1),q=[0];d[0]=0;
  for(let head=0;head<q.length;head++){const v=q[head],added=[];for(const w of adj[v])if(d[w]===-1){d[w]=d[v]+1;q.push(w);added.push(w);}
   push("Expand the next FIFO vertex and discover unvisited neighbors.",{vertex:v,distance:d[v],discovered:fmt(added),queue:fmt(q.slice(head+1)),targetDistance:d[last]===-1?"unknown":d[last]});
   if(v===last)break;
  }
  answer=d[last];cost("O(V+E)","O(V)","Adjacency lists, unweighted graph, queue with head index.");edge="If the target is unreachable its distance remains unset; weighted shortest paths need another algorithm.";break;
 }
 case "greedy-intervals":{
  const intervals=data.Intervals.split(", ").map(s=>s.split("–").map(Number)).sort((x,y)=>x[1]-y[1]||x[0]-y[0]);let end=-Infinity;const selected=[];
  for(const [s,e] of intervals){const keep=s>=end;if(keep){selected.push("["+s+","+e+")");end=e;}push(keep?"Accept the earliest finishing compatible interval.":"Reject overlap with the last accepted interval.",{candidate:"["+s+","+e+")",selected:fmt(selected),count:selected.length});}
  answer=selected.length;cost("O(n log n)","O(n)","Sorting dominates; displayed selected list uses linear space.");edge="Touching endpoints are compatible for half-open intervals; weighted scheduling is a different problem.";break;
 }
 case "queen-diagonal-conflict":{
  const [r1,c1]=a("Queen A"),[r2,c2]=a("Queen B"),dr=Math.abs(r1-r2),dc=Math.abs(c1-c2);
  push("Compare absolute row and column distances.",{rowDistance:dr,columnDistance:dc});answer=dr===dc?"Diagonal conflict":"No conflict";
  push("Equal nonzero distances mean a shared diagonal.",{result:answer});cost("O(1)","O(1)","Two queens in distinct rows and columns.");edge="In a general queens check, equal row or equal column also conflicts.";break;
 }
 case "heap-second-minimum":
 case "heap-top-k-sum":{
  const min=family==="heap-second-minimum",values=a(min?"Inserted":"Values"),k=min?2:n("Extractions"),heap=[],better=(x,y)=>min?x<y:x>y;
  for(const v of values){heap.push(v);let j=heap.length-1;while(j>0){const p=Math.floor((j-1)/2);if(!better(heap[j],heap[p]))break;[heap[j],heap[p]]=[heap[p],heap[j]];j=p;}push("Insert and sift upward to restore heap order.",{inserted:v,heap:fmt(heap)});}
  const removed=[];for(let i=0;i<k;i++){const top=heap[0],last=heap.pop();if(heap.length){heap[0]=last;let p=0;while(2*p+1<heap.length){let c=2*p+1;if(c+1<heap.length&&better(heap[c+1],heap[c]))c++;if(!better(heap[c],heap[p]))break;[heap[p],heap[c]]=[heap[c],heap[p]];p=c;}}removed.push(top);push("Extract the root and restore heap order by sifting down.",{removed:top,heap:fmt(heap),extracted:fmt(removed),sum:sum(removed)});}
  answer=min?removed[1]:sum(removed);cost("O(n log n + k log n)","O(n)","Repeated insertion build; bottom-up heapify can reduce build to O(n).");edge="Duplicates remain separate heap entries; require enough items for the requested extractions.";break;
 }
 case "linked-list-reverse-prefix":{
  const values=a("List"),k=n("Prefix length"),next=values.map((_,i)=>i+1<values.length?i+1:-1);let prev=-1,cur=0;
  const links=()=>next.map((v,i)=>i+"→"+(v===-1?"null":v)).join(", ");
  for(let i=0;i<k;i++){const saved=next[cur];next[cur]=prev;prev=cur;cur=saved;push("Save next before reversing the current node's link.",{previous:prev,current:cur,savedNext:saved,links:links()});}
  next[0]=cur;const out=[];for(let p=prev;p!==-1;p=next[p])out.push(values[p]);answer=fmt(out);
  push("Reconnect the original head to the untouched suffix.",{newHead:prev,links:links(),order:answer});
  cost("O(k)","O(1)","In-place reversal of k nodes; output traversal and snapshots excluded.");edge="For k=1 the list stays unchanged; k equal to list length reconnects to null.";break;
 }
 case "array-product-except-self":{
  const arr=a("Array"),j=n("Index");let product=1;
  for(let i=0;i<arr.length;i++){if(i!==j)product*=arr[i];push(i===j?"Skip the requested index.":"Multiply the current included value.",{index:i,value:arr[i],included:i!==j,product});}
  answer=product;cost("O(n)","O(1)","Single requested index; no division. All-index version uses prefix/suffix products.");edge="Zeros are valid; division by the excluded value can be invalid.";break;
 }
 case "array-missing-number":{
  const arr=a("Array"),max=n("Maximum");let total=0;
  for(let i=0;i<arr.length;i++){total+=arr[i];push("Accumulate the supplied distinct integers.",{index:i,value:arr[i],sum:total});}
  const expected=max*(max+1)/2;answer=expected-total;push("Subtract the actual sum from the complete range sum.",{expected,actual:total,missing:answer});
  cost("O(n)","O(1)","Exactly one missing value, no duplicates, arithmetic without overflow.");edge="Zero and the maximum can both be missing; duplicates invalidate the sum method.";break;
 }
 case "string-anagram-deletions":{
  const counts=new Map();for(const [s,d] of [[data.A,1],[data.B,-1]])for(const ch of s)counts.set(ch,(counts.get(ch)??0)+d);
  let count=0;for(const [ch,diff] of [...counts].sort()){count+=Math.abs(diff);push("Delete the excess occurrences from whichever string has more.",{character:ch,difference:diff,deletions:Math.abs(diff),total:count});}
  answer=count;cost("O(n+m) expected","O(u)","Count characters with a hash map; u distinct symbols.");edge="Identical frequency maps need zero deletions, regardless of order.";break;
 }
 case "string-longest-run":{
  const s=data.String;let prior="",run=0,best=0;
  for(let i=0;i<s.length;i++){run=s[i]===prior?run+1:1;prior=s[i];best=Math.max(best,run);push("Extend the run only if the previous character matches.",{index:i,character:s[i],run,best});}
  answer=best;cost("O(n)","O(1)","Single scan.");edge="An empty string has maximum run length zero; separated equal characters do not join.";break;
 }
 case "list-cycle-entry-distance":{
  const count=n("Nodes"),entry=n("Last link"),next=i=>i===count-1?entry:i+1,seen=new Map();let p=0,steps=0;
  while(!seen.has(p)){seen.set(p,steps);push("Record the first step at this node, then follow its link.",{node:p,step:steps,next:next(p)});p=next(p);steps++;}
  answer=seen.get(p);push("The first repeated node is the cycle entry; read its original step.",{entry:p,firstStep:answer,repeatedAt:steps});cost("O(n)","O(n)","Visited-node map; Floyd's method can use constant extra space.");edge="If the cycle starts at the head, distance is zero; without a cycle, stop at null.";break;
 }
 case "tree-level-width":{
  const size=n("Nodes"),depth=n("Depth"),lo=2**depth,hi=2**(depth+1)-1;let count=0;
  for(let i=1;i<=size;i++){const inLevel=i>=lo&&i<=hi;count+=Number(inLevel);push("Check whether the heap-order index lies in the level's interval.",{index:i,levelStart:lo,levelEnd:hi,atDepth:inLevel,count});}
  answer=count;cost("O(n) shown; O(1) formula","O(1)","Complete binary tree with 1-based heap indexing.");edge="The final level may be partial; if its first index exceeds n its width is zero.";break;
 }
 case "bst-range-count":{
  const values=a("Keys"),lo=n("Low"),hi=n("High");let root=null;
  function insert(p,v){if(!p)return {v,l:null,r:null};if(v<p.v)p.l=insert(p.l,v);else p.r=insert(p.r,v);return p;}
  for(const v of values)root=insert(root,v);
  let count=0;function visit(p){if(!p)return;const keep=p.v>=lo&&p.v<=hi;count+=Number(keep);push("Test this node; use BST ordering to skip irrelevant branches.",{node:p.v,inside:keep,left:p.v>lo?"visit":"prune",right:p.v<hi?"visit":"prune",count});if(p.v>lo)visit(p.l);if(p.v<hi)visit(p.r);}
  visit(root);answer=count;cost("O(n) worst case traversal","O(h)","Existing BST of distinct keys; build cost excluded.");edge="Both range endpoints are included; a skewed tree can have linear height.";break;
 }
 case "trie-prefix-count":{
  const words=[...new Set(data.Words.split(", "))],prefix=data.Prefix,root={children:new Map(),terminal:false};
  for(const w of words){let p=root;for(const ch of w){if(!p.children.has(ch))p.children.set(ch,{children:new Map(),terminal:false});p=p.children.get(ch);}p.terminal=true;push("Insert one distinct word, marking its final node.",{word:w});}
  let p=root,path="";for(const ch of prefix){p=p?.children.get(ch);path+=ch;push("Follow the requested prefix edge.",{prefix:path,exists:!!p});}
  let count=0;function visit(node,w){if(!node)return;if(node.terminal){count++;push("Count a distinct terminal word under the prefix.",{word:w,count});}for(const [ch,c] of node.children)visit(c,w+ch);}
  visit(p,prefix);answer=count;cost("O(L + S) query","O(h) query stack","Prefix length L and nodes S in matching subtree; trie storage/build excluded.");edge="Inserting a duplicate word does not add a terminal; a missing prefix gives zero.";break;
 }
 case "graph-component-count":{
  const size=n("Vertices"),edges=data.Edges.split(", ").map(x=>x.split("-").map(Number)),adj=Array.from({length:size},()=>[]);
  for(const [x,y] of edges){adj[x].push(y);adj[y].push(x);}
  const seen=new Set();let count=0;for(let start=0;start<size;start++){if(seen.has(start))continue;count++;const q=[start];seen.add(start);for(let i=0;i<q.length;i++){const v=q[i];for(const w of adj[v])if(!seen.has(w)){seen.add(w);q.push(w);}push("Explore a vertex in the current connected component.",{component:count,vertex:v,discovered:fmt(q)});}}
  answer=count;cost("O(V+E)","O(V)","Adjacency lists and visited set, excluding stored graph.");edge="Each isolated vertex counts as a component; directed graphs need a defined connectivity notion.";break;
 }
 case "graph-topological-indegree":{
  const size=n("Vertices"),dest=n("Destination"),indegree=Array(size).fill(0);
  for(let v=0;v<size;v++){if(v===dest)continue;indegree[dest]++;push("Add one incoming edge to the destination.",{source:v,destination:dest,destinationIndegree:indegree[dest]});}
  const zeros=indegree.map((d,i)=>d===0?i:-1).filter(i=>i!==-1);answer=zeros.length;
  push("Collect vertices with no incoming edges before any removals.",{vertices:fmt(zeros),count:answer});cost("O(V+E)","O(V)","Initialize indegrees then scan; this is only the initial Kahn queue.");edge="An isolated vertex has indegree zero; a directed cycle can leave no initial zero-indegree vertex.";break;
 }
 case "greedy-min-platforms":{
  const arrivals=a("Arrivals"),departures=a("Departures"),events=arrivals.map(t=>[t,1]).concat(departures.map(t=>[t,-1])).sort((x,y)=>x[0]-y[0]||x[1]-y[1]);
  let active=0,best=0;for(const [time,delta] of events){active+=delta;best=Math.max(best,active);push(delta===1?"Arrival needs a platform.":"Departure frees a platform before any simultaneous arrival.",{time,event:delta===1?"arrive":"depart",active,best});}
  answer=best;cost("O(n log n)","O(n)","Sort events; positive-length half-open intervals.");edge="A departure at the same instant as an arrival frees a platform first for half-open occupancy.";break;
 }
 case "backtracking-subset-target":{
  const values=a("Values"),target=n("Target");let count=0;
  function visit(i,total,chosen){if(i===values.length){const match=total===target;count+=Number(match);push("At a leaf, test this subset of positions.",{positions:fmt(chosen),sum:total,match,count});return;}visit(i+1,total,chosen);visit(i+1,total+values[i],[...chosen,i]);}
  visit(0,0,[]);answer=count;cost("O(2^n)","O(n)","Include/exclude recursion with mutable path in an implementation; display copies are excluded.");edge="Equal values at different indices are distinct choices; an empty subset matches target zero.";break;
 }
 case "bit-hamming-distance":{
  const x=n("A"),y=n("B");let count=0;
  for(let i=0;i<8;i++){const a=(x>>i)&1,b=(y>>i)&1;count+=Number(a!==b);push("Compare the same bit position in both integers.",{bit:i,A:a,B:b,different:a!==b,count});}
  answer=count;cost("O(w)","O(1)","Fixed eight-bit width w; XOR followed by popcount is equivalent.");edge="Equal integers have distance zero; leading zero bits still belong to the specified width.";break;
 }
 default:throw Error("Unhandled DSA family "+family);
 }
 push("Edge case to remember: "+edge,{answer});
 return answer;
}
