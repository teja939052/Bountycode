// Deterministic authored teaching models, not execution traces or publication approvals.
// Consume only the pinned question families; no parsing/execution of arbitrary program text.
const cell=(label,value)=>({label,value:String(value)});
const fmt=a=>a.join(", ");
const nums=s=>s.split(",").map(v=>Number(v.trim()));
const sum=a=>a.reduce((x,y)=>x+y,0);
export const FAMILIES=Object.freeze(["range-count","fixed-window","round-robin","pseudocode-sum","prefix-range","hash-frequency","sorted-pair-scan","dp-stairs","fifo-page-faults","lower-bound-first","bubble-inversion-swaps","dfs-branch-order","pseudo-triangular-iterations","sql-having-threshold","weighted-group-mean"]);
export function buildWalkthrough(q){
 const family=String(q.family).replace(/^parametric:/,"");
 if(!FAMILIES.includes(family))return null;
 const original=q.proposed_practice_visuals.neutral;
 const data=Object.fromEntries(original.cells.map(c=>[c.label,c.value]));
 const n=k=>Number(data[k]),a=k=>nums(data[k]);
 const frames=[],layout=original.layout;
 function push(caption,values){if(frames.length>=80)throw Error("Frame budget exhausted");frames.push({layout,caption,cells:Object.entries(values).map(([k,v])=>cell(k,v))});}
 let answer,complexity=null;
 const cost=(time,space,assumptions)=>{complexity={time,space,assumptions};};
 push("Read the given inputs. This is an authored reasoning model.",data);
 switch(family){
 case "range-count":{
  let count=0;const visited=[];
  for(let j=n("Start");j<n("Exclusive stop");j+=n("Step")){
   count++;visited.push(j);push("Visit "+j+"; increment the iteration count.",{j,visited:fmt(visited),count});
  }
  answer=count;push("The next value reaches or exceeds the exclusive stop.",{visited:fmt(visited),count});
  cost("O(k)","O(1)","k iterations, if only counting; the teaching display stores visited values.");break;
 }
 case "fixed-window":{
  const arr=a("Array"),k=n("Window length");let running=sum(arr.slice(0,k)),best=running;
  push("Add the first "+k+" elements.",{window:fmt(arr.slice(0,k)),sum:running,best});
  for(let i=k;i<arr.length;i++){
   const out=arr[i-k],incoming=arr[i];running+=incoming-out;best=Math.max(best,running);
   push("Remove "+out+" and add "+incoming+".",{window:fmt(arr.slice(i-k+1,i+1)),outgoing:out,incoming,sum:running,best});
  }
  answer=best;cost("O(n)","O(1)","Fixed valid window length, rolling sum, excluding input and teaching frames.");break;
 }
 case "round-robin":{
  const remaining=[n("A burst"),n("B burst"),n("C burst")],quantum=n("Quantum"),queue=[0,1,2],done=[null,null,null];let time=0;
  while(queue.length){
   const j=queue.shift(),run=Math.min(remaining[j],quantum);time+=run;remaining[j]-=run;
   if(remaining[j])queue.push(j);else done[j]=time;
   push("Run "+ "ABC"[j]+" for "+run+" unit(s). "+(remaining[j]?"Requeue it.":"It finishes."),{time,running:"ABC"[j],remaining:fmt(remaining),queue:queue.map(i=>"ABC"[i]).join(", ")||"empty",finished:done.map(x=>x??"—").join(", ")});
  }
  answer=done[0];push("Read A's recorded completion in the model.",{"A completion":done[0],"B completion":done[1],"C completion":done[2]});break;
 }
 case "pseudocode-sum":{
  let total=n("Initial total");for(const k of a("Loop values")){const before=total;total+=k;push("Add the current loop value to total.",{k,before,total});}
  answer=total;push("PRINT the final total.",{total});cost("O(n)","O(1)","Direct loop over n values, without storing a trace.");break;
 }
 case "prefix-range":{
  const arr=a("Array"),[lo,hi]=data.Range.split("..").map(Number),p=[0];
  for(let i=0;i<arr.length;i++){p.push(p.at(-1)+arr[i]);push("Extend the prefix by the next element.",{i,value:arr[i],prefix:fmt(p)});}
  answer=p[hi+1]-p[lo];push("Subtract prefix[lo] from prefix[hi+1].",{"prefix[hi+1]":p[hi+1],"prefix[lo]":p[lo],sum:answer});
  cost("O(n) build; O(1) query","O(n)","An n+1-entry prefix array, one inclusive valid range query.");break;
 }
 case "hash-frequency":{
  const arr=a("Values"),target=n("Target key"),counts=new Map();
  for(const v of arr){counts.set(v,(counts.get(v)??0)+1);push("Increment the counter for "+v+".",{value:v,counts:[...counts].map(([k,c])=>k+":"+c).join(", "),target,frequency:counts.get(target)??0});}
  answer=counts.get(target)??0;push("Read the target key's frequency.",{target,frequency:answer});cost("O(n) expected","O(u)","Hash map with expected constant-time updates; u distinct keys.");break;
 }
 case "sorted-pair-scan":{
  const arr=a("Array"),target=n("Target");let l=0,r=arr.length-1,found=false;
  while(l<r){const s=arr[l]+arr[r];push(s===target?"The pair matches.":s<target?"Sum too small; advance left.":"Sum too large; move right back.",{left:l,right:r,"left value":arr[l],"right value":arr[r],sum:s,target});
   if(s===target){found=true;break;}if(s<target)l++;else r--;}
  answer=found?"Yes, a pair exists":"No, no pair exists";push(found?"Two distinct positions match.":"Pointers meet without a match.",{left:l,right:r,result:answer});cost("O(n)","O(1)","Already sorted array; distinct positions, excluding input and teaching frames.");break;
 }
 case "dp-stairs":{
  const steps=n("Steps"),dp=[1,1];push("Base: one empty path and one way to climb one step.",{"ways(0)":1,"ways(1)":1});
  for(let i=2;i<=steps;i++){dp[i]=dp[i-1]+dp[i-2];push("Arrive from one or two steps below.",{i,"ways(i-2)":dp[i-2],"ways(i-1)":dp[i-1],"ways(i)":dp[i]});}
  answer=dp[steps];cost("O(n)","O(1) optimized","Only the previous two counts are necessary; this model keeps all counts for clarity.");break;
 }
 case "fifo-page-faults":{
  const capacity=n("Frames"),queue=[];let faults=0;
  for(const value of a("References")){
   const hit=queue.includes(value);let evicted="none";
   if(!hit){faults++;if(queue.length===capacity)evicted=String(queue.shift());queue.push(value);}
   push(hit?"Hit: keep the FIFO order unchanged.":"Fault: insert at the rear, evict the oldest if full.",{reference:value,event:hit?"hit":"fault",evicted,frames:fmt(queue),faults});
  }
  answer=faults;break;
 }
 case "lower-bound-first":{
  const arr=a("Array"),target=n("Target");let lo=0,hi=arr.length;
  while(lo<hi){const mid=Math.floor((lo+hi)/2),v=arr[mid];push(v<target?"Too small: discard through mid.":"Qualifies: keep mid as a possible first position.",{lo,hi,mid,value:v,target});if(v<target)lo=mid+1;else hi=mid;}
  answer=lo;push("The half-open interval has converged.",{lo,hi,"first qualifying index":answer});cost("O(log n)","O(1)","Sorted array and constant-time indexed access.");break;
 }
 case "bubble-inversion-swaps":{
  const arr=a("Input");let swaps=0;
  for(let end=arr.length-1;end>0;end--)for(let j=0;j<end;j++){
   const x=arr[j],y=arr[j+1],swap=x>y;if(swap){[arr[j],arr[j+1]]=[y,x];swaps++;}
   push(swap?"Strict inversion: swap neighboring values.":"Already ordered (or equal): keep the pair.",{left:j,right:j+1,compared:x+", "+y,array:fmt(arr),swaps});
  }
  answer=swaps;push("The array is sorted; count the swaps.",{array:fmt(arr),swaps});cost("O(n²)","O(1)","In-place fixed-pass bubble sort, excluding the teaching trace.");break;
 }
 case "dfs-branch-order":{
  const edges=data.Edges.split(", ").map(e=>e.split("-").map(Number)),nodes=[...new Set(edges.flat())].sort((x,y)=>x-y),seen=new Set(),stack=[],order=[];
  const state=()=>({stack:fmt(stack)||"empty",visited:fmt(order)||"empty"});
  function visit(v){seen.add(v);stack.push(v);order.push(v);push("Mark "+v+" on entry and inspect neighbors in ascending order.",state());for(const w of nodes)if(!seen.has(w)&&edges.some(([x,y])=>(x===v&&y===w)||(y===v&&x===w)))visit(w);stack.pop();push("Return from "+v+" after its branch finishes.",state());}
  visit(n("Start"));answer=fmt(order);push("Read the first-visit order.",{order:answer});cost("O(V+E)","O(V)","For an adjacency-list DFS with visited set and recursion; the small teaching model scans its edge list.");break;
 }
 case "pseudo-triangular-iterations":{
  let count=0;for(let j=1;j<=n("Outer iterations");j++){const before=count;count+=j;push("Outer iteration "+j+" runs the inner loop "+j+" times.",{j,before,increments:j,count});}
  answer=count;push("The nested loop has finished.",{count});cost("O(n²)","O(1)","Direct nested loop; the model groups the inner iterations by outer iteration.");break;
 }
 case "sql-having-threshold":{
  let count=0;const t=n("Threshold");a("Group sizes").forEach((v,i)=>{const keep=v>=t;count+=Number(keep);push("Apply HAVING to group "+"ABC"[i]+".",{group:"ABC"[i],rows:v,threshold:t,decision:keep?"keep":"discard",retained:count});});
  answer=count;push("Count the retained groups.",{"groups returned":count});break;
 }
 case "weighted-group-mean":{
  const [aCount,x]=data.A.split(" × ").map(Number),[bCount,y]=data.B.split(" × ").map(Number),ta=aCount*x,tb=bCount*y;
  push("Recover group A's total.",{count:aCount,mean:x,total:ta});push("Recover group B's total.",{count:bCount,mean:y,total:tb});
  answer=(ta+tb)/(aCount+bCount);push("Divide combined totals by the combined count.",{total:ta+tb,count:aCount+bCount,mean:answer});break;
 }
 default:throw Error("Unhandled family");
 }
 if(String(answer)!==q.correct_answer)throw Error("Walkthrough answer mismatch "+q.id+": "+answer+" vs "+q.correct_answer);
 const checkText=(s,n)=>typeof s==="string"&&s.trim()&&s.length<=n;
 if(frames.length<2||frames.length>80||frames.some(f=>!checkText(f.caption,500)||f.cells.length<1||f.cells.length>12||f.cells.some(c=>!checkText(c.label,80)||!checkText(c.value,180))||new Set(f.cells.map(c=>c.label)).size!==f.cells.length))throw Error("Walkthrough bounds exceeded "+q.id);
 return {version:"practice-walkthrough-v1",review_status:"UNVERIFIED",title:"Work through "+family.replaceAll("-"," "),answer:String(answer),frames,complexity};
}
export function buildBatch(batch,sourceBlob){
 if(!/^[a-f0-9]{40}$/.test(sourceBlob)||!Array.isArray(batch.questions)||batch.questions.length!==20)throw Error("Expected exact pinned source batch");
 return {schema:1,source_blob:sourceBlob,source_batch:batch.batch,family:batch.family,release_status:"UNVERIFIED_UNPUBLISHED",items:batch.questions.map(q=>{
  if(q.family!==batch.family||q.trust_status!=="UNVERIFIED"||q.serving_status!=="UNPUBLISHED")throw Error("Unexpected candidate status or family");
  const walkthrough=buildWalkthrough(q);if(!walkthrough)throw Error("No model for "+q.id);
  return {id:q.id,proposed_practice_walkthrough:walkthrough};
 })};
}
