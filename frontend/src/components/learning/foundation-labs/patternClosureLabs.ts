import type {Demo,Frame} from "./contracts";

const cell=(label:string,value:number|string,active=false)=>({label,value:String(value),active});
const arrayCells=(a:number[],active:number[]=[])=>
 a.map((x,i)=>cell("index "+i,x,active.includes(i)));
const output=(title:string,narration:string,cells:Frame["cells"],value:number|string):Frame=>
 ({title,narration,cells,output:String(value)});

export const stableZeroCompaction:Demo={
 id:"stable-zero-compaction",title:"Move zeros without changing nonzero order",
 purpose:"Compaction is useful when filtering a sequence in place. A read cursor examines every item while a write cursor marks the next retained position.",
 controls:[{key:"first",label:"First item",min:0,max:4,initial:0},{key:"third",label:"Third item",min:0,max:4,initial:0}],
 trace:({first,third})=>{
  const a=[first,3,third,2,1],f:Frame[]=[];let w=0;
  f.push({title:"Read versus write",narration:"The prefix before write contains exactly the nonzero values already read.",cells:[...arrayCells(a),cell("write",w)]});
  for(let r=0;r<a.length;r++){
   const x=a[r],dest=w;if(x!==0)a[w++]=x;
   f.push({title:"Read "+r,narration:x===0?"Skip zero; write does not advance.": "Copy "+x+" into slot "+dest+" and advance write.",cells:[...arrayCells(a,[r,dest]),cell("write",w)]});
  }
  while(w<a.length){a[w]=0;w++;f.push({title:"Fill suffix",narration:"Every remaining slot represents a removed zero.",cells:[...arrayCells(a,[w-1]),cell("write",w)]});}
  return [...f,output("Stable result","The retained values stay in their original relative order.",arrayCells(a),a.join(" "))];
 },
 shortcut:"Read every item once, copy only nonzero items, then fill the suffix with zero.",
 trap:"The unprocessed suffix can contain old values during compaction. Only the prefix before write is finalized."
};
export const countPairsBelow:Demo={
 id:"count-pairs-below",title:"Count a whole block of sorted pairs",
 purpose:"Rather than testing every pair, sorted order lets us count several valid partners in one step when the largest possible remaining partner qualifies.",
 controls:[{key:"threshold",label:"Strict sum threshold",min:0,max:16,initial:7}],
 trace:({threshold})=>{
  const a=[1,2,4,5,8],f:Frame[]=[];let l=0,r=a.length-1,count=0;
  const state=()=>[...arrayCells(a,[l,r]),cell("pairs",count),cell("threshold",threshold)];
  f.push({title:"Sorted endpoints",narration:"Compare the smallest and largest remaining values. Count distinct index pairs, not distinct sums.",cells:state()});
  while(l<r){const sum=a[l]+a[r],oldL=l,oldR=r,valid=sum<threshold;
   if(valid){count+=r-l;l++;}else r--;
   f.push({title:sum+" vs "+threshold,narration:valid?"All "+(oldR-oldL)+" partners to the right of index "+oldL+" through "+oldR+" qualify. Advance left.":"Even the smallest partner with index "+oldR+" fails; discard that right endpoint.",cells:state()});
  }
  return [...f,output("Count complete","Each qualifying index pair was counted exactly once.",state(),count)];
 },
 shortcut:"If sum < T, add right-left and advance left; otherwise decrease right.",
 trap:"Equality fails the strict condition. Sorting is a precondition and may add O(n log n) cost."
};
export const dutchFlagRegions:Demo={
 id:"dutch-flag-regions",title:"Three regions, one unknown interval",
 purpose:"Classifying 0, 1 and 2 in one pass illustrates why an invariant determines the next pointer movement, rather than guessing swaps.",
 controls:[{key:"first",label:"First category",min:0,max:2,initial:2},{key:"last",label:"Last category",min:0,max:2,initial:0}],
 trace:({first,last})=>{
  const a=[first,0,1,2,last],f:Frame[]=[];let low=0,mid=0,high=a.length-1;
  const state=()=>[...a.map((x,i)=>cell(i<low?"zero region":i<mid?"one region":i>high?"two region":"unknown "+i,x,i===mid)),cell("low",low),cell("mid",mid),cell("high",high)];
  f.push({title:"Unknown region",narration:"The entire array starts unclassified. Positions before low and after high are empty regions.",cells:state()});
  while(mid<=high){let message:string;const x=a[mid];
   if(x===0){[a[low],a[mid]]=[a[mid],a[low]];low++;mid++;message="Move zero into the left region and advance both cursors.";}
   else if(x===1){mid++;message="One already belongs in the middle region. Advance mid.";}
   else{[a[mid],a[high]]=[a[high],a[mid]];high--;message="Move two into the right region. Inspect the incoming unknown value before advancing mid.";}
   f.push({title:"Classify "+x,narration:message,cells:state()});
  }
  return [...f,output("All regions finalized","The unknown interval is empty. Every value is in its assigned region.",state(),a.join(" "))];
 },
 shortcut:"0: swap low/mid; 1: advance mid; 2: swap mid/high and decrease high.",
 trap:"Advancing mid after a high swap skips an unknown item. The method does not promise stable record order."
};
export const maxFlipWindow:Demo={
 id:"max-flip-window",title:"Spend a zero-flip budget",
 purpose:"A longest feasible window becomes simpler when feasibility is expressed as an additive cost: the number of zeros that need flipping.",
 controls:[{key:"budget",label:"Maximum zero flips",min:0,max:6,initial:1},{key:"middle",label:"Middle bit",min:0,max:1,initial:1}],
 trace:({budget,middle})=>{
  const a=[1,0,middle,1,0,1],f:Frame[]=[];let l=0,zeros=0,best=0;
  const state=(r:number)=>[...arrayCells(a,a.map((_,i)=>i).filter(i=>i>=l&&i<=r)),cell("zeros",zeros),cell("best",best)];
  f.push({title:"Empty window",narration:"The current window costs zero flips.",cells:state(-1)});
  for(let r=0;r<a.length;r++){zeros+=a[r]===0?1:0;
   f.push({title:"Expand right",narration:"Include index "+r+". The zero count is now "+zeros+".",cells:state(r)});
   while(zeros>budget){if(a[l]===0)zeros--;l++;f.push({title:"Restore feasibility",narration:"Remove the leftmost item until the budget is satisfied.",cells:state(r)});}
   best=Math.max(best,r-l+1);f.push({title:"Record valid width",narration:"This feasible width is "+(r-l+1)+". Best so far: "+best+".",cells:state(r)});
  }
  return [...f,output("Maximum width","Every right boundary was considered with its longest valid suffix.",state(a.length-1),best)];
 },
 shortcut:"Count zeros, shrink while over budget, then update maximum width.",
 trap:"Do not update the best with an invalid window; k is a maximum, not an exact requirement."
};
export const equilibriumScan:Demo={
 id:"equilibrium-scan",title:"Compare the two sides without repeated sums",
 purpose:"An equilibrium index has equal sums strictly to its left and right. The total and running left sum let us compute the right side without rescanning.",
 controls:[{key:"middle",label:"Middle value",min:-5,max:9,initial:3},{key:"tail",label:"Last value",min:-5,max:9,initial:6}],
 trace:({middle,tail})=>{
  const a=[1,7,middle,6,5,tail],total=a.reduce((s,x)=>s+x,0),f:Frame[]=[];let left=0,result=-1;
  f.push({title:"Compute total",narration:"All six values sum to "+total+". Before index zero, left sum is zero.",cells:[...arrayCells(a),cell("total",total)]});
  for(let i=0;i<a.length;i++){const right=total-left-a[i],equal=left===right;
   f.push({title:"Compare index "+i,narration:"Exclude the current value "+a[i]+". Left is "+left+"; right is "+right+". "+(equal?"They match.":"They differ; advance after updating left."),cells:[...arrayCells(a,[i]),cell("left",left),cell("right",right)]});
   if(equal){result=i;break;}left+=a[i];
  }
  return [...f,output("First equilibrium","Return the first matching index, or -1 if none exists.",arrayCells(a,result<0?[]:[result]),result)];
 },
 shortcut:"right = total - left - a[i]; compare, then add a[i] to left.",
 trap:"The current element belongs to neither side. Negative elements are allowed."
};
export const kadaneEnding:Demo={
 id:"kadane-ending",title:"Extend or restart the best subarray",
 purpose:"The best subarray ending at the current position only needs one earlier state. Distinguish the best ending here from the best anywhere.",
 controls:[{key:"first",label:"First value",min:-6,max:6,initial:-3},{key:"middle",label:"Third value",min:-6,max:6,initial:3}],
 trace:({first,middle})=>{
  const a=[first,-2,middle,2,-1],f:Frame[]=[];let end=a[0],best=end;
  f.push({title:"Nonempty base case",narration:"The first value is the only nonempty subarray ending at index zero. Initialize both states to "+end+".",cells:[...arrayCells(a,[0]),cell("ending",end),cell("best",best)]});
  for(let i=1;i<a.length;i++){const extend=end+a[i],start=a[i];end=Math.max(extend,start);best=Math.max(best,end);
   f.push({title:"Index "+i,narration:"Extend gives "+extend+"; restart gives "+start+". Keep "+end+" as the best ending here, and compare against the global best.",cells:[...arrayCells(a,[i]),cell("extend",extend),cell("restart",start),cell("ending",end),cell("best",best)]});
  }
  return [...f,output("Maximum nonempty sum","The global best need not end at the final index.",arrayCells(a),best)];
 },
 shortcut:"end=max(a[i],end+a[i]); best=max(best,end).",
 trap:"Initialize from the first value rather than zero when the answer must be nonempty."
};
export const nonAdjacentChoice:Demo={
 id:"nonadjacent-choice",title:"Take or skip without adjacent picks",
 purpose:"A take decision excludes the previous position. Dynamic programming compares the best compatible history for each alternative.",
 controls:[{key:"first",label:"First value",min:-5,max:9,initial:2},{key:"third",label:"Third value",min:-5,max:9,initial:9}],
 trace:({first,third})=>{
  const a=[first,7,third,3,1],f:Frame[]=[];let older=0,prev=0;
  f.push({title:"Empty selection",narration:"The empty selection is allowed and has value zero.",cells:[...arrayCells(a),cell("two back",older),cell("previous",prev)]});
  for(let i=0;i<a.length;i++){const take=older+a[i],skip=prev,cur=Math.max(take,skip);
   f.push({title:"Choose at "+i,narration:"Taking "+a[i]+" is compatible with the state two positions back: "+take+". Skipping retains "+skip+". Keep "+cur+".",cells:[...arrayCells(a,[i]),cell("take",take),cell("skip",skip),cell("best",cur)]});
   older=prev;prev=cur;
  }
  return [...f,output("Optimal value","No two selected positions need be adjacent; the recurrence enforces their separation.",arrayCells(a),prev)];
 },
 shortcut:"Update older,prev = prev,max(prev,older+x) using the old states.",
 trap:"Do not add x to the immediately previous optimum. Empty selection is allowed under this contract."
};
export const boundedPowerOfTwo:Demo={
 id:"positive-power-two",title:"Clear the lowest set bit",
 purpose:"A positive integer is a power of two exactly when it has one set bit. Comparing x with x−1 makes that bit disappear under AND.",
 controls:[{key:"x",label:"Nonnegative integer",min:0,max:63,initial:16}],
 trace:({x})=>{
  const bits=(n:number)=>n.toString(2).padStart(6,"0"),previous=(x-1)&63,cleared=x&previous,yes=x>0&&cleared===0;
  return [{title:"Represent x",narration:"Show the six-bit representation. A positive power of two has exactly one one-bit.",cells:[...bits(x).split("").map((b,i)=>cell("bit "+(5-i),b))]},
  {title:"Subtract one",narration:x===0?"Zero is excluded from the positive-power-of-two contract; the display wraps x−1 to six bits.":"Subtracting one clears the lowest set bit and sets all lower bits.",cells:[cell("x",bits(x)),cell("x−1 (6 bits)",bits(previous))]},
  output("AND result","The bit expression clears the lowest one-bit. Require x>0 separately.",[cell("x",bits(x)),cell("x & (x−1)",bits(cleared))],yes?1:0)];
 },
 shortcut:"x > 0 && (x & (x-1)) == 0.",
 trap:"Zero also gives a zero AND result. Fixed-width arithmetic and signedness need explicit bounds."
};
export const patternClosureLabs=[stableZeroCompaction,countPairsBelow,dutchFlagRegions,maxFlipWindow,equilibriumScan,kadaneEnding,nonAdjacentChoice,boundedPowerOfTwo];
export const patternClosureBindings:Readonly<Record<string,string>>={
 "kinetic.dsa.pattern.two-pointers.13.v5":"stable-zero-compaction",
 "kinetic.dsa.pattern.two-pointers.16.v5":"count-pairs-below",
 "kinetic.dsa.pattern.two-pointers.18.v5":"dutch-flag-regions",
 "kinetic.dsa.pattern.sliding-window.18.v5":"max-flip-window",
 "kinetic.dsa.pattern.prefix.21.v5":"equilibrium-scan",
 "kinetic.dsa.pattern.dp.20.v5":"kadane-ending",
 "kinetic.dsa.pattern.dp.25.v5":"nonadjacent-choice",
 "kinetic.dsa.pattern.scan.24.v5":"positive-power-two",
};
