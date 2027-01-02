// Deterministic, bounded OS teaching examples; not measured kernel execution.
function whole(v,min=0,max=1000){const n=Number(v);if(String(v).trim()===""||!Number.isSafeInteger(n)||n<min||n>max)throw Error(`Use a whole number from ${min} to ${max}.`);return n;}
function choice(v,options){const s=String(v).trim().toLowerCase();if(!options.includes(s))throw Error("Choose "+options.join(" or ")+".");return s;}
const step=(title,detail,values)=>({title,detail,cells:Object.entries(values).map(([label,value])=>({label,value:String(value)}))});
function pcbResume(input){
 const pc=whole(input.pc),other=whole(input.other);
 return {frames:[step("Save interrupted context","The example PCB saves the next instruction position for the preempted process.",{"Saved PC":pc}),step("Execute another task","A different process has its own instruction position.",{"Other PC":other}),step("Restore original context","Restore the saved program counter before resuming.",{"Restored PC":pc})],result:pc};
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
 const burst=whole(input.burst,1,1000),quantum=whole(input.quantum,1,1000),slices=Math.ceil(burst/quantum);
 return {frames:[step("Divide CPU work into slices","With the fixed burst, the example needs one dispatch per slice; actual context switches depend on other runnable tasks.",{Burst:burst,Quantum:quantum}),step("Count slices","A shorter quantum increases slice count and may increase scheduling overhead.",{Slices:slices})],result:slices};
}
function schedulingMeasure(input){
 const mode=choice(input.mode,["response","throughput","utilization"]),a=whole(input.a),b=whole(input.b,1,1000);
 if(mode==="response"&&b<a)throw Error("First execution cannot precede arrival.");
 if(mode==="utilization"&&a>b)throw Error("Busy time cannot exceed duration.");
 const value=mode==="response"?b-a:mode==="throughput"?a/b:100*a/b;
 return {frames:[step("Read measured quantities",mode==="response"?"Use arrival and first execution times.":mode==="throughput"?"Use completed jobs and elapsed seconds.":"Use busy time and elapsed time in the same units.",{First:a,Second:b}),step("Calculate the measure",mode==="response"?"First run minus arrival.":mode==="throughput"?"Completed jobs divided by elapsed seconds.":"Busy time divided by total time, multiplied by 100.",{Result:value})],result:value};
}
function deadlineOrder(input){
 const mode=choice(input.mode,["deadline","period"]),a=whole(input.a,1,1000),b=whole(input.b,1,1000);
 return {frames:[step("Compare two ready jobs",mode==="deadline"?"Earliest deadline first picks the nearest absolute deadline.":"Rate-monotonic priority assigns higher fixed priority to shorter periods.",{A:a,B:b}),step("Select priority","Ties favor A for this fixture; no schedulability guarantee is inferred.",{Selected:a<=b?"A":"B"})],result:a<=b?"A":"B"};
}
export const osModels={pcbResume,processState,childLifecycle,forkReturn,execImage,orphanCase,memoryAdmission,timerSlice,dispatchDelay,agingPriority,shortestRemaining,feedbackPriority,quantumSlices,schedulingMeasure,deadlineOrder};
