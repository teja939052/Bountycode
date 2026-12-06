import type {Demo,Frame} from "./contracts";
const cell=(label:string,value:number|string,active=false)=>({label,value:String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:number|string):Frame=>({title,narration,cells,...(output===undefined?{}:{output:String(output)})});
const arr=(a:number[],i=-1)=>a.map((x,j)=>cell("index "+j,x,i===j));
export const remainderPairs:Demo={
 id:"remainder-pairs",title:"Match prefix remainders",purpose:"Equal prefix remainders identify ranges divisible by a chosen modulus.",
 controls:[{key:"k",label:"Positive modulus",min:2,max:6,initial:3},{key:"middle",label:"Middle signed value",min:-5,max:5,initial:-2}],
 trace:({k,middle})=>{const a=[4,2,middle,3,-1],f:Frame[]=[];const counts=Array<number>(k).fill(0);counts[0]=1;let r=0,total=0;
 const state=(i:number)=>[...arr(a,i),...counts.map((x,j)=>cell("remainder "+j,x,j===r)),cell("pairs",total)];
 f.push(frame("Empty prefix","Remainder zero has one occurrence before processing.",state(-1)));
 for(let i=0;i<a.length;i++){r=((r+a[i])%k+k)%k;const matches=counts[r];total+=matches;counts[r]++;f.push(frame("Process "+a[i],"Normalized remainder "+r+" matches "+matches+" earlier prefixes. Add those ranges before recording this prefix.",state(i)));}
 return [...f,frame("Total divisible ranges","Every range has exactly one ending boundary.",state(-1),total)];},
 shortcut:"Normalize the remainder, add its earlier frequency, then increment.",trap:"Omitting the empty prefix loses ranges starting at index zero."
};
export const balancePrefix:Demo={
 id:"balance-prefix",title:"Equal zero and one counts",purpose:"A repeated signed balance turns a counting constraint into a distance between prefix positions.",
 controls:[{key:"first",label:"First bit",min:0,max:1,initial:0},{key:"last",label:"Last bit",min:0,max:1,initial:1}],
 trace:({first,last})=>{const a=[first,1,0,1,0,last],f:Frame[]=[];const seen=new Map<number,number>([[0,-1]]);let balance=0,best=0;
 const state=(i:number)=>[...arr(a,i),...Array.from(seen,([b,p])=>cell("first balance "+b,p)),cell("balance",balance),cell("best",best)];
 f.push(frame("Empty prefix","Balance zero starts at boundary -1.",state(-1)));
 for(let i=0;i<a.length;i++){balance+=a[i]===1?1:-1;const before=seen.get(balance);if(before===undefined){seen.set(balance,i);f.push(frame("New balance","Save the first occurrence for future matches.",state(i)));}else{best=Math.max(best,i-before);f.push(frame("Repeated balance","A balanced range of length "+(i-before)+" ends here. Preserve the earliest boundary.",state(i)));}}
 return [...f,frame("Maximum balanced length","The earliest equal balance gives the longest range for each endpoint.",state(-1),best)];},
 shortcut:"Treat 0 as -1 and store the earliest index per balance.",trap:"Overwriting the earliest occurrence can shorten the optimum."
};
export const distinctWindows:Demo={
 id:"distinct-windows",title:"Watch distinct counts change",purpose:"Frequency transitions, rather than repeated scans, maintain distinctness inside a moving window.",
 controls:[{key:"k",label:"Window width",min:1,max:5,initial:3},{key:"middle",label:"Third value",min:1,max:3,initial:1}],
 trace:({k,middle})=>{const a=[1,2,middle,3,2],f:Frame[]=[],freq=[0,0,0,0],out:number[]=[];let d=0;
 f.push(frame("Empty frequency table","No keys are present yet.",freq.slice(1).map((x,j)=>cell("value "+(j+1),x))));
 for(let i=0;i<a.length;i++){const x=a[i];if(freq[x]++===0)d++;let msg="Include "+x+".";if(i>=k){const y=a[i-k];if(--freq[y]===0)d--;msg+=" Remove "+y+".";}if(i>=k-1)out.push(d);f.push(frame("Right index "+i,msg+" Distinct keys: "+d,[...arr(a,i),...freq.slice(1).map((x,j)=>cell("frequency "+(j+1),x)),cell("distinct",d)]));}
 return [...f,frame("Every full window","Read the distinct counts in left-to-right order.",out.map((x,j)=>cell("window "+j,x)),out.join(" "))];},
 shortcut:"Increment distinct on 0→1; decrement on 1→0.",trap:"Removing one duplicate does not remove the key."
};
export const blockedPaths:Demo={
 id:"blocked-paths",title:"Count paths around obstacles",purpose:"A rolling DP table shows how each open grid cell combines independent incoming paths.",
 controls:[{key:"center",label:"Block center (1=yes)",min:0,max:1,initial:1},{key:"start",label:"Block start (1=yes)",min:0,max:1,initial:0}],
 trace:({center,start})=>{const g=[start,0,0,0,center,0,0,0,0],dp=[1,0,0],f:Frame[]=[];const state=(i:number)=>[...g.map((x,j)=>cell("("+Math.floor(j/3)+","+j%3+")",x?"blocked":"open",i===j)),...dp.map((x,j)=>cell("DP column "+j,x))];
 f.push(frame("Base state","One path enters the start if it is open.",state(-1)));
 for(let i=0;i<9;i++){const j=i%3,above=dp[j],left=j?dp[j-1]:0;if(g[i])dp[j]=0;else if(j)dp[j]+=left;f.push(frame("Cell "+Math.floor(i/3)+","+j,g[i]?"Blocked: reset this column to zero.":"Open: combine "+above+" from the previous row (or start seed) and "+left+" from the left.",state(i)));}
 return [...f,frame("Destination","The final column now stores paths reaching the destination.",state(8),dp[2])];},
 shortcut:"Blocked → zero; open → above + left.",trap:"Leaving a blocked column unchanged counts paths through an obstacle."
};
export const descendingSearch:Demo={
 id:"descending-search",title:"Reverse the binary-search comparison",purpose:"Ordering direction controls which half can be eliminated, not the binary-search midpoint itself.",
 controls:[{key:"target",label:"Target value",min:0,max:10,initial:4}],
 trace:({target})=>{const a=[9,7,4,2,1],f:Frame[]=[];let l=0,r=a.length-1,result=-1;
 f.push(frame("Descending invariant","The target, if present, lies within the candidate interval.",[...arr(a),cell("lo",l),cell("hi",r)]));
 while(l<=r){const m=l+Math.floor((r-l)/2),x=a[m];let msg="";if(x===target){result=m;msg="Match.";}else if(x>target){l=m+1;msg="Middle is too large; smaller values lie to the right.";}else{r=m-1;msg="Middle is too small; larger values lie to the left.";}f.push(frame("Inspect "+x,msg,[...arr(a,m),cell("lo",l),cell("hi",r),cell("target",target)]));if(result!==-1)break;}
 return [...f,frame("Search result","Return the matching index or -1.",arr(a,result),result)];},
 shortcut:"In descending order, a[mid]>target advances lo.",trap:"Ascending-order comparison rules discard the wrong half."
};
export const integerRoot:Demo={
 id:"integer-root",title:"Search for the last feasible integer root",purpose:"Binary search can find the boundary of a monotonic numerical predicate without forming an overflowing square.",
 controls:[{key:"x",label:"Nonnegative integer",min:0,max:100,initial:17}],
 trace:({x})=>{let l=1,r=x,best=0;const f:Frame[]=[frame("Initial bounds","Zero is feasible; search positive candidates.",[cell("lo",l),cell("hi",r),cell("best",best)])];
 while(l<=r){const m=l+Math.floor((r-l)/2),quotient=Math.floor(x/m),ok=m<=quotient;if(ok){best=m;l=m+1;}else r=m-1;f.push(frame("Test "+m,ok?"Candidate fits; try larger integers.":"Candidate exceeds the quotient; try smaller integers.",[cell("candidate",m,true),cell("floor(x/m)",quotient),cell("lo",l),cell("hi",r),cell("best",best)]));}
 return [...f,frame("Floor square root","No larger integer satisfies the bound.",[cell("x",x),cell("root",best)],best)];},
 shortcut:"For m>0, test m<=floor(x/m).",trap:"Do not divide by zero or multiply before widening."
};
export const subsetPartition:Demo={
 id:"subset-partition",title:"Update reachable sums backwards",purpose:"A descending capacity trace exposes why each item can be used only once in 0/1 subset sum.",
 controls:[{key:"third",label:"Third item",min:1,max:9,initial:5}],
 trace:({third})=>{const a=[1,5,third,5],total=a.reduce((s,x)=>s+x,0),t=Math.floor(total/2),dp=Array<boolean>(t+1).fill(false),f:Frame[]=[];dp[0]=true;
 const state=(j=-1)=>[...arr(a),...dp.map((x,i)=>cell("sum "+i,x?"yes":"no",i===j))];
 f.push(frame("Target half","Total "+total+". Equal partition requires an even total.",state()));
 if(total%2)return [...f,frame("Odd total","Two equal integer sums are impossible.",state(),0)];
 for(const x of a){for(let j=t;j>=x;j--){const prior=dp[j-x];if(prior)dp[j]=true;f.push(frame("Item "+x+", capacity "+j,prior?"Earlier items could make "+(j-x)+"; this item makes "+j+".":"No new reachable state from this transition.",state(j)));}}
 return [...f,frame("Half reachable?","Each item was considered exactly once.",state(t),dp[t]?1:0)];},
 shortcut:"dp[0]=true; process capacities descending for each item.",trap:"Ascending updates may reuse the current item."
};
export const weightedPrefix:Demo={
 id:"weighted-prefix",title:"Shift global weights to local weights",purpose:"Two prefix tables let a range query use weights starting at one without recomputing each weighted element.",
 controls:[{key:"left",label:"Left boundary",min:0,max:3,initial:1},{key:"right",label:"Right boundary (exclusive)",min:0,max:4,initial:4}],
 trace:({left,right})=>{const a=[2,3,4,5],l=Math.min(left,right),r=Math.max(left,right),p=[0],w=[0],f:Frame[]=[];
 for(let i=0;i<a.length;i++){p.push(p[i]+a[i]);w.push(w[i]+(i+1)*a[i]);f.push(frame("Prefix "+(i+1),"Store ordinary and globally weighted sums.",[...arr(a,i),...p.map((x,j)=>cell("P["+j+"]",x)),...w.map((x,j)=>cell("W["+j+"]",x))]));}
 const ordinary=p[r]-p[l],global=w[r]-w[l],result=global-l*ordinary;
 return [...f,frame("Range ["+l+","+r+")","Subtract "+l+" times the ordinary range sum from the global weighted range sum.",[cell("global weighted",global),cell("ordinary",ordinary),cell("offset",l),cell("local weighted",result)],result)];},
 shortcut:"W[r]-W[l]-l*(P[r]-P[l]).",trap:"The local weight of the first selected item is one, not its global index plus one."
};
export const morePatternLabs=[remainderPairs,balancePrefix,distinctWindows,blockedPaths,descendingSearch,integerRoot,subsetPartition,weightedPrefix];
export const morePatternBindings:Readonly<Record<string,string>>={
 "kinetic.dsa.pattern.hashing.13.v5":"remainder-pairs",
 "kinetic.dsa.pattern.hashing.18.v5":"balance-prefix",
 "kinetic.dsa.pattern.sliding-window.14.v5":"distinct-windows",
 "kinetic.dsa.pattern.dp.21.v5":"blocked-paths",
 "kinetic.dsa.pattern.binary-search.16.v5":"descending-search",
 "kinetic.dsa.pattern.binary-search.18.v5":"integer-root",
 "kinetic.dsa.pattern.dp.23.v5":"subset-partition",
 "kinetic.dsa.pattern.prefix.22.v5":"weighted-prefix",
};
