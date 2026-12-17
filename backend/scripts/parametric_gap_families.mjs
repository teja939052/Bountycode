// Original deterministic practice families. Each make() returns the existing
// model adapter tuple: prompt, answer, reference check, hint, explanation,
// neutral cells, solved cells, distractors. Numeric variants share one family.
export function registerGapFamilies(add){
 const sum=a=>a.reduce((x,y)=>x+y,0);
 const seq=(n,f)=>Array.from({length:n},(_,i)=>f(i));
 const fmt=a=>a.join(", ");
 const gcd=(a,b)=>b?gcd(b,a%b):a;
 const arr=(i)=>[i+2,-(i%4+1),3+i%6,0,2-i%5,5+i%3];
 const prefixes=a=>{let s=0;return a.map(x=>s+=x);};
 add("array-equilibrium-count","dsa.arrays","array",i=>{
  const x=i+1,a=[x,2,3,2,x],p=prefixes(a),total=sum(a),ans=a.reduce((s,v,j)=>s+Number(p[j]-v===total-p[j]),0),check=a.filter((_,j)=>sum(a.slice(0,j))===sum(a.slice(j+1))).length;
  return ["How many equilibrium indices in ["+fmt(a)+"] have equal sums strictly to their left and right?",ans,check,"Compare prefix and suffix excluding the current element.","The center of this symmetric array balances the two sides; test each position.",{Array:fmt(a)},{Count:ans},[0,a.length]];
 });
 add("array-maximum-later-difference","dsa.arrays","array",i=>{
  const a=[i+10,i+2,i+8,i+1,i+5],pairs=[];let min=a[0],ans=-Infinity;
  for(let j=1;j<a.length;j++){ans=Math.max(ans,a[j]-min);min=Math.min(min,a[j]);}
  for(let j=1;j<a.length;j++)for(let k=0;k<j;k++)pairs.push(a[j]-a[k]);
  return ["For ["+fmt(a)+"], maximize a[j]-a[k] over k<j. What is the maximum?",ans,Math.max(...pairs),"Keep the minimum among strictly earlier values.","At each later index, subtract the smallest previous value.",{Array:fmt(a)},{Maximum:ans},[Math.max(...a)-Math.min(...a),min]];
 });
 add("array-range-update-point","dsa.arrays","array",i=>{
  const a=seq(6,j=>i+j),updates=[[0,3,2+i%3],[2,5,4]],index=i%6,b=[...a];for(const [l,r,d] of updates)for(let j=l;j<=r;j++)b[j]+=d;
  const ans=a[index]+sum(updates.filter(([l,r])=>l<=index&&index<=r).map(x=>x[2]));
  return ["Array ["+fmt(a)+"]. Add "+updates[0][2]+" to inclusive indices 0..3, then add 4 to 2..5. Value at index "+index+"?",ans,b[index],"Only updates covering the requested index affect it.","Overlapping range additions accumulate.",{Array:fmt(a),Updates:updates.map(x=>x.join(":")).join("; "),Index:index},{Updated:fmt(b),Value:ans},[a[index],sum(b)]];
 });
 add("array-count-strict-peaks","dsa.arrays","array",i=>{
  const a=[i,i+3,i+1,i+4,i+4,i+2,i+5],ans=a.filter((v,j)=>j>0&&j<a.length-1&&v>a[j-1]&&v>a[j+1]).length;let check=0;
  for(let j=1;j<a.length-1;j++)if(a[j]-a[j-1]>0&&a[j+1]-a[j]<0)check++;
  return ["Count interior indices in ["+fmt(a)+"] strictly greater than both immediate neighbors.",ans,check,"Check both adjacent comparisons.","Equal neighbors and endpoints do not qualify.",{Array:fmt(a)},{Peaks:ans},[0,3]];
 });
 add("array-majority-frequency","dsa.hashing","array",i=>{
  const x=i+1,y=i+2,a=[x,y,x,i+3,x,y,x],freq=new Map();for(const v of a)freq.set(v,(freq.get(v)??0)+1);
  const ans=[...freq].find(([,c])=>c>a.length/2)[0],check=[...a].sort((a,b)=>a-b)[Math.floor(a.length/2)];
  return ["In ["+fmt(a)+"], which value occurs strictly more than half the time?",ans,check,"A majority occurs at least four times in seven positions.","Count frequencies; the sorted middle value must be the majority if one exists.",{Array:fmt(a)},{Majority:ans,Frequency:freq.get(ans)},[y,i+3]];
 });
 add("array-longest-ones-flip-one","dsa.sliding_window","array",i=>{
  const a=seq(i+5,j=>Number(j%5!==1&&j%5!==4));let l=0,z=0,ans=0;
  for(let r=0;r<a.length;r++){z+=Number(a[r]===0);while(z>1)z-=Number(a[l++]===0);ans=Math.max(ans,r-l+1);}
  let check=0;for(let x=0;x<a.length;x++)for(let y=x;y<a.length;y++)if(a.slice(x,y+1).filter(v=>v===0).length<=1)check=Math.max(check,y-x+1);
  return ["Binary array ["+fmt(a)+"]. Flip at most one zero to one. Longest contiguous run of ones?",ans,check,"Keep a window containing at most one zero.","Expand right and shrink left until the zero budget is restored.",{Array:fmt(a)},{Longest:ans},[a.length,0]];
 });
 add("array-minimum-swaps-group-ones","dsa.sliding_window","array",i=>{
  const a=seq(i+6,j=>Number(j%3===0||j%5===1)),k=sum(a);let cur=sum(a.slice(0,k)),best=cur;
  for(let j=k;j<a.length;j++){cur+=a[j]-a[j-k];best=Math.max(best,cur);}
  const ans=k-best,check=Math.min(...seq(a.length-k+1,j=>a.slice(j,j+k).filter(x=>x===0).length));
  return ["For binary array ["+fmt(a)+"], minimum swaps of any two positions to group all ones contiguously (not circular)?",ans,check,"A final block must have length equal to the number of ones.","Choose the length-k window with the fewest zeros; swap those zeros with outside ones.",{Array:fmt(a),Ones:k},{MinimumSwaps:ans},[k,a.length-k]];
 });
 add("array-maximum-circular-sum","dsa.arrays","array",i=>{
  const a=[i+4,-3,2,-4,i+2];let maxEnd=a[0],maxAll=a[0],minEnd=a[0],minAll=a[0];
  for(const v of a.slice(1)){maxEnd=Math.max(v,maxEnd+v);maxAll=Math.max(maxAll,maxEnd);minEnd=Math.min(v,minEnd+v);minAll=Math.min(minAll,minEnd);}
  const ans=maxAll<0?maxAll:Math.max(maxAll,sum(a)-minAll);let check=-Infinity;
  for(let j=0;j<a.length;j++){let t=0;for(let k=0;k<a.length;k++){t+=a[(j+k)%a.length];check=Math.max(check,t);}}
  return ["Maximum nonempty circular contiguous subarray sum in ["+fmt(a)+"], using each index at most once?",ans,check,"Compare ordinary maximum and total minus minimum subarray.","A wrapped segment excludes one middle contiguous segment.",{Array:fmt(a)},{Maximum:ans},[maxAll,sum(a)]];
 });
 add("string-subsequence-match-count","dsa.strings","relation",i=>{
  const s="ab".repeat(i+2)+"c",t="abc";let j=0;for(const ch of s)if(ch===t[j])j++;
  let pos=-1,check=0;for(const c of t){pos=s.indexOf(c,pos+1);if(pos<0)break;check++;}
  return ["Scan '"+s+"' left to right greedily for the prefix of pattern '"+t+"' as a subsequence. How many pattern characters can be matched?",j,check,"Advance the pattern pointer only when its current character matches.","Subsequence matching preserves order but permits gaps.",{Text:s,Pattern:t},{Matched:j},[s.length,0]];
 });
 add("string-common-prefix-length","dsa.strings","relation",i=>{
  const p="a".repeat(i+1),words=[p+"bc",p+"bd",p+"ce"];let ans=0;while(words.every(w=>w[ans]===words[0][ans])&&ans<words[0].length)ans++;
  let check=words[0].length;while(!words.every(w=>w.startsWith(words[0].slice(0,check))))check--;
  return ["Longest common prefix length of ['"+words.join("', '")+"']?",ans,check,"Stop at the first differing character across any word.","All strings must contain the entire common prefix.",{Words:words.join(", ")},{Prefix:words[0].slice(0,ans),Length:ans},[0,words[0].length]];
 });
 add("string-overlapping-occurrences","dsa.strings","relation",i=>{
  const s="a".repeat(i+3),t="aa";let ans=0;for(let j=0;j<=s.length-t.length;j++)ans+=Number(s.slice(j,j+t.length)===t);
  let check=0,pos=-1;while((pos=s.indexOf(t,pos+1))!==-1)check++;
  return ["How many occurrences of '"+t+"' in '"+s+"' when overlapping matches count separately?",ans,check,"Move the next starting position by one, not pattern length.","Each adjacent pair of a characters starts an occurrence.",{Text:s,Pattern:t},{Count:ans},[Math.floor(s.length/2),s.length]];
 });
 add("string-first-unique-index","dsa.strings","array",i=>{
  const s="ab".repeat(i+1)+"c"+"a".repeat(i%3+1),freq=new Map();for(const c of s)freq.set(c,(freq.get(c)??0)+1);
  const ans=[...s].findIndex(c=>freq.get(c)===1),check=[...s].findIndex(c=>s.indexOf(c)===s.lastIndexOf(c));
  return ["Zero-based index of the first character occurring exactly once in '"+s+"'?",ans,check,"Count globally, then scan in original order.","A first unique character is not merely the first occurrence.",{String:s},{Index:ans},[0,s.length-1]];
 });
 add("list-remove-nth-from-end","dsa.linked_list","relation",i=>{
  const a=seq(6,j=>10*i+j+1),n=i%6+1,ans=a[a.length-n],fast=a.length-1;let k=1;while(k<n){fast--;k++;}
  return ["Singly linked list "+a.join(" → ")+". Remove the "+n+"th node from the end (1-based). Which value is removed?",ans,a[fast],"Count the tail as position one.","The zero-based position from the front is length minus n.",{List:fmt(a),N:n},{Removed:ans},[a[0],a.at(-1)]];
 });
 add("list-middle-second-even","dsa.linked_list","relation",i=>{
  const a=seq(2*(i%5+1),j=>10*i+j+1);let slow=0,fast=0;while(fast<a.length){slow++;fast+=2;}const ans=a[slow];
  return ["Singly linked list "+a.join(" → ")+". With two middle nodes, choose the second. What value is the middle?",ans,a[Math.floor(a.length/2)],"Move slow one link per two fast links.","For even length the second middle is at zero-based index n/2.",{List:fmt(a)},{Middle:ans},[a[0],a[Math.max(0,slow-1)]]];
 });
 add("tree-leaf-count-heap-index","dsa.trees","relation",i=>{
  const n=i+3,ans=n-Math.floor(n/2),check=seq(n,j=>j+1).filter(j=>2*j>n).length;
  return ["Complete binary tree with "+n+" nodes, numbered in heap order starting at 1. How many leaves?",ans,check,"A node is a leaf when its left-child index is outside the tree.","Indices floor(n/2)+1 through n have no children.",{Nodes:n},{Leaves:ans},[n,Math.floor(n/2)]];
 });
 add("tree-root-to-leaf-sum","dsa.trees","relation",i=>{
  const root=i+1,l=i+4,r=i+2,ll=3,lr=1,rr=6;const paths=[root+l+ll,root+l+lr,root+r+rr];
  const tree={v:root,l:{v:l,l:{v:ll},r:{v:lr}},r:{v:r,r:{v:rr}}};function max(p){return p.v+Math.max(p.l?max(p.l):-Infinity,p.r?max(p.r):-Infinity,(!p.l&&!p.r)?0:-Infinity);}
  return ["Tree root "+root+"; left "+l+" has leaves "+ll+" and "+lr+"; right "+r+" has only right leaf "+rr+". Maximum root-to-leaf sum?",max(tree),Math.max(...paths),"A path must end at a leaf.","Add the current node to the larger valid child path.",{Root:root,Left:l,Right:r,Leaves:fmt([ll,lr,rr])},{PathSums:fmt(paths),Maximum:max(tree)},[root+l,root+r]];
 });
 add("bst-search-comparisons","dsa.bst","relation",i=>{
  const base=i*10,keys=[4,2,6,1,3,5,7].map(x=>x+base),target=keys[3+i%4];let root=null;
  function insert(p,v){if(!p)return {v};if(v<p.v)p.l=insert(p.l,v);else p.r=insert(p.r,v);return p;}for(const v of keys)root=insert(root,v);
  let p=root,count=0;while(p){count++;if(p.v===target)break;p=target<p.v?p.l:p.r;}
  const check=3;
  return ["Insert keys ["+fmt(keys)+"] in order into an initially empty ordinary BST. Search for "+target+". How many visited nodes including the match?",count,check,"Compare at each node and choose the appropriate child.","The given insertion order creates three levels; the target is a leaf.",{Keys:fmt(keys),Target:target},{Comparisons:count},[1,2]];
 });
 add("graph-degree-sum","dsa.graph","relation",i=>{
  const n=i+4,edges=seq(n-1,j=>[j,j+1]);edges.push([0,n-1]);const deg=seq(n,()=>0);for(const [u,v] of edges){deg[u]++;deg[v]++;}
  return ["Undirected simple cycle graph on "+n+" vertices (one edge between consecutive vertices plus last to first). Sum of all vertex degrees?",sum(deg),2*edges.length,"Every undirected edge contributes twice.","Each vertex has degree two in this cycle.",{Vertices:n,Edges:edges.length},{DegreeSum:sum(deg)},[n,n-1]];
 });
 add("graph-bfs-level-count-star","dsa.bfs","relation",i=>{
  const n=i+3,adj=seq(n,j=>j===0?seq(n-1,k=>k+1):[0]),q=[0],d=seq(n,()=>-1);d[0]=0;
  for(let j=0;j<q.length;j++)for(const w of adj[q[j]])if(d[w]===-1){d[w]=d[q[j]]+1;q.push(w);}
  const ans=d.filter(x=>x===1).length;
  return ["Undirected star graph with "+n+" vertices, center 0 connected to all others, no other edges. BFS from 0: how many vertices at distance 1?",ans,n-1,"The first BFS layer contains the center's neighbors.","Mark the center as distance zero and every leaf as distance one.",{Vertices:n,Center:0},{LayerOne:ans},[n,1]];
 });
 add("graph-grid-manhattan-distance","dsa.graph","relation",i=>{
  const r=2+i%4,c=i+3,dr=r-1,dc=c-1;let d=seq(r,()=>seq(c,()=>-1)),q=[[0,0]];d[0][0]=0;
  for(let j=0;j<q.length;j++){const [x,y]=q[j];for(const [dx,dy] of [[1,0],[0,1],[-1,0],[0,-1]]){const u=x+dx,v=y+dy;if(u>=0&&u<r&&v>=0&&v<c&&d[u][v]<0){d[u][v]=d[x][y]+1;q.push([u,v]);}}}
  return ["Empty "+r+" by "+c+" grid, four-direction unit moves. Minimum moves from top-left to bottom-right?",dr+dc,d[dr][dc],"Every row and column displacement requires at least that many moves.","A monotone path attains the Manhattan distance without obstacles.",{Rows:r,Columns:c},{Distance:dr+dc},[r*c,r+c]];
 });
 add("graph-dag-path-count-diamond","dsa.graph","relation",i=>{
  const n=i+3,edges=seq(n-2,j=>[0,j+1]).concat(seq(n-2,j=>[j+1,n-1])),dp=seq(n,()=>0);dp[0]=1;
  for(let v=0;v<n;v++)for(const [a,b] of edges)if(a===v)dp[b]+=dp[v];
  return ["DAG on "+n+" vertices: 0 connects to every intermediate vertex 1.."+(n-2)+", and each intermediate connects only to "+(n-1)+". Number of directed paths from 0 to "+(n-1)+"?",dp[n-1],n-2,"Every path chooses exactly one intermediate vertex.","Accumulate incoming path counts in topological order.",{Vertices:n,Intermediate:n-2},{Paths:dp[n-1]},[n-1,edges.length]];
 });
 add("graph-weighted-two-route","dsa.graph","relation",i=>{
  const edges=[[0,1,i+3],[1,3,4],[0,2,2],[2,3,i+1]],d=[0,Infinity,Infinity,Infinity];for(let t=0;t<3;t++)for(const [a,b,w] of edges)d[b]=Math.min(d[b],d[a]+w);
  const ans=d[3],check=Math.min(edges[0][2]+edges[1][2],edges[2][2]+edges[3][2]);
  return ["Directed weighted edges (u,v,w): "+edges.map(e=>"("+e.join(",")+")").join(", ")+". Shortest total weight from 0 to 3?",ans,check,"Compare total weights of the two available routes.","Relax each edge using the best known cost to its source.",{Edges:edges.map(e=>e.join(":")).join(", ")},{Distance:ans},[edges[0][2]+edges[1][2],edges[0][2]]];
 });
 add("heap-kth-largest-distinct","dsa.heap","array",i=>{
  const a=[i+1,i+8,i+3,i+9,i+2,i+5],k=i%4+1,s=[...a].sort((a,b)=>b-a),b=[...a];let check;for(let j=0;j<k;j++){check=Math.max(...b);b.splice(b.indexOf(check),1);}
  return ["For distinct values ["+fmt(a)+"], what is the "+k+"th largest value?",s[k-1],check,"Keep k largest values or remove maximum k times.","Rank one is the largest, so use index k-1 in descending order.",{Values:fmt(a),Rank:k},{Value:s[k-1]},[s[0],s.at(-1)]];
 });
 add("dp-nonadjacent-max-sum","dsa.dp","array",i=>{
  const a=[i+1,3,6,i+4,2];let prev=0,cur=0;for(const x of a){const next=Math.max(cur,prev+x);prev=cur;cur=next;}
  let check=0;for(let m=0;m<1<<a.length;m++)if((m&(m<<1))===0)check=Math.max(check,sum(a.filter((_,j)=>m&(1<<j))));
  return ["Maximum sum selecting nonadjacent positions from ["+fmt(a)+"] (empty selection allowed)?",cur,check,"Either skip this position or take it with the solution two positions back.","The recurrence is max(previous best, current value plus best two positions back).",{Array:fmt(a)},{Maximum:cur},[sum(a),Math.max(...a)]];
 });
 add("dp-grid-obstacle-paths","dsa.dp","relation",i=>{
  const r=3,c=i+3,blocked=[1,1],dp=seq(r,()=>seq(c,()=>0));dp[0][0]=1;
  for(let x=0;x<r;x++)for(let y=0;y<c;y++)if(x+y&&!(x===1&&y===1))dp[x][y]=(x?dp[x-1][y]:0)+(y?dp[x][y-1]:0);
  function visit(x,y){if(x>=r||y>=c||x===1&&y===1)return 0;if(x===r-1&&y===c-1)return 1;return visit(x+1,y)+visit(x,y+1);}
  return ["Count right/down paths from (0,0) to ("+(r-1)+","+(c-1)+") in a "+r+"x"+c+" grid with only (1,1) blocked.",dp[r-1][c-1],visit(0,0),"Add ways from above and left; blocked cells contribute zero.","Initialize the start with one empty path and propagate only through open cells.",{Rows:r,Columns:c,Blocked:blocked.join(", ")},{Paths:dp[r-1][c-1]},[0,c]];
 });
 add("dp-coin-combinations-two-denoms","dsa.dp","flow",i=>{
  const amount=i+4,coins=[1,3],dp=seq(amount+1,()=>0);dp[0]=1;for(const c of coins)for(let s=c;s<=amount;s++)dp[s]+=dp[s-c];
  const check=seq(Math.floor(amount/3)+1,j=>amount-3*j).length;
  return ["Unlimited coins of denominations 1 and 3. How many unordered combinations sum to "+amount+"?",dp[amount],check,"Process coin types outside the amount loop.","Every choice of the number of 3-coins determines exactly one count of 1-coins.",{Coins:fmt(coins),Amount:amount},{Ways:dp[amount]},[amount,1]];
 });
 add("greedy-cookie-assignment","dsa.greedy","array",i=>{
  const g=[1,i+2,i+3,i+5],s=[2,i+2,i+4];let j=0,k=0;const a=[...g].sort((x,y)=>x-y),b=[...s].sort((x,y)=>x-y);
  for(const c of b)if(j<a.length&&c>=a[j]){j++;k++;}
  function visit(pos,used){if(pos===g.length)return 0;let best=visit(pos+1,used);for(let z=0;z<s.length;z++)if(!(used&(1<<z))&&s[z]>=g[pos])best=Math.max(best,1+visit(pos+1,used|(1<<z)));return best;}
  return ["Children need cookie sizes ["+fmt(g)+"]; cookies available ["+fmt(s)+"]. Each gets at most one sufficiently large cookie. Maximum satisfied children?",k,visit(0,0),"Give the smallest sufficient cookie to the least demanding remaining child.","Sorting both sets allows a greedy one-to-one match.",{Needs:fmt(g),Cookies:fmt(s)},{Satisfied:k},[g.length,0]];
 });
 add("greedy-minimum-refills-line","dsa.greedy","relation",i=>{
  const target=10+i,range=4,stops=seq(target-1,j=>j+1);let pos=0,count=0;while(pos+range<target){pos=Math.max(...stops.filter(x=>x>pos&&x<=pos+range));count++;}
  const check=Math.ceil(target/range)-1;
  return ["Travel "+target+" km from 0 with full tank, maximum "+range+" km per tank, refill stations at every interior integer kilometre. Minimum refills before destination?",count,check,"Refill at the farthest reachable station until destination is reachable.","Each full tank covers at most four kilometres; the initial tank is already full.",{Destination:target,Range:range},{Refills:count},[Math.ceil(target/range),target-1]];
 });
 add("stack-balanced-prefix-depth","dsa.stack","flow",i=>{
  const s="(".repeat(i+2)+")".repeat(i+2)+"()";let depth=0,ans=0;for(const c of s){depth+=c==="("?1:-1;ans=Math.max(ans,depth);}
  let check=0,stack=[];for(const c of s){if(c==="(")stack.push(c);else stack.pop();check=Math.max(check,stack.length);}
  return ["Maximum nesting depth of the balanced parentheses string '"+s+"'?",ans,check,"Track unmatched opening parentheses.","The maximum stack size is the deepest nesting.",{String:s},{Depth:ans},[s.length/2,0]];
 });
 add("stack-postfix-evaluation","dsa.stack","flow",i=>{
  const x=i+2,y=i%5+2,z=3,t=[x,y,"+",z,"*"],st=[];for(const v of t){if(typeof v==="number")st.push(v);else{const b=st.pop(),a=st.pop();st.push(v==="+"?a+b:a*b);}}
  return ["Evaluate postfix tokens "+t.join(" ")+". What is the result?",st[0],(x+y)*z,"Push operands; on an operator pop right then left.","The addition happens before multiplication in this postfix expression.",{Tokens:t.join(" ")},{Result:st[0]},[x+y*z,x*y+z]];
 });
 add("bit-power-of-two-exponent","dsa.bit_manipulation","array",i=>{
  const k=i+1,x=2**k;let y=x,ans=0;while(y>1){y/=2;ans++;}
  return ["Unsigned integer "+x+" has exactly one set bit. What is the zero-based index of that bit?",ans,x.toString(2).length-1,"The bit at index k represents 2^k.","Repeated division by two reaches one after k steps.",{Value:x},{Index:ans},[0,k+1]];
 });
 add("math-lcm-two-positive","dsa.math_geometry","flow",i=>{
  const a=i+2,b=2*i+6,ans=a/gcd(a,b)*b;let check=a;while(check%b!==0)check+=a;
  return ["Least common multiple of "+a+" and "+b+"?",ans,check,"Use a divided by gcd(a,b), multiplied by b.","LCM is the smallest positive integer divisible by both inputs.",{First:a,Second:b},{LCM:ans},[a*b,gcd(a,b)]];
 });
 add("recursion-binary-tree-call-count","dsa.recursion","relation",i=>{
  const n=i%8+1;function calls(k){return k===0?1:1+2*calls(k-1);}
  return ["Function F(k) returns immediately at k=0, otherwise calls F(k-1) twice. Starting F("+n+"), count all calls including the initial and base calls. Scenario "+(i+1)+".",calls(n),2**(n+1)-1,"A full binary call tree has levels 0 through n.","Add the number of calls at each depth; base calls count too.",{Depth:n,Scenario:i+1},{Calls:calls(n)},[2**n,n+1]];
 });
 // Pseudocode: explicit semantics and separately calculated oracle.
 add("pseudo-accumulator-square-sum","pseudocode.accumulator_patterns","flow",i=>{
  const n=i+2;let t=0;for(let j=1;j<=n;j++)t+=j*j;
  return ["total=0; FOR j=1 TO "+n+" inclusive: total=total+j*j. PRINT total.",t,n*(n+1)*(2*n+1)/6,"Update total with the square, not the index.","Sum the squares from one through the inclusive bound.",{Limit:n},{Total:t},[n*(n+1)/2,n*n]];
 });
 add("pseudo-nested-dependent-start","pseudocode.nested_iteration","flow",i=>{
  const n=i+3;let t=0;for(let x=1;x<=n;x++)for(let y=x;y<=n;y++)t++;
  return ["count=0; FOR x=1 TO "+n+": FOR y=x TO "+n+": count=count+1. Both bounds inclusive. PRINT count.",t,n*(n+1)/2,"Inner length decreases as x increases.","For row x, count n-x+1 iterations.",{Limit:n},{Count:t},[n*n,n]];
 });
 add("pseudo-while-double-threshold","pseudocode.boundary_termination","flow",i=>{
  const n=i*7+3;let x=1,count=0;while(x<n){x*=2;count++;}
  return ["x=1; count=0; WHILE x<"+n+": x=2*x; count=count+1. PRINT count.",count,Math.ceil(Math.log2(n)),"Stop at the first power of two at least the threshold.","Count updates, not the final failed condition.",{Threshold:n},{FinalX:x,Count:count},[count+1,count-1]];
 });
 add("pseudo-else-if-exclusive","pseudocode.conditional_execution","flow",i=>{
  const n=i+5;let t=0;for(let x=1;x<=n;x++){if(x%2===0)t+=2;else if(x%3===0)t+=3;}
  const ev=Math.floor(n/2),odd3=Math.floor(n/3)-Math.floor(n/6);
  return ["total=0; FOR x=1 TO "+n+" inclusive: IF x MOD 2=0 THEN total+=2 ELSE IF x MOD 3=0 THEN total+=3. PRINT total.",t,2*ev+3*odd3,"An ELSE IF runs only if the first condition is false.","Even multiples of three contribute two, not five.",{Limit:n},{Total:t},[2*ev+3*Math.floor(n/3),n]];
 });
 add("pseudo-short-circuit-count","pseudocode.conditional_execution","flow",i=>{
  const n=i+5;let calls=0;for(let x=1;x<=n;x++)if(x%2===0&&((calls++,x>0))){} 
  return ["calls=0; FOR x=1 TO "+n+" inclusive: evaluate (x MOD 2=0) AND G(x), where G increments calls and returns TRUE. AND short-circuits left to right. PRINT calls.",calls,Math.floor(n/2),"The second operand runs only if the first is true.","Only even x values invoke G.",{Limit:n},{Calls:calls},[n,n-calls]];
 });
 add("pseudo-scope-shadow-local","pseudocode.scope_parameter_behavior","flow",i=>{
  const x=i+2,y=i+7;function f(){let local=y;local+=3;return local;}const out=f()+x;
  return ["Global x="+x+". F declares LOCAL x="+y+", then sets local x=x+3 and returns it. PRINT F()+global x. Local shadows global. Output?",out,x+y+3,"The local declaration creates a separate variable.","Returning local x does not modify global x.",{Global:x,Local:y},{Result:out},[2*(y+3),2*x+3]];
 });
 add("pseudo-update-order-recurrence","pseudocode.state_tracing","flow",i=>{
  const n=i%6+1,initial=i+2;let a=initial,b=1;for(let j=0;j<n;j++){a=a+b;b=a;}
  let check=initial+1;for(let j=1;j<n;j++)check*=2;
  return ["a="+initial+"; b=1; REPEAT "+n+" times: a=a+b; then b=a. PRINT b.",b,check,"The second assignment reads the new a.","After the first iteration both variables are equal, and each later iteration doubles them.",{InitialA:initial,InitialB:1,Repeats:n},{FinalA:a,FinalB:b},[initial+n,check+1]];
 });
}
