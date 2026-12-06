import type {Demo,Frame} from "./contracts";
const cell=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:string):Frame=>({title,narration,cells,...(output===undefined?{}:{output})});
export const assignmentOrder:Demo={
 id:"pseudo-assignment-order",title:"Which old values survive?",
 purpose:"Compare sequential updates with simultaneous assignment as explicitly defined in this pseudocode dialect.",
 controls:[{key:"a",label:"Initial a",min:-4,max:9,initial:2},{key:"b",label:"Initial b",min:-4,max:9,initial:9},{key:"parallel",label:"Simultaneous (0=no, 1=yes)",min:0,max:1,initial:0}],
 trace:({a,b,parallel})=>{
  const frames=[frame("Initial state","Both names have independent integer values.",[cell("a",a),cell("b",b)])];
  if(parallel){
   frames.push(frame("Evaluate both right sides","Read old b and old a before either write.",[cell("old a",a),cell("old b",b),cell("new a",b,true),cell("new b",a,true)]));
   return [...frames,frame("Commit both","The values are exchanged.",[cell("a",b,true),cell("b",a,true)],b+","+a)];
  }
  frames.push(frame("a ← b","The first write overwrites old a.",[cell("a",b,true),cell("b",b)]));
  return [...frames,frame("b ← a","The second read uses the updated a, not its old value.",[cell("a",b),cell("b",b,true)],b+","+b)];
 },
 shortcut:"Sequential reads use current state. Simultaneous assignment evaluates all right sides before any writes. Predict the pair separated by a comma.",
 trap:"Two sequential copies are not a swap unless the original values happen to be equal."
};
export const outputOrder:Demo={
 id:"pseudo-output-order",title:"Same final state, different printed trace",
 purpose:"Move PRINT before or after the update. Observe that output is an event at a particular time, not just the final value.",
 controls:[{key:"start",label:"Initial x",min:-3,max:5,initial:0},{key:"step",label:"Increment",min:-2,max:3,initial:2},{key:"n",label:"Iterations",min:0,max:5,initial:3},{key:"after",label:"Print after update (0=no,1=yes)",min:0,max:1,initial:0}],
 trace:({start,step,n,after})=>{
  let x=start;const output:number[]=[],f=[frame("Initialize","Output is initially empty.",[cell("x",x,true),cell("Output","empty")])];
  for(let i=0;i<n;i++){
   if(!after){output.push(x);f.push(frame("Print "+(i+1),"Observe the value before the update.",[cell("x",x,true),cell("Output",output.join(","))]));}
   x+=step;f.push(frame("Update "+(i+1),"Add the stated increment.",[cell("x",x,true),cell("Output",output.join(",")||"empty")]));
   if(after){output.push(x);f.push(frame("Print "+(i+1),"Observe the new value.",[cell("x",x,true),cell("Output",output.join(","))]));}
  }
  return [...f,frame("End","The final state depends on updates; the printed sequence also depends on their order.",[cell("Final x",x),cell("Output",output.join(",")||"empty",true)],output.join(",")||"empty")];
 },
 shortcut:"Final x = start + n × step. For the prediction, enter printed values separated by commas, or empty for zero iterations.",
 trap:"Do not report final x as the complete printed output."
};
export const bitMask:Demo={
 id:"pseudo-bit-mask",title:"Inspect the four-bit mask",
 purpose:"Compare AND, OR and XOR one position at a time. The output is an unsigned four-bit integer.",
 controls:[{key:"a",label:"Operand A",min:0,max:15,initial:6},{key:"b",label:"Operand B",min:0,max:15,initial:5},{key:"op",label:"Operation (0=AND,1=OR,2=XOR)",min:0,max:2,initial:0}],
 trace:({a,b,op})=>{
  const name=["AND","OR","XOR"][op],bits=(x:number)=>x.toString(2).padStart(4,"0");
  const f=[frame("Align bit positions",name+" combines corresponding bits only.",[cell("A",bits(a)),cell("B",bits(b))])];
  let result=0;const out=["?","?","?","?"];
  for(let k=3;k>=0;k--){
   const x=(a>>k)&1,y=(b>>k)&1,z=op===0?x&y:op===1?x|y:x^y;
   result+=z*2**k;out[3-k]=String(z);
   f.push(frame("Bit "+k,x+" "+name+" "+y+" gives "+z+".",[cell("A",bits(a)),cell("B",bits(b)),cell("Result",out.join(""),true)]));
  }
  return [...f,frame("Convert to decimal","Add the weights of all set result bits.",[cell("Result bits",bits(result)),cell("Decimal",result,true)],String(result))];
 },
 shortcut:"AND keeps both-set positions, OR keeps either-set positions, XOR keeps different positions.",
 trap:"XOR does not mean OR; if both bits are set, XOR produces zero."
};
export const recursiveOutput:Demo={
 id:"pseudo-recursive-output",title:"Follow the call stack into and out of recursion",
 purpose:"Move PRINT before or after a recursive call. Track each active invocation and the resulting output sequence.",
 controls:[{key:"n",label:"Initial n",min:0,max:6,initial:3},{key:"after",label:"Print after recursion (0=no,1=yes)",min:0,max:1,initial:1}],
 trace:({n,after})=>{
  const stack:number[]=[],out:number[]=[],f:Frame[]=[];
  const snapshot=()=>[...stack.map((v,i)=>cell("Frame "+i,"n="+v,i===stack.length-1)),cell("Output",out.join(",")||"empty")];
  function run(v:number){
   stack.push(v);f.push(frame("Enter f("+v+")","This invocation has its own local n.",snapshot()));
   if(v===0){stack.pop();f.push(frame("Base case","Return without printing or making another call.",snapshot()));return;}
   if(!after){out.push(v);f.push(frame("Print "+v,"Print during descent before the next call.",snapshot()));}
   run(v-1);
   if(after){out.push(v);f.push(frame("Print "+v,"Print after the deeper call returns.",snapshot()));}
   stack.pop();f.push(frame("Return from f("+v+")","The caller resumes with its saved local state.",snapshot()));
  }
  run(n);
  return [...f,frame("Complete","The call stack is empty.",[cell("Output",out.join(",")||"empty",true)],out.join(",")||"empty")];
 },
 shortcut:"Print before the call for descending output; print after it for ascending output. Use empty when n is zero.",
 trap:"The base case returns without printing. Each nonbase call prints exactly once."
};
export const pseudocodeLabs=[assignmentOrder,outputOrder,bitMask,recursiveOutput];

