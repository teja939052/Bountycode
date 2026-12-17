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

 ,{key:"sql-filter-count",skill:"sql.where_filtering",layout:"array",make:i=>{
 const a=[i,i+3,i+6,i+9,i+12],t=i+2+i%10,answer=a.filter(x=>x>=t).length;let check=0;for(const x of a)if(x>=t)check++;
 return model("Table T contains x values "+fmt(a)+". How many rows does SELECT x FROM T WHERE x >= "+t+" return?",answer,"Apply the predicate to each row.","WHERE retains the rows satisfying the condition.",[cell("Rows",fmt(a)),cell("Threshold",t)],[cell("Rows retained",answer)],check,[answer+1,answer-1,5]);
 }},
 {key:"sql-left-join-count",skill:"sql.left_join",layout:"relation",make:i=>{
 const m=i+2,n=1+i%3,left=[1,2,3],right=[...Array(m).fill(1),...Array(n).fill(2),4],answer=m+n+1;let check=0;for(const l of left)check+=Math.max(1,right.filter(v=>v===l).length);
 return model("L has keys 1,2,3 once each. R has "+m+" rows with key 1, "+n+" with key 2, and one with key 4. How many rows does L LEFT JOIN R ON L.k=R.k return, without DISTINCT?",answer,"Include one null-extended row for unmatched left key 3.","Matched pairs contribute "+(m+n)+" rows; unmatched key 3 contributes one.",[cell("Left keys","1,2,3"),cell("Right matches",m+", "+n+", 0")],[cell("Result rows",answer)],check,[m+n,m+n+2,3]);
 }},
 {key:"sql-null-count",skill:"sql.group_by_aggregation",layout:"array",make:i=>{
 const values=[i+1,null,i+3,...Array(i%4+1).fill(null),i+9],answer=values.filter(x=>x!==null).length;let check=0;for(const v of values)if(v!==null)check++;
 return model("Column x contains "+values.map(v=>v===null?"NULL":v).join(", ")+". What does SELECT COUNT(x) FROM T return?",answer,"COUNT(x) skips NULL.","COUNT(*) counts all rows; COUNT(x) counts non-NULL expressions.",[cell("Rows",values.map(v=>v===null?"NULL":v).join(", "))],[cell("COUNT(x)",answer)],check,[values.length,values.length-answer,answer+1]);
 }},
 {key:"sql-cross-product",skill:"sql.cross_join",layout:"relation",make:i=>{
 const a=i+2,b=2+i%6,answer=a*b;let check=0;for(let x=0;x<a;x++)for(let y=0;y<b;y++)check++;
 return model("Table A contains "+a+" rows and B contains "+b+" rows. With no WHERE or DISTINCT, how many rows does A CROSS JOIN B produce?",answer,"Pair every A row with every B row.","The Cartesian product has a × b rows.",[cell("A rows",a),cell("B rows",b)],[cell("Pairs",answer)],check,[a+b,answer+1,Math.max(a,b)]);
 }},
 {key:"sql-unique-key-insert",skill:"sql.constraints",lesson:"sql.constraints.01",layout:"relation",make:i=>{
 const start=100+i*5,keys=[start,start+1,start+2],newKey=start+i%4,exists=keys.includes(newKey),answer=exists?"Rejected":"Accepted";
 return model("A table with primary key id contains "+fmt(keys)+". Insert id="+newKey+" with all other fields valid and no conflict-handling clause. Does it pass the primary-key constraint?",answer,"A primary key must be unique and non-NULL.","An existing key conflicts; a new non-NULL key does not.",[cell("Existing keys",fmt(keys)),cell("New key",newKey)],[cell("Result",answer)],new Set([...keys,newKey]).size===4?"Accepted":"Rejected",[exists?"Accepted":"Rejected","Accepted only if id is NULL"]);
 }},
 {key:"transaction-rollback",skill:"sql.acid_transactions",lesson:"sql.acid.01",layout:"timeline",make:i=>{
 const start=100+i*17,delta=i+20,state={committed:start,pending:start+delta};state.pending=state.committed;
 return model("A committed account balance is "+start+". In a transaction add "+delta+", then ROLLBACK before any commit. No concurrent updates. What is the committed balance?",start,"Rollback discards uncommitted changes.","The original committed value remains.",[cell("Committed",start),cell("Uncommitted",start+delta)],[cell("After rollback",start)],state.pending,[start+delta,start-delta,0]);
 }},
 {key:"dbms-foreign-reference",skill:"sql.constraints",lesson:"sql.constraints.01",layout:"relation",make:i=>{
 const start=20+i*4,parents=[start,start+1],id=start+i%3,answer=parents.includes(id)?"Allowed":"Rejected";
 return model("Parent IDs are "+fmt(parents)+". A child references parent ID "+id+" through an enforced non-null foreign key. Other fields valid. Is insertion allowed?",answer,"Check whether the parent exists.","A non-null foreign key must reference an existing valid key.",[cell("Parent keys",fmt(parents)),cell("Child reference",id)],[cell("Result",answer)],parents.some(k=>k===id)?"Allowed":"Rejected",[answer==="Allowed"?"Rejected":"Allowed","Always creates a parent automatically"]);
 }},
 {key:"fcfs-waiting",skill:"os.cpu_scheduling_algorithms",lesson:"os.cpu_scheduling_fcfs.01",layout:"timeline",make:i=>{
 const a=2+i,b=1+i%5,c=3+i%4,answer=a+b;let time=0;const waits=[];for(const burst of [a,b,c]){waits.push(time);time+=burst;}
 return model("Processes A,B,C arrive at time zero in that order, bursts "+fmt([a,b,c])+" units. FCFS, no overhead. What is C's waiting time?",answer,"Add the bursts before C.","C waits for A and B, not its own burst.",[cell("Queue","A,B,C"),cell("Bursts",fmt([a,b,c]))],[cell("C waiting",answer)],waits[2],[time,c,answer+1]);
 }},
 {key:"page-number",skill:"os.virtual_memory_paging",lesson:"os.virtual_memory_paging.01",layout:"array",make:i=>{
 const size=2**(8+i%5),page=i+2,offset=17+i,address=size*page+offset;let count=0,v=address;while(v>=size){v-=size;count++;}
 return model("Byte-addressed virtual memory uses "+size+"-byte pages. What is the zero-based virtual page number of address "+address+"?",page,"Divide by page size and discard the remainder.","The quotient selects the page; the remainder selects the byte.",[cell("Address",address),cell("Page size",size)],[cell("Page",page),cell("Offset",offset)],count,[offset,page+1,address]);
 }},
 {key:"fifo-page-faults",skill:"os.memory_management",layout:"timeline",make:i=>{
 const a=i+1,b=i+2,c=i+3,d=i+4,seq=[a,b,a,c,b,d],q=[];let faults=0;for(const x of seq)if(!q.includes(x)){faults++;if(q.length===2)q.shift();q.push(x);}
 return model("Two initially empty frames use FIFO page replacement (hits do not reorder frames). Reference sequence "+fmt(seq)+". How many page faults?",4,"On a miss evict the oldest loaded page if full.","The first two references miss; the repeated first page hits. C misses, the second page hits, and D misses.",[cell("References",fmt(seq)),cell("Frames",2)],[cell("Faults",faults)],faults,[3,5,6]);
 }},
 {key:"mutex-serialized-increment",skill:"os.semaphores_mutex",layout:"timeline",make:i=>{
 const start=i*3,n=2+i%6,k=i+1,answer=start+n*k;let value=start;for(let j=0;j<n;j++)value+=k;
 return model("A counter starts at "+start+". "+n+" threads each add "+k+" once while holding the same mutex for the full read-modify-write. All finish. Final counter?",answer,"The mutex serializes each full update.","Every increment takes effect once.",[cell("Initial",start),cell("Threads",n),cell("Increment",k)],[cell("Final",answer)],value,[start+k,answer+1,answer-k]);
 }},
 {key:"cidr-network-count",skill:"networking.subnetting",lesson:"networking.subnetting.01",layout:"array",make:i=>{
 const prefix=25+i%5,answer=2**(prefix-24),size=2**(32-prefix);
 return model("Split 10.0."+i+".0/24 into equal /"+prefix+" IPv4 subnets with no unused address blocks. How many subnets?",answer,"Count additional prefix bits.","Each extra prefix bit doubles the subnet count.",[cell("Original prefix",24),cell("New prefix",prefix)],[cell("Subnets",answer)],256/size,[size,answer+1,answer/2]);
 }},
 {key:"http-class",skill:"networking.http_https",lesson:"networking.http_https.01",layout:"flow",make:i=>{
 const codes=[200,201,202,204,206,301,302,303,304,307,308,400,401,403,404,405,408,429,500,503],code=codes[i],names={2:"Success",3:"Redirection",4:"Client error",5:"Server error"},answer=names[Math.floor(code/100)];
 return model("Which standard HTTP response status class contains code "+code+"?",answer,"Inspect the hundreds digit.","The first digit determines the class.",[cell("HTTP code",code)],[cell("Class",answer)],names[Number(String(code)[0])],Object.values(names).filter(x=>x!==answer));
 }},
 {key:"route-longest-prefix",skill:"networking.routing",lesson:"networking.routing.01",layout:"relation",make:i=>{
 const octet=i+1,host=130+i,dest="10.0."+octet+"."+host,choices=["10.0.0.0/16","10.0."+octet+".0/24","10.0."+octet+".128/25","0.0.0.0/0"],answer=choices[2];
 return model("Destination "+dest+". Matching routing entries: "+choices.join(", ")+". Which wins longest-prefix match?",answer,"Choose the matching entry with the most prefix bits.","The /25 route is more specific than /24, /16 and default.",[cell("Destination",dest),cell("Matches",choices.join(", "))],[cell("Selected",answer)],choices.slice().sort((a,b)=>Number(b.split("/")[1])-Number(a.split("/")[1]))[0],choices.filter(x=>x!==answer));
 }},
 {key:"cache-hit-percent",skill:"architecture.cache_memory",layout:"relation",make:i=>{
 const total=100*(i+1),rate=50+i,hits=total*rate/100;return model("A cache handles "+total+" requests and records "+hits+" hits. Hit rate as a percentage?",rate,"Divide hits by all requests.","Multiply the fraction by 100.",[cell("Requests",total),cell("Hits",hits)],[cell("Hit rate %",rate)],hits/(total/100),[100-rate,rate+1,rate-1]);
 }},
 {key:"register-width",skill:"architecture.registers",layout:"array",make:i=>{
 const bits=4+i,answer=2**bits-1;let check=0;for(let j=0;j<bits;j++)check+=2**j;
 return model("Maximum unsigned integer representable in a "+bits+"-bit register?",answer,"Set every bit to 1.","Sum powers of two from 0 through bits-1.",[cell("Bits",bits)],[cell("Max unsigned",answer)],check,[answer+1,2**(bits-1)-1,bits]);
 }},
 {key:"ideal-pipeline-cycles",skill:"architecture.pipelining",layout:"timeline",make:i=>{
 const stages=3+i%4,n=i+2,answer=stages+n-1;const finish=Array.from({length:n},(_,j)=>j+stages);
 return model("An ideal "+stages+"-stage pipeline completes one stage per cycle, accepts one instruction per cycle, and has no stalls. Cycles from empty until "+n+" instructions complete?",answer,"Fill the pipeline, then finish one per cycle.","The first completes after stages cycles; the rest each add a cycle.",[cell("Stages",stages),cell("Instructions",n)],[cell("Cycles",answer)],finish.at(-1),[stages*n,n,answer+1]);
 }},
 {key:"unit-boundary-min",skill:"software_engineering.testing_unit",lesson:"software_engineering.testing_unit.01",layout:"flow",make:i=>{
 const min=i+5,max=min+10,answer=min-1;
 return model("A validator accepts integer x only when "+min+" <= x <= "+max+". Which nearest invalid integer lies below the lower boundary?",answer,"Move one integer below the inclusive minimum.","The lower boundary itself is valid.",[cell("Valid min",min),cell("Valid max",max)],[cell("Nearest invalid below",answer)],Array.from({length:4},(_,j)=>min-1-j).find(x=>x<min),[min,min+1,max+1]);
 }},
 {key:"pipeline-total-duration",skill:"software_engineering.ci_cd_pipelines",lesson:"software_engineering.ci_cd.01",layout:"timeline",make:i=>{
 const build=i+3,test=i%6+2,deploy=1+i%4,answer=build+test+deploy;
 return model("CI/CD stages build ("+build+" min), tests ("+test+" min), deploy ("+deploy+" min) run strictly sequentially without waiting. Total duration?",answer,"Sequential stages add rather than overlap.","Sum the three stage times.",[cell("Build",build),cell("Tests",test),cell("Deploy",deploy)],[cell("Total",answer)],sum([build,test,deploy]),[Math.max(build,test,deploy),build+test,answer+1]);
 }},
 {key:"replica-request-capacity",skill:"software_engineering.scalability_patterns",layout:"relation",make:i=>{
 const replicas=2+i%5,capacity=50+i*10,answer=replicas*capacity;return model("Under ideal load balancing, "+replicas+" identical stateless replicas each sustainably handle "+capacity+" requests/s, no shared bottleneck. Combined capacity?",answer,"Add the per-replica capacities.","Ideal horizontal scaling gives replicas × capacity.",[cell("Replicas",replicas),cell("Each requests/s",capacity)],[cell("Total requests/s",answer)],sum(Array(replicas).fill(capacity)),[capacity,capacity+replicas,answer+1]);
 }}

 ,{key:"lower-bound-first",skill:"dsa.binary_search",difficulty:"medium",layout:"array",make:i=>{
 const x=i*3+5,a=[x-3,x-1,x,x,x+2,x+4],target=x+(i%3-1),answer=a.findIndex(v=>v>=target);
 let lo=0,hi=a.length;while(lo<hi){const m=Math.floor((lo+hi)/2);if(a[m]<target)lo=m+1;else hi=m;}
 return model("Sorted array ["+fmt(a)+"], target "+target+". What zero-based index is the first element >= target?",answer,"Keep the first possible qualifying position.","Lower bound returns the first qualifying index, not necessarily an exact match.",[cell("Array",fmt(a)),cell("Target",target)],[cell("Lower bound",answer)],lo,[answer+1,answer+2,Math.max(0,answer-1)]);
 }},
 {key:"bubble-inversion-swaps",skill:"dsa.sorting",lesson:"dsa.sorting.bubble.01",difficulty:"medium",layout:"array",make:i=>{
 const a=[i+4,i+1+i%4,i+3-i%3,i+2,i+1+i%2],b=[...a];let answer=0,check=0;for(let j=0;j<a.length;j++)for(let k=j+1;k<a.length;k++)if(a[j]>a[k])answer++;
 for(let end=b.length-1;end>0;end--)for(let j=0;j<end;j++)if(b[j]>b[j+1]){[b[j],b[j+1]]=[b[j+1],b[j]];check++;}
 return model("Bubble sort sorts ["+fmt(a)+"] ascending using only swaps of strictly inverted adjacent pairs. How many swaps?",answer,"Count pairs with left value greater than right.","Each adjacent inverted swap removes exactly one inversion.",[cell("Input",fmt(a))],[cell("Sorted",fmt(b)),cell("Swaps",answer)],check,[Math.max(0,answer-1),answer+1,10,answer+2]);
 }},
 {key:"dfs-branch-order",skill:"dsa.dfs",lesson:"dsa.graph.dfs.01",difficulty:"medium",layout:"relation",make:i=>{
 const n=10+i,a=n,b=n+1,c=n+2,d=n+3,e=n+4,edges=[[a,b],[a,c],[b,d],[d,e],[c,e]],seen=[],visit=v=>{seen.push(v);for(const w of [a,b,c,d,e])if(!seen.includes(w)&&edges.some(([x,y])=>x===v&&y===w||y===v&&x===w))visit(w);};visit(a);
 const answer=fmt([a,b,d,e,c]);
 return model("Undirected edges "+edges.map(x=>x.join("-")).join(", ")+". Recursive DFS starts at "+a+", marks on entry, examines neighbors in numeric ascending order. Visit order?",answer,"Finish a branch before returning to its caller.","The route through the first neighbor reaches all five vertices.",[cell("Start",a),cell("Edges",edges.map(x=>x.join("-")).join(", "))],[cell("Visit order",answer)],fmt(seen),[fmt([a,b,c,d,e]),fmt([a,c,e,d,b]),fmt([a,b,d,c,e])]);
 }},
 {key:"queen-diagonal-conflict",skill:"dsa.backtracking",lesson:"dsa.backtracking.01",difficulty:"easy",layout:"relation",make:i=>{
 const row=i%4,col=2+i,delta=1+i%3,otherRow=row+delta,otherCol=col+delta+i%2;
 const answer=i%2?"No conflict":"Diagonal conflict",check=Math.abs(otherRow-row)===Math.abs(otherCol-col)?"Diagonal conflict":"No conflict";
 return model("On a sufficiently large chessboard, queens occupy ("+row+","+col+") and ("+otherRow+","+otherCol+"). They use distinct rows and columns. What conflict exists?",answer,"Compare the absolute row and column differences.","A diagonal conflict occurs exactly when the absolute differences are equal; these are "+delta+" and "+(delta+i%2)+".",[cell("Queen A",row+","+col),cell("Queen B",otherRow+","+otherCol)],[cell("Row difference",delta),cell("Column difference",delta+i%2)],check,["Same row","Same column",i%2?"Diagonal conflict":"No conflict"]);
 }},
 {key:"heap-second-minimum",skill:"dsa.heap",difficulty:"medium",layout:"array",make:i=>{
 const a=[i+8,i+3,i+6,i+3+i%3,i+10],b=a.slice().sort((x,y)=>x-y);let min=Infinity,second=Infinity;for(const v of a){if(v<min){second=min;min=v;}else if(v<second)second=v;}
 return model("A min-priority queue receives ["+fmt(a)+"], preserving duplicates. Remove its minimum twice. What is the second removed value?",b[1],"The minimum is removed, not all equal values.","The next smallest item is removed; if the minimum was duplicated, the next value may be equal.",[cell("Inserted",fmt(a))],[cell("First removal",b[0]),cell("Second removal",b[1])],second,[b[0],b[2],b[3],b[4],b[4]+1]);
 }},
 {key:"linked-list-reverse-prefix",skill:"dsa.linked_list",difficulty:"medium",layout:"relation",make:i=>{
 const a=[i+1,i+4,i+7,i+10],k=2+i%2,answer=fmt([...a.slice(0,k).reverse(),...a.slice(k)]),b=[];for(let j=k-1;j>=0;j--)b.push(a[j]);for(let j=k;j<a.length;j++)b.push(a[j]);
 return model("Singly linked list "+a.join(" → ")+". Reverse only the first "+k+" nodes, reconnect the suffix. What is the resulting order?",answer,"Reverse the prefix and join its original head to the suffix.","The suffix order is unchanged.",[cell("List",fmt(a)),cell("Prefix length",k)],[cell("New list",answer)],fmt(b),[fmt(a),fmt(a.slice().reverse()),fmt([a[k],...a.slice(0,k),...a.slice(k+1)])]);
 }},
 {key:"python-alias-append",skill:"python.object_references",language:"python",difficulty:"medium",layout:"relation",make:i=>{
 const x=i+2,y=i+7,z=i+12,a=[x],b=a,c=a.slice();b.push(y);c.push(z);
 const answer=fmt(a)+" | "+fmt(c);
 return model("Python: a=["+x+"]; b=a; c=a.copy(); b.append("+y+"); c.append("+z+"). What are a and c, respectively (values separated by |)?",answer,"b aliases a; c is a separate shallow copy of integers.","Appending to b modifies a, while appending to c modifies only c.",[cell("a initially",x),cell("b","aliases a"),cell("c","copy")],[cell("a",fmt(a)),cell("c",fmt(c))],fmt([x,y])+" | "+fmt([x,z]),[fmt([x])+" | "+fmt([x,z]),fmt([x,y,z])+" | "+fmt([x,y,z]),fmt([x,z])+" | "+fmt([x,y])]);
 }},
 {key:"c-bit-clear",skill:"c.bitwise_operations_c",language:"c",difficulty:"medium",layout:"array",make:i=>{
 const bit=i%5,x=(i+2)*32+(1<<bit)+7-(7&(1<<bit)),mask=1<<bit,answer=x&~mask,check=x-((Math.floor(x/mask)%2)*mask);
 return model("In C, unsigned int x = "+x+"; x = x & ~(1u << "+bit+"); What is x in decimal?",answer,"AND with a mask whose selected bit is zero.","Clearing a set bit subtracts its place value; other bits remain.",[cell("x",x),cell("Bit index",bit)],[cell("Bit mask",mask),cell("Result",answer)],check,[x,x+mask,answer+1]);
 }},
 {key:"cpp-reference-copy",skill:"coding.memory_model",language:"cpp",difficulty:"medium",layout:"relation",make:i=>{
 const x=i+3,y=i+11,z=i+30,answer=y+z;
 return model("C++: int a="+x+"; int b=a; int& r=a; r="+y+"; b="+z+"; What is a+b?",answer,"r refers to a; b holds a separate copied value.","Assignment through r changes a, not b.",[cell("a",x),cell("b",x),cell("r","ref a")],[cell("a",y),cell("b",z)],sum([y,z]),[x+z,x+y,y+y]);
 }},
 {key:"java-overload-widening",skill:"java.method_overloading",language:"java",difficulty:"easy",layout:"flow",make:i=>{
 const n=i+2,a=n+10,b=n+20,c=n+30;
 return model("Java overloads: static int f(int x){return "+a+";} static int f(long x){return "+b+";} static int f(double x){return "+c+";} What does f("+n+"L) return?",b,"The L suffix makes the literal long.","The exact long overload is applicable without conversion.",[cell("Argument",n+"L"),cell("Type","long")],[cell("Selected","f(long)"),cell("Result",b)],({long:b}).long,[a,c,n]);
 }},
 {key:"pseudo-triangular-iterations",skill:"pseudocode.nested_iteration",difficulty:"medium",layout:"timeline",make:i=>{
 const n=i+3,answer=n*(n+1)/2;let check=0;for(let j=1;j<=n;j++)for(let k=1;k<=j;k++)check++;
 return model("Pseudocode: FOR j=1 TO "+n+" inclusive: FOR k=1 TO j inclusive: count=count+1. Initially count=0. Final count?",answer,"The inner loop length depends on j.","Sum 1 through "+n+".",[cell("Outer iterations",n)],[cell("Total increments",answer)],check,[n*n,n*(n-1)/2,n]);
 }},
 {key:"sql-having-threshold",skill:"sql.having_filter",difficulty:"medium",layout:"relation",make:i=>{
 const a=i+2,b=i+4,c=i+6,t=a+2*(i%3),counts=[a,b,c],answer=counts.filter(x=>x>=t).length;let check=0;for(const v of counts)if(v>=t)check++;
 return model("SQL table has team A with "+a+" rows, B with "+b+", C with "+c+". SELECT team FROM T GROUP BY team HAVING COUNT(*) >= "+t+"; How many groups are returned?",answer,"HAVING filters grouped results, not input rows.","Retain groups with count at least "+t+"; the qualifying group count is "+answer+".",[cell("Group sizes",fmt(counts)),cell("Threshold",t)],[cell("Groups returned",answer)],check,[0,1,2,3].filter(x=>x!==answer));
 }},
 {key:"sql-null-three-valued",skill:"sql.where_filtering",difficulty:"medium",layout:"relation",make:i=>{
 const x=i+3,a=[x,x+1,null,i%2?null:x+2,i%3?x:x+3];const answer=a.filter(v=>v!==null&&v!==x).length;
 let check=0;for(const v of a){const result=v===null?"UNKNOWN":v!==x;if(result===true)check++;}
 return model("SQL column k contains ["+a.map(v=>v===null?"NULL":v).join(", ")+"]. SELECT k FROM T WHERE k <> "+x+"; How many rows qualify?",answer,"A comparison with NULL yields UNKNOWN, which WHERE rejects.","Only non-NULL values unequal to the target qualify.",[cell("Values",a.map(v=>v===null?"NULL":v).join(", ")),cell("Target",x)],[cell("Qualifying rows",answer)],check,[0,1,2,3,4,5].filter(v=>v!==answer));
 }},
 {key:"normalization-update-count",skill:"sql.normalization",lesson:"sql.normalization.01",difficulty:"easy",layout:"relation",make:i=>{
 const n=i+2,k=1+i%3,answer=k;
 return model("There are "+n+" orders for each of "+k+" distinct customers, each repeating the customer name. Decompose into Orders(order_id, customer_id) and Customers(customer_id PRIMARY KEY, name). All "+k+" customers change names. How many customer rows must be updated?",answer,"The name belongs in the Customers table.","Each distinct customer key identifies one row; update one row per changed customer.",[cell("Orders per customer",n),cell("Customers",k)],[cell("Rows updated",answer)],new Set(Array.from({length:k*n},(_,j)=>Math.floor(j/n))).size,[0,n*k,k+1]);
 }},
 {key:"index-comparison-count",skill:"sql.indexes",lesson:"sql.indexes.01",difficulty:"medium",layout:"array",make:i=>{
 const n=7+8*(i%4),offset=i*10,a=Array.from({length:n},(_,j)=>offset+j*2),target=a[n-1];let lo=0,hi=n-1,answer=0;while(lo<=hi){const m=Math.floor((lo+hi)/2);answer++;if(a[m]===target)break;lo=m+1;}
 let len=n,check=0;while(len>0){check++;len=Math.floor(len/2);}
 return model("As a sorted-array index analogy (not an actual SQL query plan), "+n+" keys begin at "+offset+" and increase by 2. Binary search uses floor midpoint on inclusive bounds. How many comparisons to find last key "+target+"?",answer,"The last key always lies in the upper remaining interval.","Each comparison discards the lower interval until the final key.",[cell("Keys",n),cell("Target",target)],[cell("Comparisons",answer)],check,[n,answer+1,answer-1]);
 }},
 {key:"weighted-group-mean",skill:"aptitude.averages",lesson:"aptitude.averages.01",difficulty:"medium",layout:"relation",make:i=>{
 const a=2+i%5,b=a*2,x=10+i,y=x+6,answer=(a*x+b*y)/(a+b);
 return model("Group A has "+a+" students with mean "+x+"; group B has "+b+" students with mean "+y+". What is the combined mean?",answer,"Multiply each mean by its group size.","Recover totals before dividing by the combined count.",[cell("A",a+" × "+x),cell("B",b+" × "+y)],[cell("Combined mean",answer)],sum([...Array(a).fill(x),...Array(b).fill(y)])/(a+b),[(x+y)/2,x,y]);
 }},
 {key:"reasoning-contrapositive",skill:"reasoning.deductive_elimination",difficulty:"easy",layout:"flow",make:i=>{
 const labels=["Aster","Birch","Cedar","Dahlia","Elm","Fern","Grove","Hazel","Iris","Juniper","Kite","Lime","Maple","Nettle","Olive","Pine","Quartz","Reed","Sage","Thyme"],n=labels[i],answer=n+" did not qualify.";
 return model("Rule: Every qualifying applicant receives a badge. "+n+" did not receive a badge. Assume the rule has no exceptions. Which conclusion follows?",answer,"If P implies Q, not Q implies not P.","The contrapositive is logically valid.",[cell("Rule","Qualify → badge"),cell("Observed","No badge")],[cell("Conclusion","Did not qualify")],answer,[n+" qualified.",n+" received a badge.","No conclusion can follow."]);
 }},
 {key:"verbal-qualified-inference",skill:"verbal.verbal_reasoning",difficulty:"easy",layout:"passage",make:i=>{
 const n=i+20,a=5+i%5,answer=a+" participants completed the optional survey.";
 return model("Passage: "+n+" participants attended a workshop. Of those, exactly "+a+" completed an optional survey. No opinions or reasons are reported. Which statement is supported?",answer,"Distinguish a stated count from an unsupported explanation.","The passage reports attendance and survey completion only.",[cell("Attendees",n),cell("Survey completions",a)],[cell("Supported fact",answer)],answer,["Every participant completed the survey.","All attendees enjoyed the workshop.","Nonrespondents disliked the workshop."]);
 }},
 {key:"sjf-nonpreemptive-wait",skill:"os.cpu_scheduling_algorithms",difficulty:"medium",layout:"timeline",make:i=>{
 const a=i+8,b=2+i%3,c=5+i%2,bursts=[a,b,c],answer=b+c;
 const order=[0,1,2].sort((x,y)=>bursts[x]-bursts[y]);let t=0,check=0;for(const j of order){if(j===0)check=t;t+=bursts[j];}
 return model("Nonpreemptive shortest-job-first: A,B,C all arrive at time zero, bursts "+fmt(bursts)+"; no context-switch cost. What is A's waiting time?",answer,"Order the jobs by burst length.","A is longest and waits for B and C.",[cell("Bursts A,B,C",fmt(bursts))],[cell("Order","B,C,A"),cell("A wait",answer)],check,[0,a,a+b+c]);
 }},
 {key:"direct-mapped-cache-index",skill:"architecture.cache_memory",difficulty:"easy",layout:"array",make:i=>{
 const lines=4*2**(i%3),block=i*3+lines+1,answer=block%lines;let check=block;while(check>=lines)check-=lines;
 return model("A direct-mapped cache has "+lines+" lines, indexed from 0. Memory block number "+block+" maps to which cache line?",answer,"Take the block number modulo the number of lines.","The remainder gives the cache index.",[cell("Block",block),cell("Lines",lines)],[cell("Cache index",answer)],check,[answer+lines,Math.floor(block/lines),lines]);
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
    ...(f.language?{language:f.language}:{}),difficulty:f.difficulty??"easy",question:m.prompt,title:f.key.replaceAll("-"," "),options,correct_index,correct_answer:m.answer,
    explanation:m.explanation,hints:[m.hint],assessment_only:false,review_state:"unverified",trust_status:"UNVERIFIED",serving_status:"UNPUBLISHED",
    skill_id:f.skill,estimated_minutes:f.difficulty==="medium"?5:3,companies:[],family:"parametric:"+f.key,
    ...(f.lesson?{proposed_lesson_id:f.lesson}:{}),provenance:"Original deterministic parametric intake; no employer attribution",
    candidate_binding:{skill_id:f.skill,version:"golden-parametric-v1",estimated_minutes:f.difficulty==="medium"?5:3},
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
