// Remaining deterministic families. Only exact authored prompt shapes may be parsed.
export const REMAINING_FAMILIES=Object.freeze(["integer-copy","pointer-write","vector-size","java-method","cache-miss-count","struct-member","cpp-map-replace","python-list-update","java-interface-dispatch","pseudocode-rebinding","ct-work-decomposition","opposite-direction","gcd-shared-factor","mixture-concentration","table-change","passage-explicit-fact","cache-hit-percent","register-width","ideal-pipeline-cycles","python-alias-append","c-bit-clear","cpp-reference-copy","java-overload-widening","reasoning-contrapositive","verbal-qualified-inference","direct-mapped-cache-index","pseudo-precedence-mod","pseudo-recursion-odd-sum","pseudo-value-parameter","pseudo-inclusive-boundary-fix","quant-pipe-net-rate","quant-train-crossing","quant-average-speed-equal-distance","quant-combination-pairs","quant-age-ratio-future","quant-divisibility-count"]);
export function modelRemaining(family,{q,data,n,a,push,cost}){
 let answer,edge;
 const extract=re=>{const m=q.question.match(re);if(!m)throw Error("Unexpected authored prompt: "+q.id);return m.slice(1);};
 const num=re=>Number(extract(re)[0]);
 switch(family){
 case "integer-copy":{
 const old=n("a before"),next=n("new a");push("Copy the primitive value into a separate variable.",{a:old,b:old});push("Assign a new value to a; b is unchanged.",{a:next,b:old});answer=old;edge="Primitive value copies are not aliases.";break;}
 case "pointer-write":{
 const old=n("x"),v=num(/\*p = (\d+); What is x now\?$/);push("p stores the address of x.",{x:old,p:"&x"});push("Dereference p and write to the pointed-to object.",{x:v,p:"&x"});answer=v;edge="Dereferencing an invalid pointer is not a valid write.";break;}
 case "vector-size":{
 let size=n("Initial size");for(let i=0;i<n("Appends");i++){size++;push("push_back appends one element.",{append:i+1,size});}answer=size;edge="Capacity may exceed size; size counts elements.";break;}
 case "java-method":{
 const v=n("Argument"),m=n("Multiplier"),c=n("Constant");push("Bind the argument to the method parameter.",{parameter:v});push("Multiply before adding.",{product:v*m,constant:c});answer=v*m+c;push("Return the computed value to the caller.",{returned:answer});edge="A return value need not be printed.";break;}
 case "cache-miss-count":case "cache-hit-percent":{
 const r=n("Requests"),h=n("Hits");push("Partition requests into hits and misses.",{requests:r,hits:h,misses:r-h});answer=family==="cache-miss-count"?r-h:h*100/r;push("Use the requested count or percentage.",{result:answer});edge="Hit rate requires a nonzero request count.";break;}
 case "struct-member":{
 const y=n("year"),v=num(/s\.marks=(\d+); What is s\.year\?$/);push("Initialize two separate fields.",{marks:n("marks"),year:y});push("Assign only the marks member.",{marks:v,year:y});answer=y;edge="Changing one ordinary struct member does not overwrite another.";break;}
 case "cpp-map-replace":{
 const size=n("Initial size"),k=n("Key to update");push("Check if the key is already in the map.",{key:k,exists:k>=1&&k<=size});answer=size+Number(k<1||k>size);push("Assignment to an existing key replaces its value.",{size:answer});edge="operator[] inserts a missing key; updating an existing key does not increase size.";break;}
 case "python-list-update":{
 const arr=a("List"),[i,v,j]=extract(/a\[(\d+)\] = (\d+); print\(a\[(\d+)\]\)/).map(Number);arr[i]=v;push("Overwrite the selected zero-based index.",{index:i,value:v,list:arr.join(", ")});answer=arr[j];push("Read the separately requested index.",{index:j,printed:answer});edge="An out-of-range assignment raises IndexError.";break;}
 case "java-interface-dispatch":{
 const obj=data.Object;push("The interface reference points to a concrete object.",{object:obj});answer=n(obj+".read");push("Invoke the implementation belonging to the actual object.",{implementation:obj+".read",returned:answer});edge="An interface reference does not by itself select a concrete implementation.";break;}
 case "pseudocode-rebinding":{
 const x=n("a"),b=x+n("Addend");push("Compute b from the current a.",{a:x,b});const next=Number(extract(/; a ← (\d+); PRINT b\./)[0]);push("Reassign a without recomputing b.",{a:next,b});answer=b;edge="Assignment evaluates the right-hand side at that moment.";break;}
 case "ct-work-decomposition":{
 let total=0;for(let f=1;f<=n("Forms");f++){total+=n("Fields per form");push("Validate each field in this independent form.",{form:f,fields:n("Fields per form"),total});}answer=total;edge="Shared fields or multiple checks per field would change the count.";break;}
 case "opposite-direction":{
 const [x,y]=data.Speeds.split(" + ").map(Number);push("Both cyclists close the same gap, so add speeds.",{first:x,second:y,closingSpeed:x+y});answer=n("Distance")/(x+y);push("Divide distance by closing speed.",{distance:n("Distance"),hours:answer});edge="For same-direction motion, relative speed is a difference instead.";break;}
 case "gcd-shared-factor":{
 let x=n("First"),y=n("Second");while(y){const r=x%y;push("Replace the pair with divisor and remainder.",{dividend:x,divisor:y,remainder:r});x=y;y=r;}answer=x;push("The last nonzero divisor is the GCD.",{gcd:answer});edge="gcd(a,0) equals |a| for nonzero a.";break;}
 case "mixture-concentration":{
 const s=n("Solution litres"),w=n("Water litres"),p=n("Initial percent");push("Find the amount of solute before adding water.",{solution:s,percent:p,solute:s*p/100});answer=s*p/(s+w);push("Water increases total volume but adds no solute.",{volume:s+w,percent:answer});edge="The formula assumes additive volumes and pure added water.";break;}
 case "table-change":{
 const m=n("Mon"),t=n("Tue");push("Select only the two requested days.",{Monday:m,Tuesday:t});answer=t-m;push("Subtract the earlier count from the later count.",{increase:answer});edge="Absolute change is not percentage change.";break;}
 case "passage-explicit-fact":{
 const person=data.Person,item=data.Item,count=n("Count");push("Extract the explicitly stated person, item and quantity.",{person,item,count});answer=person+" collected "+count+" "+item+".";push("Restate the supported fact.",{claim:answer});edge="No price or Tuesday activity is established.";break;}
 case "register-width":{
 let max=0;for(let i=0;i<n("Bits");i++){max+=2**i;push("Set the next bit to one for the unsigned maximum.",{bit:i,weight:2**i,maximum:max});}answer=max;edge="Signed two's-complement maximum is different.";break;}
 case "ideal-pipeline-cycles":{
 const stages=n("Stages"),instructions=n("Instructions");for(let i=1;i<=instructions;i++)push("Instruction completes after passing every stage.",{instruction:i,entryCycle:i,completionCycle:i+stages-1});answer=instructions+stages-1;edge="Stalls and hazards break the ideal one-completion-per-cycle assumption.";break;}
 case "python-alias-append":{
 const x=n("a initially"),[v,w]=extract(/b\.append\((\d+)\); c\.append\((\d+)\)/).map(Number);push("a and b refer to one list; c is a separate shallow copy.",{a:x,b:x,c:x});push("Append via b, changing the list shared with a.",{a:x+", "+v,b:x+", "+v,c:x});answer=x+", "+v+" | "+x+", "+w;push("Append to the independent copy.",{a:x+", "+v,c:x+", "+w});edge="A shallow copy does not recursively copy nested mutable objects.";break;}
 case "c-bit-clear":{
 const x=n("x"),bit=n("Bit index"),weight=2**bit;push("Build the mask for the target bit.",{x,bit,weight});const set=Math.floor(x/weight)%2;answer=x-set*weight;push("Clear only that position with AND against the complemented mask.",{wasSet:set,result:answer});edge="The shift count must be smaller than the unsigned type width.";break;}
 case "cpp-reference-copy":{
 const x=n("a"),[r,b]=extract(/r=(\d+); b=(\d+); What is a\+b\?$/).map(Number);push("b copies a; r aliases a.",{a:x,b:x,r:x});push("Assign through r.",{a:r,b:x,r});push("Assign to b independently.",{a:r,b});answer=r+b;edge="A C++ reference is not a second independent integer.";break;}
 case "java-overload-widening":{
 const type=data.Type;const m=q.question.match(/f\(int x\)\{return (\d+);\} static int f\(long x\)\{return (\d+);\} static int f\(double x\)\{return (\d+);\}/);if(!m||type!=="long")throw Error("Unexpected overload");push("The L suffix makes the argument a long.",{argument:data.Argument,type});answer=Number(m[2]);push("Choose the exact long overload over widening to double.",{selected:"f(long)",returned:answer});edge="Overload resolution uses compile-time argument types; narrowing is not an implicit method invocation conversion.";break;}
 case "reasoning-contrapositive":{
 const person=extract(/receives a badge\. ([A-Za-z]+) did not receive a badge\./)[0];push("The rule is qualification implies badge.",{qualified:"Q",badge:"B"});push("No badge contradicts qualification under the exception-free rule.",{observed:"not B",conclusion:"not Q"});answer=person+" did not qualify.";edge="The converse, having a badge implies qualification, is not established.";break;}
 case "verbal-qualified-inference":{
 const s=n("Survey completions");push("Separate attendance from the explicit survey count.",{attendees:n("Attendees"),completed:s});answer=s+" participants completed the optional survey.";push("Restate only the supported claim.",{claim:answer});edge="No opinions or reasons for noncompletion are reported.";break;}
 case "direct-mapped-cache-index":{
 const b=n("Block"),l=n("Lines");push("Divide the block number by the number of cache lines.",{block:b,lines:l,quotient:Math.floor(b/l)});answer=b%l;push("The remainder is the zero-based cache index.",{index:answer});edge="Different blocks may map to the same line.";break;}
 case "pseudo-precedence-mod":{
 const x=n("A"),product=n("B")*n("C"),mod=num(/ MOD (\d+), multiplication/);push("Evaluate multiplication first because equal-precedence operators associate left to right.",{product});push("Apply MOD to that product.",{divisor:mod,remainder:product%mod});answer=x+product%mod;push("Add the remaining term.",{result:answer});edge="A zero modulus is invalid.";break;}
 case "pseudo-recursion-odd-sum":{
 let total=0;for(let i=1;i<=n("n");i++){const odd=2*i-1;total+=odd;push("Unwind one call and add the next odd number.",{i,odd,returned:total});}answer=total;cost("O(n)","O(n)","Recursive calls; frames show the unwind.");edge="F(0) returns zero without another recursive call.";break;}
 case "pseudo-value-parameter":{
 const x=n("x"),p=x+n("Increment");push("Copy x into local parameter p.",{caller:x,p:x});push("Update only p and return twice its value.",{caller:x,p,returned:2*p});answer=x+2*p;push("Combine the unchanged caller value with the return.",{x,y:2*p,result:answer});edge="A by-value parameter does not update the caller's integer.";break;}
 case "pseudo-inclusive-boundary-fix":{
 let count=0;for(let j=n("Start");j<=n("End");j++){count++;push("Include this iteration under the corrected inclusive condition.",{j,count});}answer=count;edge="Changing < to <= adds the endpoint if the range is nonempty.";break;}
 case "quant-pipe-net-rate":{
 const f=n("Fill"),d=n("Drain");push("Subtract the outlet's rate from the inlet's rate.",{inlet:"1/"+f,outlet:"1/"+d,net:(d-f)+"/"+(f*d)});answer=f*d/(d-f);push("Invert the positive net rate.",{minutes:answer});edge="If the net rate is zero or negative the empty tank cannot fill under this model.";break;}
 case "quant-train-crossing":{
 const dist=n("Train")+n("Platform");push("The rear must clear the platform, so add both lengths.",{train:n("Train"),platform:n("Platform"),distance:dist});answer=dist/n("Speed");push("Divide distance by speed in consistent units.",{seconds:answer});edge="Crossing a point uses only train length.";break;}
 case "quant-average-speed-equal-distance":{
 const x=n("First speed"),y=n("Second speed");push("For equal distances d, total time is d/x + d/y.",{first:x,second:y,totalDistance:"2d"});answer=2*x*y/(x+y);push("Divide total distance by total time and cancel d.",{numerator:2*x*y,denominator:x+y,average:answer});edge="The arithmetic mean applies to equal time, not equal distance.";break;}
 case "quant-combination-pairs":{
 const s=n("Students");push("Count ordered selections of two distinct students.",{first:s,second:s-1,ordered:s*(s-1)});answer=s*(s-1)/2;push("Divide by two because order does not matter.",{pairs:answer});edge="A pair cannot contain the same student twice.";break;}
 case "quant-age-ratio-future":{
 const t=n("Years"),x=n("Age A")+t,y=n("Age B")+t;push("Add the elapsed years to both people's ages.",{futureA:x,futureB:y});answer=x+y;push("Sum the two future ages.",{sum:answer});edge="The total grows by twice the elapsed time.";break;}
 case "quant-divisibility-count":{
 const l=n("Limit"),a4=Math.floor(l/4),a6=Math.floor(l/6),both=Math.floor(l/12);push("Count multiples of each divisor and their LCM.",{multiples4:a4,multiples6:a6,multiples12:both});answer=a4+a6-both;push("Subtract the overlap once.",{count:answer});edge="Multiples of 12 were counted twice before subtraction.";break;}
 default:throw Error("Unhandled remaining family "+family);
 }
 push("Edge case to remember: "+edge,{answer});return answer;
}
