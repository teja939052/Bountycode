import type {Demo,Frame,Control} from "./contracts";

const control=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const cell=(label:string,value:string|number,active=false)=>({label,value:String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:string):Frame=>({title,narration,cells,layout:"relation",...(output===undefined?{}:{output})});

const dfs:Demo={
 id:"depth-dfs",title:"Explore one corridor at a time",purpose:"Track recursive calls separately from visited vertices.",
 controls:[control("start","Starting room (0=A)",0,3,0),control("extra","Add edge C-D",0,1,0)],
 trace:({start,extra})=>{
  const names=["A","B","C","D"],adj=[[1,2],[0,3],[0],[1]],seen=new Set<number>(),stack:number[]=[],order:string[]=[],f:Frame[]=[];
  if(extra){adj[2].push(3);adj[3].push(2);}
  const state=()=>[...names.map((name,i)=>cell(name,seen.has(i)?"visited":"unvisited",stack.at(-1)===i)),cell("call stack",stack.map(i=>names[i]).join(" → ")||"empty"),cell("visit order",order.join(" ")||"empty")];
  f.push(frame("Ready","Start in the selected room.",state()));
  const visit=(v:number)=>{
   seen.add(v);stack.push(v);order.push(names[v]);f.push(frame("Visit "+names[v],"Mark before following unvisited neighbors.",state()));
   for(const w of adj[v])if(!seen.has(w))visit(w);
   stack.pop();f.push(frame("Return from "+names[v],"The branch is complete. Return to its caller.",state()));
  };
  visit(start);return [...f,frame("Traversal complete","Every reachable room was visited once.",state(),order.join(" "))];
 },
 shortcut:"Mark on entry; recurse in the specified neighbor order.",trap:"A visited set prevents revisiting cycles. DFS is not a shortest-path algorithm."
};
const queens:Demo={
 id:"depth-queens",title:"Test a queen before placing it",purpose:"Visualize a single backtracking decision and its undo.",
 controls:[control("first","First queen column (0-based)",0,3,1),control("trial","Trial column in next row",0,3,3)],
 trace:({first,trial})=>{
  const conflict=trial===first||Math.abs(trial-first)===1;
  const board=()=>Array.from({length:4},(_,i)=>cell("row "+Math.floor(i/4)+" col "+i%4,i===first?"Q":"·"));
  const state=board().concat(Array.from({length:4},(_,i)=>cell("row 1 col "+i,i===trial?"trial":"·",i===trial)));
  const result=state.map((c,i)=>i===4+trial?cell(c.label,conflict?"·":"Q",true):c);
  return [frame("First queen","Row zero has one queen.",board()),frame("Test candidate","Compare column difference with row difference, which is one.",state),frame(conflict?"Undo trial":"Keep trial",conflict?"The trial conflicts. Remove it before trying another column.":"The partial placement is legal; further rows still need checking.",result,conflict?"Conflict":"Safe")];
 },
 shortcut:"Reject equal columns or equal absolute row/column differences.",trap:"A safe partial placement does not guarantee a full solution."
};
const normalization:Demo={
 id:"depth-normalization",title:"Separate customer information",purpose:"Model repeated customer names and a lossless key-based split under stated dependencies.",
 controls:[control("orders","Orders for one customer",1,6,2)],
 trace:({orders})=>{
  const original=Array.from({length:orders},(_,i)=>cell("order "+(i+1),"customer 7 · Mira"));
  const split=[...Array.from({length:orders},(_,i)=>cell("order "+(i+1),"customer 7")),cell("customer 7","Mira",true)];
  return [frame("Repeated name","Each order repeats the same customer attribute.",original),frame("Split on customer key","Keep every order; store the customer name once.",split),frame("Update once","Change the one customer record to Mina. A join can recover the current name for all orders.",split.map((c,i)=>i===orders?cell(c.label,"Mina",true):c),"1")];
 },
 shortcut:"Identify functional dependencies before decomposing.",trap:"Normalization is not simply removing duplicate rows."
};
const indexes:Demo={
 id:"depth-indexes",title:"Compare scan and sorted-key lookup",purpose:"A bounded array analogy for searchable keys, not a database query plan.",
 controls:[control("target","Target key",1,15,12)],
 trace:({target})=>{
  const a=[2,4,6,8,10,12,14],f:Frame[]=[];let lo=0,hi=a.length-1,probes=0,found=false;
  const state=(mid=-1)=>[...a.map((v,i)=>cell("key "+i,v,i===mid)),cell("target",target),cell("probes",probes),cell("candidate interval",lo+"…"+hi)];
  f.push(frame("Sorted keys","Use the sorted-key invariant to narrow the search.",state()));
  while(lo<=hi){const mid=Math.floor((lo+hi)/2);probes++;f.push(frame("Probe "+a[mid],"Compare the midpoint key with the target.",state(mid)));if(a[mid]===target){found=true;break;}if(a[mid]<target)lo=mid+1;else hi=mid-1;}
  return [...f,frame("Lookup complete",found?"The target key is present.":"The interval is empty; the target is absent.",state(),String(probes))];
 },
 shortcut:"Sorted order permits discarding half of the remaining interval.",trap:"Real index use depends on the database optimizer, selectivity and index type."
};
const averages:Demo={
 id:"depth-averages",title:"Balance the total",purpose:"Explore how changing one value affects the mean.",
 controls:[control("a","First value",0,20,6),control("b","Second value",0,20,8),control("c","Third value",0,20,10),control("extra","Include fourth value",0,1,0),control("d","Fourth value",0,20,16)],
 trace:({a,b,c,extra,d})=>{
  const values=extra?[a,b,c,d]:[a,b,c],total=values.reduce((x,y)=>x+y,0),mean=total/values.length;
  const state=values.map((v,i)=>cell("group "+(i+1),v));
  return [frame("Unequal groups","Count every group, including zero values.",state),frame("Total and count","Add values and count groups.",[...state,cell("total",total),cell("count",values.length)]),frame("Equal share","Divide total by count. Display rounded to two decimal places when needed.",values.map((_,i)=>cell("group "+(i+1),Number(mean.toFixed(2)))),String(Number(mean.toFixed(2))))];
 },
 shortcut:"Total = mean × count.",trap:"Do not average means of unequal-size groups without weights."
};
const relations:Demo={
 id:"depth-family-links",title:"Follow the requested direction",purpose:"Trace explicit parent links without guessing gender.",
 controls:[control("reverse","Reverse the relationship question",0,1,0),control("maternal","Use mother rather than father",0,1,0)],
 trace:({reverse,maternal})=>{
  const branch=maternal?"mother":"father",relation=reverse?"Grandchild":maternal?"Maternal grandmother":"Paternal grandmother";
  const state=[cell("Mira","mother of Dev"),cell("Dev",branch+" of Tara"),cell("Tara","child of Dev")];
  return [frame("Read only stated facts","Mira is Dev's mother; Dev is Tara's "+branch+".",state),frame("Follow two links",reverse?"Start at Mira and follow children to Tara.":"Start at Tara and follow parents to Mira.",[...state,cell("path",reverse?"Mira → Dev → Tara":"Tara → Dev → Mira",true)]),frame("Relationship","Name the relation from the question's viewpoint.",state,relation)];
 },
 shortcut:"Draw named parent/child edges and count generations.",trap:"Never infer gender from a name; the question supplies the parent role."
};
export const curriculumDepthLabs:Demo[]=[dfs,queens,normalization,indexes,averages,relations];
export const curriculumDepthBindings:Readonly<Record<string,string>>={
 "dsa.sorting.bubble.01":"bubble-sort","dsa.graph.dfs.01":dfs.id,"dsa.backtracking.01":queens.id,
 "sql.normalization.01":normalization.id,"sql.indexes.01":indexes.id,"aptitude.averages.01":averages.id,
 "reasoning.blood_relations.01":relations.id
};
