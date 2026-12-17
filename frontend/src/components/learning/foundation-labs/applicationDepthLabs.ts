import type {Demo} from "./contracts";

const cell=(label:string,value:string|number,active=false)=>({label,value:String(value),active});
const control=(key:string,label:string,min:number,max:number,initial:number)=>({key,label,min,max,initial});
const frame=(title:string,narration:string,cells:ReturnType<typeof cell>[],output?:string)=>({title,narration,cells,layout:"relation" as const,...(output===undefined?{}:{output})});

const heap:Demo={
 id:"application-min-heap",title:"Move the smallest priority to the root",purpose:"Insert priorities, restore the heap invariant and remove the minimum twice.",
 controls:[control("a","Priority A",1,9,4),control("b","Priority B",1,9,2),control("c","Priority C",1,9,2),control("d","Priority D",1,9,7)],
 trace:({a,b,c,d})=>{
  const heap:number[]=[],removed:number[]=[],frames:ReturnType<typeof frame>[]=[];
  const snap=(title:string,narration:string,active=-1,output?:string)=>frames.push(frame(title,narration,[...heap.map((v,i)=>cell("slot "+i,v,i===active)),cell("extracted",removed.join(", ")||"none")],output));
  snap("Empty heap","Insert each job without losing equal priorities.");
  for(const value of [a,b,c,d]){
   heap.push(value);let j=heap.length-1;snap("Append "+value,"Place the priority at the next leaf.",j);
   while(j>0){const p=Math.floor((j-1)/2);if(heap[p]<=heap[j])break;[heap[p],heap[j]]=[heap[j],heap[p]];j=p;snap("Sift up","Swap a child smaller than its parent.",j);}
   snap("Heap restored","Every parent is no greater than its children.");
  }
  for(let k=0;k<2;k++){
   removed.push(heap[0]);const tail=heap.pop()!;if(heap.length)heap[0]=tail;snap("Extract minimum","Remove one root, then move the last leaf to the root.",0);
   let j=0;while(2*j+1<heap.length){let child=2*j+1;if(child+1<heap.length&&heap[child+1]<heap[child])child++;if(heap[j]<=heap[child])break;[heap[j],heap[child]]=[heap[child],heap[j]];j=child;snap("Sift down","Swap with the smaller child while needed.",j);}
   snap("Heap restored","The next minimum is again at the root.");
  }
  snap("Read the extracted priorities","Duplicate values remain separate items.",-1,removed.join(", "));return frames;
 },shortcut:"Parent index is floor((i−1)/2); children are 2i+1 and 2i+2.",trap:"A heap array is not a sorted array."
};
const reversal:Demo={
 id:"application-list-reversal",title:"Save the next link before reversing it",purpose:"Track node identity and pointer assignments independently of values.",
 controls:[control("length","Number of nodes",1,6,3),control("start","First displayed value",0,9,1)],
 trace:({length,start})=>{
  const links=Array.from({length},(_,i)=>i+1<length?i+1:-1),frames:ReturnType<typeof frame>[]=[];let prev=-1,cur=0,saved=-1;
  const label=(i:number)=>i<0?"null":"N"+i;
  const snap=(title:string,narration:string,output?:string)=>frames.push(frame(title,narration,[...links.map((v,i)=>cell(label(i)+" ("+(start+i)+")",label(v),i===cur)),cell("prev",label(prev)),cell("current",label(cur)),cell("saved next",label(saved))],output));
  snap("Original list","Start with prev=null and current at the old head.");
  while(cur>=0){saved=links[cur];snap("Save next","Preserve the unvisited suffix before writing the link.");links[cur]=prev;snap("Reverse link","Point the current node to the already reversed prefix.");prev=cur;cur=saved;snap("Advance pointers","Move prev and current forward using the saved next.");}
  const out:number[]=[];for(let j=prev;j>=0;j=links[j])out.push(start+j);
  snap("New head","Follow the reversed links starting at prev.",out.join(" → "));return frames;
 },shortcut:"saved=current.next; current.next=prev; prev=current; current=saved.",trap:"Overwriting next before saving it can lose the rest of the list."
};
const nested:Demo={
 id:"application-dependent-loops",title:"Watch the triangular loop grow",purpose:"Show each actual inner iteration rather than assuming a rectangular loop.",
 controls:[control("n","Outer limit",1,6,3)],
 trace:({n})=>{
  let count=0;const frames=[frame("Start","Both loop bounds are inclusive.",[cell("count",0)])];
  for(let j=1;j<=n;j++){frames.push(frame("Outer "+j,"The inner loop runs from 1 through "+j+".",[cell("j",j),cell("inner limit",j),cell("count",count)]));for(let k=1;k<=j;k++){count++;frames.push(frame("Visit ("+j+", "+k+")","Increment once for this pair.",[cell("j",j),cell("k",k,true),cell("count",count)]));}}
  return [...frames,frame("Finished","Sum the dependent inner bounds: 1 + 2 + ... + n.",[cell("count",count)],String(count))];
 },shortcut:"1+2+…+n = n(n+1)/2.",trap:"n² applies to a full n by n rectangular loop, not this loop."
};
const having:Demo={
 id:"application-having-count",title:"Count rows, then filter groups",purpose:"Track group counts and the inclusive HAVING predicate.",
 controls:[control("a","Rows in A",1,5,2),control("b","Rows in B",1,5,4),control("c","Rows in C",1,5,3),control("threshold","Minimum count",1,6,3)],
 trace:({a,b,c,threshold})=>{
  const names=["A","B","C"],counts=[a,b,c],totals=[0,0,0],kept:string[]=[],frames:ReturnType<typeof frame>[]=[];
  const state=()=>names.map((v,i)=>cell(v+" count",totals[i]));
  frames.push(frame("Source rows","Every input row belongs to one group.",names.map((v,i)=>cell(v+" rows",counts[i]))));
  for(let i=0;i<3;i++)for(let j=0;j<counts[i];j++){totals[i]++;frames.push(frame("Read "+names[i]+" row "+(j+1),"Increment only this group's COUNT(*).",state()));}
  for(let i=0;i<3;i++){if(totals[i]>=threshold)kept.push(names[i]);frames.push(frame("HAVING for "+names[i],"Compare the group count with the minimum.",[...state(),cell("threshold",threshold),cell("decision",totals[i]>=threshold?"keep":"discard",true),cell("retained",kept.join(", ")||"none")]));}
  return [...frames,frame("Result","Groups whose count equals the threshold also qualify.",[cell("groups",kept.join(", ")||"none"),cell("count",kept.length)],String(kept.length))];
 },shortcut:"WHERE filters source rows; HAVING filters aggregate groups.",trap:"COUNT(*) counts rows, not distinct values."
};
const sqlNull:Demo={
 id:"application-null-comparison",title:"Follow TRUE, FALSE and UNKNOWN",purpose:"Compare a nullable column with a value and see which rows pass WHERE.",
 controls:[control("target","Comparison value",0,9,4),control("a","First row",0,9,4),control("b","Third row",0,9,7),control("equals","Use equality (1) or inequality (0)",0,1,0)],
 trace:({target,a,b,equals})=>{
  const rows=[a,null,b],kept:number[]=[],frames=[frame("Input","NULL means unknown; it is not the number zero.",rows.map((v,i)=>cell("row "+(i+1),v===null?"NULL":v)))];
  rows.forEach((v,i)=>{const result=v===null?"UNKNOWN":(equals?v===target:v!==target)?"TRUE":"FALSE";if(result==="TRUE")kept.push(i+1);frames.push(frame("Evaluate row "+(i+1),"Only TRUE passes the WHERE predicate.",[cell("value",v===null?"NULL":v),cell("target",target),cell("truth",result,true),cell("retained IDs",kept.join(", ")||"none")]));});
  return [...frames,frame("Filtered result","FALSE and UNKNOWN are both excluded, but are distinct truth values.",[cell("retained IDs",kept.join(", ")||"none"),cell("count",kept.length)],String(kept.length))];
 },shortcut:"Use IS NULL to explicitly test for NULL.",trap:"Comparisons with NULL are UNKNOWN, not ordinary inequality."
};
const mixture:Demo={
 id:"application-mixture",title:"Recover the amount of solute",purpose:"Compute weighted concentration using actual volumes, assuming additive volumes.",
 controls:[control("a","First volume (L)",1,5,2),control("b","Second volume (L)",1,5,3),control("x","First concentration (%)",0,100,20),control("y","Second concentration (%)",0,100,40)],
 trace:({a,b,x,y})=>{
  const total=a*x+b*y,mean=Number((total/(a+b)).toFixed(2));
  return [frame("Two solutions","The amounts need not be equal.",[cell("A",a+" L at "+x+"%"),cell("B",b+" L at "+y+"%")]),frame("Compute solute A","Volume times concentration divided by 100.",[cell("A solute",a*x/100+" L")]),frame("Compute solute B","Use the second volume as its weight.",[cell("A solute",a*x/100+" L"),cell("B solute",b*y/100+" L")]),frame("Combine","Add solute and volume separately.",[cell("solute",total/100+" L"),cell("volume",a+b+" L")]),frame("Concentration","Divide total solute by total volume and multiply by 100. Rounded to two decimals if needed.",[cell("concentration",mean+"%")],String(mean)+"%")];
 },shortcut:"Weighted concentration = (v1×p1+v2×p2)/(v1+v2).",trap:"A simple average only works for equal volumes."
};
export const applicationDepthLabs:Demo[]=[heap,reversal,nested,having,sqlNull,mixture];
export const applicationDepthBindings:Readonly<Record<string,string>>={
 "dsa.heap.ops.01":heap.id,"dsa.linked_list.reversal.01":reversal.id,
 "pseudocode.nested.01":nested.id,"sql.group_by_having.01":having.id,
 "sql.null_three_valued.01":sqlNull.id,"aptitude.mixtures.01":mixture.id
};
