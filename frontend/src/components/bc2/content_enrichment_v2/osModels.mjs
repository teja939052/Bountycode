// Deterministic, bounded OS teaching examples; not measured kernel execution.
function whole(v,min=0,max=1000){const n=Number(v);if(String(v).trim()===""||!Number.isSafeInteger(n)||n<min||n>max)throw Error(`Use a whole number from ${min} to ${max}.`);return n;}
function choice(v,options){const s=String(v).trim().toLowerCase();if(!options.includes(s))throw Error("Choose "+options.join(" or ")+".");return s;}
const step=(title,detail,values)=>({title,detail,cells:Object.entries(values).map(([label,value])=>({label,value:String(value)}))});
function pcbResume(input){
 const pc=whole(input.pc),other=whole(input.other);
 const registers=input.registers===undefined?null:String(input.registers).split("|").map(part=>{const match=/^([A-Za-z][A-Za-z0-9]*):(\d+)$/.exec(part.trim());if(!match)throw Error("Use register:value pairs separated by |, such as SP:900|R1:4.");return [match[1],whole(match[2])];});
 if(registers&&(!registers.length||registers.length>8||new Set(registers.map(([name])=>name)).size!==registers.length))throw Error("Use 1–8 distinct saved registers.");
 const saved=registers?Object.fromEntries(registers):null;
 const frames=[step("Save interrupted context","Save the process program counter and register values so it can continue correctly; saving/restoring has cost and may disturb caches.",{"Saved PC":pc,...(saved?{"Saved registers":Object.entries(saved).map(([name,value])=>`${name}=${value}`).join(", ")}: {})}),step("Execute another task","A different process has its own instruction position and register context.",{"Other PC":other}),step("Restore original context","Restore the saved program counter and registers before resuming the interrupted process.",{"Restored PC":pc,...(saved?{"Restored registers":Object.entries(saved).map(([name,value])=>`${name}=${value}`).join(", ")}: {})})];
 return {frames,result:pc};
}
function processState(input){
 const state=choice(input.state,["running","ready","waiting"]),event=choice(input.event,["dispatch","preempt","block","wake"]);
 const transition={running:{preempt:"ready",block:"waiting"},ready:{dispatch:"running"},waiting:{wake:"ready"}};
 const next=transition[state][event];if(!next)throw Error("That event is invalid for this starting state.");
 return {frames:[step("Inspect scheduler state","Ready tasks can execute when scheduled; waiting tasks require an event.",{State:state}),step("Apply the event","A wakeup returns a blocked task to ready; it does not guarantee immediate CPU execution.",{Event:event,"Next state":next})],result:next};
}
function childLifecycle(input){
 const status=whole(input.status,0,255),event=choice(input.event,["exit","wait"]);
 return {frames:[step("Child exits","In this Unix-like example the exited child retains a status for collection; it no longer runs.",{Status:status,State:"zombie"}),step("Inspect parent action",event==="wait"?"The parent collects the exit status and the child's retained entry can be reclaimed.":"No wait occurs yet; the exited child is still awaiting collection.",{Action:event,Result:event==="wait"?status:"zombie"})],result:event==="wait"?status:"zombie"};
}
function forkReturn(input){
 const pid=whole(input.pid,1,99999),caller=choice(input.caller,["parent","child"]);
 return {frames:[step("Create a child process","A successful POSIX fork creates a child; both processes resume after the call.",{"Child PID":pid}),step("Distinguish return values","The parent receives the child PID; the child receives zero.",{Caller:caller,Return:caller==="parent"?pid:0})],result:caller==="parent"?pid:0};
}
function execImage(input){
 const pid=whole(input.pid,1,99999),success=choice(input.success,["yes","no"]);
 return {frames:[step("Inspect the shell child","A process invokes exec to replace its program image.",{PID:pid,Image:"shell child"}),step("Inspect exec outcome",success==="yes"?"On success exec does not return to the previous image; the process ID stays the same.":"On failure the original image remains and the call returns an error.",{PID:pid,Image:success==="yes"?"command":"shell child"})],result:success==="yes"?"command":"shell child"};
}
function orphanCase(input){
 const child=whole(input.child,1,99999),newParent=whole(input.newParent,1,99999);
 if(child===newParent)throw Error("A process cannot be its own parent.");
 return {frames:[step("Parent exits","A child may continue after its parent exits.",{"Child PID":child}),step("Reparent surviving child","On a Unix-like system the child is adopted by an appropriate reaper (which can be a subreaper); the fixture supplies its PID.",{"Child PID":child,"New parent PID":newParent})],result:newParent};
}
function memoryAdmission(input){
 const capacity=whole(input.capacity,1,1000),used=whole(input.used,0,capacity),request=whole(input.request,1,1000),ok=request<=capacity-used;
 return {frames:[step("Check admission capacity","This simplified admission policy requires the job's memory demand to fit available capacity.",{Capacity:capacity,Used:used,Free:capacity-used}),step("Admit or defer","A job that does not fit stays outside this admitted set.",{Request:request,Decision:ok?"admit":"defer"})],result:ok?"admit":"defer"};
}
function timerSlice(input){
 const remaining=whole(input.remaining,1,1000),quantum=whole(input.quantum,1,1000),run=Math.min(remaining,quantum),left=remaining-run;
 return {frames:[step("Run the current slice","Timer-driven preemption limits a running CPU burst to its quantum.",{Remaining:remaining,Quantum:quantum}),step("End the slice",left?"The timer expires while CPU work remains; the task becomes ready.":"The CPU burst completes before or at the timer boundary.",{Ran:run,Remaining:left})],result:left};
}
function dispatchDelay(input){
 const from=whole(input.from),save=whole(input.save),restore=whole(input.restore);
 return {frames:[step("Begin context switch","The example has sequential save and restore delays.",{Start:from,"Save duration":save}),step("Restore registers","The new process cannot execute until its context is restored.",{"Restore duration":restore,"First execution":from+save+restore})],result:from+save+restore};
}
function agingPriority(input){
 const base=whole(input.base,0,100),wait=whole(input.wait),interval=whole(input.interval,1,1000),boost=Math.floor(wait/interval),priority=Math.max(0,base-boost);
 return {frames:[step("Read the initial priority","In this example lower numbers mean higher priority. Each complete aging interval raises priority by one.",{Priority:base,Wait:wait,Interval:interval}),step("Apply bounded aging","Priority cannot improve beyond zero.",{Boost:boost,Priority:priority})],result:priority};
}
function shortestRemaining(input){
 if(input.jobs!==undefined){
  const spec=String(input.jobs).split(",").map(part=>part.trim());
  if(spec.length<2||spec.length>8)throw Error("Enter 2–8 ready jobs as ID:burst pairs.");
  const queue=spec.map((part,order)=>{const match=/^([A-Za-z][A-Za-z0-9_]*):(\d+)$/.exec(part);if(!match)throw Error("Use distinct job IDs and positive whole CPU bursts, such as A:6,B:2,C:4.");return {id:match[1],burst:whole(match[2],1,1000),order};});
  if(new Set(queue.map(job=>job.id)).size!==queue.length)throw Error("Job IDs must be distinct.");
  const total=queue.reduce((sum,job)=>sum+job.burst,0);if(total>10000)throw Error("Keep the total CPU burst at or below 10000 units.");
  const remaining=[...queue],sequence=[],frames=[step("Inspect ready jobs","All jobs arrive at time 0 with known bursts; this is nonpreemptive SJF.",{Ready:remaining.map(job=>`${job.id}:${job.burst}`).join(" → ")})];let time=0;
  while(remaining.length){
   const ready=remaining.map(job=>`${job.id}:${job.burst}`).join(" → "),chosen=remaining.reduce((best,job)=>job.burst<best.burst?job:best),index=remaining.indexOf(chosen);remaining.splice(index,1);sequence.push(chosen.id);
   frames.push(step(`Run ${chosen.id}`,"Choose the shortest ready burst; once started, this job runs to completion.",{Ready:ready,Selected:chosen.id,Burst:chosen.burst,Start:time,Completion:time+chosen.burst}));time+=chosen.burst;
  }
  return {frames,result:sequence.join(", ")};
 }
 const running=whole(input.running,1,1000),arriving=whole(input.arriving,1,1000),winner=arriving<running?"arriving":"running";
 return {frames:[step("Compare remaining CPU work","The ready job with the shortest remaining burst is preferred; equal bursts retain the running task.",{Running:running,Arriving:arriving}),step("Select next CPU task","A shorter arriving burst preempts the current task.",{Selected:winner})],result:winner};
}
function feedbackPriority(input){
 const level=whole(input.level,0,2),used=whole(input.used,1,1000),quantum=whole(input.quantum,1,1000);
 if(used>quantum)throw Error("The observed CPU use cannot exceed this quantum.");
 const next=used===quantum?Math.min(2,level+1):level;
 return {frames:[step("Observe CPU use","This simplified three-level feedback policy demotes a task that consumes its full quantum; a task that blocks early keeps its level.",{Level:level,Used:used,Quantum:quantum}),step("Return task to scheduling","The level stays within the three configured queues.",{"Next level":next})],result:next};
}
function quantumSlices(input){
 if(input.jobs!==undefined){
  const quantum=whole(input.quantum,1,1000),spec=String(input.jobs).split(",").map(part=>part.trim());
  if(spec.length<2||spec.length>8)throw Error("Enter 2–8 runnable jobs as ID:burst pairs.");
  const jobs=spec.map(part=>{const match=/^([A-Za-z][A-Za-z0-9_]*):(\d+)$/.exec(part);if(!match)throw Error("Use distinct job IDs and positive whole CPU bursts, such as A:5,B:3.");return {id:match[1],remaining:whole(match[2],1,1000)};});
  if(new Set(jobs.map(job=>job.id)).size!==jobs.length)throw Error("Job IDs must be distinct.");
  const queue=[...jobs],sequence=[],frames=[step("Load the ready queue","All jobs have arrived and are ready. Round robin starts in queue order.",{Queue:queue.map(job=>`${job.id}:${job.remaining}`).join(" → "),Quantum:quantum})];
  while(queue.length){
   const before=queue.map(job=>`${job.id}:${job.remaining}`).join(" → "),job=queue.shift(),ran=Math.min(quantum,job.remaining);job.remaining-=ran;sequence.push(`${job.id}(${ran})`);if(job.remaining)queue.push(job);
   if(sequence.length>100)throw Error("Use inputs that finish within 100 time slices.");
   frames.push(step(`Dispatch ${job.id}`,job.remaining?"Run for at most one quantum, then place the unfinished job at the queue tail.":"The job used its remaining burst and leaves the ready queue.",{"Ready before":before,Ran:ran,Remaining:job.remaining,"Ready after":queue.map(item=>`${item.id}:${item.remaining}`).join(" → ")||"empty"}));
  }
  return {frames,result:sequence.join(", ")};
 }
 const burst=whole(input.burst,1,1000),quantum=whole(input.quantum,1,1000),slices=Math.ceil(burst/quantum);
 return {frames:[step("Divide CPU work into slices","With the fixed burst, the example needs one dispatch per slice; actual context switches depend on other runnable tasks.",{Burst:burst,Quantum:quantum}),step("Count slices","A shorter quantum increases slice count and may increase scheduling overhead.",{Slices:slices})],result:slices};
}
function schedulingMeasure(input){
 const mode=choice(input.mode,["response","throughput","utilization","waiting","turnaround"]),a=whole(input.a),b=whole(input.b,1,1000);
 if(mode==="waiting"||mode==="turnaround"){
  if(b<a)throw Error("Completion cannot precede arrival.");
  const turnaround=b-a;
  if(mode==="turnaround")return {frames:[step("Measure the full job interval","Turnaround includes all elapsed time from arrival to completion, including ready waiting, CPU execution and blocking.",{Arrival:a,Completion:b}),step("Calculate turnaround","Completion minus arrival.",{Turnaround:turnaround})],result:turnaround};
  const burst=whole(input.burst,0,1000),blocked=whole(input.blocked??0,0,1000);
  if(burst+blocked>turnaround)throw Error("CPU burst plus blocked time cannot exceed turnaround.");
  const waiting=turnaround-burst-blocked;
  return {frames:[step("Separate job time","Turnaround includes CPU execution, ready-queue waiting and any blocked time.",{Arrival:a,Completion:b,Turnaround:turnaround,CPU:burst,Blocked:blocked}),step("Calculate ready-queue waiting","Subtract CPU burst and blocked time from turnaround.",{Waiting:waiting})],result:waiting};
 }
 if(mode==="response"&&b<a)throw Error("First execution cannot precede arrival.");
 if(mode==="utilization"&&a>b)throw Error("Busy time cannot exceed duration.");
 const value=mode==="response"?b-a:mode==="throughput"?a/b:100*a/b;
 return {frames:[step("Read measured quantities",mode==="response"?"Use arrival and first execution times.":mode==="throughput"?"Use completed jobs and elapsed seconds.":"Use busy time and elapsed time in the same units.",{First:a,Second:b}),step("Calculate the measure",mode==="response"?"First run minus arrival.":mode==="throughput"?"Completed jobs divided by elapsed seconds.":"Busy time divided by total time, multiplied by 100.",{Result:value})],result:value};
}
function deadlineOrder(input){
 const mode=choice(input.mode,["deadline","period"]),a=whole(input.a,1,1000),b=whole(input.b,1,1000);
 return {frames:[step("Compare two ready jobs",mode==="deadline"?"Earliest deadline first picks the nearest absolute deadline.":"Rate-monotonic priority assigns higher fixed priority to shorter periods.",{A:a,B:b}),step("Select priority","Ties favor A for this fixture; no schedulability guarantee is inferred.",{Selected:a<=b?"A":"B"})],result:a<=b?"A":"B"};
}
function lockOwnership(input){
 const owner=choice(input.owner,["a","b","none"]),actor=choice(input.actor,["a","b"]),action=choice(input.action,["acquire","release"]);
 const allowed=action==="acquire"?owner==="none":owner===actor;
 const next=allowed?(action==="acquire"?actor:"none"):owner;
 return {frames:[step("Inspect exclusive ownership","The example mutex is nonrecursive; only its owner may release it.",{Owner:owner,Actor:actor}),step("Apply requested operation",allowed?"Ownership changes according to the request.":"The request cannot proceed; existing ownership stays intact.",{Action:action,Owner:next,Decision:allowed?"allowed":"blocked"})],result:allowed?"allowed":"blocked"};
}
function holdAndWait(input){
 const holds=whole(input.holds,0,8),available=whole(input.available,0,8),requests=whole(input.requests,1,8);
 return {frames:[step("Inspect retained resources","The task keeps its existing resource allocation while requesting more.",{Held:holds,Requested:requests,Available:available}),step("Check whether it waits","Holding a resource while an unsatisfied request waits meets the hold-and-wait condition.",{Condition:holds>0&&requests>available?"holds":"absent"})],result:holds>0&&requests>available?"holds":"absent"};
}
function waitGraph(input){
 const mode=choice(input.mode,["detect","abort"]),nodes=String(input.nodes).trim().split(",");
 if(nodes.length<1||nodes.length>8||nodes.some(n=>!/^[A-Za-z0-9]{1,8}$/.test(n))||new Set(nodes).size!==nodes.length)throw Error("Use 1–8 distinct task IDs.");
 const raw=String(input.edges??"").trim(),edges=raw?raw.split(",").map(e=>e.split(":")):[];
 if(edges.length>32||edges.some(e=>e.length!==2||!nodes.includes(e[0])||!nodes.includes(e[1])))throw Error("Use waiting-task:holder-task edges.");
 function cycle(es){const visited=new Set(),active=new Set();function visit(n){if(active.has(n))return true;if(visited.has(n))return false;visited.add(n);active.add(n);for(const [,to] of es.filter(([from])=>from===n))if(visit(to))return true;active.delete(n);return false;}return nodes.some(visit)}
 const before=cycle(edges),frames=[step("Read the wait-for graph","For this single-instance resource model, directed cycles represent deadlocked waits.",{Edges:edges.map(x=>x.join("→")).join(",")||"none",Cycle:before?"yes":"no"})];
 let after=before;
 if(mode==="abort"){const victim=String(input.victim).trim();if(!nodes.includes(victim))throw Error("Choose an existing task ID.");const remain=edges.filter(e=>!e.includes(victim));after=cycle(remain);frames.push(step("Remove the chosen victim","The example assumes abort releases all victim resources and removes its waits. Other cycles may remain; this is not a live database rollback.",{Victim:victim,"Remaining edges":remain.map(x=>x.join("→")).join(",")||"none",Cycle:after?"yes":"no"}))}
 return {frames,result:after?"cycle":"no cycle"};
}
function safeAllocation(input){
 const available=whole(input.available,0,20),raw=String(input.tasks).trim().split(",");
 if(raw.length<1||raw.length>8)throw Error("Use 1–8 allocation:maximum pairs.");
 const tasks=raw.map((s,i)=>{const a=s.split(":");if(a.length!==2)throw Error("Use allocation:maximum pairs.");const allocation=whole(a[0],0,20),max=whole(a[1],allocation,20);return {id:i+1,allocation,need:max-allocation}});
 const task=whole(input.task,1,tasks.length)-1,request=whole(input.request,0,20);
 const frames=[step("Check resource request","This single-resource-type Banker's algorithm checks remaining need and availability before tentatively granting.",{Available:available,Need:tasks[task].need,Request:request})];
 if(request>available||request>tasks[task].need)return {frames:[...frames,step("Reject request","The request exceeds available units or the declared maximum.",{Decision:"reject"})],result:"reject"};
 tasks[task].allocation+=request;tasks[task].need-=request;let work=available-request;const finished=new Set(),sequence=[];
 while(finished.size<tasks.length){const next=tasks.find(t=>!finished.has(t.id)&&t.need<=work);if(!next)break;finished.add(next.id);sequence.push(next.id);work+=next.allocation;frames.push(step("Test one completion","Assume this task can finish and release its allocated units.",{Task:next.id,Work:work,Sequence:sequence.join(",")}))}
 const safe=finished.size===tasks.length;frames.push(step("Decide safe allocation","Grant only if every task can finish in a safe sequence under declared maximum claims.",{Decision:safe?"grant":"reject"}));return {frames,result:safe?"grant":"reject"};
}
function lockOrder(input){
 const first=choice(input.first,["x,y","y,x"]),second=choice(input.second,["x,y","y,x"]);
 return {frames:[step("Compare acquisition order","Both tasks need X and Y. A consistent global ordering eliminates circular wait for these two locks.",{TaskA:first,TaskB:second}),step("Check ordering constraint",first===second?"Both tasks acquire resources in a consistent order.":"Opposite order permits a circular-wait schedule; it does not prove deadlock occurred.",{Result:first===second?"consistent":"risk"})],result:first===second?"consistent":"risk"};
}
function addressTranslation(input){
 const pageSize=whole(input.pageSize,1,4096),address=whole(input.address,0,65535),a=whole(input.a,0,1000),b=whole(input.b,0,1000),process=choice(input.process,["a","b"]);
 const page=Math.floor(address/pageSize),offset=address%pageSize,frame=process==="a"?a:b;
 return {frames:[step("Split virtual address","The fixture supplies a frame mapping for the referenced virtual page in each process.",{Page:page,Offset:offset,"Process A frame":a,"Process B frame":b}),step("Select process mapping","Each process has its own page table. Physical address is frame × page size + offset.",{Process:process,Frame:frame,"Physical address":frame*pageSize+offset})],result:frame*pageSize+offset};
}
function fragmentation(input){
 const mode=choice(input.mode,["internal","external"]),request=whole(input.request,1,1000);
 if(mode==="internal"){const allocated=whole(input.allocated,request,1000);return {frames:[step("Compare allocation and demand","Internal fragmentation is unused space within the assigned region.",{Allocated:allocated,Requested:request}),step("Calculate unused space","Allocated minus requested.",{Unused:allocated-request})],result:allocated-request}}
 const holes=String(input.holes).trim().split(",").map(v=>whole(v,1,1000));if(holes.length>12)throw Error("Use up to 12 holes.");
 const total=holes.reduce((a,b)=>a+b,0),largest=Math.max(...holes),result=largest>=request?"fits":total>=request?"fragmented":"insufficient";
 return {frames:[step("Inspect separated free regions","A contiguous request must fit one hole; total free space is not enough by itself.",{Total:total,Largest:largest,Request:request}),step("Classify the request","The model assumes the holes are separated by allocated regions.",{Result:result})],result};
}
function memoryFit(input){
 const mode=choice(input.mode,["first","best","worst"]),holes=String(input.holes).trim().split(",").map(v=>whole(v,1,1000)),request=whole(input.request,1,1000);
 if(holes.length>12)throw Error("Use up to 12 holes.");
 let chosen=-1;
 for(let i=0;i<holes.length;i++)if(holes[i]>=request&&(chosen<0||(mode==="best"&&holes[i]<holes[chosen])||(mode==="worst"&&holes[i]>holes[chosen])))chosen=i;
 return {frames:[step("Inspect candidates","First fit keeps the earliest sufficient hole, best fit chooses the smallest sufficient hole, and worst fit chooses the largest. Ties keep the first.",{Holes:holes.join(","),Request:request,Rule:mode}),step("Select a region",chosen<0?"No contiguous hole is large enough.":"Allocate the request from the chosen hole.",{Selected:chosen<0?"none":holes[chosen],Remainder:chosen<0?"none":holes[chosen]-request})],result:chosen<0?"none":holes[chosen]};
}
function coalesceBlocks(input){
 const a=whole(input.a,1,1000),b=whole(input.b,1,1000),adjacent=choice(input.adjacent,["yes","no"])==="yes";
 return {frames:[step("Read free block boundaries","Only physically adjacent free blocks coalesce in this simplified contiguous allocator.",{A:a,B:b,Adjacent:adjacent?"yes":"no"}),step("Merge if contiguous","Separated holes remain distinct.",{"Largest block":adjacent?a+b:Math.max(a,b)})],result:adjacent?a+b:Math.max(a,b)};
}
function buddySplit(input){
 const total=whole(input.total,1,1024),request=whole(input.request,1,total);
 if((total&(total-1))!==0)throw Error("Initial block must be a power of two.");
 let block=total;const frames=[step("Begin with a free buddy block","The example allocates the smallest power-of-two block that fits the request.",{Block:block,Request:request})];
 while(block/2>=request){block/=2;frames.push(step("Split into equal buddies","One half remains available while the other may be split again.",{Buddy:block}))}
 frames.push(step("Allocate the fitting block","Unused space inside the chosen block is internal fragmentation.",{Allocated:block,Unused:block-request}));
 return {frames,result:block};
}
function pageResidency(input){
 const mode=choice(input.mode,["tlb","resident","lazy","fifo"]),capacity=whole(input.capacity,1,8),sequence=String(input.sequence).trim().split(",").map(v=>whole(v,0,100));
 if(sequence.length>32)throw Error("Use up to 32 references.");
 const entries=[],frames=[];let misses=0;
 for(const page of sequence){const hit=entries.includes(page);if(!hit){misses++;if(entries.length===capacity)entries.shift();entries.push(page)}frames.push(step(hit?"Hit":"Miss",mode==="tlb"?"This example caches translations with FIFO replacement; a TLB miss is not necessarily a page fault.":"Begin empty and load a referenced page on a miss. This example uses FIFO when full.",{Page:page,Entries:entries.join(","),Misses:misses}))}
 return {frames,result:mode==="lazy"?entries.length:misses};
}
function pageVictim(input){
 const mode=choice(input.mode,["lru","second","optimal"]),pairs=String(input.entries).trim().split(",").map(s=>s.split(":"));
 if(!pairs.length||pairs.length>8||pairs.some(x=>x.length!==2))throw Error("Use page:metric pairs.");
 const entries=pairs.map(([p,v])=>({page:whole(p,0,100),metric:mode==="optimal"&&v.trim().toLowerCase()==="never"?Infinity:whole(v,0,mode==="second"?1:1000)}));
 if(new Set(entries.map(e=>e.page)).size!==entries.length)throw Error("Use unique resident page IDs.");
 let victim,frames=[step("Read replacement candidates","For LRU use last-use time; for second chance use reference bits in queue order; for optimal use next-use position or never.",{Mode:mode,Entries:input.entries})];
 if(mode==="second"){let q=entries.map(e=>({...e}));while(q[0].metric===1){const e=q.shift();e.metric=0;q.push(e);frames.push(step("Give a second chance","Clear the reference bit and move past this candidate.",{Page:e.page}))}victim=q[0]}
 else victim=entries.reduce((a,b)=>mode==="lru"?b.metric<a.metric?b:a:b.metric>a.metric?b:a);
 frames.push(step("Choose victim","LRU picks oldest last use; future-optimal picks farthest next use. Ties retain initial order.",{Victim:victim.page}));
 return {frames,result:victim.page};
}
function counterUpdate(input){
 const start=whole(input.start),mode=choice(input.mode,["atomic","split"]);
 const frames=[step("Read initial counter","Two threads each increment once under the illustrated ordering.",{Counter:start})];
 if(mode==="atomic"){frames.push(step("Atomic fetch-add A","The operation is indivisible in this model.",{Counter:start+1}),step("Atomic fetch-add B","B observes the already incremented state.",{Counter:start+2}))}
 else{frames.push(step("Read in both threads","Both reads happen before either write.",{A:start,B:start}),step("Write both results","Each stores the same incremented value; one increment is lost.",{Counter:start+1}))}
 return {frames,result:start+(mode==="atomic"?2:1)};
}
function protectedQueue(input){
 const mode=choice(input.mode,["protected","split"]),initial=whole(input.initial,0,8),count=initial+1;
 return {frames:[step("Inspect the queue invariant","In this example the count equals the number of stored items.",{Items:initial,Count:initial}),step("Append and update metadata",mode==="protected"?"The protected observer can see state only after both updates.":"An unprotected observer reads after append but before the count update.",{Items:count,Count:mode==="protected"?count:initial})],result:mode==="protected"?"consistent":"inconsistent"};
}
function predicateWait(input){
 const items=whole(input.items,0,8),producer=choice(input.producer,["yes","no"]),wake=choice(input.wake,["normal","spurious"]);
 const after=items+(producer==="yes"?1:0);
 return {frames:[step("Check the queue predicate","A consumer must check the predicate while holding the associated lock.",{Items:items}),step("Inspect the wakeup","A notification or a spurious wakeup is not proof that the queue is nonempty; recheck the predicate.",{Producer:producer,Wake:wake,Items:after}),step("Proceed or continue waiting","A consumer can dequeue only when the predicate holds.",{Result:after>0?"consume":"wait"})],result:after>0?"consume":"wait"};
}
function barrierArrival(input){
 const workers=whole(input.workers,1,12),arrived=whole(input.arrived,0,workers);
 return {frames:[step("Arrive at phase boundary","Every participating worker must reach this barrier before the next phase starts.",{Workers:workers,Arrived:arrived}),step("Check rendezvous",arrived===workers?"All participants arrived; the barrier releases.":"Early participants remain waiting.",{Remaining:workers-arrived,State:arrived===workers?"released":"waiting"})],result:arrived===workers?"released":"waiting"};
}
function semaphorePool(input){
 const permits=whole(input.permits,0,12),requests=whole(input.requests,0,12),releases=whole(input.releases,0,Math.min(permits,requests));
 return {frames:[step("Acquire pool permits","Each successful acquire consumes a permit; excess requests wait in this simplified nonblocking snapshot.",{Permits:permits,Requests:requests,Acquired:Math.min(permits,requests)}),step("Return permits","The fixture releases permits from acquired resources; this result is available count before a waiting request resumes.",{Releases:releases,Available:permits-Math.min(permits,requests)+releases})],result:permits-Math.min(permits,requests)+releases};
}
function spinWait(input){
 const release=whole(input.release,0,100),attempts=whole(input.attempts,1,100);
 return {frames:[step("Poll the lock","The fixture tests once per discrete tick from zero, with no real CPU timing measured.",{"Release tick":release,"Maximum polls":attempts}),step("Count polls","The first poll at or after release succeeds; earlier polls consume CPU in the busy-wait model.",{Polls:Math.min(release+1,attempts),Acquired:release<attempts?"yes":"no"})],result:Math.min(release+1,attempts)};
}
function readWriteLock(input){
 const readers=whole(input.readers,0,12),writer=choice(input.writer,["yes","no"]),request=choice(input.request,["read","write"]);
 if(readers&&writer==="yes")throw Error("A held writer excludes readers.");
 const allowed=writer==="no"&&(request==="read"||readers===0);
 return {frames:[step("Inspect lock holders","Multiple shared readers can coexist; a writer requires exclusive ownership.",{Readers:readers,Writer:writer}),step("Check the request","This model checks compatibility only, without fairness or queue policy.",{Request:request,Decision:allowed?"allowed":"blocked"})],result:allowed?"allowed":"blocked"};
}
function ipcTransfer(input){
 const mode=choice(input.mode,["stream","messages"]),raw=String(input.data??"");if(raw.length>80||!/^[\x20-\x7e]*$/.test(raw))throw Error("Use at most 80 printable ASCII characters.");
 const parts=raw.split("|"),joined=parts.join("");
 const size=mode==="stream"?joined.length:parts.length;
 return {frames:[step("Write to IPC channel","This fixture uses ASCII text and separates write calls with |. A byte stream does not preserve write boundaries; a message channel preserves individual messages.",{Mode:mode,Writes:parts.length}),step("Inspect receiver data",mode==="stream"?"The receiver sees an ordered stream of bytes, possibly read in different chunk sizes.":"The receiver sees discrete messages.",{Data:mode==="stream"?joined:parts.join(" / "),Result:size})],result:size};
}
function sharedMapping(input){
 const initial=whole(input.initial),write=whole(input.write),mode=choice(input.mode,["shared","private"]);
 return {frames:[step("Map a buffer into two processes","The same underlying shared memory can be mapped at different virtual addresses.",{A:initial,B:initial}),step("Write through mapping A","The fixture compares shared visibility with private copy-on-write; synchronizing concurrent access is a separate concern.",{A:write,B:mode==="shared"?write:initial})],result:mode==="shared"?write:initial};
}
function signalNotice(input){
 const handler=choice(input.handler,["default","handle","ignore"]);
 return {frames:[step("Deliver SIGTERM","A POSIX termination signal requests termination; it can be caught or ignored.",{Disposition:handler}),step("Inspect disposition","Default terminates; a custom handler determines subsequent behavior; ignored delivery leaves the process running.",{Result:handler==="default"?"terminates":handler==="handle"?"handler runs":"ignored"})],result:handler==="default"?"terminates":handler==="handle"?"handler runs":"ignored"};
}
function fileNames(input){
 const mode=choice(input.mode,["hard","rename","symbolic"]),remove=choice(input.remove,["yes","no"]);
 const result=mode==="hard"?"same inode":mode==="rename"?"same inode":remove==="yes"?"dangling":"resolves";
 return {frames:[step("Inspect the names",mode==="hard"?"Two hard-link directory entries reference the same inode.":mode==="rename"?"A directory entry maps a filename to an inode.":"A symbolic link stores a target path, not the target inode.",{Mode:mode,TargetRemoved:remove}),step("Resolve after the operation",mode==="hard"?"Removing one hard-link name leaves the other link to the inode.":mode==="rename"?"This same-filesystem rename changes the name mapping without changing the inode.":"Removing the target path makes this symlink dangling.",{Result:result})],result};
}
function journalReplay(input){
 const committed=choice(input.committed,["yes","no"]),applied=choice(input.applied,["yes","no"]);
 const result=committed==="yes"&&applied==="no"?"replay":"skip";
 return {frames:[step("Inspect the illustrative metadata journal","The fixture uses a simplified redo-only metadata journal. It does not describe all filesystem recovery semantics.",{Committed:committed,Applied:applied}),step("Recover the committed transaction","A durable committed record not yet applied is replayed; uncommitted or already applied records do not need this model's replay.",{Action:result})],result};
}
function kernelSeparation(input){
 const mode=choice(input.mode,["vm","container"]),count=whole(input.count,1,12);
 return {frames:[step("Inspect isolation boundary","This conventional model counts one host kernel plus separate guest kernels for virtual machines. Containers share the host kernel.",{Mode:mode,Workloads:count}),step("Count kernels","Container isolation does not create a separate guest kernel.",{Kernels:mode==="vm"?count+1:1})],result:mode==="vm"?count+1:1};
}
export const osModels={counterUpdate,protectedQueue,predicateWait,barrierArrival,semaphorePool,spinWait,readWriteLock,ipcTransfer,sharedMapping,signalNotice,fileNames,journalReplay,kernelSeparation,addressTranslation,fragmentation,memoryFit,coalesceBlocks,buddySplit,pageResidency,pageVictim,lockOwnership,holdAndWait,waitGraph,safeAllocation,lockOrder,pcbResume,processState,childLifecycle,forkReturn,execImage,orphanCase,memoryAdmission,timerSlice,dispatchDelay,agingPriority,shortestRemaining,feedbackPriority,quantumSlices,schedulingMeasure,deadlineOrder};
