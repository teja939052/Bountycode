// Deterministic extension of the existing parametric intake workflow.
// No LLM calls, no execution of arbitrary question source, no release authority.
// Each family is formative only; numeric variants are NOT independent families.
const cell=(label,value)=>({label,value:String(value)});
const fmt=a=>a.join(", ");
const sum=a=>a.reduce((s,x)=>s+x,0);
const model=(prompt,answer,hint,explanation,before,after,check,distractors)=>({prompt,answer:String(answer),hint,explanation,before,after,check:String(check),distractors:distractors.map(String)});
const families=[
 {key:"integer-copy",language:"java",skill:"coding.variables",lesson:"coding.variables.intro.01",layout:"relation",make:i=>{
  const x=11+i*3,y=x+4+i%5;
  return model("In Java: int a = "+x+"; int b = a; a = "+y+"; What is b?",x,"Follow the integer assigned to b before a changes.","Copying an int stores a separate value. Changing a does not change b.",[cell("a before",x),cell("b","?"),cell("new a",y)],[cell("a",y),cell("b",x)],Number(String(x)),[y,x+y,x-1]);
 }},
 {key:"pointer-write",language:"c",skill:"c.pointers",lesson:"c.pointers.dereference.01",layout:"relation",make:i=>{
  const x=i+3,y=i*2+17;
  return model("In C: int x = "+x+"; int *p = &x; *p = "+y+"; What is x now?",y,"Follow p to the object it designates.","p stores the address of x. Assigning through *p changes x, not the stored address.",[cell("x",x),cell("p","&x")],[cell("x",y),cell("p","&x")],({x:y}).x,[x,y+x,y-1]);
 }},
 {key:"vector-size",language:"cpp",skill:"cpp.stl_containers",lesson:"cpp.stl.vector.01",layout:"array",make:i=>{
  const start=2+i%5,adds=2+Math.floor(i/5),v=Array.from({length:start},(_,j)=>j+1);
  const a=Array.from({length:adds},(_,j)=>i+j+10);
  return model("A C++ vector initially contains ["+fmt(v)+"]. Append each of ["+fmt(a)+"] with push_back. What is its final size?",start+adds,"Each append adds exactly one element.","Count the initial elements and the appended elements.",[cell("Initial size",start),cell("Appends",adds)],[cell("Final size",start+adds),cell("Last index",start+adds-1)],[...v,...a].length,[start,start+adds-1,start+adds+1]);
 }},
 {key:"range-count",language:"python",skill:"python.for_loops",lesson:"python.loops.for_range.01",layout:"timeline",make:i=>{
  const start=1+i%4,step=2+i%3,stop=start+step*(2+Math.floor(i/4))+1;
  const n=Math.ceil((stop-start)/step),visited=[];for(let j=start;j<stop;j+=step)visited.push(j);
  return model("How many iterations does Python's for j in range("+start+", "+stop+", "+step+") perform?",n,"Start at the first argument and never include the exclusive stop.","The visited values are "+fmt(visited)+". Count them.",[cell("Start",start),cell("Exclusive stop",stop),cell("Step",step)],[cell("Visited",fmt(visited)),cell("Count",n)],visited.length,[n-1,n+1,stop-start]);
 }},
 {key:"java-method",language:"java",skill:"java.classes_objects_java",lesson:"java.methods.01",layout:"flow",make:i=>{
  const x=i+2,m=2+i%4,b=1+i%3,result=x*m+b;
  let check=b;for(let j=0;j<m;j++)check+=x;
  return model("In Java, static int transform(int n) { return n * "+m+" + "+b+"; } What does transform("+x+") return?",result,"Substitute the argument into parameter n.","Multiply the parameter first, then add the constant.",[cell("Argument",x),cell("Multiplier",m),cell("Constant",b)],[cell("Product",x*m),cell("Returned value",result)],check,[x+m+b,x*m,result+b]);
 }},
 {key:"binary-interval",skill:"dsa.binary_search",lesson:"dsa.binary_search.01",layout:"array",make:i=>{
  const offset=3*i,step=2+i%3,arr=Array.from({length:7},(_,j)=>offset+j*step),target=arr[i%3===0?1:5],mid=3,lower=target<arr[mid]?0:4,upper=target<arr[mid]?2:6;
  const retained=arr.map((v,j)=>({v,j})).filter(o=>target<arr[mid]?o.v<arr[mid]:o.v>arr[mid]);
  const check=retained[0].j+".."+retained.at(-1).j;
  return model("Binary search uses inclusive zero-based bounds 0..6 in ["+fmt(arr)+"], target "+target+". After the first comparison at index 3, which interval remains?",lower+".."+upper,"Compare the target with the middle value and exclude the middle itself.","Sorted order rules out the other side including the tested middle.",[cell("lo",0),cell("mid value",arr[mid]),cell("target",target),cell("hi",6)],[cell("lo",lower),cell("hi",upper)],check,[target<arr[mid]?"4..6":"0..2",target<arr[mid]?"0..3":"3..6","0..6"]);
 }},
 {key:"fixed-window",skill:"dsa.fixed_sliding_window",lesson:"dsa.sliding_window.max_sum.01",layout:"array",make:i=>{
  const a=[i%5-4,2+i%7,1-i%3,i+3,4-i%6],k=2+i%2;
  const totals=Array.from({length:a.length-k+1},(_,j)=>sum(a.slice(j,j+k))),answer=Math.max(...totals);
  let running=sum(a.slice(0,k)),check=running;for(let j=k;j<a.length;j++){running+=a[j]-a[j-k];check=Math.max(check,running);}
  return model("Find the maximum sum of exactly "+k+" consecutive elements of ["+fmt(a)+"].",answer,"Evaluate a fixed window, then remove the outgoing value and add the incoming value.","The valid window sums are "+fmt(totals)+". Take the largest.",[cell("Array",fmt(a)),cell("Window length",k)],[cell("Window sums",fmt(totals)),cell("Maximum",answer)],check,[Math.min(...totals),sum(a),answer+1,answer-1]);
 }},
 {key:"join-pairs",skill:"sql.inner_join",lesson:"sql.join.inner.01",layout:"relation",make:i=>{
  const a=1+i%4,b=1+Math.floor(i/4),c=1+i%3;
  const l=[...Array(a).fill(1),...Array(b).fill(2)],r=[...Array(c).fill(1),2,3];
  const answer=a*c+b;let check=0;for(const x of l)for(const y of r)if(x===y)check++;
  return model("SQL tables L and R have key columns. L has "+a+" rows with key 1 and "+b+" with key 2. R has "+c+" rows with key 1, one with key 2 and one with key 3. With no DISTINCT, how many rows does L INNER JOIN R ON L.key=R.key return?",answer,"Count each matching pair, including repeated keys.","Multiply counts for each matching key, then sum. Key 3 contributes zero.",[cell("L key 1",a),cell("R key 1",c),cell("L key 2",b),cell("R key 2",1)],[cell("Key 1 pairs",a*c),cell("Key 2 pairs",b),cell("Total",answer)],check,[a+b,c+1,answer+1,answer-1]);
 }},
 {key:"round-robin",skill:"os.cpu_scheduling_algorithms",lesson:"os.cpu_scheduling_round_robin.01",layout:"timeline",make:i=>{
  const burst=[3+i%5,1+Math.floor(i/5),2+i%4],q=1+i%3,remaining=[...burst],queue=[0,1,2],finish=[0,0,0];let time=0;const slices=[];
  while(queue.length){const j=queue.shift(),used=Math.min(q,remaining[j]);time+=used;remaining[j]-=used;slices.push("ABC"[j]+":"+used);if(remaining[j])queue.push(j);else finish[j]=time;}
  const units=[...burst];let t=0,check=0;
  while(units.some(x=>x>0)){for(let j=0;j<3;j++)for(let k=0;k<q&&units[j]>0;k++){units[j]--;t++;if(j===0&&units[j]===0)check=t;}}
  return model("Round robin: all processes arrive at time 0, ready queue A,B,C, bursts "+fmt(burst)+", quantum "+q+", zero context-switch overhead. At what time does A complete?",finish[0],"Run each process for at most the quantum and requeue unfinished work at the tail.","Dispatch slices (process:duration) are "+fmt(slices)+". A completes at the end of its final slice.",[cell("A burst",burst[0]),cell("B burst",burst[1]),cell("C burst",burst[2]),cell("Quantum",q)],[cell("A completion",finish[0]),cell("B completion",finish[1]),cell("C completion",finish[2])],check,[burst[0],finish[0]+1,finish[0]-1,time]);
 }},
 {key:"successive-percent",skill:"aptitude.successive_percentage",lesson:"aptitude.percentage.successive.01",layout:"flow",make:i=>{
  const base=1000*(i+1),up=10+5*(i%3),down=10+5*(i%4),first=base*(100+up)/100,answer=first*(100-down)/100;
  const check=base+base*up/100-(base+base*up/100)*down/100;
  return model("A price of "+base+" rises by "+up+"% and then falls by "+down+"%. What is the final price?",answer,"The discount is calculated from the increased price, not the original price.","Apply the increase and then the decrease to the changed base.",[cell("Original",base),cell("Increase",up+"%"),cell("Decrease",down+"%")],[cell("After increase",first),cell("Final",answer)],check,[base,base*(100+up-down)/100,answer+10,answer-10]);
 }}
];

function choices(m,i){
 const options=[...new Set([m.answer,...m.distractors])].slice(0,4);
 if(options.length<3||m.answer!==m.check)throw Error("Oracle or distractor mismatch");
 const shift=i%options.length;
 const rotated=[...options.slice(shift),...options.slice(0,shift)];
 return {options:rotated,correct_index:rotated.indexOf(m.answer)};
}
function scenario(m,label,i){
 const {options,correct_index}=choices(m,i);
 return {label,setup:m.prompt,steps:[{state:m.before,prompt:m.prompt,options,correct_index,explanation:m.explanation,next_state:m.after}]};
}
function generate(count=20){
 if(!Number.isInteger(count)||count<1||count>20)throw Error("Review batch limit is 20 per family");
 const prompts=new Set(),ids=new Set();
 return families.map((f,batch)=>{
  const questions=[];
  for(let i=0;i<count;i++){
   const m=f.make(i),id="bc-g20-param-"+f.key+"-"+String(i+1).padStart(3,"0");
   if(ids.has(id)||prompts.has(m.prompt))throw Error("Duplicate prompt or identity: "+id);
   ids.add(id);prompts.add(m.prompt);
   const {options,correct_index}=choices(m,i);
   // All instances from the template share a family. Transfer examples are
   // formative, not new independent evidence. No approved cognitive metadata.
   const other=f.make((i+1)%20);
   questions.push({id,type:"mcq",topic:f.skill.split(".")[0],sub_topic:f.skill.split(".")[1],
    ...(f.language?{language:f.language}:{}),difficulty:"easy",question:m.prompt,title:f.key.replaceAll("-"," "),options,correct_index,correct_answer:m.answer,
    explanation:m.explanation,hints:[m.hint],assessment_only:false,review_state:"unverified",trust_status:"UNVERIFIED",serving_status:"UNPUBLISHED",
    skill_id:f.skill,estimated_minutes:3,companies:[],family:"parametric:"+f.key,
    proposed_lesson_id:f.lesson,provenance:"Original deterministic parametric intake; no employer attribution",
    candidate_binding:{skill_id:f.skill,version:"golden-parametric-v1",estimated_minutes:3},
    proposed_practice_visuals:{version:"practice-visual-v1",review_status:"UNVERIFIED",
     neutral:{layout:f.layout,caption:"Initial information",cells:m.before},
     hints:[{layout:f.layout,caption:m.hint,cells:[...m.before,{label:"Next reasoning step",value:"Apply the rule in the hint"}]}],
     solution:{version:"guided-trace-v1",title:"Explore "+f.key.replaceAll("-"," "),goal:m.explanation,scenarios:[scenario(m,"Original case",i),scenario(other,"Compare another case",i+1)]}}
   });
  }
  return {schema_version:1,batch:batch+1,family:"parametric:"+f.key,release_status:"UNVERIFIED_UNPUBLISHED",questions};
 });
}
export {generate};
