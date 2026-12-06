import type {Demo,Frame,Language} from "./contracts";
const cell=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:string):Frame=>({title,narration,cells,...(output===undefined?{}:{output})});
const print=(l:Language,v:string)=>l==="python"?`print(${v})`:l==="java"?`System.out.println(${v});`:l==="cpp"?`std::cout << ${v};`:`printf("%d", ${v});`;
export const loopLifecycle:Demo={
 id:"beginner-loop-lifecycle",title:"Follow the condition, body and update",
 purpose:"A loop changes state over time. Count the visits, but also inspect the final failed condition.",
 controls:[{key:"start",label:"Starting index",min:0,max:6,initial:1},{key:"end",label:"Inclusive end",min:0,max:6,initial:3},{key:"step",label:"Positive step",min:1,max:3,initial:1}],
 trace:({start,end,step})=>{
  let i=start,count=0;const f=[frame("Initialize","Set the starting state exactly once.",[cell("i",i,true),cell("Visits",0)])];
  while(i<=end){f.push(frame("Condition true","The current index is within the inclusive bound.",[cell("i",i,true),cell("Condition",i+" <= "+end)]));count++;
   f.push(frame("Body","Perform one visit.",[cell("i",i),cell("Visits",count,true)]));i+=step;
   f.push(frame("Update","Advance by "+step+" before testing again.",[cell("i",i,true),cell("Visits",count)]));}
  return [...f,frame("Condition false","The current index exceeds the bound. The body does not execute again.",[cell("i",i),cell("Visits",count,true)],String(count))];
 },
 code:({start,end,step},l)=>l==="python"?`i = ${start}\ncount = 0\nwhile i <= ${end}:\n    count += 1\n    i += ${step}\nprint(count)`:`int i = ${start}, count = 0;\nwhile (i <= ${end}) {\n    count++;\n    i += ${step};\n}\n${print(l,"count")}`,
 shortcut:"For start<=end and positive step, visits = floor((end-start)/step)+1. Otherwise zero.",trap:"The failed final condition is a check, not another body execution."
};
export const arbitraryAccumulator:Demo={
 id:"beginner-accumulator",title:"Keep the running total alive",
 purpose:"An accumulator remembers the processed prefix. Change the values and compare a correct initialization with a reset bug.",
 controls:[{key:"a",label:"First value",min:-5,max:9,initial:3},{key:"b",label:"Second value",min:-5,max:9,initial:1},{key:"c",label:"Third value",min:-5,max:9,initial:4},{key:"reset",label:"Reset each iteration (0=no, 1=yes)",min:0,max:1,initial:0}],
 trace:({a,b,c,reset})=>{
  const values=[a,b,c];let total=0;const f=[frame("Initialize","Start with the additive identity zero.",[cell("Total",0,true)])];
  values.forEach((v,i)=>{if(reset){total=0;f.push(frame("Incorrect reset","This erases the sum of the earlier prefix.",[cell("Total",0,true)]));}
   const before=total;total+=v;f.push(frame("Process index "+i,before+" + "+v+" = "+total,[...values.map((x,j)=>cell("a["+j+"]",x,i===j)),cell("Total",total,true)]));});
  return [...f,frame("Result",reset?"Only the last contribution survives.":"The total includes all three values.",[cell("Total",total,true)],String(total))];
 },
 code:({a,b,c,reset},l)=>{
  if(l==="python")return `a = [${a}, ${b}, ${c}]\ntotal = 0\nfor x in a:\n${reset?"    total = 0\n":""}    total += x\nprint(total)`;
  const decl=l==="java"?`int[] a = {${a}, ${b}, ${c}};`:`int a[] = {${a}, ${b}, ${c}};`;
  return `${decl}\nint total = 0;\nfor(int i=0; i<3; i++){\n${reset?"    total = 0;\n":""}    total += a[i];\n}\n${print(l,"total")}`;
 },
 shortcut:"The invariant before index i is total = sum of elements before i.",trap:"Resetting inside the loop breaks this invariant; a zero-length sum still returns zero."
};
export const nestedVisits:Demo={
 id:"beginner-nested-visits",title:"See the inner loop restart",
 purpose:"A rectangular traversal visits every row-column pair. The inner index starts over for each outer iteration.",
 controls:[{key:"rows",label:"Rows",min:0,max:4,initial:2},{key:"cols",label:"Columns",min:0,max:4,initial:3}],
 trace:({rows,cols})=>{
  const visited=new Set<string>(),f=[frame("Start","No cells visited.",[cell("Visits",0)])];
  const cells=(active:string)=>Array.from({length:rows*cols},(_,k)=>{const id=Math.floor(k/cols)+","+k%cols;return {label:id,value:visited.has(id)?"visited":"—",active:id===active};});
  for(let i=0;i<rows;i++)for(let j=0;j<cols;j++){const key=i+","+j;visited.add(key);f.push(frame("Visit ("+key+")","Row "+i+", column "+j+". Inner loop runs before advancing the row.",cells(key)));}
  return [...f,frame("Complete","The independent counts multiply.",[...cells(""),cell("Visits",visited.size,true)],String(visited.size))];
 },
 code:({rows,cols},l)=>l==="python"?`count = 0\nfor i in range(${rows}):\n    for j in range(${cols}):\n        count += 1\nprint(count)`:`int count = 0;\nfor(int i=0; i<${rows}; i++) {\n    for(int j=0; j<${cols}; j++) count++;\n}\n${print(l,"count")}`,
 shortcut:"Independent rectangular bounds produce rows × columns visits.",trap:"If either dimension is zero, there are no inner-body executions."
};
export const dependentPairs:Demo={
 id:"beginner-dependent-pairs",title:"Visit each unordered pair once",
 purpose:"A dependent inner bound removes self-pairs and mirrored pairs. Watch which pairs survive i<j.",
 controls:[{key:"n",label:"Number of positions",min:0,max:6,initial:4}],
 trace:({n})=>{
  const f=[frame("Start","Only pairs with i<j will be visited.",[cell("Positions",n),cell("Pairs",0)])];let count=0;
  for(let i=0;i<n;i++){f.push(frame("Outer index "+i,"Begin the inner loop at i+1, not zero.",[cell("i",i,true),cell("Start j",i+1),cell("Pairs",count)]));
   for(let j=i+1;j<n;j++){count++;f.push(frame("Pair ("+i+","+j+")","This pair has distinct positions and will not be revisited in reverse order.",Array.from({length:n},(_,k)=>cell("Index "+k,k===i?"i":k===j?"j":"—",k===i||k===j)).concat(cell("Pairs",count,true))));}}
  return [...f,frame("Complete","Add the inner counts: n−1 through zero.",[cell("Pairs",count,true)],String(count))];
 },
 code:({n},l)=>l==="python"?`count = 0\nfor i in range(${n}):\n    for j in range(i+1, ${n}):\n        count += 1\nprint(count)`:`int count = 0;\nfor(int i=0; i<${n}; i++) {\n    for(int j=i+1; j<${n}; j++) count++;\n}\n${print(l,"count")}`,
 shortcut:"n(n−1)/2 distinct unordered index pairs; quadratic growth for large n.",trap:"Do not use this enumeration when ordered pairs or self-pairs are required."
};
export const beginnerLoopLabs=[loopLifecycle,arbitraryAccumulator,nestedVisits,dependentPairs];
