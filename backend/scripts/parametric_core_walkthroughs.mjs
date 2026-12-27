// Authored teaching models, not actual SQL execution, OS traces or network measurements.
export const CORE_FAMILIES=Object.freeze(["join-pairs","sql-group-count","sql-filter-count","sql-left-join-count","sql-null-count","sql-cross-product","sql-unique-key-insert","transaction-rollback","dbms-foreign-reference","sql-null-three-valued","normalization-update-count","index-comparison-count","page-offset","fcfs-waiting","page-number","mutex-serialized-increment","sjf-nonpreemptive-wait","network-subnet","cidr-network-count","http-class","route-longest-prefix","branch-coverage","unit-boundary-min","pipeline-total-duration","replica-request-capacity"]);
export function modelCore(family,{data,n,a,push,cost}){
 let answer,edge;
 const fmt=x=>x.join(", ")||"empty";
 switch(family){
 case "join-pairs":{
  let rows=0;for(let k=1;k<=2;k++){const l=n("L key "+k),r=n("R key "+k),pairs=l*r;rows+=pairs;push("Each left row matches every right row with the same key.",{key:k,leftRows:l,rightRows:r,pairs,total:rows});}
  answer=rows;push("Unmatched right key 3 contributes no inner-join rows.",{total:rows});edge="Duplicate matching keys multiply row counts when DISTINCT is absent.";break;
 }
 case "sql-group-count":{
  const counts={A:n("A rows"),B:n("B rows")};
  for(const [team,count] of Object.entries(counts))push("Group rows by team and count the rows in this group.",{team,count});
  answer=counts.A;push("Read only the A group's count.",{team:"A",count:answer});edge="GROUP BY returns separate groups; COUNT(*) counts rows including rows with null non-grouping columns.";break;
 }
 case "sql-filter-count":{
  const t=n("Threshold");let count=0;
  for(const v of a("Rows")){const keep=v>=t;count+=Number(keep);push("Keep the row only when the WHERE comparison is true.",{value:v,threshold:t,decision:keep?"keep":"discard",count});}
  answer=count;edge="Equality qualifies for >=; SQL NULL comparisons are not true.";break;
 }
 case "sql-left-join-count":{
  const keys=a("Left keys"),matches=a("Right matches");let count=0;
  for(let i=0;i<keys.length;i++){const rows=Math.max(1,matches[i]);count+=rows;push(matches[i]?"Emit one row for each right match.":"Preserve the unmatched left row with NULL right columns.",{key:keys[i],matches:matches[i],emitted:rows,total:count});}
  answer=count;edge="A right-only key is not retained by a left join; an unmatched left key still produces one row.";break;
 }
 case "sql-null-count":{
  let count=0;for(const v of data.Rows.split(", ")){const keep=v!=="NULL";count+=Number(keep);push(keep?"COUNT(x) includes this non-NULL value.":"COUNT(x) excludes NULL.",{value:v,count});}
  answer=count;edge="COUNT(*) counts every row, while COUNT(x) excludes NULL but does not remove duplicates.";break;
 }
 case "sql-cross-product":{
  const left=n("A rows"),right=n("B rows");let count=0;
  for(let i=1;i<=left;i++){count+=right;push("Pair this A row with every B row.",{rowA:i,pairs:right,total:count});}
  answer=count;edge="An empty input table yields zero cross-join rows.";break;
 }
 case "sql-unique-key-insert":{
  const key=n("New key"),keys=a("Existing keys");let duplicate=false;
  for(const v of keys){duplicate||=v===key;push("Check whether the candidate conflicts with this stored key.",{existing:v,candidate:key,duplicate});}
  answer=duplicate?"Rejected":"Accepted";push("Enforce uniqueness before allowing the insert.",{result:answer});edge="A primary key also rejects NULL; this exercise assumes all other fields are valid and no conflict handling.";break;
 }
 case "transaction-rollback":{
  const committed=n("Committed"),pending=n("Uncommitted");
  push("The transaction changes its working balance without committing.",{committed,transactionBalance:pending});
  answer=committed;push("ROLLBACK discards the uncommitted change.",{committed:answer});edge="Rollback cannot undo an already committed transaction in this model.";break;
 }
 case "dbms-foreign-reference":{
  const keys=a("Parent keys"),key=n("Child reference");let found=false;
  for(const v of keys){found||=v===key;push("Check whether the referenced parent exists.",{parent:v,reference:key,found});}
  answer=found?"Allowed":"Rejected";push("Apply the enforced non-null foreign-key rule.",{result:answer});edge="A missing referenced key violates the constraint; nullable and deferred constraints require different assumptions.";break;
 }
 case "sql-null-three-valued":{
  const target=n("Target");let count=0;
  for(const v of data.Values.split(", ")){const state=v==="NULL"?"UNKNOWN":Number(v)===target?"FALSE":"TRUE";count+=Number(state==="TRUE");push("WHERE keeps only TRUE, not FALSE or UNKNOWN.",{value:v,target,comparison:state,count});}
  answer=count;edge="NULL <> a value is UNKNOWN; test NULL explicitly using IS NULL.";break;
 }
 case "normalization-update-count":{
  const customers=n("Customers"),orders=n("Orders per customer");
  push("Before decomposition, names repeat once per order.",{customers,ordersPerCustomer:orders,repeatedRows:customers*orders});
  answer=customers;push("After decomposition, update each customer name in its single customer row.",{customerRows:answer,orderRowsChanged:0});edge="Orders reference customer IDs; changing the name is not changing the foreign key.";break;
 }
 case "index-comparison-count":{
  const size=n("Keys"),target=n("Target"),start=target-2*(size-1);let lo=0,hi=size-1,count=0;
  while(lo<=hi){const mid=Math.floor((lo+hi)/2),v=start+2*mid;count++;push("Compare the target with the floor midpoint.",{lo,hi,mid,value:v,target,comparisons:count});if(v===target)break;if(v<target)lo=mid+1;else hi=mid-1;}
  answer=count;cost("O(log n)","O(1)","Binary search over an implicit sorted array; not an actual SQL execution plan.");edge="A database may use a B-tree or choose a different query plan; this is only the stated array analogy.";break;
 }
 case "page-offset":
 case "page-number":{
  const address=n("Address"),size=n("Page size"),page=Math.floor(address/size),offset=address%size;
  push("Divide the byte address by the page size using integer quotient.",{address,size,page});
  push("The remainder is the byte offset within that page.",{page,pageStart:page*size,offset});
  answer=family==="page-offset"?offset:page;edge="An exact multiple of page size has offset zero; page numbering here is zero-based.";break;
 }
 case "fcfs-waiting":
 case "sjf-nonpreemptive-wait":{
  const sjf=family==="sjf-nonpreemptive-wait",bursts=a(sjf?"Bursts A,B,C":"Bursts"),jobs=bursts.map((burst,i)=>({name:"ABC"[i],burst,i}));
  if(sjf)jobs.sort((x,y)=>x.burst-y.burst||x.i-y.i);
  let time=0;const waits={};
  for(const j of jobs){waits[j.name]=time;push("Run the next selected job to completion without preemption.",{process:j.name,start:time,burst:j.burst,finish:time+j.burst,waiting:time});time+=j.burst;}
  answer=waits[sjf?"A":"C"];push("Read the requested process's waiting time; all arrival times are zero.",{process:sjf?"A":"C",waiting:answer});edge="With later arrival times, waiting equals start minus arrival, not simply start time.";break;
 }
 case "mutex-serialized-increment":{
  let value=n("Initial");const increment=n("Increment");
  for(let i=1;i<=n("Threads");i++){const before=value;value+=increment;push("One thread holds the mutex for read, add and write, then releases it.",{thread:i,before,increment,after:value});}
  answer=value;edge="Protecting only the write does not prevent a lost update in the full read-modify-write.";break;
 }
 case "network-subnet":{
  const host=n("Total bits")-n("Prefix"),all=2**host;push("Subtract the prefix length to obtain host bits.",{addressBits:n("Total bits"),prefix:n("Prefix"),hostBits:host});
  answer=all-2;push("Reserve the network and broadcast addresses under the stated ordinary subnet rule.",{addresses:all,reserved:2,usable:answer});edge="The ordinary minus-two rule does not describe IPv4 /31 point-to-point links or /32 host routes.";break;
 }
 case "cidr-network-count":{
  const old=n("Original prefix"),next=n("New prefix"),extra=next-old;push("Count the additional subnet bits.",{original:old,newPrefix:next,extra});
  answer=2**extra;push("Each additional binary bit doubles the number of equal subnets.",{bits:extra,subnets:answer});edge="The new prefix must be at least as long as the original and no greater than 32.";break;
 }
 case "http-class":{
  const code=n("HTTP code"),digit=Math.floor(code/100),classes={1:"Informational",2:"Success",3:"Redirection",4:"Client error",5:"Server error"};
  push("Take the hundreds digit of the status code.",{code,hundreds:digit});answer=classes[digit];push("Map the first digit to its standard HTTP class.",{code,class:answer});edge="The class describes the broad result; individual codes in the same class have different semantics.";break;
 }
 case "route-longest-prefix":{
  const routes=data.Matches.split(", ");let best=null,bits=-1;
  for(const route of routes){const prefix=Number(route.split("/")[1]);if(prefix>bits){best=route;bits=prefix;}push("Compare prefix lengths among the entries already stated to match.",{candidate:route,prefix,best});}
  answer=best;edge="The default /0 matches every IPv4 destination but loses to a more specific matching prefix.";break;
 }
 case "branch-coverage":{
  const threshold=Number(data.Condition.split(">=")[1]),low=threshold-1;push("Test the nearest integer below the threshold; the condition is false.",{x:low,condition:false,returned:0});push("Test the threshold itself; the condition is true.",{x:threshold,condition:true,returned:1});answer=low+" and "+threshold;edge="Both outcomes are covered here; branch coverage does not guarantee all possible inputs are tested.";break;
 }
 case "unit-boundary-min":{
  const lo=n("Valid min"),hi=n("Valid max");answer=lo-1;push("Check the inclusive lower boundary.",{value:lo,valid:true});push("Move one integer below it.",{candidate:answer,min:lo,max:hi,valid:false});edge="For integer inputs, one below the inclusive minimum is the closest lower invalid case.";break;
 }
 case "pipeline-total-duration":{
  let elapsed=0;for(const stage of ["Build","Tests","Deploy"]){const duration=n(stage),start=elapsed;elapsed+=duration;push("Start this stage only after the previous stage finishes.",{stage,start,duration,finish:elapsed});}
  answer=elapsed;edge="Parallel stages or queueing delays change the elapsed time; this pipeline is strictly sequential.";break;
 }
 case "replica-request-capacity":{
  const replicas=n("Replicas"),capacity=n("Each requests/s");let total=0;
  for(let i=1;i<=replicas;i++){total+=capacity;push("Add the sustainable capacity of one identical replica under ideal balancing.",{replicas:i,perReplica:capacity,total});}
  answer=total;edge="Real throughput may be capped by a shared database, network, load balancer or uneven traffic.";break;
 }
 default:throw Error("Unhandled core family "+family);
 }
 push("Edge case to remember: "+edge,{answer});
 return answer;
}
