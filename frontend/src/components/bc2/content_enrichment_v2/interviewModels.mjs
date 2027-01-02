// Public interview reasoning exercises. No rubric, grading or mastery authority.
function whole(v,min=0,max=1000){const n=Number(v);if(String(v).trim()===""||!Number.isSafeInteger(n)||n<min||n>max)throw Error(`Use a whole number from ${min} to ${max}.`);return n;}
function choice(v,options){const s=String(v).trim().toLowerCase();if(!options.includes(s))throw Error("Choose "+options.join(" or ")+".");return s;}
function numbers(raw,empty=false){const s=String(raw??"").trim();if(!s&&empty)return [];const values=s.split(",").map(v=>whole(v,-1000,1000));if(values.length>32)throw Error("Use at most 32 integers.");return values;}
const step=(title,detail,values)=>({title,detail,cells:Object.entries(values).map(([label,value])=>({label,value:String(value)}))});
function pairContract(input){
 const a=numbers(input.values,true),target=whole(input.target,-2000,2000),mode=choice(input.mode,["indices","values"]);
 let pair=null;for(let i=0;i<a.length&&!pair;i++)for(let j=i+1;j<a.length;j++)if(a[i]+a[j]===target){pair=[i,j];break;}
 const result=pair?(mode==="indices"?pair:pair.map(i=>a[i])).join(","):"none";
 return {frames:[step("Declare output and tie rules","Choose zero-based distinct indices or their values. This example picks the lexicographically first index pair, or none.",{Input:a.join(","),Target:target,Output:mode}),step("Search distinct pairs","Enumerate pairs with i < j in declared order.",{Pair:pair?.join(",")??"none",Result:result})],result};
}
function pairBaseline(input){
 const a=numbers(input.values,true),target=whole(input.target,-2000,2000);
 let count=0,first=null;for(let i=0;i<a.length;i++)for(let j=i+1;j<a.length;j++){count++;if(!first&&a[i]+a[j]===target)first=[i,j]}
 const earliest=new Map(),candidates=[];for(let j=0;j<a.length;j++){const i=earliest.get(target-a[j]);if(i!==undefined)candidates.push([i,j]);if(!earliest.has(a[j]))earliest.set(a[j],j)}
 candidates.sort((x,y)=>x[0]-y[0]||x[1]-y[1]);const fast=candidates[0]??null,agreement=JSON.stringify(first)===JSON.stringify(fast);
 return {frames:[step("Run the reference enumeration","The baseline checks every distinct pair and retains the first under the contract.",{Comparisons:count,Pair:first?.join(",")??"none"}),step("Compare hash-based lookup","Keep the earliest previous index for each value and choose the lexicographically earliest matching pair.",{Lookups:a.length,Pair:fast?.join(",")??"none",Agreement:agreement?"yes":"no"})],result:agreement?"matches":"mismatch"};
}
function shippingFeasibility(input){
 const weights=numbers(input.weights),days=whole(input.days,1,32),capacity=whole(input.capacity,1,32000);
 if(weights.some(x=>x<=0))throw Error("Use positive package weights.");
 let usedDays=1,load=0;const frames=[step("Check capacity against ordered packages","The greedy feasibility check must preserve package order.",{Capacity:capacity,Days:days})];
 if(weights.some(x=>x>capacity))return {frames:[...frames,step("Reject too-heavy item","A package cannot fit in any day.",{Feasible:"no"})],result:"no"};
 for(const weight of weights){if(load+weight>capacity){usedDays++;load=0}load+=weight;frames.push(step("Place next package","Start a new day only when the next package would exceed the capacity.",{Weight:weight,Day:usedDays,Load:load}))}
 return {frames,result:usedDays<=days?"yes":"no"};
}
function interviewPrefixInvariant(input){
 const a=numbers(input.values,true),threshold=whole(input.threshold,-1000,1000),frames=[step("Initialize invariant","Before the loop, the empty prefix contains zero qualifying values.",{Processed:0,Count:0})];let c=0;
 for(let i=0;i<a.length;i++){if(a[i]>=threshold)c++;frames.push(step("Extend the processed prefix","Increment exactly when the next value meets the threshold.",{Value:a[i],Processed:i+1,Count:c}))}
 return {frames,result:c};
}
function maxEarliest(input){
 const a=numbers(input.values,true),mode=choice(input.mode,["value","index"]);
 let best=-1;const frames=[step("Declare absence and tie rules","An empty array has no maximum; ties retain the earliest position.",{Input:a.join(",")||"empty"})];
 for(let i=0;i<a.length;i++){if(best<0||a[i]>a[best])best=i;frames.push(step("Inspect next value","Only a strictly larger value replaces the current candidate.",{Index:i,Value:a[i],BestIndex:best}))}
 return {frames,result:best<0?"none":mode==="index"?best:a[best]};
}
function safeSquare(input){
 const m=whole(input.m,1,2147483647),x=whole(input.x,1,2147483647),exact=BigInt(m)*BigInt(m)<=BigInt(x),division=m<=Math.floor(x/m);
 return {frames:[step("Compare exact intermediate magnitude","Signed 32-bit multiplication may overflow although both inputs fit.",{m,x,"Exact square":String(BigInt(m)*BigInt(m)),"32-bit product":Math.imul(m,m)}),step("Use division guard","For positive integers, m <= floor(x/m) is equivalent to m² <= x without multiplying in a fixed-width integer.",{DivisionGuard:division?"true":"false",Agreement:exact===division?"yes":"no"})],result:division?"true":"false"};
}
function pivotComparisons(input){
 const a=numbers(input.values,true),frames=[];let comparisons=0;
 function sort(v){if(v.length<=1)return v;const pivot=v[0],left=[],right=[];for(const x of v.slice(1)){comparisons++;(x<pivot?left:right).push(x)}frames.push(step("Partition around first pivot","This explicit first-pivot variant sends equal values to the right; sorted or equal values can produce unbalanced partitions.",{Pivot:pivot,Left:left.length,Right:right.length,Comparisons:comparisons}));return [...sort(left),pivot,...sort(right)]}
 const out=sort(a);if(!frames.length)frames.push(step("Base case","No partition comparisons are needed.",{Length:a.length}));frames.push(step("Inspect sorted result","Count actual comparisons in this example, not a runtime benchmark.",{Sorted:out.join(","),Comparisons:comparisons}));return {frames,result:comparisons};
}
function storageAccounting(input){
 const n=whole(input.n,0,1000),workspace=whole(input.workspace,0,1000);
 return {frames:[step("Separate space categories","Assume an output array of n items plus the supplied auxiliary slots.",{Output:n,Auxiliary:workspace}),step("Report both costs","The convention should state which slots are included.",{Total:n+workspace})],result:workspace+","+n};
}
function stackDepth(input){
 const n=whole(input.n,0,32),shape=choice(input.shape,["chain","star"]),depth=n===0?0:shape==="chain"?n:Math.min(n,2);
 return {frames:[step("Read DFS tree shape","A recursive DFS keeps one active call frame per ancestor on the current traversal path.",{Nodes:n,Shape:shape}),step("Count maximum active depth","The example excludes separate traversal arrays and assumes no guaranteed tail-call elimination.",{Depth:depth})],result:depth};
}
function dynamicAppend(input){
 const n=whole(input.n,0,100),start=whole(input.capacity,1,16);let capacity=start,size=0,copies=0,maxCost=0;const frames=[step("Initialize dynamic array","Append writes one item; resizing doubles capacity and copies existing items.",{Capacity:capacity})];
 for(let i=0;i<n;i++){let cost=1;if(size===capacity){cost+=size;copies+=size;capacity*=2;frames.push(step("Grow array","This append pays an extra copy per stored item.",{Size:size,Capacity:capacity,Cost:cost}))}size++;maxCost=Math.max(maxCost,cost)}
 frames.push(step("Inspect aggregate versus worst append","Count writes plus copies across this sequence; geometric growth yields amortized constant cost.",{Appends:n,Copies:copies,"Largest append cost":maxCost,"Aggregate cost":n+copies}));return {frames,result:n+copies};
}
function nestedDimensions(input){
 const n=whole(input.n,0,1000),m=whole(input.m,0,1000);
 return {frames:[step("Read independent input dimensions","The inner loop has m iterations for each of n outer iterations.",{Outer:n,Inner:m}),step("Multiply counts","Neither dimension can be replaced by the other without a stated bound.",{Iterations:n*m})],result:n*m};
}
function shrinkTie(input){
 let a=numbers(input.values,true);const failure=v=>v.length>1&&v.filter(x=>x===Math.max(...v)).length>1;
 const frames=[step("Run the tie fixture","The example bug replaces the earliest maximum on equality, choosing the last maximum instead.",{Input:a.join(",")||"empty",Failure:failure(a)?"yes":"no"})];
 if(!failure(a))return {frames,result:"no failure"};
 for(let i=0;i<a.length;){const candidate=a.filter((_,j)=>j!==i);if(failure(candidate)){a=candidate;frames.push(step("Remove an irrelevant value","The smaller input still reproduces the tie failure.",{Input:a.join(",")}));i=0}else i++}
 return {frames,result:a.join(",")};
}
function firstDivergence(input){
 const expected=numbers(input.expected,true),actual=numbers(input.actual,true),n=Math.max(expected.length,actual.length),frames=[];let first=-1;
 for(let i=0;i<n;i++){const same=expected[i]===actual[i];frames.push(step("Compare intermediate state","Stop at the earliest divergent transition.",{Index:i,Expected:expected[i]??"absent",Actual:actual[i]??"absent"}));if(!same){first=i;break}}
 if(!frames.length)frames.push(step("Compare empty traces","There are no divergent transitions.",{Result:"none"}));
 return {frames,result:first<0?"none":first};
}
function regressionLengths(input){
 const mode=choice(input.mode,["buggy","fixed"]),lengths=numbers(input.lengths);if(lengths.some(n=>n<0))throw Error("Lengths must be nonnegative.");
 let fails=0;const frames=[];for(const n of lengths){const expected=n,actual=mode==="buggy"?Math.max(0,n-1):n;if(actual!==expected)fails++;frames.push(step("Check a boundary length","This fixture counts array visits and compares a loop that stops one index early with the corrected loop.",{Length:n,Expected:expected,Actual:actual,Pass:actual===expected?"yes":"no"}))}
 return {frames,result:fails};
}
export const interviewModels={pairContract,pairBaseline,shippingFeasibility,interviewPrefixInvariant,maxEarliest,safeSquare,pivotComparisons,storageAccounting,stackDepth,dynamicAppend,nestedDimensions,shrinkTie,firstDivergence,regressionLengths};
