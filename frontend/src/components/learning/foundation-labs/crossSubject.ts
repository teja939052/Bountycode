import type {Demo,Frame} from "./contracts";

const cell=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:string):Frame=>({title,narration,cells,...(output===undefined?{}:{output})});
export const weightedMean:Demo={
 id:"weighted-mean",title:"Combine groups without losing their sizes",
 purpose:"A group average hides how many observations contributed. Recover totals before combining them.",
 controls:[{key:"a",label:"First group size",min:1,max:20,initial:10},{key:"b",label:"Second group size",min:1,max:20,initial:20},{key:"x",label:"First group mean",min:0,max:100,initial:60},{key:"y",label:"Second group mean",min:0,max:100,initial:75}],
 trace:({a,b,x,y})=>{
  const total=a*x+b*y,mean=total/(a+b);
  return [frame("Group means","Group size determines weight.",[cell("Group A",a+" × "+x),cell("Group B",b+" × "+y)]),
   frame("Recover totals","Multiply each mean by its group size.",[cell("A total",a*x,true),cell("B total",b*y,true)]),
   frame("Combine","Divide the combined total by the combined count.",[cell("Total",total),cell("Count",a+b),cell("Mean",Number(mean.toFixed(4)),true)],String(Number(mean.toFixed(4))))];
 },
 shortcut:"Weighted mean = sum of group size × group mean / total size. Display rounded to four decimals.",trap:"Averaging two group means gives equal weight to groups, not to individuals."
};
export const fcfs:Demo={
 id:"fcfs",title:"Watch waiting time accumulate",
 purpose:"A process cannot use a single CPU while another process is executing. FCFS serves ready processes in arrival order.",
 controls:[{key:"p1",label:"P1 burst",min:1,max:10,initial:5},{key:"p2",label:"P2 burst",min:1,max:10,initial:2},{key:"p3",label:"P3 burst",min:1,max:10,initial:1}],
 trace:({p1,p2,p3})=>{
  const bursts=[p1,p2,p3],f:Frame[]=[];let clock=0;const waits:number[]=[];
  f.push(frame("Ready queue","All three arrive at zero in the order shown.",bursts.map((b,i)=>cell("P"+(i+1),b))));
  for(let i=0;i<bursts.length;i++){const start=clock;waits.push(start);clock+=bursts[i];
   f.push(frame("Run P"+(i+1),"P"+(i+1)+" starts at "+start+" and finishes at "+clock+".",bursts.map((b,j)=>cell("P"+(j+1),j<i?"done":j===i?start+"–"+clock:"waiting",j===i))));}
  const mean=waits.reduce((a,b)=>a+b,0)/3;
  return [...f,frame("Waiting time","Waiting time equals start minus arrival; all arrivals are zero.",waits.map((v,i)=>cell("P"+(i+1)+" wait",v)),String(Number(mean.toFixed(4))))];
 },
 shortcut:"FCFS here is nonpreemptive; average waiting time = sum of waits / 3, rounded to four decimals.",trap:"Do not include the process's own CPU burst in its waiting time."
};
export const fifoPages:Demo={
 id:"fifo-pages",title:"Replace the oldest loaded page",
 purpose:"RAM holds only a limited number of pages. FIFO chooses the oldest loaded resident page, not the least recently used.",
 controls:[{key:"capacity",label:"Available frames",min:1,max:4,initial:3},{key:"last",label:"Last referenced page",min:1,max:5,initial:4}],
 trace:({capacity,last})=>{
  const refs=[1,2,3,1,last],resident:number[]=[],f:Frame[]=[];let faults=0;
  for(const v of refs){const hit=resident.includes(v);let evicted:number|undefined;
   if(!hit){faults++;if(resident.length===capacity)evicted=resident.shift();resident.push(v);}
   f.push(frame("Reference "+v,hit?"Hit: FIFO order remains unchanged.":evicted===undefined?"Fault: load into a free frame.":"Fault: evict oldest page "+evicted+" and load "+v+".",
    [...resident.map((p,i)=>cell(i===0?"Oldest":"Resident "+(i+1),p,p===v)),cell("Faults",faults)]));}
  return [...f,frame("Total faults","Count every miss, including loads into free frames.",[cell("Faults",faults,true)],String(faults))];
 },
 shortcut:"FIFO tracks loading order; hits do not reorder pages.",trap:"LRU and FIFO can evict different pages after a hit."
};
export const subnet:Demo={
 id:"cidr-subnet",title:"Split an IPv4 network into blocks",
 purpose:"A CIDR prefix fixes network bits. Within this lab's /24 to /30 range, remaining host bits determine block size.",
 controls:[{key:"prefix",label:"Prefix length",min:24,max:30,initial:26},{key:"host",label:"Last octet",min:0,max:255,initial:70}],
 trace:({prefix,host})=>{
  const size=2**(32-prefix),start=Math.floor(host/size)*size,end=start+size-1;
  return [frame("Choose prefix","Host bits = 32 minus prefix.",[cell("Network bits",prefix),cell("Host bits",32-prefix,true)]),
   frame("Locate block","Find the multiple of block size containing this last octet.",[cell("Block size",size),cell("Address","192.0.2."+host),cell("Network","192.0.2."+start,true)]),
   frame("Read boundaries","First and last address are network and broadcast for this conventional subnet.",[cell("Network","192.0.2."+start),cell("Broadcast","192.0.2."+end),cell("Usable hosts",size-2,true)],String(size-2))];
 },
 shortcut:"Block size = 2^(32−prefix); this restricted lab uses block size minus two usable addresses.",trap:"/31 point-to-point and /32 routes use special conventions outside this lab."
};
export const sqlNull:Demo={
 id:"sql-null",title:"Filter rows through SQL truth values",
 purpose:"WHERE does not keep every row that is not false: it keeps only true. NULL comparisons produce UNKNOWN.",
 controls:[{key:"threshold",label:"Keep scores greater than",min:0,max:100,initial:50},{key:"score",label:"Third row score",min:0,max:100,initial:40}],
 trace:({threshold,score})=>{
  const rows=[80,null,score],out:number[]=[],f:Frame[]=[];
  f.push(frame("Input table","Each row has an ID and a possibly missing score.",rows.map((v,i)=>cell("ID "+(i+1),v===null?"NULL":v))));
  rows.forEach((v,i)=>{const verdict=v===null?"UNKNOWN":v>threshold?"TRUE":"FALSE";if(verdict==="TRUE")out.push(i+1);
   f.push(frame("Evaluate ID "+(i+1),verdict==="TRUE"?"TRUE passes WHERE.":verdict+" does not pass WHERE.",rows.map((s,j)=>cell("ID "+(j+1),j===i?verdict:s===null?"NULL":s,i===j))));});
  return [...f,frame("Result","Only TRUE rows remain; output IDs in input order for this visualization.",out.map(i=>cell("ID",i)),out.join(",")||"empty")];
 },
 shortcut:"Use IS NULL to test missing values; use ORDER BY if result order matters in actual SQL.",trap:"UNKNOWN is not the same truth value as FALSE, even though both are excluded by WHERE."
};
export const sqlHaving:Demo={
 id:"sql-having",title:"Filter groups, not rows",
 purpose:"Aggregate functions operate on groups; HAVING decides which groups survive after aggregation.",
 controls:[{key:"threshold",label:"Keep group totals greater than",min:0,max:60,initial:20},{key:"a",label:"Second sale in A",min:0,max:40,initial:20}],
 trace:({threshold,a})=>{
  const total=10+a;const passed=[...(total>threshold?["A"]:[]),...(12>threshold?["B"]:[])];
  return [frame("Rows","Three sales belong to two departments.",[cell("A",10),cell("A",a),cell("B",12)]),
   frame("Group and sum","GROUP BY collects A and B separately.",[cell("A total",total,true),cell("B total",12,true)]),
   frame("HAVING","Keep only groups whose total exceeds "+threshold+".",[cell("A",total>threshold?"keep":"discard"),cell("B",12>threshold?"keep":"discard")],passed.join(",")||"empty")];
 },
 shortcut:"WHERE filters before grouping. HAVING filters groups after aggregation.",trap:"Filtering individual sales by threshold is not equivalent to filtering department totals."
};
export const staging:Demo={
 id:"git-staging",title:"Three snapshots, one commit",
 purpose:"The working tree is editable; the index is staged; the commit stores the staged snapshot.",
 controls:[{key:"before",label:"First file revision",min:1,max:9,initial:2},{key:"after",label:"Later file revision",min:1,max:9,initial:3},{key:"restage",label:"Stage later edit (0=no, 1=yes)",min:0,max:1,initial:0}],
 trace:({before,after,restage})=>{
  const f=[frame("Edit","Change the working copy without staging.",[cell("Working",before,true),cell("Index",0),cell("HEAD",0)]),
   frame("git add","Copy current content to the index.",[cell("Working",before),cell("Index",before,true),cell("HEAD",0)]),
   frame("Edit again","The index still contains the earlier snapshot.",[cell("Working",after,true),cell("Index",before),cell("HEAD",0)])];
  if(restage)f.push(frame("Stage again","Update the index with the latest content.",[cell("Working",after),cell("Index",after,true),cell("HEAD",0)]));
  const committed=restage?after:before;
  return [...f,frame("git commit","Record the staged version, not automatically the working version.",[cell("Working",after),cell("Index",committed),cell("HEAD",committed,true)],String(committed))];
 },
 shortcut:"Inspect staged changes with git diff --cached; inspect unstaged changes with git diff.",trap:"Editing a file after git add does not stage the new edits."
};
export const agreement:Demo={
 id:"subject-agreement",title:"Find the grammatical subject",
 purpose:"A modifying phrase can contain a noun with a different number. Agreement follows the head noun.",
 controls:[{key:"plural",label:"Head noun (0=list, 1=lists)",min:0,max:1,initial:0},{key:"modifier",label:"Modifier (0=task, 1=tasks)",min:0,max:1,initial:1}],
 trace:({plural,modifier})=>{
  const head=plural?"lists":"list",noun=modifier?"tasks":"task",verb=plural?"are":"is";
  return [frame("Identify sentence","Read the entire subject phrase.",[cell("The",head),cell("of",noun),cell("Verb","?")]),
   frame("Find the head","The head noun is "+head+", not "+noun+".",[cell("Head",head,true),cell("Modifier",noun)]),
   frame("Agree","The subject is "+(plural?"plural":"singular")+".",[cell("Subject",head),cell("Verb",verb,true),cell("Complement","ready")],verb)];
 },
 shortcut:"Ignore the number of nouns inside a modifying prepositional phrase when deciding agreement.",trap:"This simple rule is not a complete treatment of collective nouns, coordination or special subjects."
};
export const difference:Demo={
 id:"difference-array",title:"Mark the boundaries of a range update",
 purpose:"An inclusive range addition affects a contiguous interval. Store only the beginning and cancellation boundaries and reconstruct with prefix sums.",
 controls:[{key:"l",label:"Left boundary",min:0,max:4,initial:1},{key:"r",label:"Right boundary candidate",min:0,max:4,initial:3},{key:"x",label:"Amount to add",min:-5,max:5,initial:3}],
 trace:({l,r,x})=>{
  const left=Math.min(l,r),right=Math.max(l,r),d=[0,0,0,0,0],f:Frame[]=[];
  d[left]+=x;if(right+1<d.length)d[right+1]-=x;
  f.push(frame("Boundary markers","Inclusive interval ["+left+","+right+"]: add at the start and cancel immediately after it if in bounds.",d.map((v,i)=>cell("d["+i+"]",v,i===left||i===right+1))));
  const out:number[]=[];let running=0;for(let i=0;i<d.length;i++){running+=d[i];out.push(running);f.push(frame("Prefix "+i,"Accumulate the boundary markers to recover the current value.",d.map((v,j)=>cell("index "+j,j<=i?out[j]:"—",j===i))));}
  return [...f,frame("Result","Every index inside the interval received exactly one addition.",out.map((v,i)=>cell("a["+i+"]",v)),out.join(","))];
 },
 shortcut:"For q offline updates and n elements, marking boundaries and reconstructing once costs O(n+q).",trap:"Cancel at r+1, not r. If r is the last index, there is no in-bounds cancellation."
};
export const crossSubjectLabs=[weightedMean,fcfs,fifoPages,subnet,sqlNull,sqlHaving,staging,agreement,difference];
