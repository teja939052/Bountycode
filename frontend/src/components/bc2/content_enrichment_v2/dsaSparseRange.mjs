// Authored static range model for kinetic.dsa.pattern.prefix.19.v5.
// The table computes idempotent min/max; overlap is not valid for sums.
import {parsePrefixValues,parsePrefixRanges} from "./dsaPrefixRange.mjs";
const MAX=32;
function prepComparisons(n){
 let total=0;for(let width=2;width<=n;width*=2)total+=n-width+1;
 return total;
}
export function sparseRangeExtrema(input){
 const a=parsePrefixValues(input.values),n=a.length,mode=String(input.mode);
 if(!n)throw Error("A static range minimum/maximum requires at least one value.");
 if(!["min","max"].includes(mode))throw Error("Choose min or max.");
 const queries=parsePrefixRanges(input.ranges,n,false),operation=mode==="min"?Math.min:Math.max;
 const frames=[],table=[a.slice()],logs=Array(n+1).fill(0),result=[],directResults=[];
 let build=0,direct=0,queryOps=0;
 const source=[
  "a = ["+a.join(", ")+"]",
  "queries = ["+queries.map(([l,r])=>`(${l}, ${r})`).join(", ")+"]",
  "n = len(a)",
  "op = "+mode,
  "logs = [0] * (n + 1)",
  "for i in range(2, n + 1): logs[i] = logs[i // 2] + 1",
  "table = [a[:]]",
  "k = 1",
  "while (1 << k) <= n:",
  "    half = 1 << (k - 1)",
  "    table.append([op(table[-1][i], table[-1][i + half]) for i in range(n - (1 << k) + 1)])",
  "    k += 1",
  "for l, r in queries:",
  "    k = logs[r - l]",
  "    print(op(table[k][l], table[k][r - (1 << k)]))",
 ].join("\n")+"\n";
 const cells=active=>a.map((value,i)=>({label:String(i),value:String(value),active:active.includes(i)}));
 const snapshot=(title,detail,stage,active=[],line)=>frames.push({title,detail,stage,cells:cells(active),
  headers:["Block width",...a.map((_,i)=>"Start "+i)],rows:table.map((row,k)=>[2**k,...Array.from({length:n},(_,i)=>i<row.length?row[i]:"—")]),...(line?{source_line:line}:{})});
 for(let i=2;i<=n;i++)logs[i]=logs[Math.floor(i/2)]+1;
 snapshot("Initialize singleton blocks","Each width-one block takes its own value. Integer logs use log[i] = log[⌊i/2⌋] + 1 for i≥2; no floating-point rounding.","Preprocessing",[],7);
 for(let width=2,k=1;width<=n;width*=2,k++){
  const half=width/2,row=[];
  for(let i=0;i+width<=n;i++){row.push(operation(table[k-1][i],table[k-1][i+half]));build++;}
  table.push(row);
  snapshot(`Build width ${width}`,`Combine two adjacent width-${half} blocks for every legal start. ${row.length} new values; cumulative ${build} value comparisons.`,"Preprocessing",[],11);
 }
 const bounds=[];
 for(const [index,[l,r]] of queries.entries()){
  const length=r-l,k=logs[length],width=2**k,rightStart=r-width;
  const first=table[k][l],second=table[k][rightStart],answer=operation(first,second);
  queryOps++;result.push(answer);bounds.push({left:[l,l+width],right:[rightStart,r],k,width});
  const active=Array.from({length},(_,i)=>l+i);
  frames.push({title:`Query ${index+1}: cover [${l}, ${r})`,detail:`Width ${width} is the largest power of two ≤ length ${length}. Blocks [${l}, ${l+width}) and [${rightStart}, ${r}) cover the range; overlap is harmless for idempotent ${mode} because op(x,x)=x, but would double-count in an ordinary sum. Their extrema ${first} and ${second} give ${answer}.`,stage:"Query: two overlapping blocks",source_line:15,cells:cells(active),
   headers:["Index","Value","Left block","Right block"],rows:active.map(i=>[i,a[i],i<l+width?"included":"—",i>=rightStart?"included":"—"])});
  let scan=a[l];
  for(let i=l+1;i<r;i++){scan=operation(scan,a[i]);direct++;}
  directResults.push(scan);
  frames.push({title:`Verify query ${index+1} by direct scan`,detail:`Scan the same half-open range, starting with a[${l}]. It needs ${length-1} comparisons; table query needs one value comparison (the largest fitting width is looked up).`,stage:"Independent arithmetic comparison",cells:cells(active),headers:["Method","Result"],rows:[["Direct scan",scan],["Sparse table",answer]]});
 }
 frames.push({title:"Choose by workload",detail:`Exact counted value comparisons (integer log preparation/index arithmetic excluded): table build ${build}, queries ${queryOps}; direct scans ${direct}. Static sparse table uses O(n log n) auxiliary storage and time to build, then O(1) per min/max query. Direct scan needs O(range length) time and O(1) extra algorithm storage. Any updates require rebuilding or a structure designed for updates. Excludes replay and output storage.`,stage:"Compare actual operations",cells:[],headers:["Method","Build","Queries","Total"],rows:[["Direct scan",0,direct,direct],["Sparse table",build,queryOps,build+queryOps]]});
 const q=queries.length;
 frames.push({title:"Scale static full-range queries",detail:"Mathematical value-comparison growth for the edited number of full-range queries, not empirical time or the actual edited range counts.",cells:[],visual:{kind:"analytical_growth",label:"Analytical static range comparisons",unit:"Value comparisons",focus:n,series:[
  {name:"Direct full-range scans",formula:`${q}(n−1)`,points:Array.from({length:MAX},(_,i)=>({n:i+1,value:q*i}))},
  {name:"Sparse table + queries",formula:`Σ(n−2ᵏ+1) + ${q} for 1≤k≤⌊log₂ n⌋`,points:Array.from({length:MAX},(_,i)=>({n:i+1,value:prepComparisons(i+1)+q}))}
 ]}});
 return {source,frames,result,directResults,table,logs,bounds,operationCounts:{build,queries:queryOps,direct},provenance:"authored-conceptual"};
}
