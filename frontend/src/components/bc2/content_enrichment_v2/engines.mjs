import {advanced} from './advanced.mjs';
import {backtracking} from './backtracking.mjs';
import {sqlModels} from './sqlModels.mjs';
import {sqlProjectionModels} from './sqlProjectionModels.mjs';
import {representation} from './representation.mjs';
import {oopModels} from './oopModels.mjs';
import {osModels} from './osModels.mjs';
import {cnModels} from './cnModels.mjs';
import {gitSeModels} from './gitSeModels.mjs';
import {interviewModels} from './interviewModels.mjs';
import {dbmsModels} from './dbmsModels.mjs';
import {translationUnits} from './translationUnits.mjs';
import {cppObjectLifetime} from './cppObjectLifetime.mjs';
import {dnsResolution} from './dnsResolution.mjs';
import {cIntegerPromotions} from './cIntegerPromotions.mjs';
import {breakEvenModels} from './breakEven.mjs';
import {referenceSemantics} from './referenceSemantics.mjs';
import {prefixParityQueries,weightedPrefixQueries} from './dsaPrefixRange.mjs';
import {agreementModels} from './agreementModels.mjs';
import {constraintModels} from './constraintModels.mjs';
import {dataSufficiencyModels} from './dataSufficiencyModels.mjs';
import {divisibilityModels} from './divisibilityModels.mjs';
import {createFactorRelationModels} from './factorRelationModels.mjs';
import {modularArithmeticModels} from './modularArithmetic.mjs';
import {rationalQuantityModels} from './rationalQuantityModels.mjs';
import {sequenceReasoningModels} from './sequenceReasoning.mjs';
import {syllogismModels} from './syllogismModels.mjs';
import {unitCostModels} from './unitCost.mjs';
import {verbalEvidenceModels} from './verbalEvidenceModels.mjs';
import {countPrefixesBelow,firstPrefixReaching,equilibriumIndices} from './dsaPrefixSearch.mjs';
import {sparseRangeExtrema} from './dsaSparseRange.mjs';
// BountyCode teaching-only deterministic lab runtime. Never a source of assessment evidence.
const MAX=32;
function num(v,min=-100000,max=100000){if(typeof v==='string'&&!v.trim())throw Error('Enter a number.');const x=Number(v);if(!Number.isSafeInteger(x)||x<min||x>max)throw Error(`Use whole numbers from ${min} to ${max}.`);return x}
function decimal(v,min=0,max=1000000){if(typeof v==='string'&&!v.trim())throw Error('Enter a number.');const x=Number(v);if(!Number.isFinite(x)||x<min||x>max)throw Error(`Use a number from ${min} to ${max}.`);return x}
function csv(v,{min=-10000,max=10000,limit=MAX,empty=false}={}){const s=String(v).trim();if(!s){if(empty)return [];throw Error('Enter at least one number.')}const a=s.split(',');if(a.length>limit)throw Error(`Use at most ${limit} entries.`);return a.map(x=>num(x,min,max))}
function pairs(v,{limit=MAX,min=-10000,max=10000}={}){const s=String(v).trim();if(!s)return [];const a=s.split(',');if(a.length>limit)throw Error(`Use at most ${limit} pairs.`);return a.map(x=>{const p=x.split(':');if(p.length!==2)throw Error('Use pairs such as 1:3, 2:5.');return p.map(y=>num(y,min,max))})}
function chars(v,max=24){const a=Array.from(String(v));if(a.length>max)throw Error(`Use at most ${max} characters.`);return a}
function cells(a,active=[]){return a.map((value,i)=>({label:String(i),value,active:active.includes(i)}))}
function fr(title,detail,values=[],active=[],extra={}){return {title,detail,cells:cells(values,active),...extra}}
function done(frames,result){if(!frames.length)frames.push(fr('Initial or terminal state','No intermediate transitions are needed for this input.'));return {frames,result}}
function sorted(a){if(a.some((x,i)=>i&&x<a[i-1]))throw Error('Enter values in nondecreasing order.');return a}
function graph(v,weighted=false){const n=num(v.n,1,12);const edges=String(v.edges).trim()?String(v.edges).split(',').map(s=>{const a=s.split(':');if(a.length!==(weighted?3:2))throw Error(weighted?'Use from:to:weight.':'Use from:to.');return [num(a[0],0,n-1),num(a[1],0,n-1),...(weighted?[num(a[2],0,1000)]:[])]}):[];if(edges.length>48)throw Error('Use at most 48 edges.');return {n,edges}}
// Count nonempty subarrays. Each valid suffix ending at right contributes one.
// Separate passes are needed for exactly-k; these teaching frames expose the
// current frequency map, not the server-owned assessment state.
function distinctWindowModel(v,exact){
 const a=csv(v.values),k=num(v.k,0,32),frames=[];
 function pass(limit){
  if(limit<0){
   frames.push(fr('No nonempty windows',`At most ${limit} distinct values is defined as zero.`,a,[],{headers:['Value','Count'],rows:[],stage:'Boundary'}));
   return 0;
  }
  let left=0,total=0;
  const counts=new Map();
  for(let right=0;right<a.length;right++){
   const x=a[right];counts.set(x,(counts.get(x)||0)+1);
   while(counts.size>limit){
    const old=a[left++],remaining=counts.get(old)-1;
    if(remaining===0)counts.delete(old);else counts.set(old,remaining);
   }
   const contribution=right-left+1;total+=contribution;
   frames.push(fr(`At most ${limit}: end ${right}`,`Window ${left}..${right} has ${counts.size} distinct values. Add ${contribution} valid suffix(es); total ${total}.`,a,Array.from({length:contribution},(_,i)=>left+i),{headers:['Value','Count'],rows:[...counts].map(([value,count])=>[value,count]),stage:`At most ${limit}`}));
  }
  return total;
 }
 const upper=pass(k);
 if(!exact)return done(frames,upper);
 const lower=pass(k-1),result=upper-lower;
 frames.push(fr('Exactly by subtraction',`At most ${k}: ${upper}; at most ${k-1}: ${lower}. Exactly ${k}: ${upper} − ${lower} = ${result}.`,a,[],{headers:['Count','Subarrays'],rows:[[`At most ${k}`,upper],[`At most ${k-1}`,lower],[`Exactly ${k}`,result]],stage:'Compare counts'}));
 return done(frames,result);
}
// Nonnegative predicate counts share the same expand/shrink invariant.
function predicateWindow(a,limit,predicate,unit,frames,stage){
 let left=0,count=0,total=0,best=0,bestStart=0;
 const active=right=>Array.from({length:Math.max(0,right-left+1)},(_,i)=>left+i);
 const snapshot=(title,detail,right)=>frames.push(fr(title,detail,a,active(right),{
  headers:['State','Value'],rows:[['Left',left],['Right',right],[unit,count],['Limit',limit],['Valid suffixes so far',total],['Best width',best]],stage,
 }));
 if(limit<0){snapshot('No qualifying nonempty ranges','A negative predicate budget admits no nonempty range.',-1);return {total,best,bestStart};}
 for(let right=0;right<a.length;right++){
  count+=Number(predicate(a[right]));
  snapshot('Expand right',`Add index ${right}; ${unit}: ${count}.`,right);
  while(count>limit){
   const removed=left;count-=Number(predicate(a[left++]));
   snapshot('Shrink left',`Remove index ${removed}; ${unit}: ${count}. Restore count ≤ ${limit}.`,right);
  }
  const length=right-left+1;
  total+=length;
  if(length>best){best=length;bestStart=left;}
  snapshot('Record feasible window',`All ${length} suffix(es) ending here meet the predicate budget; running count ${total}. Best feasible width ${best}.`,right);
 }
 return {total,best,bestStart};
}
// This is a mathematical curve, not collected timings. n is the number of
// input elements, and the series share a precisely defined comparison unit.
function analyticalGrowth(label,unit,focus,definitions){
 return {kind:'analytical_growth',label,unit,focus,series:definitions.map(([name,formula,evaluate])=>({name,formula,points:Array.from({length:MAX+1},(_,n)=>({n,value:evaluate(n)}))}))};
}
const firstSearchGrowth=n=>analyticalGrowth('Worst-case value comparisons','Value comparisons',n,[
 ['Forward scan','n',x=>x],
 ['Lower bound + final equality','⌊log₂ n⌋ + 2 for n > 0',x=>x===0?0:Math.floor(Math.log2(x))+2],
]);
const scanCaseGrowth=n=>{
 const chart=analyticalGrowth('Successful forward search: cases','Value comparisons',n,[
  ['Best','1',()=>1],['Uniform target position','(n+1)/2',x=>(x+1)/2],['Worst','n',x=>x],
 ]);
 // A successful search is impossible for empty input.
 chart.series.forEach(s=>{s.points=s.points.slice(1)});
 return chart;
};
const recursiveSearchGrowth=n=>analyticalGrowth('Worst-case active call depth','Active search frames',n,[
 ['Iterative search','1',()=>1],
 ['Recursive search without tail-call elimination','n + 1 (missing target)',x=>x+1],
]);
const E={
firstOccurrenceComparison(v){
 const a=sorted(csv(v.values,{empty:true})),target=num(v.target),frames=[];
 let linear=-1,linearCount=0,binaryCount=0;
 for(let i=0;i<a.length;i++){
  linearCount++;
  frames.push(fr(`Forward scan: inspect ${i}`,`Compare ${a[i]} with ${target}. ${a[i]===target?'Stop at the first match.':'Continue right.'}`,a,[i],{headers:['Method','Value comparisons'],rows:[['Forward scan',linearCount]],stage:'Brute force'}));
  if(a[i]===target){linear=i;break;}
 }
 let left=0,right=a.length;
 while(left<right){
  const mid=left+Math.floor((right-left)/2),oldLeft=left,oldRight=right;
  binaryCount++;
  if(a[mid]<target)left=mid+1;else right=mid;
  frames.push(fr(`Lower bound: midpoint ${mid}`,`Before [${oldLeft}, ${oldRight}); after [${left}, ${right}). Values below left are strictly smaller; at and above right they are at least the target. Equality keeps the left side eligible.`,a,Array.from({length:right-left},(_,i)=>left+i),{headers:['Boundary','Value'],rows:[['Left',left],['Right (exclusive)',right],['Midpoint compared',mid],['Value comparisons',binaryCount]],stage:'Optimized: half-open invariant'}));
 }
 if(left<a.length)binaryCount++;
 const result=left<a.length&&a[left]===target?left:-1;
 frames.push(fr('Compare answers and operations',`Both methods return the first matching index, or −1. Forward scan: ${linearCount} equality checks. Lower bound: ${binaryCount} value comparisons including the final equality when in bounds. Both use O(1) auxiliary algorithm storage; sortedness is required only for the lower-bound method.`,a,result<0?[]:[result],{headers:['Method','Result','Value comparisons'],rows:[['Forward scan',linear,linearCount],['Lower bound',result,binaryCount]],stage:'Counted model operations, not timings'}));
 frames.push(fr('Scale the same comparison contract','Analytical worst-case comparisons, not measured timings. A successful scan on uniformly distributed distinct target positions averages (n+1)/2 comparisons; its best successful case is one. Lower bound repeatedly halves candidates, even on equality. Sorting an unsorted input incurs additional work not included here.',a,[],{visual:firstSearchGrowth(a.length)}));
 frames.push(fr('Compare successful search cases','For distinct values with a target uniformly drawn from the array: best is a first-element match, worst is a last-element match, and average is (n+1)/2. This expected count does not apply to arbitrary distributions, duplicate-heavy inputs or unsuccessful searches.',a,[],{visual:scanCaseGrowth(a.length)}));
 return done(frames,result);
},
recursiveSearchComparison(v){
 const a=csv(v.values,{empty:true}),target=num(v.target),frames=[];
 let index=0,count=0,result=-1;
 const stack=[];
 // Explicit simulated calls, not native execution or a VM stack capture.
 for(;;index++){
  stack.push(index);
  if(index<a.length)count++;
  const matched=index<a.length&&a[index]===target;
  frames.push(fr(`Call search(${index})`,index===a.length?'Empty suffix: return −1.':matched?'Equal: return this first index.':`Not equal; recurse on suffix beginning at ${index+1}.`,a,index<a.length?[index]:[],{headers:['Active frame','Index'],rows:stack.map((i,j)=>[j+1,i]),stage:`Call depth ${stack.length}` }));
  if(index===a.length||matched){result=matched?index:-1;break;}
 }
 const peak=stack.length;
 while(stack.length){
  const returning=stack.pop();
  frames.push(fr(`Return from search(${returning})`,`Propagate ${result}; remaining active calls: ${stack.length}.`,a,result<0?[]:[result],{headers:['Active frame','Index'],rows:stack.map((i,j)=>[j+1,i]),stage:'Unwind'}));
 }
 frames.push(fr('Compare iterative and recursive search',`Both inspect the same prefix and return ${result}. Both perform ${count} element equality checks. Iteration needs one active search frame; recursion reaches ${peak} active frames in this model without tail-call elimination.`,a,result<0?[]:[result],{headers:['Method','Value comparisons','Peak search frames'],rows:[['Iterative',count,1],['Recursive',count,peak]],stage:'Modeled counts, not VM measurements'}));
 frames.push(fr('Scale auxiliary call depth','For a missing target, recursive linear search also invokes the empty-suffix base case: n+1 active frames. The loop keeps one frame. This is analytical auxiliary storage in logical frames, not bytes or measured stack memory; tail-call elimination is not assumed.',a,[],{visual:recursiveSearchGrowth(a.length)}));
 return done(frames,result);
},
oddWindowCounts(v){
 const a=csv(v.values),k=num(v.k,0,32),frames=[],odd=x=>Math.abs(x)%2===1;
 const upper=predicateWindow(a,k,odd,'Odd count',frames,`At most ${k} odds`).total;
 const lower=predicateWindow(a,k-1,odd,'Odd count',frames,`At most ${k-1} odds`).total;
 frames.push(fr('Exactly by subtraction',`Every nonempty range counted by at most ${k} but not at most ${k-1} has exactly ${k} odd values.`,a,[],{headers:['Count','Subarrays'],rows:[['At most',upper],['Exactly',upper-lower]],stage:'Compare counts'}));
 return done(frames,[upper,upper-lower]);
},
binaryFlipWindow(v){
 const a=csv(v.values,{min:0,max:1}),k=num(v.k,0,32),frames=[];
 const {best,bestStart}=predicateWindow(a,k,x=>x===0,'Zero count',frames,'Flip budget');
 const range=Array.from({length:best},(_,i)=>bestStart+i),flips=range.filter(i=>a[i]===0);
 frames.push(fr('Earliest best range',best===0?'No nonempty window is feasible.':`Range ${bestStart}..${bestStart+best-1} has length ${best}; flip precisely the zero indices shown. Ties keep the earliest range.`,a,range,{
  headers:['Measure','Value'],rows:[['Length',best],['Flip indices',flips.length?flips.join(', '):'None']],stage:'Transfer: recover indices'
 }));
 return done(frames,best);
},
requiredSymbolsWindow(v){
 const size=num(v.size,3,4),a=csv(v.values,{min:0,max:size-1}),last=Array(size).fill(-1),frames=[];
 let total=0;
 for(let right=0;right<a.length;right++){
  const x=a[right];last[x]=right;
  const earliestLast=Math.min(...last),contribution=earliestLast+1;
  total+=contribution;
  const active=contribution?Array.from({length:right-earliestLast+1},(_,i)=>earliestLast+i):[];
  frames.push(fr(`Record last position of ${x}`,contribution?`All symbols appeared. Starts 0..${earliestLast} cover every required symbol through index ${right}; add ${contribution}, total ${total}.`:'At least one required symbol has not appeared; no valid start yet.',a,active,{
   headers:['Symbol','Last index'],rows:last.map((index,symbol)=>[symbol,index===-1?'Not seen':index]),stage:`Required symbols: ${size}; count ${total}`
  }));
 }
 return done(frames,total);
},
atMostDistinct(v){return distinctWindowModel(v,false)},
exactDistinct(v){return distinctWindowModel(v,true)},
scan(v){const a=csv(v.values),target=num(v.target),f=[];for(let i=0;i<a.length;i++){f.push(fr(`Inspect index ${i}`,`${a[i]} ${a[i]===target?'matches':'does not match'} ${target}.`,a,[i]));if(a[i]===target)return done(f,i)}return done(f,-1)},
frequency(v){const a=csv(v.values),m=new Map(),f=[];a.forEach((x,i)=>{m.set(x,(m.get(x)||0)+1);f.push(fr(`Count ${x}`,`Frequency of ${x}: ${m.get(x)}.`,a,[i],{rows:[...m].map(([key,count])=>[key,count]),headers:['Value','Count']}))});return done(f,Object.fromEntries(m))},
prefix(v){const a=csv(v.values),p=[0],f=[fr('Start with sentinel','P[0] = 0.',p)];a.forEach((x,i)=>{p.push(p.at(-1)+x);f.push(fr(`Include index ${i}`,`Add ${x} to the previous prefix.`,[...p],[i+1]))});const l=num(v.left,0,a.length-1),r=num(v.right,l,a.length-1),res=p[r+1]-p[l];f.push(fr('Query',`P[${r+1}] − P[${l}] = ${res}`,[...p],[l,r+1]));return done(f,res)},
difference(v){const n=num(v.n,1,MAX),d=Array(n+1).fill(0),f=[fr('Initialize','Difference array includes a sentinel.',[...d])];const updates=String(v.updates).trim()?String(v.updates).split(','):[];if(updates.length>16)throw Error('Use at most 16 updates.');for(const s of updates){const q=s.split(':');if(q.length!==3)throw Error('Use left:right:delta.');const l=num(q[0],0,n-1),r=num(q[1],l,n-1),x=num(q[2],-1000,1000);d[l]+=x;d[r+1]-=x;f.push(fr(`Range ${l}..${r}`,`Add ${x} at ${l}; subtract it at ${r+1}.`,[...d],[l,r+1]))}let sum=0;const a=[];for(let i=0;i<n;i++){sum+=d[i];a.push(sum);f.push(fr(`Reconstruct ${i}`,`Running sum = ${sum}.`,[...a],[i]))}return done(f,a)},
twoSum(v){const a=csv(v.values),target=num(v.target),f=[],m=new Map();for(let i=0;i<a.length;i++){const need=target-a[i];f.push(fr(`Find complement ${need}`,m.has(need)?'Complement already seen.':'Store current value after lookup.',a,[i],{headers:['Seen','Index'],rows:[...m]}));if(m.has(need))return done(f,[m.get(need),i]);if(!m.has(a[i]))m.set(a[i],i)}return done(f,null)},
twoPointers(v){const a=sorted(csv(v.values)),target=num(v.target),f=[];let l=0,r=a.length-1;while(l<r){const s=a[l]+a[r];f.push(fr(`Compare ${l} and ${r}`,`${a[l]} + ${a[r]} = ${s}. ${s===target?'Found.':s<target?'Move left rightward.':'Move right leftward.'}`,a,[l,r]));if(s===target)return done(f,[l,r]);s<target?l++:r--}return done(f,null)},
fixedWindow(v,minimum=false){
 const a=csv(v.values),k=num(v.k,1,a.length),f=[];
 const tie=minimum?String(v.tie):'earliest';
 if(!['earliest','latest'].includes(tie))throw Error('Choose earliest or latest.');
 let sum=a.slice(0,k).reduce((total,value)=>total+value,0),best=sum,bestStart=0;
 f.push(fr(`Window 0..${k-1}`,`First complete window: sum ${sum}; best ${best}.`,a,Array.from({length:k},(_,j)=>j)));
 for(let i=k;i<a.length;i++){
  const outgoing=i-k,previous=sum;
  sum-=a[outgoing];
  f.push(fr(`Remove index ${outgoing}`,`Remove ${a[outgoing]}: ${previous} - (${a[outgoing]}) = ${sum}. The window is incomplete; best remains ${best}.`,a,Array.from({length:k-1},(_,j)=>outgoing+1+j)));
  const remaining=sum;
  sum+=a[i];
  if(minimum?(sum<best||(tie==='latest'&&sum===best)):sum>best){best=sum;bestStart=outgoing+1;}
  f.push(fr(`Add index ${i}`,`Add ${a[i]}: ${remaining} + (${a[i]}) = ${sum}. The window is complete; best is ${best}.`,a,Array.from({length:k},(_,j)=>outgoing+1+j)));
 }
 if(minimum){
  f.at(-1).detail+=` The ${tie} minimum-sum window is ${bestStart}..${bestStart+k-1}, with sum ${best}. ${tie==='earliest'?'Only strictly smaller sums replace the best.':'Equal sums also replace the best.'}`;
  return done(f,[bestStart,best]);
 }
 f.at(-1).detail+=` The earliest maximum-sum window is ${bestStart}..${bestStart+k-1}. All windows have length ${k}, so the maximum average is exactly ${best}/${k}; compare sums before dividing.`;
 return done(f,best);
},
minimumFixedWindow(v){return E.fixedWindow(v,true)},
frequencyWindow(v){
 const a=csv(v.values),k=num(v.k,1,a.length),counts=new Map(),output=[],frames=[];
 const active=(left,right)=>Array.from({length:Math.max(0,right-left+1)},(_,i)=>left+i);
 const snap=(title,detail,left,right)=>frames.push(fr(title,detail,a,active(left,right),{headers:['Value','Count'],rows:[...counts].map(([value,count])=>[value,count]),stage:'Active window frequencies'}));
 for(let i=0;i<a.length;i++){
  if(i>=k){
   const old=a[i-k],remaining=counts.get(old)-1;
   if(remaining===0)counts.delete(old);else counts.set(old,remaining);
   snap('Remove outgoing',`Remove index ${i-k}, value ${old}; ${remaining===0?'its count reaches zero, so remove the key':`its count becomes ${remaining}`}.`,i-k+1,i-1);
  }
  const value=a[i],before=counts.get(value)||0;counts.set(value,before+1);
  snap('Add incoming',`Add index ${i}, value ${value}; count ${before} → ${before+1}.`,Math.max(0,i-k+1),i);
  if(i>=k-1){
   output.push(counts.size);
   snap('Record complete window',`This window has ${counts.size} distinct value(s). Results so far: ${output.join(', ')}.`,i-k+1,i);
  }
 }
 return done(frames,output);
},
signedWindowComparison(v){
 const a=csv(v.values),limit=num(v.k,-100000,100000),frames=[];
 const nonnegative=a.every(x=>x>=0);
 let left=0,sum=0,fast=0,exhaustive=0,updates=0,suffixAdds=0;
 const snapshot=(title,detail,right)=>frames.push(fr(title,detail,a,Array.from({length:Math.max(0,right-left+1)},(_,i)=>left+i),{
  headers:['Method','Best recorded length','Sum updates'],
  rows:[['Nonnegative-only rule',fast,updates],['Exhaustive signed search',exhaustive,suffixAdds]],
  stage:'Compare assumptions and counted sum updates',
 }));
 for(let right=0;right<a.length;right++){
  const previous=sum;sum+=a[right];updates++;
  snapshot('Expand right',`Add a[${right}] = ${a[right]}: ${previous} → ${sum}. ${a[right]<0?'Expansion decreased the sum: discarded starts may become feasible again.':'This expansion cannot decrease the sum.'}`,right);
  while(left<=right&&sum>limit){
   const removed=left,old=sum;sum-=a[left++];updates++;
   snapshot('Discard left',`Sum ${old} exceeds limit ${limit}. Remove a[${removed}] = ${a[removed]}: sum becomes ${sum}. ${a[removed]<0?'Removing a negative value increases the sum.':nonnegative?'Nonnegative input makes this discard permanent for future right endpoints.':'This discard is not guaranteed safe for signed input.'}`,right);
  }
  fast=Math.max(fast,right-left+1);
  let candidate=0;
  for(let start=right;start>=0;start--){candidate+=a[start];suffixAdds++;if(candidate<=limit)exhaustive=Math.max(exhaustive,right-start+1)}
  snapshot(`Compare through index ${right}`,`Nonnegative-only rule: length ${fast}; exhaustive signed search: length ${exhaustive}. ${nonnegative?'The nonnegative assumption holds.':fast!==exhaustive?'A discarded start was needed: the rule has missed a valid range.':'Agreement on this prefix does not validate the rule for signed values.'}`,right);
 }
 snapshot('Operation count and validity',`On this input the rule uses ${updates} additions/subtractions; exhaustive search uses ${suffixAdds} additions. These are counted model operations, not timings. For length n the rule takes n through 2n sum updates (O(n)); exhaustive search takes n(n+1)/2 (O(n²)). Both use O(1) auxiliary algorithm storage, excluding the input and recorded teaching trace. ${nonnegative?'Only the nonnegative assumption justifies the optimized result.':'Use the exhaustive answer for this signed input, even if the rule happens to agree.'}`,a.length-1);
 return done(frames,[fast,exhaustive]);
},
shortestPositiveWindow(v){
 const a=csv(v.values,{min:1}),target=num(v.target,1,100000),frames=[];
 let left=0,sum=0,best=a.length+1,bestStart=null;
 const active=right=>Array.from({length:Math.max(0,right-left+1)},(_,i)=>left+i);
 for(let right=0;right<a.length;right++){
  sum+=a[right];
  frames.push(fr('Expand',`Add index ${right}: sum ${sum}; target ${target}.`,a,active(right)));
  while(left<=right&&sum>=target){
   const length=right-left+1;
   if(length<best){best=length;bestStart=left}
   frames.push(fr('Record feasible window',`Sum ${sum} meets the target. Range ${left}..${right}, length ${length}; earliest shortest length ${best}.`,a,active(right)));
   const removed=left,old=sum;sum-=a[left++];
   frames.push(fr('Shrink',`Remove index ${removed}: ${old} − ${a[removed]} = ${sum}. Positive values make this sum decrease.`,a,active(right)));
  }
 }
 const result=bestStart===null?0:best;
 frames.push(fr('Shortest result',bestStart===null?'No nonempty range reaches the target.':`Earliest shortest range ${bestStart}..${bestStart+best-1} has length ${best}.`,a,bestStart===null?[]:Array.from({length:best},(_,j)=>bestStart+j)));
 return done(frames,result);
},
windowAverageThreshold(v){
 const a=csv(v.values),k=num(v.k,1,a.length),p=num(v.numerator,-10000,10000),q=num(v.denominator,1,10000),frames=[];
 let sum=0,count=0;
 for(let i=0;i<a.length;i++){
  sum+=a[i];
  if(i>=k)sum-=a[i-k];
  const left=Math.max(0,i-k+1),full=i>=k-1;
  if(full&&q*sum>=p*k)count++;
  const detail=full?`Sum ${sum}; compare ${q} × ${sum} = ${q*sum} with ${p} × ${k} = ${p*k}. ${q*sum>=p*k?'Meets':'Below'} the threshold; count ${count}.`:`Sum ${sum}; the window is not full yet.`;
  frames.push(fr(`End at index ${i}`,detail,a,Array.from({length:i-left+1},(_,j)=>left+j),{headers:['Measure','Value'],rows:[['Window sum',sum],['Required threshold',`${p}/${q}`],['Qualifying windows',count]],stage:'Exact threshold comparison'}));
 }
 return done(frames,count);
},
longestUniqueWindow(v){
 const a=csv(v.values),last=new Map(),frames=[];
 let left=0,best=0,bestStart=0;
 for(let right=0;right<a.length;right++){
  const x=a[right],previous=last.has(x)?last.get(x):-1,old=left;
  left=Math.max(left,previous+1);last.set(x,right);
  const length=right-left+1;if(length>best){best=length;bestStart=left}
  frames.push(fr(`Inspect index ${right}`,`Value ${x} was last at ${previous}. Left moves from ${old} to ${left} and never backward; current length ${length}, best ${best}.`,a,Array.from({length},(_,i)=>left+i),{headers:['Value','Last index'],rows:[...last].map(([value,index])=>[value,index]),stage:'Last seen positions'}));
 }
 frames.at(-1).detail+=` Earliest longest range is ${bestStart}..${bestStart+best-1}.`;
 return done(frames,best);
},
replacementBudgetWindow(v){
 const a=csv(v.values,{min:0,max:2}),k=num(v.k,0,32),counts=[0,0,0],frames=[];
 let left=0,best=0,bestStart=0;
 const active=right=>Array.from({length:Math.max(0,right-left+1)},(_,i)=>left+i);
 const snap=(title,detail,right)=>frames.push(fr(title,detail,a,active(right),{headers:['Symbol','Count'],rows:counts.map((count,index)=>[index,count]),stage:'Current symbol frequencies'}));
 for(let right=0;right<a.length;right++){
  counts[a[right]]++;
  snap('Expand',`Add symbol ${a[right]}. Replacements needed: ${right-left+1-Math.max(...counts)}; budget ${k}.`,right);
  while(right-left+1-Math.max(...counts)>k){
   const removed=left;counts[a[left++]]--;
   snap('Shrink',`Remove index ${removed}; recompute the most frequent symbol before checking again.`,right);
  }
  const length=right-left+1;if(length>best){best=length;bestStart=left}
  snap('Valid window',`Length ${length}; replace ${length-Math.max(...counts)} value(s). Best length ${best}.`,right);
 }
 frames.at(-1).detail+=` Earliest best range is ${bestStart}..${bestStart+best-1}.`;
 return done(frames,best);
},
fixedWindowBounds(v){
 const n=num(v.n,0,32),k=num(v.k,0,32),cells=Array.from({length:n},(_,i)=>i),frames=[],ranges=[];
 if(k===0||k>n){
  frames.push(fr('No valid nonempty window',k===0?'This source contract excludes zero-length windows.':`Length ${k} exceeds ${n} values.`,cells,[],{headers:['Start','End (exclusive)'],rows:[],stage:'Boundary'}));
  return done(frames,0);
 }
 for(let start=0;start<=n-k;start++){
  const end=start+k;ranges.push([start,end]);
  frames.push(fr(`Window [${start}, ${end})`,`Start ${start} is valid; end ${end} is exclusive. There are ${n}-${k}+1 = ${n-k+1} legal starts.`,cells,Array.from({length:k},(_,i)=>start+i),{headers:['Start','End (exclusive)'],rows:ranges.map(range=>[...range]),stage:'Half-open ranges'}));
 }
 return done(frames,n-k+1);
},
variableWindow(v){
 const a=csv(v.values,{min:0}),k=num(v.k,0,100000),f=[];
 let l=0,sum=0,best=0;
 const active=(r)=>Array.from({length:Math.max(0,r-l+1)},(_,j)=>l+j);
 for(let r=0;r<a.length;r++){
  sum+=a[r];
  f.push(fr('Expand',`Add index ${r}: ${a[r]}; sum ${sum}; limit ${k}. ${sum>k?'Shrink until valid.':'The window is valid.'}`,a,active(r)));
  while(l<=r&&sum>k){
   const removed=l,old=sum;
   sum-=a[l++];
   f.push(fr('Shrink',`Remove index ${removed}: ${old} - ${a[removed]} = ${sum}. Left is now ${l}.`,a,active(r)));
  }
  best=Math.max(best,r-l+1);
  f.push(fr('Valid window',`Sum ${sum} is at most ${k}. Length ${r-l+1}; best ${best}.`,a,active(r)));
 }
 return done(f,best);
},
kadane(v){const a=csv(v.values),f=[];let cur=a[0],best=cur;for(let i=0;i<a.length;i++){if(i)cur=Math.max(a[i],cur+a[i]);best=Math.max(best,cur);f.push(fr(`End at ${i}`,`Best ending here: ${cur}; global best: ${best}.`,a,[i]))}return done(f,best)},
binary(v){const a=sorted(csv(v.values)),target=num(v.target),f=[];let l=0,r=a.length-1;while(l<=r){const m=l+Math.floor((r-l)/2),x=a[m];f.push(fr(`Inspect midpoint ${m}`,`Search bounds ${l}..${r}; ${x===target?'match':x<target?'discard left half':'discard right half'}.`,a,[m]));if(x===target)return done(f,m);x<target?l=m+1:r=m-1}return done(f,-1)},
insertion(v){const a=csv(v.values),f=[fr('Initial array','Start with a sorted prefix of one element.',[...a])];for(let i=1;i<a.length;i++){const key=a[i];let j=i-1;while(j>=0&&a[j]>key){a[j+1]=a[j];f.push(fr('Shift larger element',`Hold ${key} separately; shift index ${j}.`,[...a],[j,j+1]));j--}a[j+1]=key;f.push(fr('Insert held value',`Sorted prefix ends at index ${i}.`,[...a],[j+1]))}return done(f,a)},
mergeSort(v){const a=csv(v.values),f=[];function sort(x){if(x.length<=1)return x;const m=Math.floor(x.length/2);f.push(fr('Split','Sort the two halves independently.',x,[m]));const l=sort(x.slice(0,m)),r=sort(x.slice(m));let i=0,j=0;const o=[];while(i<l.length||j<r.length)o.push(j>=r.length||i<l.length&&l[i]<=r[j]?l[i++]:r[j++]);f.push(fr('Merge sorted halves',`${l.join(', ')} + ${r.join(', ')}`,[...o]));return o}return done(f,sort(a))},
quickSort(v){const a=csv(v.values),f=[];function q(x){if(x.length<2)return x;const p=x[0],l=x.filter(i=>i<p),e=x.filter(i=>i===p),r=x.filter(i=>i>p);f.push(fr(`Partition around ${p}`,'Three groups: less, equal and greater.',[...l,...e,...r],e.map((_,i)=>l.length+i)));return [...q(l),...e,...q(r)]}const r=q(a);f.push(fr('Combine partitions','Sorted output.',r));return done(f,r)},
counting(v){const a=csv(v.values,{min:0,max:30}),counts=Array(Math.max(...a)+1).fill(0),f=[];a.forEach(x=>{counts[x]++;f.push(fr(`Count ${x}`,`Bucket ${x} now contains ${counts[x]} item(s).`,[...counts],[x]))});const r=counts.flatMap((c,i)=>Array(c).fill(i));f.push(fr('Emit sorted values','Repeat each value by its count.',r));return done(f,r)},
stack(v){const a=chars(v.text),st=[],f=[];const match={')':'(',']':'[','}':'{'};for(const c of a){if('([{'.includes(c)){st.push(c);f.push(fr(`Push ${c}`,'Opening delimiter waits for its match.',[...st],[st.length-1]))}else if(')]}'.includes(c)){if(st.at(-1)!==match[c]){f.push(fr(`Mismatch at ${c}`,'Top of stack is not the matching opener.',[...st]));return done(f,false)}st.pop();f.push(fr(`Match ${c}`,'Pop matching opener.',[...st]))}else throw Error('Use brackets only.')}return done(f,!st.length)},
nextGreater(v){const a=csv(v.values),s=[],r=a.map(()=>null),f=[];a.forEach((x,i)=>{while(s.length&&a[s.at(-1)]<x){const j=s.pop();r[j]=x;f.push(fr(`Resolve index ${j}`,`${x} is its next strictly greater value.`,a,[j,i],{headers:['Index','Next greater'],rows:r.map((y,k)=>[k,y??'—'])}))}s.push(i);f.push(fr(`Push index ${i}`,'Unresolved candidates remain in the stack.',a,[i],{headers:['Stack index'],rows:s.map(y=>[y])}))});return done(f,r)},
windowMax(v){
 const a=csv(v.values),k=num(v.k,1,a.length),q=[],result=[],frames=[];
 const snap=(title,detail,left,right)=>frames.push(fr(title,detail,a,Array.from({length:Math.max(0,right-left+1)},(_,j)=>left+j),{headers:['Candidate index','Candidate value'],rows:q.map(index=>[index,a[index]]),stage:'Decreasing deque'}));
 for(let i=0;i<a.length;i++){
  const left=Math.max(0,i-k+1);
  while(q.length&&q[0]<left){
   const expired=q.shift();
   snap('Expire candidate',`Index ${expired} lies outside the window and leaves the front.`,left,i-1);
  }
  while(q.length&&a[q.at(-1)]<=a[i]){
   const removed=q.pop();
   snap('Remove dominated candidate',`Index ${removed} has value ${a[removed]} ≤ ${a[i]}; the newer index lasts at least as long.`,left,i-1);
  }
  q.push(i);
  if(i>=k-1)result.push(a[q[0]]);
  snap(`Insert index ${i}`,`Candidate indices: ${q.join(', ')}; ${i>=k-1?'window maximum '+a[q[0]]:'window not full'}.`,left,i);
 }
 return done(frames,result);
},
intervals(v){const a=pairs(v.intervals).sort((x,y)=>x[0]-y[0]||x[1]-y[1]),r=[],f=[];for(const [l,h] of a){if(l>h)throw Error('Start must not exceed end.');const last=r.at(-1);if(last&&l<=last[1]){last[1]=Math.max(last[1],h);f.push(fr('Merge overlap',`Extend to ${last[1]}.`,[],[],{headers:['Start','End'],rows:r.map(x=>[...x])}))}else{r.push([l,h]);f.push(fr('New interval','No overlap with previous merged interval.',[],[],{headers:['Start','End'],rows:r.map(x=>[...x])}))}}return done(f,r)},
activity(v){const a=pairs(v.intervals).sort((x,y)=>x[1]-y[1]||x[0]-y[0]),r=[],f=[];let end=-Infinity;for(const [l,h] of a){if(l>=h)throw Error('Activity needs positive duration.');const take=l>=end;if(take){r.push([l,h]);end=h}f.push(fr(take?'Choose activity':'Skip activity',`[${l}, ${h}) ${take?'fits after previous finish':'overlaps previous choice'}.`,[],[],{headers:['Selected start','Selected finish'],rows:r.map(x=>[...x])}))}return done(f,r)},
sweep(v){const a=pairs(v.intervals),ev=[];for(const [l,r] of a){if(l>=r)throw Error('Use positive half-open intervals.');ev.push([l,1],[r,-1])}ev.sort((x,y)=>x[0]-y[0]||x[1]-y[1]);let c=0,best=0;const f=[];for(const [t,d] of ev){c+=d;best=Math.max(c,best);f.push(fr(`Time ${t}`,`${d===1?'Start':'End'}: active ${c}, maximum ${best}.`,[c,best],[0]))}return done(f,best)},
subsets(v){const a=csv(v.values,{limit:5,empty:true}),f=[],r=[];for(let mask=0;mask<2**a.length;mask++){const selected=a.filter((_,i)=>mask&(1<<i));r.push(selected);f.push(fr(`Mask ${mask.toString(2).padStart(a.length,'0')}`,'Each set bit includes its element.',a,a.map((_,i)=>i).filter(i=>mask&(1<<i))))}return done(f,r)},
graphTraversal(v,depth=false){const {n,edges}=graph(v),start=num(v.start,0,n-1),adj=Array.from({length:n},()=>[]);for(const [a,b] of edges){adj[a].push(b);adj[b].push(a)}adj.forEach(x=>x.sort((a,b)=>a-b));const seen=new Set([start]),q=[start],order=[],dist=Array(n).fill(null),f=[];dist[start]=0;while(q.length){const x=depth?q.pop():q.shift();order.push(x);const neighbors=depth?[...adj[x]].reverse():adj[x];for(const y of neighbors)if(!seen.has(y)){seen.add(y);dist[y]=dist[x]+1;q.push(y)}f.push(fr(`Visit ${x}`,`${depth?'Stack':'Queue'}: ${q.join(', ')||'empty'}.`,order,[order.length-1],{graph:{n,edges,active:x,visited:[...seen]},headers:['Vertex','Depth / distance'],rows:dist.map((d,i)=>[i,d??'—'])}))}return done(f,depth?order:{order,distance:dist})},
topo(v){const {n,edges}=graph(v),adj=Array.from({length:n},()=>[]),d=Array(n).fill(0),q=[],r=[],f=[];for(const [a,b] of edges){adj[a].push(b);d[b]++}d.forEach((x,i)=>{if(!x)q.push(i)});while(q.length){q.sort((a,b)=>a-b);const x=q.shift();r.push(x);for(const y of adj[x])if(--d[y]===0)q.push(y);f.push(fr(`Emit ${x}`,`Zero-indegree queue: ${q.join(', ')||'empty'}.`,[...d],[x],{graph:{n,edges,active:x,visited:[...r],directed:true}}))}if(r.length!==n){f.push(fr('Cycle detected','Some vertices still have positive indegree.',d));return done(f,null)}return done(f,r)},
dijkstra(v){const {n,edges}=graph(v,true),start=num(v.start,0,n-1),d=Array(n).fill(Infinity),seen=new Set(),f=[];d[start]=0;for(let step=0;step<n;step++){let x=-1;for(let i=0;i<n;i++)if(!seen.has(i)&&(x<0||d[i]<d[x]))x=i;if(x<0||!Number.isFinite(d[x]))break;seen.add(x);for(const [a,b,w] of edges)if(a===x&&!seen.has(b))d[b]=Math.min(d[b],d[x]+w);f.push(fr(`Finalize ${x}`,'Relax outgoing edges; finalized shortest distance cannot improve.',d.map(x=>Number.isFinite(x)?x:'∞'),[x],{graph:{n,edges,active:x,visited:[...seen],directed:true}}))}return done(f,d.map(x=>Number.isFinite(x)?x:null))},
unionFind(v){const {n,edges}=graph(v),p=Array.from({length:n},(_,i)=>i),size=Array(n).fill(1),f=[];function root(x){while(p[x]!==x){p[x]=p[p[x]];x=p[x]}return x}for(const [a,b] of edges){let x=root(a),y=root(b);if(x!==y){if(size[x]<size[y])[x,y]=[y,x];p[y]=x;size[x]+=size[y]}f.push(fr(`Union ${a}, ${b}`,x===y?'Already connected.':`Attach root ${y} to ${x}.`,[...p],[a,b]))}return done(f,p.map((_,i)=>root(i)))},
stairs(v){const n=num(v.n,0,24),d=[1],f=[fr('Base case','One way to climb zero steps.',[1])];if(n>=1)d.push(1);for(let i=2;i<=n;i++){d.push(d[i-1]+d[i-2]);f.push(fr(`Compute ways(${i})`,`Add ${d[i-1]} + ${d[i-2]}.`,[...d],[i]))}return done(f,d[n])},
knapsack(v){const cap=num(v.capacity,0,24),a=pairs(v.items,{min:0,max:100,limit:10}),dp=Array(cap+1).fill(0),f=[fr('Empty selection','All capacities begin with value zero.',[...dp])];for(const [w,val] of a){if(w<1)throw Error('Item weight must be positive.');for(let c=cap;c>=w;c--)dp[c]=Math.max(dp[c],dp[c-w]+val);f.push(fr(`Consider item (${w}, ${val})`,'Update capacities right to left to avoid taking item twice.',[...dp]))}return done(f,dp[cap])},
coins(v){const a=csv(v.coins,{min:1,max:100,limit:12}),n=num(v.amount,0,32),dp=Array(n+1).fill(Infinity),f=[];dp[0]=0;for(let x=0;x<=n;x++){if(x)for(const c of a)if(c<=x)dp[x]=Math.min(dp[x],dp[x-c]+1);f.push(fr(`Amount ${x}`,Number.isFinite(dp[x])?`Minimum coins ${dp[x]}.`:'Amount not reachable.',dp.slice(0,x+1).map(x=>Number.isFinite(x)?x:'∞'),[x]))}return done(f,Number.isFinite(dp[n])?dp[n]:null)},
stringDP(v,edit=false){const a=chars(v.a,12),b=chars(v.b,12),dp=Array.from({length:a.length+1},()=>Array(b.length+1).fill(0)),f=[];if(edit){for(let i=0;i<=a.length;i++)dp[i][0]=i;for(let j=0;j<=b.length;j++)dp[0][j]=j}for(let i=1;i<=a.length;i++){for(let j=1;j<=b.length;j++){dp[i][j]=edit?Math.min(dp[i-1][j]+1,dp[i][j-1]+1,dp[i-1][j-1]+(a[i-1]!==b[j-1])):a[i-1]===b[j-1]?dp[i-1][j-1]+1:Math.max(dp[i-1][j],dp[i][j-1])}f.push(fr(`Process prefix length ${i}`,`Compare ${a[i-1]} against the second string.`,[],[],{headers:['Prefix', '∅',...b],rows:dp.slice(0,i+1).map((r,k)=>[k?a[k-1]:'∅',...r])}))}return done(f,dp[a.length][b.length])},
lis(v){const a=csv(v.values),tails=[],f=[];a.forEach((x,i)=>{let l=0,r=tails.length;while(l<r){const m=(l+r)>>1;tails[m]<x?l=m+1:r=m}tails[l]=x;f.push(fr(`Process ${x}`,`Smallest known tails: ${tails.join(', ')}. Length ${tails.length}.`,a,[i],{headers:['Length','Tail'],rows:tails.map((y,k)=>[k+1,y])}))});return done(f,tails.length)},
grid(v){const r=num(v.rows,1,8),c=num(v.cols,1,8),d=Array.from({length:r},()=>Array(c).fill(0)),f=[];for(let i=0;i<r;i++){for(let j=0;j<c;j++){d[i][j]=i===0||j===0?1:d[i-1][j]+d[i][j-1]}f.push(fr(`Fill row ${i}`,'Each interior cell adds above and left.',[],[],{headers:Array.from({length:c},(_,k)=>String(k)),rows:d.slice(0,i+1).map(x=>[...x])}))}return done(f,d[r-1][c-1])},
gcd(v){let a=num(v.a,0,100000),b=num(v.b,0,100000),f=[];if(!a&&!b)throw Error('At least one value must be positive.');const original=[a,b];while(b){const r=a%b;f.push(fr(`Remainder ${r}`,`${a} mod ${b} = ${r}; next pair (${b}, ${r}).`,[a,b,r],[2]));[a,b]=[b,r]}f.push(fr('Stop',`GCD is ${a}.`,[a,0],[0]));return done(f,{gcd:a,lcm:original[0]*original[1]/a})},
sieve(v){const n=num(v.n,2,64),prime=Array(n+1).fill(true),f=[];prime[0]=prime[1]=false;for(let p=2;p*p<=n;p++)if(prime[p]){const marked=[];for(let k=p*p;k<=n;k+=p){prime[k]=false;marked.push(k)}f.push(fr(`Mark multiples of ${p}`,`New step marks ${marked.join(', ')}.`,Array.from({length:n-1},(_,i)=>prime[i+2]?i+2:'×'),marked.map(x=>x-2)))}return done(f,prime.flatMap((x,i)=>x?[i]:[]))},
bits(v){const a=num(v.a,0,255),b=num(v.b,0,255),op=String(v.op),fn={AND:(a,b)=>a&b,OR:(a,b)=>a|b,XOR:(a,b)=>a^b}[op];if(!fn)throw Error('Choose a bitwise operation.');const r=fn(a,b),str=x=>x.toString(2).padStart(8,'0');return done([fr('Align bits',`${op} operates at matching bit positions.`,[],[],{headers:['Operand',...Array.from({length:8},(_,i)=>String(7-i))],rows:[['A',...str(a)],['B',...str(b)]]}),fr('Result',`${r} in decimal.`,Array.from(str(r)))],r)},
mod(v){const a=num(v.a),b=num(v.b,1,100000),r=((a%b)+b)%b;return done([fr('Divide into groups',`${a} = ${b} × ${Math.floor(a/b)} + ${r}.`,[a,b,r],[2])],r)},
kmp(v){const t=chars(v.text,64),p=chars(v.pattern,16);if(!p.length)throw Error('Pattern cannot be empty.');const pi=Array(p.length).fill(0),f=[],hits=[];for(let i=1,j=0;i<p.length;i++){while(j&&p[i]!==p[j])j=pi[j-1];if(p[i]===p[j])j++;pi[i]=j;f.push(fr(`Prefix at ${i}`,`Longest proper matching prefix length ${j}.`,[...pi],[i]))}for(let i=0,j=0;i<t.length;i++){while(j&&t[i]!==p[j])j=pi[j-1];if(t[i]===p[j])j++;if(j===p.length){hits.push(i-p.length+1);j=pi[j-1]}f.push(fr(`Scan text ${i}`,`Current matched prefix length ${j}; matches at ${hits.join(', ')||'none'}.`,t,[i]))}return done(f,hits)},
page(v){const cap=num(v.capacity,1,8),a=csv(v.refs,{min:0,max:100}),policy=String(v.policy),q=[],f=[];if(!['FIFO','LRU'].includes(policy))throw Error('Choose FIFO or LRU.');let misses=0;for(const x of a){const i=q.indexOf(x);let detail;if(i>=0){detail='Hit';if(policy==='LRU'){q.splice(i,1);q.push(x)}}else{misses++;detail='Miss';if(q.length===cap)detail+=`; evict ${q.shift()}`;q.push(x)}f.push(fr(`Reference ${x}`,`${detail}. Faults so far: ${misses}.`,[...q],q.includes(x)?[q.indexOf(x)]:[]))}return done(f,{faults:misses,frames:[...q]})},
schedule(v){const a=csv(v.bursts,{min:1,max:25,limit:8}),policy=String(v.policy),q=a.map((_,i)=>i),remain=[...a],finish=Array(a.length).fill(0),events=[],f=[];let time=0;if(!['FCFS','SJF','RR'].includes(policy))throw Error('Choose scheduling policy.');if(policy==='SJF')q.sort((i,j)=>a[i]-a[j]||i-j);const quantum=policy==='RR'?num(v.quantum,1,25):25;while(q.length){const i=q.shift(),t=policy==='RR'?Math.min(remain[i],quantum):remain[i];events.push([`P${i}`,time,time+t]);time+=t;remain[i]-=t;if(remain[i])q.push(i);else finish[i]=time;f.push(fr(`Run P${i}`,`Time ${time}; remaining CPU bursts below. All arrive at 0.`,[...remain],[i],{headers:['Process','Start','Finish'],rows:events.map(x=>[...x])}))}return done(f,{completion:finish,waiting:finish.map((x,i)=>x-a[i])})},
subnet(v){const p=num(v.prefix,0,32),oct=String(v.ip).split('.');if(oct.length!==4)throw Error('Use an IPv4 address.');const a=oct.map(x=>num(x,0,255)),n=a.reduce((s,x)=>s*256+x,0),block=2**(32-p),start=Math.floor(n/block)*block,end=start+block-1,ip=x=>[24,16,8,0].map(s=>Math.floor(x/2**s)%256).join('.');return done([fr('Host bits',`${32-p} bits; block size ${block}.`,[p,32-p,block]),fr('Network range',`${ip(start)} through ${ip(end)}.`,[],[],{headers:['Network','Last address','Total'],rows:[[ip(start),ip(end),block]]})],{network:ip(start),last:ip(end),total:block})},
percent(v){const base=decimal(v.base,0),rates=csv(v.rates,{min:-100,max:1000,limit:8}),f=[];let n=base;rates.forEach(r=>{n*=1+r/100;f.push(fr(`Apply ${r}%`,`Multiply by ${1+r/100}; new value ${Number(n.toFixed(6))}.`,[Number(n.toFixed(6))],[0]))});return done(f,Number(n.toFixed(6)))},
weighted(v){const a=pairs(v.items,{min:0,max:100000,limit:12}),f=[];let s=0,w=0;for(const [value,weight] of a){if(!weight)throw Error('Weights must be positive.');s+=value*weight;w+=weight;f.push(fr('Add group',`Weighted total ${s}; total weight ${w}.`,[s,w]))}if(!w)throw Error('Enter groups.');return done(f,s/w)},
work(v){const a=decimal(v.a,0.001),b=decimal(v.b,0.001),drain=String(v.mode)==='drain',rate=1/a+(drain?-1:1)/b;if(!['add','drain'].includes(String(v.mode)))throw Error('Choose add or drain.');if(rate<=0)throw Error('Net rate must be positive to finish.');return done([fr('Convert times to rates','One job divided by each worker’s completion time.',[Number((1/a).toFixed(6)),Number((1/b).toFixed(6))]),fr('Combine rates',`Net rate ${Number(rate.toFixed(6))}; invert for time.`,[Number((1/rate).toFixed(6))],[0])],1/rate)},
directions(v){let x=0,y=0;const f=[];const s=String(v.moves).split(',');if(s.length>16)throw Error('Use at most 16 movements.');for(const move of s){const tokens=move.trim().toUpperCase().split(':');if(tokens.length!==2)throw Error('Use direction:distance.');const [d,n]=tokens;const val=num(n,0,100);if(!['N','S','E','W'].includes(d))throw Error('Use N:3,E:4 etc.');if(d==='N')y+=val;if(d==='S')y-=val;if(d==='E')x+=val;if(d==='W')x-=val;f.push(fr(`Move ${d} ${val}`,`Position (${x}, ${y}).`,[x,y],[],{coordinate:{x,y}}))}return done(f,{x,y,distance:Math.hypot(x,y)})},
truth(v){if(!['true','false'].includes(String(v.a))||!['true','false'].includes(String(v.b)))throw Error('Choose true or false.');const a=String(v.a)==='true',b=String(v.b)==='true',op=String(v.op);if(!['AND','OR','XOR'].includes(op))throw Error('Choose Boolean operator.');const r=op==='AND'?a&&b:op==='OR'?a||b:a!==b;return done([fr('Evaluate operands','Boolean values are true or false.',[a,b]),fr('Apply operator',`${a} ${op} ${b} = ${r}.`,[r],[0])],r)},
loop(v){const start=num(v.start,-20,20),stop=num(v.stop,-20,40),step=num(v.step,-10,10),f=[],a=[];if(step===0)throw Error('Step cannot be zero.');for(let i=start;step>0?i<stop:i>stop;i+=step){a.push(i);if(a.length>MAX)throw Error('Use a range with at most 32 visits.');f.push(fr(`Visit ${i}`,`Exclusive stop ${stop}; next value ${i+step}.`,[...a],[a.length-1]))}return done(f,a)},
pythonGenerator(v){
 const values=csv(v.values,{min:-10000,max:10000,limit:MAX,empty:true}),requests=num(v.requests,0,64),mode=String(v.mode??'generator');
 if(!['generator','list'].includes(mode))throw Error('Choose generator or list mode.');
 const isGenerator=mode==='generator',yielded=[],frames=[];
 frames.push(fr(isGenerator?'Call nums()':'Materialize list',isGenerator?'Calling a generator creates its iterator; the body has not run and no yield expression has been evaluated.':'A list evaluates and retains every item before the first request.',[],[],{headers:['State','Values evaluated','Materialized items'],rows:[[isGenerator?'not started':'list ready',isGenerator?0:values.length,isGenerator?0:values.length]]}));
 let stopped=false;
 for(let request=0;request<requests;request++){
  if(request<values.length){
   const value=values[request];yielded.push(value);
   frames.push(fr(`Request next ${request+1}`,isGenerator?`Resume execution, yield ${value}, then suspend at the next yield point.`:`Read item ${request+1} from the already materialized list; no value is generated on demand.`,[],[],{headers:['Returned','Values evaluated','Retained list items','Iterator state'],rows:[[value,isGenerator?request+1:values.length,isGenerator?0:values.length,isGenerator?'suspended at yield':'reading list']]}));
  }else{
   stopped=true;
   frames.push(fr(`Request next ${request+1}`,'No item remains. Python signals StopIteration; it does not return a value or restart automatically.',[],[],{headers:['Returned','Values evaluated','Retained list items','Iterator state'],rows:[['StopIteration',values.length,isGenerator?0:values.length,'exhausted']]}));
  }
 }
 frames.push(fr('Inspect iteration',`${yielded.length} value(s) returned across ${requests} request(s).${stopped?' Further next calls remain exhausted.':''}`,[],[],{headers:['Strategy','Values returned','StopIteration observed','List items retained'],rows:[[mode,yielded.length,stopped?'yes':'no',isGenerator?0:values.length]]}));
 return done(frames,{mode,requested:requests,yielded,stopIteration:stopped,retainedListItems:isGenerator?0:values.length});
},
aggregate(v){const a=csv(v.values),op=String(v.op),f=[];if(!['sum','product','count even','maximum'].includes(op))throw Error('Choose operation.');let total=op==='product'?1:op==='maximum'?-Infinity:0;for(let i=0;i<a.length;i++){const x=a[i];total=op==='product'?total*x:op==='maximum'?Math.max(total,x):op==='count even'?total+(x%2===0?1:0):total+x;if(!Number.isSafeInteger(total))throw Error('Use smaller numbers.');f.push(fr(`Process ${x}`,`Running ${op}: ${total}.`,a,[i],{headers:['Accumulator'],rows:[[total]]}))}return done(f,total)},
sqlFilter(v){const a=pairs(v.rows,{min:-1000,max:100000}),threshold=num(v.threshold,-1000,100000),op=String(v.op);if(!['>','>=','='].includes(op))throw Error('Choose comparison.');const r=[],f=[];for(const [id,x] of a){const keep=op==='>'?x>threshold:op==='>='?x>=threshold:x===threshold;if(keep)r.push([id,x]);f.push(fr(`Row ${id}`,`${x} ${op} ${threshold}: ${keep?'TRUE; keep':'FALSE; discard'}.`,[],[],{headers:['ID','Value'],rows:r.map(x=>[...x])}))}return done(f,r)},
sqlGroup(v){
 const bySum=v.sumThreshold!==undefined,byAverage=v.avgThreshold!==undefined,useWhere=v.whereStatus!==undefined;
 if(bySum&&byAverage)throw Error('Choose one aggregate filter.');
 let inputRows=[],frames=[];
 if(useWhere){
  const selected=String(v.whereStatus).trim().toLowerCase();
  if(!['paid','unpaid'].includes(selected))throw Error('Choose paid or unpaid for the WHERE status.');
  const raw=String(v.rows).trim();
  if(!raw)throw Error('Enter at least one customer:amount:status row.');
  const parts=raw.split(',');
  if(parts.length>MAX)throw Error(`Use at most ${MAX} rows.`);
  const records=parts.map(part=>{
   const fields=part.split(':');
   if(fields.length!==3)throw Error('Use customer:amount:paid or customer:amount:unpaid rows.');
   const customer=num(fields[0],-10000,10000),amount=num(fields[1],-1000,100000),status=String(fields[2]).trim().toLowerCase();
   if(!['paid','unpaid'].includes(status))throw Error('Each row status must be paid or unpaid.');
   return {customer,amount,status};
  });
  inputRows=records.filter(row=>row.status===selected).map(row=>[row.customer,row.amount]);
  frames.push(fr('WHERE',`Keep rows where status = '${selected}' before grouping.`,[],[],{
   headers:['Customer','Amount','Status','WHERE'],
   rows:records.map(row=>[row.customer,row.amount,row.status,row.status===selected?'keep':'filter out']),
  }));
 }else{
  inputRows=pairs(v.rows,{min:-1000,max:100000}).map(([key,value])=>[key,value]);
 }
 const m=new Map(),f=frames,hasHaving=bySum||byAverage||v.minCount!==undefined;
 const threshold=byAverage?decimal(v.avgThreshold,-1000,100000):bySum?num(v.sumThreshold,-32000,3200000):v.minCount!==undefined?num(v.minCount,1,32):undefined;
 const headers=byAverage?['Group','Count','Sum','Average']:['Group','Count','Sum'];
 const rows=()=>[...m].map(([key,[count,sum]])=>byAverage?[key,count,sum,sum/count]:[key,count,sum]);
 for(const [key,value] of inputRows){
  const old=m.get(key)||[0,0];
  m.set(key,[old[0]+1,old[1]+value]);
  f.push(fr(`Group ${key}`,'Accumulate count and sum after WHERE filtering.',[],[],{headers,rows:rows()}));
 }
 const result=[...m].filter(([,aggregate])=>!hasHaving?true:byAverage?aggregate[1]/aggregate[0]>=threshold:bySum?aggregate[1]>threshold:aggregate[0]>=threshold)
  .map(([key,[count,sum]])=>byAverage?[key,count,sum,sum/count]:[key,count,sum]);
 const rule=!hasHaving?'no HAVING filter; keep every nonempty group':byAverage?`average at least ${threshold}`:bySum?`sum greater than ${threshold}`:`count at least ${threshold}`;
 f.push(fr('HAVING',`Keep groups with ${rule}.`,[],[],{headers,rows:result}));
 return done(f,result)
},
sqlJoin(v){
 const selfManager=v.employees!==undefined,composite=String(v.keyMode??'single')==='composite',predicate=String(v.predicate??'equality'),mode=String(v.mode);
 if(!['INNER','LEFT','RIGHT','FULL','CROSS'].includes(mode))throw Error('Choose join mode.');
 const keyValues=value=>{const raw=String(value).trim();if(!raw)return [];const entries=raw.split(',').map(item=>item.trim());if(entries.length>12)throw Error('Use at most 12 rows.');if(entries.some(item=>!item))throw Error('Each join input row needs a key.');return entries.map(item=>/^[+-]?[0-9]+$/.test(item)?num(item,-10000,10000):item)};
 const onFilter=v.onStatus!==undefined||v.minimumRightAmount!==undefined;
 if(!['equality','range'].includes(predicate))throw Error('Choose equality or range matching.');
 if(composite&&predicate==='range')throw Error('Choose either composite-key or range matching.');
 if(selfManager&&(composite||predicate!=='equality'))throw Error('Self-manager joins use employee IDs as equality keys.');
 if(onFilter&&(v.onStatus===undefined||v.minimumRightAmount===undefined))throw Error('Set both ON status and amount conditions.');
 if(onFilter&&(composite||predicate!=='equality'))throw Error('Status and amount ON filters require scalar equality keys.');
 const employeeRecords=selfManager?(()=>{
  const raw=String(v.employees).trim();
  if(!raw)throw Error('Enter employee:id:manager-id:name rows.');
  const rows=raw.split(',');
  if(rows.length>MAX)throw Error(`Use at most ${MAX} employees.`);
  const records=rows.map(value=>{
   const fields=value.split(':');
   if(fields.length!==3)throw Error('Use employee-id:manager-id-or-NULL:name rows.');
   const id=num(fields[0],-10000,10000),rawManager=String(fields[1]).trim(),managerId=rawManager.toUpperCase()==='NULL'?null:num(rawManager,-10000,10000),name=String(fields[2]).trim();
   if(!name)throw Error('Each employee needs a name.');
   return {id,managerId,name};
  });
  if(new Set(records.map(record=>record.id)).size!==records.length)throw Error('Employee IDs must be unique.');
  return records;
 })():[];
 const left=selfManager?employeeRecords:composite?pairs(v.left,{limit:12,min:-10000,max:10000}):keyValues(v.left);
 const onStatus=String(v.onStatus??'').trim(),minimumRightAmount=onFilter?num(v.minimumRightAmount,-1000,100000):undefined;
 const rightRecords=onFilter?(()=>{
  const raw=String(v.right).trim();
  if(!raw)throw Error('Enter at least one customer:amount:status order row.');
  const rows=raw.split(',');
  if(rows.length>MAX)throw Error(`Use at most ${MAX} rows.`);
  return rows.map(value=>{
   const fields=value.split(':');
   if(fields.length!==3)throw Error('Use customer:amount:status order rows.');
   const customer=num(fields[0],-10000,10000),rawAmount=String(fields[1]).trim(),amount=rawAmount.toUpperCase()==='NULL'?null:num(rawAmount,-1000,100000),status=String(fields[2]).trim();
   if(!status)throw Error('Each order needs a status.');
   return {customer,amount,status};
  });
 })():[];
 if(onFilter&&!onStatus)throw Error('Choose a non-empty ON status.');
 const right=selfManager?employeeRecords.map(record=>record.id):onFilter?rightRecords.map(record=>record.customer):composite||predicate==='range'?pairs(v.right,{limit:12,min:-10000,max:10000}):keyValues(v.right);
 if(predicate==='range'&&right.some(([low,high])=>low>=high))throw Error('Each range must have low < high.');
 if(onFilter&&mode==='CROSS')throw Error('CROSS does not apply an ON relationship filter.');
 const placement=v.filterPlacement,rawNullFilter=v.whereRightIsNull;
 if(placement!==undefined&&(mode!=='LEFT'||!['ON','WHERE'].includes(placement)))throw Error('Choose ON or WHERE for the LEFT JOIN filter.');
 if(rawNullFilter!==undefined&&!['true','false'].includes(String(rawNullFilter)))throw Error('Choose true or false for the right-key NULL filter.');
 const whereRightIsNull=String(rawNullFilter??'false')==='true';
 if(whereRightIsNull&&(placement!=='WHERE'||onFilter))throw Error('Right-key IS NULL requires a WHERE filter without order status/amount filters.');
 if((composite||predicate==='range')&&placement!==undefined)throw Error('Composite-key and range joins do not use the scalar right-key filter.');
 if(onFilter&&placement!==undefined&&!['ON','WHERE'].includes(placement))throw Error('Choose ON or WHERE for the status and amount conditions.');
 const minimum=placement===undefined||onFilter||whereRightIsNull?0:num(v.minimumRightKey,-10000,10000);
 const rightValues=selfManager?employeeRecords.map(record=>[record.id,record.name]):onFilter?rightRecords.map(record=>[record.customer,record.amount,record.status]):right;
 const frames=[],usedRight=new Set();
 let joined=[];
 const matches=(leftKey,rightKey)=>selfManager?leftKey.managerId!==null&&leftKey.managerId===rightKey:composite?leftKey[0]===rightKey[0]&&leftKey[1]===rightKey[1]:predicate==='range'?leftKey>=rightKey[0]&&leftKey<rightKey[1]:leftKey===rightKey;
 const onKeeps=index=>!onFilter||placement==='WHERE'||(rightRecords[index].status===onStatus&&rightRecords[index].amount!==null&&rightRecords[index].amount>=minimumRightAmount);
 const keyLabel=key=>selfManager?key.id+' (manager '+(key.managerId===null?'NULL':key.managerId)+')':Array.isArray(key)?key.join(':'):key;
 const emit=(leftIndex,rightIndex)=>joined.push({
  id:`${leftIndex===null?'–':'L'+(leftIndex+1)} / ${rightIndex===null?'–':'R'+(rightIndex+1)}`,
  values:[leftIndex===null?null:selfManager?[left[leftIndex].id,left[leftIndex].name]:left[leftIndex],rightIndex===null?null:rightValues[rightIndex]],
 });
 const frame=(title,detail,stage)=>fr(title,detail,[],[],{
  headers:selfManager?['Employee','Manager']:onFilter?['Customer ID','Order (customer, amount, status)']:['Left key','Right key'],
  rows:joined.map(row=>row.values),rowIds:joined.map(row=>row.id),stage,
 });
 if(onFilter)frames.push(fr(placement==='WHERE'?'WHERE candidates':'ON',`Evaluate customer ID with status = '${onStatus}' and amount >= ${minimumRightAmount}; NULL amount is not TRUE.${placement==='WHERE'?' Unmatched left rows are removed by the later WHERE.':' Only qualifying orders match; unmatched customers remain.'}`,[],[],{
  headers:['Order customer','Amount','Status',placement==='WHERE'?'WHERE check':'ON'],
  rows:rightRecords.map((record,index)=>[record.customer,record.amount,record.status,onKeeps(index)?'keep match':'filter out']),
 }));
 left.forEach((key,leftIndex)=>{
  const start=joined.length;
  right.forEach((rightKey,rightIndex)=>{
   if((mode==='CROSS'||matches(key,rightKey))&&onKeeps(rightIndex)&&(placement!=='ON'||rightKey>=minimum)){
    emit(leftIndex,rightIndex);
    usedRight.add(rightIndex);
   }
  });
  const count=joined.length-start;
  const preserved=count===0&&['LEFT','FULL'].includes(mode);
  if(preserved)emit(leftIndex,null);
  const detail=count>0?'Emit '+count+' matching row(s)'+(onFilter?' after the ON status and amount conditions':predicate==='range'?'; keep score >= low and < high':'')+'.':preserved?'No right row satisfies ON. Keep the left row with NULL on the right.':'No right match.';
  frames.push(frame('Process L'+(leftIndex+1)+' (key '+keyLabel(key)+')',detail,'join'));
 });
 if(['RIGHT','FULL'].includes(mode))right.forEach((_,index)=>{if(!usedRight.has(index))emit(null,index)});
 if(placement==='WHERE'){
  const before=joined.length;
  joined=joined.filter(({values:[,rightValue]})=>whereRightIsNull?rightValue===null:onFilter?rightValue!==null&&rightValue[2]===onStatus&&rightValue[1]!==null&&rightValue[1]>=minimumRightAmount:rightValue!==null&&rightValue>=minimum);
  const explanation=whereRightIsNull?'Keep only rows where the non-null right key IS NULL; matched rows are discarded.':onFilter?'Remove rows without a paid order of at least '+minimumRightAmount+'. Unmatched left rows and NULL amounts are not TRUE.':'Remove '+(before-joined.length)+' row(s). WHERE keeps only TRUE. Comparing NULL to '+minimum+' yields UNKNOWN.';
  frames.push(frame('Apply WHERE',explanation,'filter'));
 }
 frames.push(frame('Join result',joined.length+' row(s).','result'));
 return done(frames,joined.map(row=>row.values));
},
};
E.bfs=v=>E.graphTraversal(v,false);E.dfs=v=>E.graphTraversal(v,true);E.lcs=v=>E.stringDP(v,false);E.edit=v=>E.stringDP(v,true);
Object.assign(E,advanced);
Object.assign(E,backtracking);
Object.assign(E,sqlModels);
Object.assign(E,sqlProjectionModels);
Object.assign(E,representation);
Object.assign(E,oopModels);
Object.assign(E,osModels);
Object.assign(E,cnModels);
Object.assign(E,interviewModels);
Object.assign(E,gitSeModels);
Object.assign(E,dbmsModels);
Object.assign(E,translationUnits);
Object.assign(E,cppObjectLifetime);
Object.assign(E,{dnsResolution});
Object.assign(E,cIntegerPromotions);
Object.assign(E,breakEvenModels);
Object.assign(E,referenceSemantics);
Object.assign(E,agreementModels,constraintModels,dataSufficiencyModels,divisibilityModels);
Object.assign(E,createFactorRelationModels(E.gcd));
Object.assign(E,modularArithmeticModels,rationalQuantityModels,sequenceReasoningModels,syllogismModels,unitCostModels,verbalEvidenceModels);
Object.assign(E,{prefixParityQueries,weightedPrefixQueries,countPrefixesBelow,firstPrefixReaching,equilibriumIndices,sparseRangeExtrema});
export const engineNames=Object.freeze(Object.keys(E).filter(x=>!['graphTraversal','stringDP'].includes(x)));
export function runLab(name,values){if(!engineNames.includes(name))throw Error('Unknown teaching engine.');const result=E[name](values);if(result.frames.length>600)throw Error('Too many animation frames.');return result}
