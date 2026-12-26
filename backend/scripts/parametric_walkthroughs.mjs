import {GAP_FAMILIES,modelGap} from "./parametric_gap_walkthroughs.mjs";
import {COMPLETION_FAMILIES,modelCompletion} from "./parametric_completion_walkthroughs.mjs";
import {REMAINING_FAMILIES,modelRemaining} from "./parametric_remaining_walkthroughs.mjs";
import {CORE_FAMILIES,modelCore} from "./parametric_core_walkthroughs.mjs";
import {PLACEMENT_FAMILIES,modelPlacement} from "./parametric_placement_walkthroughs.mjs";
import {DSA_FAMILIES,modelDSA} from "./parametric_dsa_walkthroughs.mjs";
// Deterministic authored teaching models, not execution traces or publication approvals.
// Consume only the pinned question families; no parsing/execution of arbitrary program text.
const cell=(label,value)=>({label,value:String(value)});
const fmt=a=>a.join(", ");
const nums=s=>s.split(",").map(v=>Number(v.trim()));
const sum=a=>a.reduce((x,y)=>x+y,0);
export const FAMILIES=Object.freeze(["range-count","fixed-window","round-robin","pseudocode-sum","prefix-range","hash-frequency","sorted-pair-scan","dp-stairs","fifo-page-faults","lower-bound-first","bubble-inversion-swaps","dfs-branch-order","pseudo-triangular-iterations","sql-having-threshold","weighted-group-mean","array-rotation-index","array-kadane-ending","prefix-zero-sum-count","hash-complement-pair-count","two-pointer-merge-rank","window-distinct-max","monotonic-next-greater-distance","binary-upper-bound","dp-min-coin-count","dp-lis-length",...DSA_FAMILIES,...PLACEMENT_FAMILIES,...CORE_FAMILIES,...REMAINING_FAMILIES,...COMPLETION_FAMILIES,...GAP_FAMILIES]);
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

 case "array-rotation-index":{
  const arr=a("Array"),k=n("Rotations"),j=n("Index");
  for(let t=0;t<k;t++){const tail=arr.pop();arr.unshift(tail);push("Move the last element to the front.",{rotation:t+1,array:fmt(arr)});}
  answer=arr[j];push("Read the requested zero-based index.",{array:fmt(arr),index:j,value:answer});cost("O(n × k)","O(1)","Repeated one-position array shifts, excluding teaching snapshots. A three-reversal rotation can instead achieve O(n) time.");break;
 }
 case "array-kadane-ending":{
  const arr=a("Array"),j=n("Index");let ending=arr[0];
  push("Initialize the nonempty subarray at the first position.",{index:0,value:arr[0],ending});
  for(let k=1;k<=j;k++){const previous=ending,extended=previous+arr[k];ending=Math.max(arr[k],extended);push(extended>=arr[k]?"Extend the prior ending subarray.":"Start a new nonempty subarray.",{index:k,value:arr[k],previous,extended,ending});}
  answer=ending;cost("O(n)","O(1)","Scan through the requested endpoint; n is the number of visited elements.");break;
 }
 case "prefix-zero-sum-count":{
  const arr=a("Array"),seen=new Map([[0,1]]);let p=0,count=0;
  push("Register the empty prefix with frequency one.",{prefix:0,frequencies:"0:1",count});
  for(let j=0;j<arr.length;j++){p+=arr[j];const added=seen.get(p)??0;count+=added;seen.set(p,added+1);push("Count earlier prefixes equal to the current prefix, then register this prefix.",{index:j,value:arr[j],prefix:p,added,count,frequencies:[...seen].map(([v,f])=>v+":"+f).join(", ")});}
  answer=count;cost("O(n) expected","O(n)","Hash-map lookup is expected constant time; count each nonempty position range separately.");break;
 }
 case "hash-complement-pair-count":{
  const arr=a("Array"),target=n("Target"),seen=new Map();let count=0;
  for(let j=0;j<arr.length;j++){const v=arr[j],complement=target-v,added=seen.get(complement)??0;count+=added;seen.set(v,(seen.get(v)??0)+1);push("Look up only earlier complements before inserting this value.",{index:j,value:v,complement,added,count,frequencies:[...seen].map(([x,f])=>x+":"+f).join(", ")});}
  answer=count;cost("O(n) expected","O(n)","Each index pair is counted once using expected constant-time hash-map operations.");break;
 }
 case "two-pointer-merge-rank":{
  const left=a("Left"),right=a("Right"),rank=n("Rank"),out=[];let l=0,r=0;
  while(out.length<rank){const useLeft=r===right.length||(l<left.length&&left[l]<=right[r]);const value=useLeft?left[l++]:right[r++];out.push(value);push("Consume the smaller available head from "+(useLeft?"left":"right")+".",{leftPointer:l,rightPointer:r,value,merged:fmt(out),rank:out.length});}
  answer=out.at(-1);cost("O(k)","O(1)","Stop at rank k; only pointers and the most recent value are required when not retaining the merged output.");break;
 }
 case "window-distinct-max":{
  const arr=a("Array"),k=n("Length"),seen=new Map();let best=0;
  for(let j=0;j<arr.length;j++){const v=arr[j];seen.set(v,(seen.get(v)??0)+1);let outgoing="none";if(j>=k){outgoing=arr[j-k];const f=seen.get(outgoing)-1;if(f)seen.set(outgoing,f);else seen.delete(outgoing);}
   if(j>=k-1)best=Math.max(best,seen.size);push(j>=k-1?"Evaluate a full window; update the best distinct count.":"Build the first window.",{index:j,incoming:v,outgoing,window:fmt(arr.slice(Math.max(0,j-k+1),j+1)),frequencies:[...seen].map(([x,f])=>x+":"+f).join(", "),distinct:seen.size,best});}
  answer=best;cost("O(n) expected","O(k)","Fixed window length k; count only full windows and remove keys at zero frequency.");break;
 }
 case "monotonic-next-greater-distance":{
  const arr=a("Array"),j=n("Index"),stack=[],out=arr.map(()=>0);
  for(let k=0;k<arr.length;k++){while(stack.length&&arr[stack.at(-1)]<arr[k]){const p=stack.pop();out[p]=k-p;push("Resolve an earlier position using its first strictly greater value.",{index:k,value:arr[k],resolved:p,distance:out[p],stack:fmt(stack)||"empty",distances:fmt(out)});}stack.push(k);push("Keep this position waiting for a greater value.",{index:k,value:arr[k],stack:fmt(stack),distances:fmt(out)});}
  answer=out[j];push("Read the requested distance. Unresolved positions keep zero.",{index:j,distances:fmt(out),answer});cost("O(n)","O(n)","Every index is pushed and popped at most once.");break;
 }
 case "binary-upper-bound":{
  const arr=a("Array"),target=n("Target");let lo=0,hi=arr.length;
  while(lo<hi){const mid=Math.floor((lo+hi)/2),value=arr[mid],oldLo=lo,oldHi=hi;if(value<=target)lo=mid+1;else hi=mid;push(value<=target?"Discard the midpoint and everything before it.":"Keep the midpoint as a possible answer.",{oldLo,oldHi,mid,value,target,lo,hi});}
  answer=lo;push("The half-open search interval is empty; lo is the insertion index.",{index:answer,length:arr.length});cost("O(log n)","O(1)","Sorted array with random access.");break;
 }
 case "dp-min-coin-count":{
  const amount=n("Amount"),coins=a("Coins"),dp=[0];
  push("Zero amount requires zero coins.",{amount:0,minimum:0});
  for(let s=1;s<=amount;s++){const options=coins.filter(c=>c<=s).map(c=>({coin:c,cost:1+dp[s-c]}));dp[s]=Math.min(...options.map(o=>o.cost));push("Compare reachable last-coin choices for this amount.",{amount:s,choices:options.map(o=>o.coin+" → "+o.cost).join(", "),minimum:dp[s],table:fmt(dp)});}
  answer=dp[amount];cost("O(A × k)","O(A)","A is the amount, k the number of positive denominations; this family includes coin 1.");break;
 }
 case "dp-lis-length":{
  const arr=a("Array"),dp=arr.map(()=>1);
  push("Each element alone forms an increasing subsequence of length one.",{array:fmt(arr),table:fmt(dp)});
  for(let j=1;j<arr.length;j++){for(let k=0;k<j;k++){const old=dp[j],valid=arr[k]<arr[j];if(valid)dp[j]=Math.max(dp[j],dp[k]+1);push(valid?"An earlier smaller value can extend its subsequence.":"Equal or larger values cannot extend a strictly increasing subsequence.",{index:j,earlier:k,value:arr[j],priorValue:arr[k],previous:old,current:dp[j],table:fmt(dp)});}}
  answer=Math.max(...dp);push("Take the maximum ending length across all positions.",{table:fmt(dp),length:answer});cost("O(n²)","O(n)","Quadratic dynamic programming, not the faster tails-based algorithm.");break;
 }
 default:answer=GAP_FAMILIES.includes(family)?modelGap(family,{data,n,a,push,cost}):COMPLETION_FAMILIES.includes(family)?modelCompletion(family,{data,n,a,push,cost}):REMAINING_FAMILIES.includes(family)?modelRemaining(family,{q,data,n,a,push,cost}):CORE_FAMILIES.includes(family)?modelCore(family,{data,n,a,push,cost}):PLACEMENT_FAMILIES.includes(family)?modelPlacement(family,{data,n,a,push,cost}):modelDSA(family,{data,n,a,push,cost});break;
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
