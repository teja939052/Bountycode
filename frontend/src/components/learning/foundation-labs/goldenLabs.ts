import type {Control,Demo,Frame} from "./contracts";

// Bounded, deterministic conceptual models. No execution of student code.
// One frame protocol serves all subjects; layout is a semantic presentation hint.
const c=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const f=(title:string,narration:string,cells:Frame["cells"],output?:string,layout:Frame["layout"]="flow"):Frame=>({title,narration,cells,output,layout});
const control=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const lab=(id:string,title:string,purpose:string,controls:Control[],trace:Demo["trace"],shortcut:string,trap:string):Demo=>({id,title,purpose,controls,trace,shortcut,trap});

export const goldenLabs:Demo[]=[
 lab("golden-jvm","Source to console","Follow a simplified Java compilation and execution path.",[control("message","Message choice (0=Hello, 1=Welcome)",0,1,0)],({message})=>{
  const m=message?"Welcome":"Hello";
  return [f("Write source","Java source contains the println call.",[c("Main.java",'println("'+m+'")',true)]),f("Compile","javac produces JVM bytecode, not a printed message.",[c("Source","Main.java"),c("javac","compile",true),c("Artifact","Main.class")]),f("Execute","The JVM executes the class and println writes to the console.",[c("Main.class","bytecode"),c("JVM","execute",true),c("Console",m,true)],m)];
 },"Source → class file → JVM → output.","A class file is not the source text or console output."),
 lab("golden-java-copy","Primitive copy versus reference copy","Compare two primitive variables with two references to the same array.",[control("start","Initial value",0,9,4),control("next","Replacement",0,9,8),control("ref","Model (0=int copy, 1=array reference)",0,1,0)],({start,next,ref})=>[
  f("Create",ref?"a refers to one array.":"a stores an integer.",[c("a",ref?"object A":start),...(ref?[c("Object A[0]",start,true)]:[])],undefined,"relation"),
  f("Copy",ref?"b=a copies the reference, not the array.":"b=a copies the integer value.",[c("a",ref?"object A":start),c("b",ref?"object A":start,true),...(ref?[c("Object A[0]",start)]:[])],undefined,"relation"),
  f("Change through b",ref?"b[0] changes the shared array; a[0] sees the change.":"b receives a new integer; a is unchanged.",[c("a",ref?"object A":start),c("b",ref?"object A":next,true),...(ref?[c("Object A[0]",next,true)]:[])],String(ref?next:start),"relation")
 ],"Predict the value read through a.","Rebinding a reference and mutating its object are different."),
 lab("golden-exclusive-loop","Follow the exclusive boundary","Trace initialization, test, body and positive update.",[control("start","Start",0,8,2),control("stop","Exclusive stop",0,10,7),control("stride","Step",1,3,2)],({start,stop,stride})=>{
  const visits:number[]=[];const frames=[f("Initialize","Set the starting value.",[c("i",start,true),c("Stop",stop)])];let i=start;
  while(i<stop){visits.push(i);frames.push(f("Visit "+i,"The test i < stop is true; execute the body, then update.",[c("i",i,true),c("Test",i+" < "+stop),c("Visited",visits.join(", "))]));i+=stride;}
  return [...frames,f("Stop","The condition is false; no further body execution.",[c("Next candidate",i),c("Stop",stop),c("Visited",visits.join(", ")||"none",true)],visits.join(",")||"none")];
 },"Predict the visited values, separated by commas, or none.","The exclusive stop is never visited."),
 lab("golden-cpp-reference","Reference or copy?","Observe whether writing through the second name changes x.",[control("x","Initial x",-5,10,7),control("replacement","Write through r",-5,10,3),control("alias","Declaration (0=copy, 1=reference)",0,1,1)],({x,replacement,alias})=>[
  f("Declare x","x holds an integer.",[c("x",x,true)],undefined,"relation"),
  f("Declare r",alias?"int& r=x names the existing object.":"int r=x creates another integer.",[c("x",x),c("r",alias?"alias of x":x,true)],undefined,"relation"),
  f("Assign r",alias?"The existing x changes.":"Only the copy changes.",[c("x",alias?replacement:x,!!alias),c("r",replacement,true)],String(alias?replacement:x),"relation")
 ],"Predict x after writing through r.","A C++ reference is initialized to an object; assignment does not reseat it."),
 lab("golden-vector","Grow a vector","Append values and distinguish size from the last index.",[control("value","Appended value",-9,20,12),control("count","Number of appends",0,4,1)],({value,count})=>{
  const a=[4,8];const frames=[f("Initial vector","Two elements, indices 0 and 1.",a.map((v,i)=>c(String(i),v)),undefined,"array")];
  for(let i=0;i<count;i++){a.push(value+i);frames.push(f("push_back","One new element increases size by one.",a.map((v,j)=>c(String(j),v,j===a.length-1)),undefined,"array"));}
  return [...frames,f("Inspect size","Size counts elements. The last index is size − 1.",[c("Size",a.length,true),c("Last index",a.length-1),c("Last value",a[a.length-1])],String(a.length))];
 },"Predict the final size.","Do not read index size; it is outside the vector."),
 lab("golden-python-alias","One list or two?","Compare mutation through an alias with mutation of a flat shallow copy.",[control("initial","First element",0,9,1),control("replacement","New first element",0,9,9),control("copy","Assignment (0=alias, 1=copy)",0,1,0)],({initial,replacement,copy})=>[
  f("Create a","a refers to list A.",[c("a","A"),c("List A","["+initial+", 2]",true)],undefined,"relation"),
  f("Bind b",copy?"b=a.copy() makes a new outer list.":"b=a gives another reference to A.",[c("a","A"),c("b",copy?"B":"A",true),c("List A","["+initial+", 2]"),...(copy?[c("List B","["+initial+", 2]")]:[])],undefined,"relation"),
  f("Mutate b[0]",copy?"The copied flat list changes; A stays the same.":"Both names refer to the changed list.",[c("a","A"),c("b",copy?"B":"A"),c("List A","["+(copy?initial:replacement)+", 2]",!copy),...(copy?[c("List B","["+replacement+", 2]",true)]:[])],String(copy?initial:replacement),"relation")
 ],"Predict a[0] after mutation.","A shallow copy can still share nested mutable objects."),
 lab("golden-window","Move a fixed window","Remove the outgoing value and add the incoming value.",[control("a","First value",-5,9,2),control("b","Second value",-5,9,5),control("d","Third value",-5,9,1),control("e","Fourth value",-5,9,7),control("k","Window length",1,4,2)],({a,b,d,e,k})=>{
  const v=[a,b,d,e];let sum=v.slice(0,k).reduce((s,x)=>s+x,0),best=sum;
  const cells=(left:number)=>[...v.map((x,i)=>c(String(i),x,i>=left&&i<left+k)),c("Sum",sum),c("Best",best)];
  const frames=[f("First window","Initialize from a real window, even when values are negative.",cells(0),undefined,"array")];
  for(let i=k;i<v.length;i++){const old=sum;sum+=v[i]-v[i-k];best=Math.max(best,sum);frames.push(f("Slide",old+" − ("+v[i-k]+") + ("+v[i]+") = "+sum,cells(i-k+1),undefined,"array"));}
  return [...frames,f("Maximum","The largest valid window sum is "+best,[c("Maximum",best,true)],String(best))];
 },"One subtraction and addition per slide.","Do not initialize best to zero if every window is negative."),
 lab("golden-inner-join","Every matching pair counts","Explore duplicate matching keys in an inner join.",[control("matches","Enrollments for student 1",0,4,2),control("second","Enrollments for student 2",0,3,0)],({matches,second})=>{
  const right=[...Array.from({length:matches},(_,i)=>c("Enrollment "+(i+1),"ID 1")), ...Array.from({length:second},(_,i)=>c("Enrollment "+(matches+i+1),"ID 2")),c("Unmatched","ID 3")];
  return [f("Input tables","Students have IDs 1 and 2. The right table can repeat IDs.",[c("Student 1","ID 1"),c("Student 2","ID 2"),...right],undefined,"relation"),f("Match","Each pair with equal IDs creates a row.",[c("ID 1 matches",matches,true),c("ID 2 matches",second,true),c("ID 3 matches",0)],undefined,"relation"),f("Result","Unmatched records do not appear in an inner join.",[c("Joined rows",matches+second,true)],String(matches+second))];
 },"Count matching pairs, not distinct keys.","One key can produce many output rows."),
 lab("golden-round-robin","Rotate the ready queue","All jobs arrive at zero; ignore context-switch overhead.",[control("a","A burst",1,8,5),control("b","B burst",1,8,3),control("d","C burst",1,8,1),control("q","Quantum",1,4,2)],({a,b,d,q})=>{
  const remaining=[a,b,d],names=["A","B","C"],queue=[0,1,2],done:string[]=[];let time=0;
  const frames=[f("Ready queue","A, B and C are ready.",queue.map(i=>c(names[i],remaining[i])),undefined,"timeline")];
  while(queue.length){const i=queue.shift()!,start=time,used=Math.min(q,remaining[i]);time+=used;remaining[i]-=used;if(remaining[i])queue.push(i);else done.push(names[i]);frames.push(f(names[i]+" runs",start+"–"+time+": "+(remaining[i]?"unfinished; return to tail.":"finished; leave queue."),[c("CPU",names[i],true),c("Time",start+"–"+time),c("Queue",queue.map(j=>names[j]).join(",")||"empty"),c("Completed",done.join(",")||"none")],undefined,"timeline"));}
  return [...frames,f("Finished","Completion order depends on bursts and quantum.",[c("Completion order",done.join(","),true)],done.join(","),"timeline")];
 },"Predict completion order as A,B,C-style comma-separated names.","Only unfinished jobs return to the queue."),
 lab("golden-dns","Resolve before connecting","A simplified resolver model contrasts a valid cache hit with a cold lookup.",[control("cached","Valid resolver cache (0=no, 1=yes)",0,1,0)],({cached})=>{
  const frames=[f("Client request","Resolve example.test.",[c("Client","hostname",true),c("Resolver",cached?"valid cache":"cache miss")])];
  if(!cached)frames.push(f("Root referral","In this simplified cold lookup, the root refers to the TLD.",[c("Resolver","query"),c("Root","referral",true)]),f("TLD referral","The TLD directs the resolver to an authoritative server.",[c("Resolver","query"),c("TLD","referral",true)]),f("Authoritative answer","The authoritative server returns an address record.",[c("Resolver","query"),c("Authoritative","address",true)]));
  return [...frames,f("Answer","The resolver returns a record; HTTP is a separate operation.",[c("Upstream queries in this model",cached?0:3,true),c("Client","address record")],String(cached?0:3))];
 },"Predict upstream queries in this simplified model.","Real DNS paths depend on caches, referrals, retries and configuration."),
 lab("golden-ratio","Partition equal units","Divide a total proportional to a:b, not by a/b of the whole.",[control("units","Value per unit",10,100,50),control("a","First part units",1,5,2),control("b","Second part units",1,5,3)],({units,a,b})=>[
  f("Whole","Total = unit value × number of units.",[c("Total",units*(a+b),true),c("Units",a+b)]),
  f("Divide into units","Each unit is worth "+units+".",Array.from({length:a+b},(_,i)=>c(i<a?"First":"Second",units,i<a)),undefined,"array"),
  f("Combine shares","The two shares add back to the total.",[c("First",units*a,true),c("Second",units*b),c("Total",units*(a+b))],String(units*a))
 ],"Predict the first share.","The denominator is a+b, not b."),
 lab("golden-syllogism","Find a counterexample","Compare two valid arrangements: all A are B, some B are C.",[control("overlap","Arrangement (0=disjoint A/C, 1=overlap)",0,1,0)],({overlap})=>[
  f("Premises","A is {a}, B is {a,b}; C overlaps B.",[c("A","{a}"),c("B","{a,b}"),c("C",overlap?"{a,c}":"{b,c}")],undefined,"relation"),
  f("Test conclusion",overlap?"This model has A/C overlap.":"This model satisfies both premises but A/C do not overlap.",[c("A ∩ C",overlap?"{a}":"∅",true),c("Premises","both true")],overlap?"yes":"no","relation")
 ],"Predict whether A intersects C in this specific arrangement.","One possible overlap does not prove necessary overlap; the disjoint model disproves necessity."),
 lab("golden-vocabulary","Read the contextual clue","Choose a passage, then connect its evidence to the meaning of the target word.",[control("passage","Passage (0=arduous, 1=concise, 2=immaculate)",0,2,0)],({passage})=>{
  const cases=[["The trail was arduous; the hikers were exhausted after steep climbing.","arduous","exhausted after steep climbing","difficult"],["The instructions were concise, using only a few words.","concise","only a few words","brief"],["The room was immaculate; every surface was spotless.","immaculate","every surface was spotless","very clean"]];const [sentence,word,clue,meaning]=cases[passage];
  return [f("Read the sentence","Read the whole passage before choosing a meaning.",[c("Passage",sentence)],undefined,"passage"),f("Find evidence","Identify the words supporting the inference.",[c("Target",word),c("Clue",clue,true)],undefined,"passage"),f("Interpret","Replace the target with a meaning that fits the evidence.",[c("Target",word),c("Meaning",meaning,true)],meaning,"passage")];
 },"Predict the meaning in the displayed context.","Similar sounding words are not reliable contextual evidence.")
];

export const goldenBindings:Readonly<Record<string,string>>={
 "java.jvm.architecture.01":"golden-jvm",
 "coding.variables.intro.01":"variables",
 "java.types_objects.01":"golden-java-copy",
 "java.arrays.declaration.01":"arrays",
 "java.methods.01":"functions",
 "c.pointers.dereference.01":"c-pointer-write",
 "c.loops.for.01":"golden-exclusive-loop",
 "cpp.references.intro.01":"golden-cpp-reference",
 "cpp.stl.vector.01":"golden-vector",
 "python.aliasing.mutation.01":"golden-python-alias",
 "python.loops.for_range.01":"golden-exclusive-loop",
 "dsa.binary_search.01":"binary-search",
 "dsa.sliding_window.max_sum.01":"golden-window",
 "sql.join.inner.01":"golden-inner-join",
 "os.cpu_scheduling_round_robin.01":"golden-round-robin",
 "networking.dns.01":"golden-dns",
 "aptitude.percentage.successive.01":"percentages",
 "aptitude.ratios.01":"golden-ratio",
 "reasoning.syllogisms.01":"golden-syllogism",
 "verbal.vocabulary_context.01":"golden-vocabulary"
};
