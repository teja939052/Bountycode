import type {Control,Demo,Frame} from "./contracts";
const c=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const cell=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const f=(title:string,narration:string,cells:Frame["cells"],output?:unknown):Frame=>({title,narration,cells,...(output===undefined?{}:{output:String(output)})});
type Policy="first"|"best"|"worst";
export function chooseHole(holes:number[],request:number,policy:Policy):number{
 let pick=-1;
 holes.forEach((size,i)=>{if(size>=request&&(pick<0||(policy==="best"&&size<holes[pick])||(policy==="worst"&&size>holes[pick])))pick=i;});
 return pick;
}
function fitLab(policy:Policy):Demo{
 const rule=policy==="first"?"First sufficient hole in address order":policy==="best"?"Smallest sufficient hole":"Largest sufficient hole";
 return {id:"os-fit-"+policy,title:rule,purpose:"Choose a contiguous free region for a variable-size allocation.",controls:[c("a","First hole",1,12,7),c("b","Second hole",1,12,5),c("d","Third hole",1,12,10),c("request","Requested units",1,15,5)],
 trace:({a,b,d,request})=>{
 const holes=[a,b,d],pick=chooseHole(holes,request,policy);
 const state=(i=-1)=>holes.map((v,j)=>cell("Hole "+(j+1),v,j===i));
 const frames=[f("Free regions","Occupied regions separate these holes.",[...state(),cell("Request",request)])];
 holes.forEach((v,i)=>{if(policy==="first"&&pick>=0&&i>pick)return;frames.push(f("Inspect hole "+(i+1),v<request?"Too small.":policy==="first"?"First sufficient region; stop scanning.":"Eligible candidate; compare sizes.",state(i)))});
 return [...frames,f("Allocate",pick<0?"No contiguous hole is sufficient.":rule+"; ties use earlier address order.",[...state(pick),cell("Selected",pick<0?"none":pick+1,true),cell("Remainder",pick<0?"—":holes[pick]-request)],pick<0?"none":pick+1)];
 },shortcut:rule+".",trap:"Enough total free memory does not imply a sufficiently large individual hole."};
}
const internal:Demo={id:"os-internal-waste",title:"Measure the unused allocation tail",purpose:"Fixed-size allocation rounds up a request to full blocks.",controls:[c("request","Requested bytes",1,64,19),c("block","Block bytes",4,16,8)],
 trace:({request,block})=>{const n=Math.ceil(request/block),allocated=n*block,waste=allocated-request;return [f("Request","Allocation is rounded up to a block multiple.",[cell("Request",request),cell("Block",block)]),f("Reserve blocks","Reserve ceil(request/block) blocks.",Array.from({length:n},(_,i)=>cell("Block "+(i+1),Math.min(block,request-i*block)+" used",i===n-1))),f("Unused tail","The unused bytes are inside allocated storage.",[cell("Allocated",allocated),cell("Used",request),cell("Waste",waste,true)],waste)]},shortcut:"Internal waste = allocated bytes − requested bytes.",trap:"This waste is not a free hole available to another allocation."};
const external:Demo={id:"os-external-holes",title:"Separate total space from contiguous space",purpose:"A contiguous request must fit a single free hole.",controls:[c("a","Hole A",1,12,5),c("b","Hole B",1,12,5),c("request","Request",1,24,9)],
 trace:({a,b,request})=>[f("Memory layout","An occupied region separates the holes.",[cell("Hole A",a),cell("Occupied","in use"),cell("Hole B",b)]),f("Compare","Sum and largest hole answer different questions.",[cell("Total",a+b),cell("Largest",Math.max(a,b)),cell("Request",request)]),f("Decision",request<=Math.max(a,b)?"A single hole fits.":request<=a+b?"Enough aggregate space, but fragmented.":"Insufficient total space.",[cell("Allocation",request<=Math.max(a,b)?"fits":"fails",true)],request<=Math.max(a,b)?"fits":"fails")],shortcut:"Compare contiguous request with maximum hole size.",trap:"Separated holes cannot be merged without changing the intervening allocation."};
const coalesce:Demo={id:"os-coalesce",title:"Merge only adjacent free regions",purpose:"A released middle block can connect previously separated free holes.",controls:[c("a","Left free units",1,12,4),c("b","Middle units",1,12,3),c("d","Right free units",1,12,5),c("release","Release middle (1=yes)",0,1,1)],
 trace:({a,b,d,release})=>[f("Before release","Free regions are separated by an allocated middle block.",[cell("Free",a),cell("Allocated",b),cell("Free",d)]),f("Update middle",release?"Middle becomes free.":"Middle remains allocated.",[cell("Free",a),cell(release?"Free":"Allocated",b,true),cell("Free",d)]),f("Coalesce",release?"All three are adjacent and free.":"No merge across occupied storage.",release?[cell("Merged hole",a+b+d,true)]:[cell("Hole A",a),cell("Hole B",d)],release?a+b+d:Math.max(a,d))],shortcut:"Merge neighboring free blocks, not arbitrary free blocks.",trap:"The largest hole is not the total of disconnected holes."};

type Replacement="lru"|"clock"|"optimal";
export function pageTrace(policy:Replacement,refs:number[],capacity:number){
 const slots:(number|null)[]=Array(capacity).fill(null),bits=Array<number>(capacity).fill(0),used=Array<number>(capacity).fill(-1);
 let hand=0,faults=0;
 return refs.map((page,i)=>{
 const hit=slots.indexOf(page);let victim:number|null=null,scans:number[]=[];
 if(hit>=0){bits[hit]=1;used[hit]=i;}
 else{
 faults++;let at=slots.indexOf(null);
 if(policy==="clock"){
  while(slots[hand]!==null&&bits[hand]===1){scans.push(hand);bits[hand]=0;hand=(hand+1)%capacity}
  at=hand;hand=(hand+1)%capacity;
 }else if(at<0){
  if(policy==="lru")at=used.indexOf(Math.min(...used));
  else {let far=-1;for(let j=0;j<capacity;j++){const next=refs.indexOf(slots[j] as number,i+1),distance=next<0?Infinity:next;if(distance>far){far=distance;at=j}}}
 }
 victim=slots[at];slots[at]=page;bits[at]=1;used[at]=i;
 }
 return {page,hit:hit>=0,victim,slots:[...slots],bits:[...bits],used:[...used],hand,scans,faults};
 });
}
function replacementLab(policy:Replacement):Demo{
 const rule=policy==="lru"?"Evict the resident page with oldest last-use time.":policy==="clock"?"Clear set reference bits while scanning; replace the first available or zero-bit frame.":"Evict the page with farthest next use, including pages never used again.";
 return {id:"os-page-"+policy,title:policy.toUpperCase()+" page replacement",purpose:rule,controls:[c("capacity","Frames",1,4,3),c("middle","Fourth reference",1,5,1),c("last","Final reference",1,5,2)],
 trace:({capacity,middle,last})=>{
 const refs=[1,2,3,middle,4,1,last],steps=pageTrace(policy,refs,capacity),frames:Frame[]=[f("Reference stream","Start with empty frames.",refs.map((p,i)=>cell("Ref "+(i+1),p)))];
 steps.forEach(s=>{frames.push(f("Reference "+s.page,s.hit?"Hit: update reference metadata.":s.victim===null?"Fault: load into a free frame.":"Fault: replace "+s.victim+". "+rule,[...s.slots.map((p,j)=>cell("Frame "+j,p===null?"empty":String(p)+(policy==="clock"?" / bit "+s.bits[j]:policy==="lru"?" / last "+s.used[j]:""),p===s.page)),...(policy==="clock"?[cell("Cleared frames",s.scans.join(",")||"none"),cell("Next hand",s.hand)]:[]),cell("Faults",s.faults)]))});
 return [...frames,f("Total faults",policy==="optimal"?"This benchmark knows future references; real workloads do not.":rule,[cell("Faults",steps[steps.length-1].faults,true)],steps[steps.length-1].faults)];
 },shortcut:rule,trap:policy==="lru"?"A hit updates last use; FIFO does not.":policy==="clock"?"A set reference bit earns another chance, not permanent protection.":"Optimal replacement is a theoretical benchmark, not a normal online policy."};
}

type Metric="response"|"throughput"|"utilization";
function metricLab(kind:Metric):Demo{
 const rule=kind==="response"?"Response time = first execution − arrival.":kind==="throughput"?"Throughput = completed jobs / observed duration.":"CPU utilization = busy time / observed duration.";
 const controls=kind==="response"?[c("arrival","Arrival time",0,8,2),c("delay","Time in ready queue",0,10,3),c("burst","CPU burst",1,10,4)]:[c("jobs","Completed sequential jobs",1,6,3),c("burst","CPU time per job",1,5,2),c("idle","Total idle time",0,10,3)];
 return {id:"os-metric-"+kind,title:kind==="response"?"When execution begins":kind==="throughput"?"Jobs completed per time":"Busy fraction of a CPU",purpose:rule,controls,
 trace:(v)=>{
 if(kind==="response"){const start=v.arrival+v.delay,end=start+v.burst;return [f("Arrive","The process enters the ready queue.",[cell("Arrival",v.arrival)]),f("First dispatch","Waiting ends at first execution.",[cell("Start",start,true),cell("Finish",end)]),f("Response",rule,[cell("Response",v.delay,true)],v.delay)]}
 const busy=v.jobs*v.burst,total=busy+v.idle,value=kind==="throughput"?v.jobs/total:100*busy/total,result=String(Number(value.toFixed(4)));
 return [f("Observe workload","Jobs run sequentially in this simple measurement model.",[cell("Jobs",v.jobs),cell("CPU per job",v.burst)]),f("Measure duration","Observation includes idle time.",[cell("Busy",busy),cell("Idle",v.idle),cell("Elapsed",total)]),f("Calculate",rule+" Rounded to four decimals"+(kind==="utilization"?", percent.":"."),[cell(kind,result,true)],result)];
 },shortcut:rule,trap:kind==="response"?"Completion minus arrival is turnaround, not response.":kind==="throughput"?"Do not divide jobs by busy time when the observation includes idle periods.":"Utilization and throughput measure different quantities."};
}
const os:Record<number,Demo>={43:internal,44:external,45:fitLab("first"),46:fitLab("best"),47:fitLab("worst"),48:coalesce,54:replacementLab("lru"),55:replacementLab("clock"),56:replacementLab("optimal"),29:metricLab("response"),30:metricLab("throughput"),31:metricLab("utilization")};

type Tcp="handshake"|"ack"|"retransmit"|"half-close"|"window";
function tcpLab(kind:Tcp):Demo{
 const common="Simplified TCP teaching trace; no packet capture or real network execution.";
 if(kind==="handshake")return {id:"cn-tcp-handshake",title:"Establish both TCP sequence spaces",purpose:common,controls:[c("client","Client initial sequence",10,100,40),c("server","Server initial sequence",10,100,70)],
 trace:({client,server})=>[f("SYN","Client consumes one sequence number for SYN.",[cell("Client → Server","SYN seq="+client,true)]),f("SYN-ACK","Server acknowledges client SYN and supplies its own sequence.",[cell("Server → Client","SYN-ACK seq="+server+" ack="+(client+1),true)]),f("ACK","Client acknowledges server SYN; both endpoints can establish the connection in this no-loss model.",[cell("Client → Server","ACK seq="+(client+1)+" ack="+(server+1),true)],server+1)],shortcut:"SYN consumes one sequence number on each side.",trap:"The final ACK is not another SYN."};
 if(kind==="ack")return {id:"cn-tcp-ack",title:"Acknowledge the next expected byte",purpose:common,controls:[c("start","First byte sequence",10,100,30),c("length","Contiguous bytes",1,20,8)],trace:({start,length})=>[f("Send bytes","A segment covers an inclusive byte range.",[cell("First",start),cell("Last",start+length-1)]),f("Receive in order","Every byte in that range is now contiguous.",[cell("Last received",start+length-1)]),f("ACK","ACK is the next expected byte number.",[cell("ACK",start+length,true)],start+length)],shortcut:"ACK = first sequence + contiguous byte count.",trap:"ACK is not the last received sequence number."};
 if(kind==="retransmit")return {id:"cn-tcp-retransmit",title:"Resend missing bytes after a timeout",purpose:common,controls:[c("start","First sequence",10,100,30),c("length","Payload bytes",1,20,5),c("loss","First transmission lost (1=yes)",0,1,1)],trace:({start,length,loss})=>{const frames=[f("Transmit","Send a payload and await acknowledgement.",[cell("Segment",start+"–"+(start+length-1))]),f("Network",loss?"The initial segment is lost.":"The segment reaches the receiver.",[cell("Received",loss?"none":length,true)])];if(loss)frames.push(f("Timeout and retransmit","Retransmit the same sequence range; assume this attempt arrives.",[cell("Segment",start+"–"+(start+length-1),true)]));return [...frames,f("Complete","Receiver acknowledges contiguous bytes.",[cell("ACK",start+length),cell("Transmissions",loss?2:1,true)],loss?2:1)]},shortcut:"Retransmit missing sequence ranges; ACK confirms received contiguous data.",trap:"A retransmission does not represent new application bytes."};
 if(kind==="half-close")return {id:"cn-tcp-half-close",title:"Close one direction, not both",purpose:common,controls:[c("start","Client next sequence",10,100,40),c("reply","Server reply bytes",1,20,6)],trace:({start,reply})=>[f("Client sends FIN","Client will send no more application data.",[cell("Client FIN",start,true),cell("Server send","open")]),f("Server acknowledges","FIN consumes one sequence number.",[cell("ACK",start+1),cell("Client send","closed"),cell("Server send","open")]),f("Server still sends","The reverse direction remains usable until it is closed independently.",[cell("Reply bytes",reply,true),cell("Client receives","yes")],reply)],shortcut:"FIN closes its sender's data direction.",trap:"One FIN does not immediately close the opposite data direction."};
 return {id:"cn-tcp-receive-window",title:"Respect the advertised receive window",purpose:"Illustrate receiver flow control assuming congestion window is not the limiting factor.",controls:[c("window","Advertised window bytes",0,20,10),c("outstanding","Outstanding bytes",0,20,6),c("pending","New bytes available",0,20,8)],trace:({window,outstanding,pending})=>{const credit=Math.max(0,window-outstanding),send=Math.min(credit,pending);return [f("Receiver advertises","The receiver communicates available sequence-space capacity.",[cell("Window",window),cell("Outstanding",outstanding)]),f("Calculate credit","Do not send new bytes beyond the current window.",[cell("Remaining credit",credit,true),cell("Pending",pending)]),f("Send new data","This simplified model ignores window probes and congestion limits.",[cell("New bytes",send,true)],send)]},shortcut:"New send allowance = max(0, window − outstanding).",trap:"Receive window is not the congestion window."};
}
type Cidr="prefix"|"size"|"network"|"broadcast";
function cidrLab(kind:Cidr):Demo{
 const rule=kind==="prefix"?"Leading prefix bits identify the network; remaining bits identify positions inside the block.":kind==="size"?"An IPv4 /p block contains 2^(32−p) total addresses.":kind==="network"?"Clear host bits to obtain the network address.":"Set all host bits to one for the conventional directed broadcast address.";
 return {id:"cn-cidr-"+kind,title:"IPv4 "+kind+" calculation",purpose:rule,controls:[c("prefix","Prefix length",24,30,26),...(kind==="network"||kind==="broadcast"?[c("host","Last octet",0,255,70)]:[])],
 trace:({prefix,host=70})=>{const bits=32-prefix,size=2**bits,network=Math.floor(host/size)*size,broadcast=network+size-1;const out=kind==="prefix"?bits:kind==="size"?size:kind==="network"?"192.0.2."+network:"192.0.2."+broadcast;
 return [f("Prefix","Restricted to /24 through /30 conventional IPv4 subnets.",[cell("Network bits",prefix),cell("Host bits",bits)]),f("Compute",rule,[cell("Block size",size),...(kind==="network"||kind==="broadcast"?[cell("Address","192.0.2."+host),cell("Network octet",network),cell("Broadcast octet",broadcast)]:[])]),f("Result",kind==="prefix"?"Output is the number of host bits.":kind==="size"?"Total addresses include network and broadcast.":rule,[cell("Answer",out,true)],out)];
 },shortcut:rule,trap:kind==="size"?"Total addresses are not usable host addresses.":"This lab does not model special /31 and /32 cases."};
}
// Prefix is relative to the fixed /24 domain; -1 represents the global default.
type Route={prefix:number;network:number;via:string};
export function chooseRoute(host:number,routes:Route[]):Route|undefined{
 return routes.filter(r=>r.prefix===-1||Math.floor(host/2**(8-r.prefix))*2**(8-r.prefix)===r.network).sort((a,b)=>b.prefix-a.prefix)[0];
}
function routeLab(kind:"specific"|"default"):Demo{
 return {id:"cn-route-"+kind,title:kind==="specific"?"Choose the longest matching prefix":"Use a default only without a specific match",purpose:"Compare destination last octet in 192.0.2.0/24; /24 and /0 entries are represented as matching every address in this restricted domain.",controls:[c("host","Destination last octet",0,255,70),c("specific","Install /26 route (1=yes)",0,1,1)],
 trace:({host,specific})=>{const routes:Route[]=[...(specific?[{prefix:2,network:64,via:"R-specific"}]:[]),...(kind==="specific"?[{prefix:0,network:0,via:"R-local"}]:[]),{prefix:-1,network:0,via:"R-default"}];const result=chooseRoute(host,routes);const labels=routes.map(r=>cell(r.via,r.via==="R-default"?"0.0.0.0/0":r.prefix===2?"192.0.2.64/26":"192.0.2.0/24",result?.via===r.via));return [f("Routing table","Consider only usable routes in this example.",labels),f("Match destination","Compare network prefixes against 192.0.2."+host+".",[...labels,cell("Destination",host)]),f("Forward","Prefer the longest matching prefix; default is the fallback.",[cell("Next hop",result?.via??"none",true)],result?.via??"none")]},shortcut:"Longest usable matching prefix wins.",trap:"Default is not preferred just because it appears first."};
}
const ttl:Demo={id:"cn-ipv4-ttl",title:"Stop an IPv4 forwarding loop",purpose:"Each router forwarding step decrements TTL; packets cannot be forwarded once it is exhausted.",controls:[c("ttl","Initial TTL",1,8,4),c("hops","Requested router hops",1,8,5)],trace:({ttl,hops})=>{let remaining=ttl,forwarded=0;const frames=[f("At source","Packet starts with a positive TTL.",[cell("TTL",ttl)])];for(let i=0;i<hops;i++){remaining--;frames.push(f("Router "+(i+1),remaining===0?"TTL exhausted; discard instead of forwarding.":"Decrement and forward.",[cell("TTL",remaining,true)]));if(!remaining)break;forwarded++}return [...frames,f("Outcome",remaining===0?"Packet discarded.":"Packet forwarded through the requested routers.",[cell("Forwarded hops",forwarded),cell("TTL",remaining)],remaining===0?"discarded":remaining)]},shortcut:"A router cannot forward a packet with exhausted TTL.",trap:"TTL is not the count of successful hops already traveled."};
const cn:Record<number,Demo>={18:tcpLab("handshake"),19:tcpLab("ack"),20:tcpLab("retransmit"),21:tcpLab("half-close"),22:tcpLab("window"),30:cidrLab("prefix"),31:cidrLab("size"),32:cidrLab("network"),33:cidrLab("broadcast"),34:routeLab("specific"),35:routeLab("default"),36:ttl};
export const systemsNetworkLabs=[...Object.values(os),...Object.values(cn)];
export const systemsNetworkBindings:Readonly<Record<string,string>>=Object.fromEntries([["os",os],["cn",cn]].flatMap(([domain,models])=>Object.entries(models as Record<number,Demo>).map(([n,d])=>["kinetic."+domain+".extension."+n.padStart(3,"0")+".v3",d.id])));
