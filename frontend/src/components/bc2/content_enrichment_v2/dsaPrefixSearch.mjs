// Exact source-based prefix search and balance teaching models. All state
// transitions are computed over bounded input; not observed execution.
import {parsePrefixValues,boundedPrefixInteger} from "./dsaPrefixRange.mjs";
const values=input=>parsePrefixValues(input.values);
const threshold=input=>boundedPrefixInteger(input.threshold,-320000,320000,"Threshold");
const display=(a,active=[])=>a.map((x,i)=>({label:String(i),value:String(x),active:active.includes(i)}));
const list=a=>a.join(", ");
const table=(title,detail,stage,a,active,headers,rows,source_line)=>({title,detail,stage,cells:display(a,active),headers,rows,...(source_line?{source_line}:{})});
function prefixes(a,frames,sourceLine){
 const p=[0];
 frames.push(table("Empty prefix","P[0] = 0. Boundary k contains k values.","Build ordered prefixes",a,[],["Boundary","Prefix sum"],[[0,0]]));
 a.forEach((x,i)=>{
  p.push(p.at(-1)+x);
  frames.push(table(`Extend to boundary ${i+1}`,`Add a[${i}] = ${x}; P[${i+1}] = ${p.at(-1)}.`,"Build ordered prefixes",a,[i],["Boundary","Prefix sum"],p.map((x,k)=>[k,x]),sourceLine));
 });
 return p;
}
// Lower bound is only a valid search when the supplied values are ordered.
// The caller explicitly labels the invalid demonstration on signed prefixes.
function lowerBound(a,target,frames,stage,valid=true){
 let left=0,right=a.length,comparisons=0;
 while(left<right){
  const l=left,r=right,mid=l+Math.floor((r-l)/2);comparisons++;
  if(a[mid]<target)left=mid+1;else right=mid;
  frames.push(table(`Compare midpoint ${mid}`,`Compare ${a[mid]} < ${target}; [${l},${r}) → [${left},${right}). ${valid?"Indices below left are strictly below the threshold; at/above right are at least it.":"This elimination is NOT justified on the signed nonmonotonic input."}`,stage,a,Array.from({length:right-left},(_,i)=>left+i),["Midpoint","Left","Right exclusive","Comparisons"],[[mid,left,right,comparisons]]));
 }
 return {index:left,comparisons};
}
function sortedCopy(a,frames){
 const sorted=a.slice();let comparisons=0;
 function sort(lo,hi){
  if(hi-lo<=1)return;
  const mid=lo+Math.floor((hi-lo)/2);sort(lo,mid);sort(mid,hi);
  const left=sorted.slice(lo,mid),right=sorted.slice(mid,hi),merged=[];
  let i=0,j=0;
  while(i<left.length&&j<right.length){
   comparisons++;merged.push(left[i]<=right[j]?left[i++]:right[j++]);
  }
  merged.push(...left.slice(i),...right.slice(j));sorted.splice(lo,hi-lo,...merged);
  frames.push(table(`Merge sorted ranges [${lo},${hi})`,`Merge [${list(left)}] and [${list(right)}]; copied-prefix ordering is about values, not original boundaries.`,"Prepare sorted copy",sorted,Array.from({length:hi-lo},(_,i)=>lo+i),["Cumulative merge value comparisons"],[[comparisons]]));
 }
 sort(0,a.length);return {sorted,comparisons};
}
export function countPrefixesBelow(input){
 const a=values(input),t=threshold(input),frames=[];
 const source=["a = ["+a.join(", ")+"]","threshold = "+t,"s = count = 0","for x in a:","    s += x","    if s < threshold: count += 1","print(count)"].join("\n")+"\n";
 const p=prefixes(a,frames,5);
 const original=p.slice(1); // nonempty prefixes only
 let count=0,stopCount=0,stopped=false,firstMiss=null;
 for(let i=0;i<original.length;i++){
  const include=original[i]<t;
  if(include){
   count++;
   if(!stopped)stopCount++;
   else if(firstMiss===null)firstMiss=i+1;
  }else stopped=true;
  frames.push(table(`Inspect nonempty prefix ${i+1}`,`P[${i+1}] = ${original[i]} ${include?"<":"≥"} ${t}; correct total ${count}. Do not stop when a signed prefix exceeds the threshold.`,"Direct scan",original,[i],["Correct count","Premature-stop count"],[[count,stopCount]],6));
 }
 const {sorted,comparisons:sortComparisons}=sortedCopy(original,frames);
 const b=lowerBound(sorted,t,frames,"Lower bound on sorted copy");
 frames.push(table("Compare counts and constraints",`Scan counts ${count} nonempty prefixes; sorting a copy then lower-bound counts ${b.index}. ${firstMiss===null?"The premature-stop count happens to agree for this input; that does not establish validity on signed inputs.":`Premature stopping missed boundary ${firstMiss}; later negatives can lower the running sum.`} Preprocessing is O(n log n) time, O(n) auxiliary storage, then O(log n) comparisons per threshold. One query can use an O(n)-time O(1)-space rolling scan. Replay and result storage are excluded.`,"Compare methods",original,[],["Method","Result","Value comparisons"],[["Scan",count,a.length],["Sort + lower bound",b.index,sortComparisons+b.comparisons],["Invalid premature stop",stopCount,"Not a correct general method"]]));
 return {source,frames,result:count,prefix:p,sortedPrefix:sorted,sortedResult:b.index,firstMiss,stopCount,counts:{scan:a.length,sort:sortComparisons,search:b.comparisons},provenance:"authored-conceptual"};
}
export function firstPrefixReaching(input){
 const a=values(input),t=threshold(input),frames=[],n=a.length;
 const source=["a = ["+a.join(", ")+"]","threshold = "+t,"p = [0]","for x in a: p.append(p[-1] + x)","if all(x >= 0 for x in a):","    from bisect import bisect_left","    print(bisect_left(p, threshold))","else:","    print(next((i for i, s in enumerate(p) if s >= threshold), len(p)))"].join("\n")+"\n";
 const p=prefixes(a,frames,4);
 let result=n+1,scanComparisons=0;
 for(let i=0;i<p.length;i++){
  scanComparisons++;
  frames.push(table(`Inspect prefix boundary ${i}`,`P[${i}] = ${p[i]}; ${p[i]>=t?"first reaching boundary":"below threshold"}.`,"Direct first-reaching scan",p,[i],["Threshold","Comparisons"],[[t,scanComparisons]]));
  if(p[i]>=t){result=i;break;}
 }
 const nonnegative=a.every(x=>x>=0);
 const b=lowerBound(p,t,frames,nonnegative?"Valid lower bound":"Counterexample: unjustified lower bound",nonnegative);
 frames.push(table("Choose a valid method",`The first prefix with sum ≥ ${t} has length ${result===n+1?`${n+1} (missing sentinel)`:result}. ${nonnegative?"Nonnegative increments make all prefixes nondecreasing, so lower bound is valid, including zero and duplicate sums.":`Negative increments break monotonicity: the unjustified lower bound returned ${b.index}; ${b.index===result?"agreement here is accidental":"it misses the first valid boundary"}. Use the linear scan.`} A prepared nondecreasing prefix table requires O(n) storage and preprocessing, O(log n) query comparisons. Direct rolling search uses O(1) auxiliary algorithm storage and O(n) worst-case time without the table.`,"Check precondition",p,result<=n?[result]:[],["Method","Boundary","Value comparisons"],[["Direct",result,scanComparisons],[nonnegative?"Lower bound":"Invalid lower bound",b.index,b.comparisons]]));
 return {source,frames,result,prefix:p,nonnegative,binaryResult:b.index,counts:{scan:scanComparisons,binary:b.comparisons},provenance:"authored-conceptual"};
}
export function equilibriumIndices(input){
 const a=values(input),mode=String(input.mode),frames=[];
 if(!["first","all"].includes(mode))throw Error("Choose first or all.");
 const total=a.reduce((sum,x)=>sum+x,0);let left=0,comparisons=0;const matches=[];
 const source=[
  "a = ["+a.join(", ")+"]",
  "total = sum(a)",
  "left = 0; matches = []",
  "for i, x in enumerate(a):",
  "    right = total - left - x",
  "    if left == right:",
  "        matches.append(i)",
  ...(mode==="first"?["        break"]:[]),
  "    left += x",
  mode==="first"?"print(matches[0] if matches else -1)":"print(matches)",
 ].join("\n")+"\n";
 frames.push(table("Compute total once",`Total ${total}; before the first index, left sum is 0.`,"Balance invariant",a,[],["Total","Left"],[[total,left]],2));
 for(let i=0;i<a.length;i++){
  const right=total-left-a[i],equal=left===right;comparisons++;
  if(equal)matches.push(i);
  frames.push(table(`Test balance at index ${i}`,`Left = ${left}; current = ${a[i]}; right = ${total} − ${left} − ${a[i]} = ${right}. ${equal?"Both sides match.":"Sides differ."} Current value belongs to neither side.`,"Balance before updating",a,[i],["Index","Left sum","Current","Right sum","Matches"],[[i,left,a[i],right,list(matches)||"none"]],equal?7:6));
  if(equal&&mode==="first")break;
  left+=a[i];
 }
 const result=mode==="first"?matches[0]??-1:matches;
 frames.push(table("Return under the selected policy",`First mode stops at the earliest match, or −1; all mode returns every matching index, possibly empty. One total pass and at most n equality checks: O(n) time, O(1) auxiliary storage excluding recorded results and teaching trace.`,"Result",a,matches,["Mode","Result","Equality checks"],[[mode,Array.isArray(result)?`[${list(result)}]`:result,comparisons]],source.trimEnd().split("\n").length));
 return {source,frames,result,matches,comparisons,provenance:"authored-conceptual"};
}
