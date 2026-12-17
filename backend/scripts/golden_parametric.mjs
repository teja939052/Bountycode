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
 ,{key:"pseudocode-sum",skill:"pseudocode.accumulator_patterns",layout:"timeline",make:i=>{
  const n=i+3,start=i+1,vals=Array.from({length:n},(_,j)=>j+1),answer=start+n*(n+1)/2;
  let check=start;for(const v of vals)check+=v;
  return model("Pseudocode: total ← "+start+"; FOR k ← 1 TO "+n+" inclusive: total ← total + k. PRINT total. What is printed?",answer,"Keep the previous total before each addition.","Add every integer from 1 through "+n+" to the initial total.",[cell("Initial total",start),cell("Loop values",fmt(vals))],[cell("Final total",answer)],check,[answer-start,answer-n,answer+1,answer+2]);
 }},
 {key:"rank-from-bottom",skill:"reasoning.ordering_ranking",layout:"timeline",make:i=>{
  const total=30+i,top=4+i%11,answer=total-top+1,positions=Array.from({length:total},(_,j)=>j+1);
  return model("In a queue of "+total+" people, Riya is "+top+"th from the front. What is her rank from the back? Count Riya herself.",answer,"Count the people behind Riya, then include her.","There are "+(total-top)+" behind her; add one.",[cell("Total people",total),cell("Front rank",top)],[cell("Behind",total-top),cell("Back rank",answer)],positions.reverse().indexOf(top)+1,[total-top,top,answer+1,answer+2]);
 }},
 {key:"reading-comparison",skill:"verbal.reading_comprehension",layout:"relation",make:i=>{
  const a=22+i*3,b=11+i,delta=a-b;
  return model("Read: The library recorded "+a+" book returns on Monday and "+b+" on Tuesday. No other days are discussed. Which statement is supported?", "Monday had "+delta+" more returns than Tuesday.","Use only the two reported counts; do not generalize beyond them.","Monday's count exceeds Tuesday's by "+delta+". No weekly trend or borrowing count is stated.",[cell("Monday returns",a),cell("Tuesday returns",b)],[cell("Difference",delta)],"Monday had "+Array.from({length:a},(_,j)=>j).slice(b).length+" more returns than Tuesday.",["Tuesday had more returns than Monday.","The library lent "+a+" books on Monday.","Returns fell every day that week."]);
 }},
 {key:"sql-group-count",skill:"sql.group_by_aggregation",layout:"relation",make:i=>{
  const a=i+2,b=i%4+1,rows=[...Array(a).fill("A"),...Array(b).fill("B")],answer=rows.filter(x=>x==="A").length;
  let check=0;for(const r of rows)if(r==="A")check++;
  return model("A table has "+a+" rows with team='A' and "+b+" rows with team='B'. For SELECT team, COUNT(*) FROM T GROUP BY team, what count appears on the A row?",answer,"GROUP BY separates rows by their team value.","COUNT(*) counts the rows in the A group, not both groups.",[cell("A rows",a),cell("B rows",b)],[cell("A count",answer),cell("B count",b)],check,[a+b,b,a+1,a-1]);
 }},
 {key:"network-subnet",skill:"networking.subnetting",layout:"array",make:i=>{
  const prefix=25+i%5,octet=i,host=32-prefix,answer=2**host-2,mask=2**host;
  let check=0;for(let j=1;j<mask-1;j++)check++;
  return model("An ordinary IPv4 subnet 192.168."+octet+".0/"+prefix+" reserves its network and broadcast addresses. How many usable host addresses does it contain?",answer,"Subtract the prefix from 32 to find the host bits.","There are 2^"+host+" addresses; exclude network and broadcast.",[cell("Prefix",prefix),cell("Total bits",32)],[cell("Host bits",host),cell("Usable addresses",answer)],check,[mask,mask-1,answer+1,host]);
 }},
 {key:"page-offset",skill:"os.virtual_memory_paging",layout:"array",make:i=>{
  const page=2**(8+i%5),index=i+2,offset=7+i*3,address=page*index+offset;
  let remaining=address;while(remaining>=page)remaining-=page;
  return model("A byte-addressed system uses "+page+"-byte pages. What is the offset within the page for virtual byte address "+address+"?",offset,"Divide by page size and keep the remainder.","The address is "+index+" complete pages plus "+offset+" bytes.",[cell("Page size",page),cell("Address",address)],[cell("Page number",index),cell("Offset",offset)],remaining,[index,page-offset,address,offset+1]);
 }},
 {key:"branch-coverage",skill:"software_engineering.testing_unit",layout:"flow",make:i=>{
  const threshold=i+10,answer=threshold-1+" and "+threshold;
  const check=[threshold-1,threshold].filter((v,j,a)=>j===0||(v>=threshold)!==(a[0]>=threshold)).join(" and ");
  return model("A function has one condition: IF x >= "+threshold+" then return 1 ELSE return 0. Which pair covers both outcomes and includes the nearest value on either side of the boundary?",answer,"The condition is true at the threshold, false immediately below.","Test "+(threshold-1)+" for false and "+threshold+" for true.",[cell("Condition","x >= "+threshold)],[cell("False boundary",threshold-1),cell("True boundary",threshold)],check,[threshold+" and "+(threshold+1),(threshold-2)+" and "+(threshold-1),(threshold-2)+" and "+(threshold+2)]);
 }},
 {key:"stack-pop",skill:"dsa.stack",layout:"array",make:i=>{
  const a=i+5,b=i+12,c=i+21,arr=[a,b,c];const check=arr.pop(); 
  return model("An empty stack receives PUSH("+a+"), PUSH("+b+"), PUSH("+c+"). What value does one POP return?",c,"A stack returns the last item added.","The most recent push is "+c+"; the earlier values remain.",[cell("Bottom",a),cell("Middle",b),cell("Top",c)],[cell("Popped",c),cell("New top",b)],check,[a,b,c+1]);
 }},
 {key:"simple-interest",skill:"aptitude.simple_interest",layout:"flow",make:i=>{
  const principal=1000*(i+1),rate=5+i%5,years=1+i%4,answer=principal*rate*years/100;
  let check=0;for(let y=0;y<years;y++)check+=principal*rate/100;
  return model("A principal of "+principal+" earns simple interest at "+rate+"% per year for "+years+" years. What is the total interest, excluding principal?",answer,"Each year earns interest on the original principal.","Multiply principal, annual rate as a fraction, and years.",[cell("Principal",principal),cell("Rate",rate+"%"),cell("Years",years)],[cell("Annual interest",principal*rate/100),cell("Total interest",answer)],check,[principal+answer,answer+10,answer-10]);
 }},
 {key:"cache-miss-count",skill:"architecture.cache_memory",layout:"relation",make:i=>{
  const total=40+i*2,hits=20+i,answer=total-hits,flags=[...Array(hits).fill(true),...Array(answer).fill(false)];
  return model("A cache sees "+total+" requests, of which "+hits+" are hits. Every request is either a hit or a miss. How many misses occur?",answer,"Subtract the hits from all requests.","Each request contributes to exactly one of the two counts.",[cell("Requests",total),cell("Hits",hits)],[cell("Misses",answer)],flags.filter(v=>!v).length,[total,hits+1,answer-1,answer+2]);
 }}

 ,{key:"struct-member",language:"c",skill:"c.structs",lesson:"c.structs.definition.01",layout:"relation",make:i=>{
 const marks=30+i,year=1+i%4,next=60+i,record={marks,year};record.marks=next;
 return model("In C, struct Student { int marks; int year; }; struct Student s={"+marks+","+year+"}; s.marks="+next+"; What is s.year?",year,"Find the member being written.","Only marks changes; year retains its value.",[cell("marks",marks),cell("year",year)],[cell("marks",next),cell("year",year)],record.year,[marks,next,year+1]);
 }},
 {key:"cpp-map-replace",language:"cpp",skill:"cpp.stl_containers",lesson:"cpp.stl.map.01",layout:"relation",make:i=>{
 const n=2+i%5,key=1+i%n,next=i+30,m=new Map(Array.from({length:n},(_,j)=>[j+1,j+5]));m.set(key,next);
 return model("A C++ std::map<int,int> contains exactly the keys 1 through "+n+". Execute m["+key+"]="+next+". What is m.size()?",n,"The target key already exists.","Updating an existing mapping keeps the same set of keys.",[cell("Initial size",n),cell("Key to update",key)],[cell("Final size",n),cell("New value",next)],m.size,[n+1,n-1,next]);
 }},
 {key:"python-list-update",language:"python",skill:"coding.lists",lesson:"python.collections.lists.01",layout:"array",make:i=>{
 const a=[i+1,i+4,i+7],j=i%3,next=i+20,b=[...a];b[j]=next;
 return model("Python: a = ["+fmt(a)+"]; a["+j+"] = "+next+"; print(a["+((j+1)%3)+"]). What is printed?",a[(j+1)%3],"Identify which index was written and which is read.","Only the selected position changes; the printed position is different.",[cell("List",fmt(a)),cell("Write index",j)],[cell("New list",fmt(b)),cell("Read index",(j+1)%3)],b[(j+1)%3],[next,a[j],a[(j+1)%3]+1]);
 }},
 {key:"java-interface-dispatch",language:"java",skill:"java.interfaces",lesson:"java.interfaces.01",layout:"flow",make:i=>{
 const v=3+i,w=v+5,selected=i%2,answer=selected?w:v;
 const impl=[()=>v,()=>w][selected];
 return model("Java interface Meter has int read(). Classes A and B implement it, returning "+v+" and "+w+" respectively. Meter m = new "+(selected?"B":"A")+"(); What does m.read() return?",answer,"Find the actual object assigned to m.","The call executes the concrete object's implementation.",[cell("A.read",v),cell("B.read",w),cell("Object",selected?"B":"A")],[cell("Return",answer)],impl(),[selected?v:w,0,answer+1]);
 }},
 {key:"pseudocode-rebinding",skill:"pseudocode.tracing",lesson:"pseudocode.tracing.01",layout:"timeline",make:i=>{
 const start=i+2,delta=i%4+3,next=start+10,answer=start+delta,state={a:start,b:0};state.b=state.a+delta;state.a=next;
 return model("Pseudocode: a ← "+start+"; b ← a + "+delta+"; a ← "+next+"; PRINT b. What is printed?",answer,"Evaluate b when it is assigned.","Changing a later does not recalculate b.",[cell("a",start),cell("Addend",delta)],[cell("a",next),cell("b",answer)],state.b,[next,next+delta,start]);
 }},
 {key:"ct-work-decomposition",skill:"computational_thinking.problem_decomposition",layout:"flow",make:i=>{
 const groups=2+i%4,tasks=3+i,answer=groups*tasks,ids=Array.from({length:groups},(_,g)=>Array.from({length:tasks},(_,t)=>g+":"+t)).flat();
 return model("A registration system must validate "+groups+" separate forms, each with "+tasks+" required fields. Each field needs exactly one validation and forms share no fields. After decomposing by form and field, how many field validations are needed?",answer,"Break the work into a group of checks for each form.","Each form contributes "+tasks+" independent checks; combine the group counts.",[cell("Forms",groups),cell("Fields per form",tasks)],[cell("Independent field checks",answer)],ids.length,[groups+tasks,tasks,answer+1]);
 }}

 ,{key:"prefix-range",skill:"dsa.prefix_sum",lesson:"dsa.prefix_sum.01",layout:"array",make:i=>{
 const a=[i-5,3,i+2,-2,4],l=i%3,r=l+1+i%2,p=[0];for(const v of a)p.push(p.at(-1)+v);const answer=p[r+1]-p[l];
 return model("Array ["+fmt(a)+"]. What is the inclusive zero-based range sum from "+l+" to "+r+"?",answer,"Subtract the prefix before l from the prefix through r.","P[r+1] - P[l] gives the requested sum.",[cell("Array",fmt(a)),cell("Range",l+".."+r)],[cell("Prefix sums",fmt(p)),cell("Sum",answer)],sum(a.slice(l,r+1)),[answer+1,answer-1,sum(a)]);
 }},
 {key:"hash-frequency",skill:"dsa.hashing",lesson:"dsa.hashing.frequency.01",layout:"relation",make:i=>{
 const x=i+1,a=[x,x+1,x,x+2,x+1,x],target=x+i%3,m=new Map();for(const v of a)m.set(v,(m.get(v)||0)+1);
 const answer=m.get(target)||0;
 return model("Count the occurrences of "+target+" in ["+fmt(a)+"]. What frequency does a hash map store for this key?",answer,"Increment a count once for each occurrence.","Equal values share one frequency entry.",[cell("Values",fmt(a)),cell("Target key",target)],[cell("Counts",Array.from(m).map(([k,v])=>k+":"+v).join(", ")),cell("Frequency",answer)],a.filter(v=>v===target).length,[0,6,answer+1]);
 }},
 {key:"sorted-pair-scan",skill:"dsa.two_pointers",layout:"array",make:i=>{
 const a=Array.from({length:6},(_,j)=>i+j*2),target=a[1]+a[4]+(i%2?1:0);let l=0,r=a.length-1,found=false;
 while(l<r){const v=a[l]+a[r];if(v===target){found=true;break}if(v<target)l++;else r--;}
 const check=a.some((v,j)=>a.slice(j+1).some(w=>v+w===target));
 return model("Sorted array ["+fmt(a)+"], target "+target+". Can two distinct positions sum to the target? Choose the correct conclusion.",found?"Yes, a pair exists":"No, no pair exists","If the sum is too small move left forward; if too large move right backward.","The two-pointer scan preserves all still-possible pairs.",[cell("Array",fmt(a)),cell("Target",target)],[cell("Left index",l),cell("Right index",r),cell("Found",found)],check?"Yes, a pair exists":"No, no pair exists",[found?"No, no pair exists":"Yes, a pair exists","Only by reusing one position; distinct positions cannot be checked"]);
 }},
 {key:"palindrome-mismatch",skill:"dsa.strings",layout:"array",make:i=>{
 const left=String.fromCharCode(97+i),mid=String.fromCharCode(97+(i+1)%26),right=i%2?String.fromCharCode(97+(i+2)%26):left,s=left+mid+right;const answer=left===right?"Palindrome":"Not a palindrome";
 return model("Is the exact case-sensitive string '"+s+"' a palindrome?",answer,"Compare mirrored positions, not neighboring characters.","The first and last characters must agree; a middle character is harmless.",[cell("String",s),cell("Left",left),cell("Right",right)],[cell("Result",answer)],s===[...s].reverse().join("")?"Palindrome":"Not a palindrome",[answer==="Palindrome"?"Not a palindrome":"Palindrome","Cannot decide without sorting"]);
 }},
 {key:"fifo-dequeue",skill:"dsa.stack",lesson:"dsa.stack_queue.lifo_fifo.01",layout:"timeline",make:i=>{
 const a=[i+1,i+9,i+15],q=[...a];q.shift();const answer=q.shift();
 return model("An empty FIFO queue enqueues "+fmt(a)+" in that order. Two dequeue operations occur. What does the second return?",a[1],"A queue removes the oldest remaining entry.","The first dequeue removes "+a[0]+"; the second removes "+a[1]+".",[cell("Front to rear",fmt(a))],[cell("Second removed",answer),cell("Remaining",fmt(q))],answer,[a[0],a[2],a[1]+1]);
 }},
 {key:"recursive-product",skill:"dsa.recursion",lesson:"dsa.recursion.factorial.01",layout:"flow",make:i=>{
 const n=2+i%5,base=i+1;const recur=k=>k===0?base:k*recur(k-1);let check=base;for(let k=1;k<=n;k++)check*=k;const answer=recur(n);
 return model("Define f(0)="+base+" and f(k)=k*f(k-1) for positive k. What is f("+n+")?",answer,"Evaluate the base case then return through the calls.","Multiply the base value by each factor from 1 to "+n+".",[cell("Base",base),cell("n",n)],[cell("Result",answer)],check,[answer+base,answer-1,base+n]);
 }},
 {key:"tree-inorder",skill:"dsa.trees",lesson:"dsa.trees.traversal.01",layout:"relation",make:i=>{
 const root=i+10,l=root-3,r=root+4,tree={v:root,l:{v:l},r:{v:r}};const walk=t=>t?[...walk(t.l),t.v,...walk(t.r)]:[];const answer=fmt([l,root,r]);
 return model("A binary tree has root "+root+", left leaf "+l+", right leaf "+r+". What is its inorder traversal?",answer,"Inorder visits left subtree, node, then right subtree.","Visit left leaf, root and right leaf.",[cell("Root",root),cell("Left",l),cell("Right",r)],[cell("Order",answer)],fmt(walk(tree)),[fmt([root,l,r]),fmt([r,root,l]),fmt([l,r,root])]);
 }},
 {key:"bfs-distance",skill:"dsa.bfs",lesson:"dsa.graph.bfs.01",layout:"relation",make:i=>{
 const n=i+4,edges=Array.from({length:n-1},(_,j)=>[j,j+1]);edges.push([0,n-2]);const adj=Array.from({length:n},()=>[]);for(const [u,v] of edges){adj[u].push(v);adj[v].push(u)}const d=Array(n).fill(-1),q=[0];d[0]=0;for(let k=0;k<q.length;k++)for(const v of adj[q[k]])if(d[v]<0){d[v]=d[q[k]]+1;q.push(v);}
 return model("An undirected unweighted graph has vertices 0 through "+(n-1)+", edges between consecutive vertices, and one extra edge 0—"+(n-2)+". What is the shortest distance in edges from 0 to "+(n-1)+"?",2,"BFS counts edges by layers; use the extra edge.","Follow 0 → "+(n-2)+" → "+(n-1)+". The target is not adjacent to 0.",[cell("Chain length",n-1),cell("Shortcut","0—"+(n-2))],[cell("Target distance",d[n-1])],d[n-1],[1,n-1,3]);
 }},
 {key:"dp-stairs",skill:"dsa.dp",layout:"timeline",make:i=>{
 const n=3+i,dp=[1,1];for(let k=2;k<=n;k++)dp.push(dp[k-1]+dp[k-2]);let a=1,b=1;for(let k=2;k<=n;k++)[a,b]=[b,a+b];
 return model("A staircase has "+n+" steps. You may climb one or two steps per move. How many ordered ways reach the top?",dp[n],"The last move comes from n-1 or n-2.","Start with ways(0)=1, ways(1)=1 and add the two previous counts.",[cell("Steps",n),cell("Base counts","1, 1")],[cell("Ways",dp[n])],b,[dp[n-1],dp[n]+1,n]);
 }},
 {key:"greedy-intervals",skill:"dsa.greedy",lesson:"dsa.greedy.01",layout:"timeline",make:i=>{
 const s=i,intervals=[[s,s+4],[s,s+2],[s+2,s+3],[s+3,s+5],[s+1,s+5]];const sorted=[...intervals].sort((a,b)=>a[1]-b[1]);let end=-Infinity,count=0;for(const [l,r] of sorted)if(l>=end){count++;end=r;}
 let best=0;for(let mask=0;mask<32;mask++){const pick=intervals.filter((_,j)=>mask>>j&1).sort((a,b)=>a[0]-b[0]);if(pick.every((v,j)=>!j||pick[j-1][1]<=v[0]))best=Math.max(best,pick.length);}
 return model("Choose the maximum number of non-overlapping half-open intervals: "+intervals.map(v=>"["+v.join(",")+")").join(", ")+". Touching endpoints are allowed. How many can be selected?",count,"Pick the earliest finishing compatible interval.","Earliest finish leaves maximal room for remaining choices.",[cell("Intervals",intervals.map(v=>v.join("–")).join(", "))],[cell("Max count",count)],best,[1,2,4]);
 }}

 ,{key:"percent-of-base",skill:"aptitude.percentage_fundamentals",lesson:"aptitude.percentage.fundamentals.01",layout:"flow",make:i=>{
 const base=100*(i+2),rate=5*(i%8+1),answer=base*rate/100;
 return model("What is "+rate+"% of "+base+"?",answer,"Divide the base into 100 equal shares.","Take "+rate+" shares of "+base/100+".",[cell("Base",base),cell("Percent",rate)],[cell("Result",answer)],Array(rate).fill(base/100).reduce((s,x)=>s+x,0),[answer+1,answer+10,base-answer]);
 }},
 {key:"profit-percent",skill:"aptitude.profit_loss",lesson:"aptitude.profit_loss.01",layout:"flow",make:i=>{
 const cost=100*(i+2),rate=10+5*(i%7),selling=cost+cost*rate/100;
 return model("An item costs "+cost+" and sells for "+selling+". What is the profit percentage based on cost?",rate,"Profit is selling price minus cost; divide by cost.","Profit percentage is 100 × profit / cost.",[cell("Cost",cost),cell("Selling",selling)],[cell("Profit",selling-cost),cell("Profit %",rate)],(selling-cost)/(cost/100),[rate+5,rate-5,rate+1]);
 }},
 {key:"discount-amount",skill:"aptitude.marked_price_discounts",layout:"flow",make:i=>{
 const marked=200*(i+1),rate=5*(i%8+1),discount=marked*rate/100,answer=marked-discount;
 return model("A marked price of "+marked+" has a "+rate+"% discount. What price is payable?",answer,"Subtract the discount from the marked price.","Pay the remaining "+(100-rate)+"% of the marked price.",[cell("Marked price",marked),cell("Discount %",rate)],[cell("Discount",discount),cell("Payable",answer)],marked*(100-rate)/100,[discount,marked+discount,answer+10]);
 }},
 {key:"compound-two-years",skill:"aptitude.compound_interest",lesson:"aptitude.compound_interest.01",layout:"timeline",make:i=>{
 const p=10000*(i+1),rate=5*(i%4+1),first=p+p*rate/100,answer=first+first*rate/100;
 return model("A deposit of "+p+" earns "+rate+"% annual compound interest for two years, with no deposits or withdrawals. What is the final amount?",answer,"Apply the second year's rate to the first year's balance.","Each year multiplies the current balance by "+(100+rate)+"/100.",[cell("Principal",p),cell("Annual rate",rate)],[cell("Year 1",first),cell("Year 2",answer)],p*(100+rate)*(100+rate)/10000,[p+2*p*rate/100,first,answer+100]);
 }},
 {key:"equal-worker-time",skill:"aptitude.combined_work",lesson:"aptitude.combined_work.01",layout:"timeline",make:i=>{
 const workers=2+i%4,days=workers*(i+2),answer=days/workers;
 return model("One worker completes a job in "+days+" days. "+workers+" identical workers work together at constant independent rates. How many days are needed?",answer,"Multiply the one-worker daily rate by the worker count.","Total worker-days stay constant.",[cell("Worker-days",days),cell("Workers",workers)],[cell("Days",answer)],Array(answer).fill(workers).reduce((s,x)=>s+x,0)===days?answer:-1,[days,answer+1,answer+workers]);
 }},
 {key:"ratio-share",skill:"aptitude.ratio_proportion",lesson:"aptitude.ratios.01",layout:"relation",make:i=>{
 const a=2+i%4,b=3+i%5,u=10*(i+1),total=(a+b)*u;
 return model("Divide "+total+" in the ratio "+a+":"+b+". What is the first share?",a*u,"Add the ratio parts and calculate one part.","Multiply one part by the first ratio number.",[cell("Total",total),cell("Ratio",a+":"+b)],[cell("One part",u),cell("First share",a*u)],total/(a+b)*a,[total-u,total,a*u+1]);
 }},
 {key:"missing-average",skill:"aptitude.averages",layout:"array",make:i=>{
 const mean=i+12,a=mean-3,b=mean+1,c=mean-1,answer=mean+3;
 return model("Four scores have mean "+mean+". Three scores are "+fmt([a,b,c])+". What is the fourth?",answer,"Find the total of all four scores first.","Subtract the known three scores from four times the mean.",[cell("Mean",mean),cell("Known scores",fmt([a,b,c]))],[cell("Required total",4*mean),cell("Missing",answer)],4*mean-a-b-c,[mean,mean-3,answer+1]);
 }},
 {key:"opposite-direction",skill:"aptitude.relative_speed",lesson:"aptitude.relative_speed.01",layout:"relation",make:i=>{
 const a=20+i,b=30+i%8,t=1+i%4,dist=(a+b)*t;
 return model("Two cyclists start "+dist+" km apart and travel directly toward each other at "+a+" and "+b+" km/h. After how many hours do they meet?",t,"Their closing speed is the sum of their speeds.","Divide the initial separation by the closing speed.",[cell("Distance",dist),cell("Speeds",a+" + "+b)],[cell("Closing speed",a+b),cell("Hours",t)],dist/(a+b),[t+1,t+2,dist]);
 }},
 {key:"probability-count",skill:"aptitude.probability",lesson:"aptitude.probability.01",layout:"relation",make:i=>{
 const red=i+2,blue=red*3,total=red+blue,answer="1/4";
 return model("A bag contains "+red+" red and "+blue+" blue balls. One ball is drawn uniformly. What is the probability of red in lowest terms?",answer,"Divide favorable outcomes by all outcomes.","Red accounts for one of four equal groups.",[cell("Red",red),cell("Blue",blue)],[cell("Total",total),cell("Probability",answer)],red*4===total?"1/4":"error",["1/3","3/4","1/2"]);
 }},
 {key:"gcd-shared-factor",skill:"aptitude.hcf_lcm",lesson:"aptitude.hcf_lcm.01",layout:"relation",make:i=>{
 const k=i+2,a=6*k,b=9*k;let x=a,y=b;while(y)[x,y]=[y,x%y];
 return model("What is the greatest common divisor of "+a+" and "+b+"?",3*k,"Find the largest number dividing both values.","The scaled factors 6 and 9 have GCD 3.",[cell("First",a),cell("Second",b)],[cell("GCD",3*k)],x,[k,6*k,9*k]);
 }},
 {key:"mixture-concentration",skill:"aptitude.mixtures_alligation",layout:"relation",make:i=>{
 const a=10*(i+1),b=a*3,c=20+i%5*4,answer=c/4;
 return model("Mix "+a+" litres of a "+c+"% solution with "+b+" litres of pure water. Assume additive volumes. What is the resulting concentration in percent?",answer,"The amount of solute stays unchanged.","The total volume becomes four times the original solution volume.",[cell("Solution litres",a),cell("Water litres",b),cell("Initial percent",c)],[cell("Final percent",answer)],a*c/(a+b),[c,c/2,answer+1]);
 }},
 {key:"table-change",skill:"aptitude.data_interpretation",lesson:"aptitude.data_interpretation.01",layout:"array",make:i=>{
 const a=50+i*10,b=a+10+5*(i%5),c=a-5;
 return model("A shop records sales units: Monday "+a+", Tuesday "+b+", Wednesday "+c+". By how many units did sales increase from Monday to Tuesday?",b-a,"Compare only the two specified days.","Tuesday minus Monday gives the absolute increase.",[cell("Mon",a),cell("Tue",b),cell("Wed",c)],[cell("Increase",b-a)],sum([b,-a]),[b-c,a-c,b-a+1]);
 }},
 {key:"arithmetic-series-next",skill:"reasoning.series",lesson:"reasoning.number_series.01",layout:"timeline",make:i=>{
 const start=3+i,d=2+i%6,a=Array.from({length:4},(_,j)=>start+j*d),answer=start+4*d;
 return model("The sequence ["+fmt(a)+"] has a constant difference. What is the next term?",answer,"Subtract adjacent terms.","Add the same difference "+d+" to the last term.",[cell("Sequence",fmt(a))],[cell("Difference",d),cell("Next",answer)],a.at(-1)+(a[1]-a[0]),[answer+d,answer-1,a.at(-1)]);
 }},
 {key:"direction-net-east",skill:"reasoning.direction_sense",lesson:"reasoning.direction_sense.01",layout:"relation",make:i=>{
 const east=8+i,north=2+i%5,west=3+i%4,answer=east-west;
 return model("A person walks "+east+" m east, "+north+" m north, then "+west+" m west. How far east of the starting point are they?",answer,"Track east-west displacement separately from north-south.","Subtract westward movement from eastward movement.",[cell("East",east),cell("North",north),cell("West",west)],[cell("East displacement",answer)],sum([east,0,-west]),[east+west,east,answer+1]);
 }},
 {key:"letter-shift",skill:"reasoning.coding_decoding",lesson:"reasoning.coding_decoding.01",layout:"flow",make:i=>{
 const s=String.fromCharCode(65+i)+String.fromCharCode(66+i),shift=1+i%3,answer=[...s].map(x=>String.fromCharCode(x.charCodeAt(0)+shift)).join("");
 const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ",check=[...s].map(x=>alphabet[alphabet.indexOf(x)+shift]).join("");
 return model("A code replaces each letter with the letter "+shift+" positions later in the alphabet. How is "+s+" encoded?",answer,"Shift each letter independently.","Apply the same forward shift to both letters.",[cell("Original",s),cell("Shift",shift)],[cell("Encoded",answer)],check,[s,[...answer].reverse().join(""),answer[0]+s[1]]);
 }},
 {key:"linear-seat-order",skill:"reasoning.seating_arrangements",layout:"timeline",make:i=>{
 const names=["Asha","Bina","Chitra","Diya","Esha","Farah","Gita","Hema","Ira","Jaya","Kavya","Lata","Maya","Nila","Ovi","Priya","Riya","Sara","Tara","Uma"],a=names[i],b="Meera",c="Neha",seq=[a,b,c];
 return model("Three people sit in a row facing north. "+a+" is immediately left of Meera, and Neha is immediately right of Meera. Who sits in the middle?","Meera","Join the two immediate-neighbor constraints.","The only order from left to right is "+seq.join(", ")+".",[cell("Left relation",a+" < Meera"),cell("Right relation","Meera < Neha")],[cell("Order",seq.join(", "))],seq[1],[a,c,"Cannot determine"]);
 }},
 {key:"subject-verb-singular",skill:"verbal.sentence_correction",lesson:"verbal.sentence_correction.01",layout:"passage",make:i=>{
 const nouns=["box","bag","basket","bundle","set","pack","carton","packet","collection","stack","pile","case","tray","container","jar","bottle","crate","shelf","drawer","folder"],n=nouns[i],s="The "+n+" of supplies";
 return model("Choose the standard present-tense sentence: "+s+" ___ ready.",s+" is ready.","Identify the head noun before the of-phrase.","The singular head noun "+n+" agrees with is.",[cell("Subject",s),cell("Head noun",n)],[cell("Verb","is")],s+" is ready.",[s+" are ready.",s+" am ready.",s+" be ready."]);
 }},
 {key:"plural-agreement",skill:"verbal.grammar",layout:"passage",make:i=>{
 const nouns=["students","workers","teachers","players","artists","drivers","readers","writers","pilots","doctors","nurses","farmers","singers","dancers","runners","engineers","designers","visitors","members","editors"],n=nouns[i],s="The "+n+" in the hall";
 return model("Select the standard simple-present form: "+s+" ___ quietly.",s+" work quietly.","The main subject is plural.","Use the base verb with a plural subject.",[cell("Subject",n),cell("Verb","work")],[cell("Correct","work")],s+" work quietly.",[s+" works quietly.",s+" working quietly.",s+" has worked quietly. (not simple present)"]);
 }},
 {key:"passage-explicit-fact",skill:"verbal.reading_comprehension",layout:"passage",make:i=>{
 const names=["Asha","Bina","Chitra","Diya","Esha","Farah","Gita","Hema","Ira","Jaya","Kavya","Lata","Maya","Nila","Ovi","Priya","Riya","Sara","Tara","Uma"],n=names[i],items=["notebooks","pens","folders","maps"][i%4],count=i+3,answer=n+" collected "+count+" "+items+".";
 return model("Read: "+n+" collected "+count+" "+items+" on Monday. The passage does not mention their price or Tuesday. Which claim is explicitly supported?",answer,"Do not infer facts outside the passage.","The count and item are stated directly.",[cell("Person",n),cell("Item",items),cell("Count",count)],[cell("Supported fact",answer)],answer,[n+" bought them for free.",n+" collected more on Tuesday.",n+" sold every item."]);
 }},
 {key:"chronological-connectors",skill:"verbal.para_jumbles",layout:"timeline",make:i=>{
 const nouns=["report","letter","essay","proposal","notice","article","memo","summary","review","story","draft","outline","email","application","script","plan","description","statement","document","message"],n=nouns[i];
 return model("Order these sentences using their explicit time markers: A. Finally, she submitted the "+n+". B. First, she wrote the "+n+". C. Next, she revised the "+n+".","B, C, A","Follow first, next, finally.","Writing precedes revision, which precedes submission.",[cell("A","Finally"),cell("B","First"),cell("C","Next")],[cell("Order","B, C, A")],["B","C","A"].join(", "),["A, B, C","C, A, B","B, A, C"]);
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
    ...(f.lesson?{proposed_lesson_id:f.lesson}:{}),provenance:"Original deterministic parametric intake; no employer attribution",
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
