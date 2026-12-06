import type {Demo,Frame} from "./contracts";
const cell=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:string):Frame=>({title,narration,cells,...(output===undefined?{}:{output})});
export const pointerWrite:Demo={
 id:"c-pointer-write",title:"Follow the address, change the object",
 purpose:"A pointer contains an address, not a copy of the integer. Choose a target and observe which object changes. A and B are symbolic addresses, not real machine addresses.",
 controls:[{key:"a",label:"Value at A (x)",min:-5,max:10,initial:4},{key:"b",label:"Value at B (y)",min:-5,max:10,initial:9},{key:"target",label:"Pointer target (0=x,1=y)",min:0,max:1,initial:0},{key:"delta",label:"Increment through *p",min:-3,max:5,initial:2}],
 trace:({a,b,target,delta})=>{
  const address=target?"B":"A";
  const cells=(x:number,y:number,write=false)=>[cell("x at A",x,write&&!target),cell("y at B",y,write&&!!target),cell("p",address,true)];
  return [frame("Bind p","Store the selected object's address in p.",cells(a,b)),
   frame("Resolve *p","Dereference p to access the object at "+address+".",cells(a,b,true)),
   frame("Write through p","Update only that object. The pointer's address does not change.",cells(a+(target?0:delta),b+(target?delta:0),true),(a+(target?0:delta))+","+(b+(target?delta:0)))];
 },
 shortcut:"Read *p as the object designated by p. Predict the final x,y values separated by a comma.",
 trap:"Changing *p is not the same operation as assigning a different address to p."
};
export const doublePointer:Demo={
 id:"c-double-pointer",title:"Change a pointer through its address",
 purpose:"A pointer-to-pointer designates a pointer object. Compare redirecting p with modifying the integer reached by **pp.",
 controls:[{key:"x",label:"x",min:-5,max:10,initial:3},{key:"y",label:"y",min:-5,max:10,initial:8},{key:"redirect",label:"Redirect p to y (0=no,1=yes)",min:0,max:1,initial:1},{key:"value",label:"Write through **pp",min:-5,max:10,initial:6}],
 trace:({x,y,redirect,value})=>{
  const cells=(a:number,b:number,p:string)=>[cell("x at A",a),cell("y at B",b),cell("p at P",p,true),cell("pp","P")];
  const f=[frame("Two indirections","p stores A; pp stores the address P of p.",cells(x,y,"A"))];
  if(redirect)f.push(frame("*pp = &y","Writing to *pp changes p itself from A to B.",cells(x,y,"B")));
  const a=redirect?x:value,b=redirect?value:y;
  return [...f,frame("**pp = value","Follow pp to p, then follow p to the selected integer.",cells(a,b,redirect?"B":"A"),a+","+b)];
 },
 shortcut:"One dereference reaches the pointer object; two reach the integer. Predict x,y.",
 trap:"Changing *pp redirects the pointer; changing **pp writes the pointee."
};
export const reallocPath:Demo={
 id:"c-realloc-path",title:"Keep the owner until allocation succeeds",
 purpose:"Model the positive-size realloc contract, including failure and movement. A/B are symbolic allocations. Choose an outcome; success may preserve the address or move the allocation.",
 controls:[{key:"outcome",label:"0=failure,1=same address,2=moved",min:0,max:2,initial:2},{key:"a",label:"Old first element",min:0,max:9,initial:4},{key:"b",label:"Old second element",min:0,max:9,initial:7}],
 trace:({outcome,a,b})=>{
  const f=[frame("Before realloc","p owns a live two-element allocation A.",[cell("p","A",true),cell("A[0]",a),cell("A[1]",b)])];
  if(outcome===0)return [...f,frame("Failure","q is NULL. The original allocation remains valid; p still owns A.",[cell("q","NULL"),cell("p","A",true),cell("A[0]",a),cell("A[1]",b)],"A,2")];
  const addr=outcome===1?"A":"B";
  f.push(frame("Success","q designates the resized allocation. The first two values survive; the new slot is not initialized.",[cell("q",addr,true),cell("prefix 0",a),cell("prefix 1",b),cell("new slot","uninitialized")]));
  return [...f,frame("Adopt q","Assign p=q only after success. Do not use old aliases.",[cell("p",addr,true),cell("capacity",3),cell("old aliases","do not use")],addr+",3")];
 },
 shortcut:"Use a temporary q, check it, then update p. Predict owner,capacity (such as B,3).",
 trap:"Do not overwrite the sole owner on failure; do not read newly added storage before initialization."
};
export const queueWrap:Demo={
 id:"c-queue-wrap",title:"Move FIFO positions around a fixed buffer",
 purpose:"A circular queue preserves logical order while physical indices wrap. Change the initial head and two inserted values, then remove the first.",
 controls:[{key:"head",label:"Initial head",min:0,max:2,initial:2},{key:"a",label:"First value",min:0,max:9,initial:7},{key:"b",label:"Second value",min:0,max:9,initial:5}],
 trace:({head,a,b})=>{
  const slots=["empty","empty","empty"],cells=(h:number,count:number)=>[...slots.map((v,i)=>cell("slot "+i,v,i===h)),cell("head",h),cell("count",count)];
  const f=[frame("Empty queue","The next insertion uses (head+count) mod 3.",cells(head,0))];
  slots[head]=String(a);f.push(frame("Enqueue first","Insert at the current head when count is zero.",cells(head,1)));
  slots[(head+1)%3]=String(b);f.push(frame("Enqueue second","The second insertion may wrap to slot zero.",cells(head,2)));
  slots[head]="empty";const next=(head+1)%3;
  return [...f,frame("Dequeue first","Advance head modulo capacity and decrement count.",[...cells(next,1),cell("removed",a,true),cell("next front",b)],a+","+b)];
 },
 shortcut:"FIFO removes the earliest inserted value. Predict removed,next-front.",
 trap:"An empty physical slot is a teaching marker; actual C storage may retain its old bytes after removal."
};
export const cMemoryLabs=[pointerWrite,doublePointer,reallocPath,queueWrap];
