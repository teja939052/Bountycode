import type {Control,Demo,Frame} from "./contracts";
const c=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const f=(title:string,narration:string,cells:Frame["cells"],output?:string,layout:Frame["layout"]="flow"):Frame=>({title,narration,cells,output,layout});
const control=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const lab=(id:string,title:string,purpose:string,controls:Control[],trace:Demo["trace"],shortcut:string,trap:string):Demo=>({id,title,purpose,controls,trace,shortcut,trap});
export const coreCsStoryLabs:Demo[]=[
 lab("corecs-select","Project columns","Observe duplicate rows after projection.",
 [control("distinct","DISTINCT (0=no, 1=yes)",0,1,0),control("third","Third score",70,90,85)],({distinct,third})=>{
 const values=[70,85,third],result=distinct?[...new Set(values)]:values;
 return [f("Source table","Three source rows have ID and score.",values.map((v,i)=>c("ID "+(i+1),v)),undefined,"relation"),f("Projection","SELECT score reads the score column from each row.",values.map((v,i)=>c("Projected row "+(i+1),v)),undefined,"array"),f("Result",distinct?"DISTINCT removes duplicate projected values.":"Without DISTINCT duplicate projected values remain.",[...result.map((v,i)=>c("Row "+(i+1),v)),c("Count",result.length,true)],String(result.length),"array")];
 },"Projection changes columns; DISTINCT changes duplicate count.","SELECT is not implicitly DISTINCT."),
 lab("corecs-foreign-key","Check the parent key","Test an immediate enforced non-null foreign key.",
 [control("key","Child reference",10,30,30)],({key})=>{
 const allowed=[10,20].includes(key);return [f("Parent rows","Only parent keys 10 and 20 exist.",[c("Parent",10),c("Parent",20)],undefined,"relation"),f("Check reference","Compare the proposed child reference with the parent keys.",[c("Reference",key,true),c("Match",allowed?"yes":"no")]),f("Outcome",allowed?"The reference exists.":"The missing parent violates the constraint.",[c("Result",allowed?"Allowed":"Rejected",true)],allowed?"Allowed":"Rejected")];
 },"Look for a matching parent key.","A foreign key does not create parents."),
 lab("corecs-transaction","Pending versus committed","Compare commit and rollback in one isolated transaction.",
 [control("start","Initial balance",0,200,100),control("delta","Increment",0,100,40),control("commit","Commit (0=no, 1=yes)",0,1,0)],({start,delta,commit})=>{
 const pending=start+delta;return [f("Begin","Start from a committed value.",[c("Committed",start)]),f("Update","The transaction now contains a pending value.",[c("Committed before transaction",start),c("Pending",pending,true)]),f(commit?"Commit":"Rollback",commit?"Commit applies the pending change.":"Rollback discards the pending change.",[c("Committed",commit?pending:start,true)],String(commit?pending:start))];
 },"Separate pending changes from commit outcome.","An UPDATE alone is not a commit."),
 lab("corecs-fcfs","Queue on a timeline","Calculate C's waiting time with fixed arrival order.",
 [control("a","A burst",1,8,3),control("b","B burst",1,8,2),control("d","C burst",1,8,4)],({a,b,d})=>{
 let t=0;const frames=[f("Arrival","A, B and C arrive at zero in that order.",[c("Queue","A B C")],undefined,"timeline")];for(const [i,v] of [a,b,d].entries()){const start=t;t+=v;frames.push(f("Execute "+"ABC"[i],"Start at "+start+" and finish at "+t+".",[c("CPU","ABC"[i],true),c("Start",start),c("Finish",t),c("Waiting",start)],undefined,"timeline"));}return [...frames,f("C waiting","Waiting time is C's start minus arrival.",[c("C waiting",a+b,true)],String(a+b),"timeline")];
 },"Sum earlier bursts when all arrive at zero.","Do not add C's own burst to its waiting time."),
 lab("corecs-paging","Quotient and remainder","Decompose a virtual byte address without claiming physical translation.",
 [control("address","Virtual byte address",0,1024,530),control("bits","Offset bits",7,9,8)],({address,bits})=>{
 const size=2**bits,page=Math.floor(address/size),offset=address%size;return [f("Page size","A page contains 2^offsetBits bytes.",[c("Bytes/page",size),c("Address",address)]),f("Divide","The quotient gives the virtual page number.",[c("Page",page,true),c("Complete-page bytes",page*size)]),f("Remainder","The remaining bytes give the offset within the page.",[c("Page",page),c("Offset",offset,true)],page+","+offset)];
 },"Page=floor(address/size), offset=address mod size.","A page number is not a physical frame number."),
 lab("corecs-deadlock","Follow wait-for edges","Recognize a cycle in the stated two-process single-instance model.",
 [control("cycle","Q also waits for P (0=no, 1=yes)",0,1,1)],({cycle})=>[
 f("Resources","P holds A; Q holds B.",[c("P holds","A"),c("Q holds","B")],undefined,"relation"),
 f("Waiting","P requests B. "+(cycle?"Q requests A.":"Q will finish and release B."),[c("P → Q","waiting",true),c("Q → P",cycle?"waiting":"none",!!cycle)],undefined,"relation"),
 f("Check cycle",cycle?"Both wait for each other and cannot release under the stated assumptions.":"There is no circular wait in this model.",[c("Result",cycle?"Deadlock":"No deadlock",true)],cycle?"Deadlock":"No deadlock","relation")
 ],"Detect a circular wait under the model assumptions.","One waiting edge alone does not prove deadlock."),
 lab("corecs-subnet","Split the address block","Divide a /24 into equal smaller IPv4 blocks.",
 [control("prefix","New prefix",25,30,26)],({prefix})=>{
 const count=2**(prefix-24),size=256/count;return [f("Original block","A /24 contains 256 addresses.",[c("Old prefix",24),c("Addresses",256)]),f("Borrow bits","Each additional prefix bit doubles the number of blocks.",[c("Extra bits",prefix-24),c("Blocks",count,true)]),f("Split","Each equal block contains the same number of addresses.",[c("Subnet count",count,true),c("Addresses/block",size)],String(count))];
 },"Count=2^(newPrefix-oldPrefix).","Addresses per subnet are not subnet count."),
 lab("corecs-http","Read the response class","Classify standard HTTP status codes.",
 [control("choice","Code (0=200,1=302,2=404,3=503)",0,3,2)],({choice})=>{
 const code=[200,302,404,503][choice],kind=["Success","Redirection","Client error","Server error"][choice];
 return [f("Request","A client receives an HTTP response.",[c("Response",code)]),f("Hundreds digit","The first digit identifies the class.",[c("Digit",Math.floor(code/100),true)]),f("Class","The status class summarizes the response category.",[c("Class",kind,true)],kind)];
 },"Read the hundreds digit first.","The class does not explain every individual cause."),
 lab("corecs-route","Most specific matching route","Compare route prefixes for a destination within 10.0.2.0/24.",
 [control("host","Last address octet",0,255,150)],({host})=>{
 const matches=["/0","/16","/24",...(host>=128?["/25"]:[])],selected=matches.at(-1)!;
 return [f("Destination","Check the last octet of the address.",[c("IP","10.0.2."+host)]),f("Filter","The route 10.0.2.128/25 matches only octets 128 through 255.",[c("Matching prefixes",matches.join(" ")),c("/25 eligible",host>=128?"yes":"no")]),f("Select","Choose the longest matching prefix.",[c("Route",selected,true)],selected)];
 },"Filter by prefix match before selecting the longest.","A nonmatching longer route is not eligible."),
 lab("corecs-unit-test","Three adjacent values","Inspect an inclusive lower integer boundary.",
 [control("min","Inclusive minimum",0,15,5)],({min})=>[
 f("Specification","Accept integer values from min through min+10.",[c("Minimum",min),c("Maximum",min+10)]),
 f("Boundary tests","Compare the value just below, exactly at and just above min.",[c(String(min-1),"invalid",true),c(String(min),"valid"),c(String(min+1),"valid")]),
 f("Answer","The nearest lower invalid integer is min−1.",[c("Invalid",min-1,true)],String(min-1))
 ],"Test the boundary and its neighbors.","An inclusive boundary itself is valid."),
 lab("corecs-ci","Respect the test gate","Trace sequential build, test and deploy execution.",
 [control("build","Build minutes",1,8,3),control("test","Test minutes",1,8,4),control("deploy","Deploy minutes",1,8,2),control("pass","Tests pass (0=no,1=yes)",0,1,1)],({build,test,deploy,pass})=>[
 f("Build","Build the artifact.",[c("Build finish",build,true)],undefined,"timeline"),
 f("Test",pass?"Required tests pass.":"Required tests fail.",[c("Elapsed",build+test),c("Tests",pass?"PASS":"FAIL",true)],undefined,"timeline"),
 f(pass?"Deploy":"Stop",pass?"The release gate permits deploy.":"Deploy is blocked by the required test gate.",[c("Deploy",pass?"executed":"blocked"),c("Elapsed",build+test+(pass?deploy:0),true)],String(build+test+(pass?deploy:0)),"timeline")
 ],"Count only executed stages.","Failed required tests block deployment in this pipeline.")
];
export const coreCsStoryBindings:Readonly<Record<string,string>>={
 "sql.select.01":"corecs-select",
 "sql.constraints.01":"corecs-foreign-key",
 "sql.acid.01":"corecs-transaction",
 "os.cpu_scheduling_fcfs.01":"corecs-fcfs",
 "os.virtual_memory_paging.01":"corecs-paging",
 "os.deadlocks.01":"corecs-deadlock",
 "networking.subnetting.01":"corecs-subnet",
 "networking.http_https.01":"corecs-http",
 "networking.routing.01":"corecs-route",
 "software_engineering.testing_unit.01":"corecs-unit-test",
 "software_engineering.ci_cd.01":"corecs-ci"
};
