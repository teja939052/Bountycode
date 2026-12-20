/** Formative development fixtures for the existing CT skills. No grading or mastery writes. */
export type Node = { id: string; label: string; value: string; x: number; y: number; kind: "source" | "process" | "decision" | "result" | "discard" };
export type Edge = [string, string];
export type Frame = { title: string; explanation: string; nodes: Node[]; edges: Edge[]; active: string; from?: string };
export type Controls = { n: number; alternate: boolean; order: string[] };
export type Concept = {
  id: string; title: string; skill: string; lesson: string;
  why: string; definition: string; prerequisite: string; deep: string;
  revision: string; misconception: string;
  input: { label: string; min: number; max: number; initial: number };
  toggle: string; actions?: string[]; build: (c: Controls) => Frame[];
  predict: (c: Controls) => { prompt: string; options: string[]; correct: string; explanation: string };
};
const node = (id:string,label:string,value:string,x:number,y:number,kind:Node["kind"]):Node => ({id,label,value,x,y,kind});
const frame = (title:string,explanation:string,nodes:Node[],edges:Edge[],active:string,from?:string):Frame => ({title,explanation,nodes,edges,active,from});
const link = (a:string,b:string):Edge => [a,b];
const source = (label:string,value:string) => node("in",label,value,52,110,"source");
const output = (label:string,value:string) => node("out",label,value,308,110,"result");
const middle = (label:string,value:string) => node("work",label,value,180,110,"process");
const chain = (a:Node,b:Node,c:Node):Edge[] => [link(a.id,b.id),link(b.id,c.id)];
const ct = "computational_thinking.";
export const CT_CONCEPTS: Concept[] = [
 {
  id:"GL-001-001",title:"Decomposition",skill:ct+"problem_decomposition",lesson:ct+"decomposition_abstraction.01",
  why:"A canteen has to serve an order. One instruction — 'serve lunch' — leaves too much unspecified. Smaller responsibilities make the work easier to plan and test.",
  definition:"Decomposition is the process of breaking a complex problem into smaller, manageable subproblems with clear responsibilities.",
  prerequisite:"A task is a piece of work with an identifiable result. A dependency means one task needs the result of another.",
  deep:"The order has a state record: paid, prepared and collected. A dependency graph has an edge from a prerequisite to its dependent task. Payment and preparation can be independent in this example; pickup requires both. This is logical state, not a physical memory layout.",
  revision:"How would you split an online library checkout so a failed eligibility check cannot create a loan?",
  misconception:"Doing every task eventually does not make an invalid execution order safe. Check dependencies at the instant each task executes.",
  input:{label:"Meals ordered",min:1,max:6,initial:2},toggle:"Payment is rejected",actions:["Pay","Prepare","Collect"],
  build:({n,alternate,order})=>{
   let paid=false,prepared=false,collected=false;
   const scene=()=>[node("order","Order",n+" meals",52,110,"source"),node("pay","Payment",paid?"Paid":"Unpaid",180,48,"process"),node("cook","Kitchen",prepared?"Ready":"Waiting",180,172,"process"),node("pick","Pickup",collected?"Collected":"Waiting",308,110,"result")];
   const edges=[link("order","pay"),link("order","cook"),link("pay","pick"),link("cook","pick")];
   const out=[frame("One job, three responsibilities","Payment and preparation can happen in either order; collection needs both.",scene(),edges,"order")];
   for(const action of order){
    if(action==="Pay"){paid=!alternate;out.push(frame("Process payment",paid?"Payment succeeded. The order is marked paid.":"Payment failed. Pickup remains blocked.",scene(),edges,"pay","order"));}
    if(action==="Prepare"){prepared=true;out.push(frame("Prepare the meals","Kitchen preparation changes only the preparation state.",scene(),edges,"cook","order"));}
    if(action==="Collect"){collected=paid&&prepared;out.push(frame(collected?"Collect the order":"Pickup blocked",collected?"Both dependencies have been satisfied.":"At the time of pickup, payment and preparation must both have succeeded.",scene(),edges,"pick","pay"));}
   }return out;
  },
  predict:({alternate,order})=>{const ok=!alternate&&order.indexOf("Collect")>order.indexOf("Pay")&&order.indexOf("Collect")>order.indexOf("Prepare");return {prompt:"Will the collection attempt succeed?",options:["Yes","No"],correct:ok?"Yes":"No",explanation:ok?"Both prerequisites are complete before pickup.":"Pickup cannot happen until payment succeeds and the meals are ready."};}
 },
 {
  id:"GL-001-002",title:"Pattern recognition",skill:ct+"pattern_recognition",lesson:ct+"pattern_recognition.01",
  why:"Every canteen receipt charges the number of meals multiplied by the price per meal. We can reuse this rule for many orders.",
  definition:"Pattern recognition identifies recurring structures or relationships that can support reusable solutions.",
  prerequisite:"Multiplication combines equal-sized groups. Three meals at ₹20 cost ₹60.",
  deep:"Store quantity and unit price independently; compute total = quantity × price. Matching examples suggest a hypothesis. The stated pricing rule, not two examples alone, justifies the formula.",
  revision:"A new receipt has quantity 8 and unit price ₹15. Explain which part changes and which rule stays the same.",
  misconception:"Do not assume that a rule inferred from a few examples must be the only possible rule.",
  input:{label:"Meal quantity",min:1,max:10,initial:4},toggle:"Use ₹30 instead of ₹20 per meal",
  build:({n,alternate})=>{const p=alternate?30:20;const nodes=[node("a","Receipt A","1 × ₹"+p,55,48,"source"),node("b","Receipt B","2 × ₹"+p,55,172,"source"),node("rule","Shared rule","q × price",180,110,"process"),node("out","New receipt","₹"+n*p,308,110,"result")];const edges=[link("a","rule"),link("b","rule"),link("rule","out")];return [frame("Compare examples","The receipts differ in quantity, but both use the same unit-price rule.",nodes.map(v=>v.id==="out"?{...v,value:"Pending"}:v),edges,"a"),frame("Extract the rule","Multiply the quantity by the unit price. Do not hard-code an old total.",nodes.map(v=>v.id==="out"?{...v,value:"Pending"}:v),edges,"rule","b"),frame("Apply the rule",n+" × "+p+" = "+n*p+". The same rule solves the new order.",nodes,edges,"out","rule")];},
  predict:({n,alternate})=>{const p=alternate?30:20;return {prompt:"What is the new receipt total?",options:[String(n*p),String(n+p),String(n*p+p)],correct:String(n*p),explanation:"Each of the "+n+" meals costs ₹"+p+", so multiply."};}
 },
 {
  id:"GL-001-003",title:"Abstraction",skill:ct+"problem_decomposition",lesson:ct+"decomposition_abstraction.01",
  why:"A delivery service needs a distance and a rate to calculate a fare. It does not need the parcel's color. A different task may need different information.",
  definition:"Abstraction retains information relevant to a task while hiding unnecessary detail.",
  prerequisite:"A property is a fact about an object, such as its weight, color or distance travelled.",
  deep:"A view is a projection of selected fields from a richer record. Information omitted from a view still exists in the underlying record; the abstraction is chosen for a purpose.",
  revision:"Choose the minimum fields needed for shipping by weight versus finding a parcel by tracking ID.",
  misconception:"An irrelevant detail for one task may be essential for another. Abstraction is not deleting the original data.",
  input:{label:"Distance (km)",min:1,max:12,initial:6},toggle:"Goal is identify a red parcel, not calculate fare",
  build:({n,alternate})=>{const ns=(selected:boolean)=>[node("distance","Distance",n+" km",55,40,selected&&alternate?"discard":"source"),node("color","Color","Red",55,110,selected&&!alternate?"discard":"source"),node("rate","Rate","₹5/km",55,180,selected&&alternate?"discard":"source"),node("filter","Goal",alternate?"Find red":"Fare",180,110,"decision"),node("out","Relevant result",alternate?"Red parcel":"₹"+n*5,308,110,"result")];const es=[link("distance","filter"),link("color","filter"),link("rate","filter"),link("filter","out")];return [frame("See the complete record","All three facts exist. The goal determines which facts matter.",ns(false),es,"filter"),frame("Keep what matters",alternate?"For identifying red parcels, color matters; distance and rate do not.":"For this fare rule, distance and rate matter; color does not.",ns(true),es,"filter",alternate?"color":"distance"),frame("Use the abstraction","Only relevant inputs enter the calculation or selection.",ns(true),es,"out","filter")];},
  predict:({alternate})=>({prompt:"Is the parcel color relevant for the selected goal?",options:["Yes","No"],correct:alternate?"Yes":"No",explanation:alternate?"Color is the criterion for this search.":"Fare depends only on distance and rate under the stated rule."})
 },
 {
  id:"GL-001-004",title:"Algorithm",skill:ct+"algorithmic_thinking",lesson:ct+"what_computers_execute.01",
  why:"A receipt machine needs precise instructions. It cannot correctly print the sum before reading and adding the inputs.",
  definition:"An algorithm is a finite sequence of well-defined steps for solving a problem.",
  prerequisite:"Input is information supplied to a procedure; the result is what it produces.",
  deep:"The algorithm defines an operational contract: read two values, compute a sum, emit it. The state changes after each instruction; an attempted operation with missing inputs is invalid in this model.",
  revision:"Describe an algorithm to find the smaller of two values, including what to do when they are equal.",
  misconception:"A list of valid actions is not enough; their order and preconditions must be correct.",
  input:{label:"First number",min:0,max:12,initial:7},toggle:"Second number is 5 instead of 3",actions:["Read","Add","Print"],
  build:({n,alternate,order})=>{let read=false,sum:number|null=null,result:number|null=null;const b=alternate?5:3;const ns=()=>[node("in","Inputs",read?n+" & "+b:"Not read",52,110,"source"),node("work","Sum",sum===null?"Not set":String(sum),180,110,"process"),node("out","Print",result===null?"No result":String(result),308,110,"result")];const es=[link("in","work"),link("work","out")];const f=[frame("Plan the algorithm","The machine starts with no loaded input or calculated result.",ns(),es,"in")];for(const a of order){if(a==="Read"){read=true;f.push(frame("Read the input","Load both numbers before calculating.",ns(),es,"in"));}if(a==="Add"){if(read)sum=n+b;f.push(frame("Add the numbers",read?"Both operands are available.":"Addition is blocked because the operands have not been read.",ns(),es,"work","in"));}if(a==="Print"){result=sum;f.push(frame("Produce output",result===null?"No calculated sum is available.":"The calculated sum is emitted.",ns(),es,"out","work"));}}return f;},
  predict:({n,alternate,order})=>{const ok=order.join(",")==="Read,Add,Print";const sum=n+(alternate?5:3);return {prompt:"What will this sequence print?",options:[String(sum),"No result"],correct:ok?String(sum):"No result",explanation:ok?"Read → add → print satisfies all prerequisites.":"The calculation or printing runs before its prerequisite."};}
 },
 {
  id:"GL-001-005",title:"Input and output",skill:ct+"algorithmic_thinking",lesson:ct+"input_processing_output.01",
  why:"A ticket machine receives your money, subtracts the fare and returns change. Inputs and results are different things.",
  definition:"Input is information supplied to a computation; output is the result it produces.",
  prerequisite:"Subtraction tells us what remains after removing an amount.",
  deep:"Specify an input contract (nonnegative amount), a rule (amount − fare when sufficient), and an output contract (change or rejection). The processing stage can maintain temporary logical state.",
  revision:"Design input and output contracts for a machine that converts minutes to seconds.",
  misconception:"An input is not the answer. Also distinguish invalid input from a valid zero result.",
  input:{label:"Money inserted (₹)",min:0,max:60,initial:50},toggle:"Fare ₹45 instead of ₹32",
  build:({n,alternate})=>{const fare=alternate?45:32;const valid=n>=fare;const a=source("Money","₹"+n),b=middle("Fare","₹"+fare),c=output("Change",valid?"₹"+(n-fare):"Rejected");const e=chain(a,b,c);return [frame("Receive input","The inserted amount is supplied by the user.",[a,b,{...c,value:"Pending"}],e,"in"),frame("Process input",valid?"Subtract the fare from the money supplied.":"Insufficient funds: reject instead of producing negative change.",[a,b,{...c,value:"Pending"}],e,"work","in"),frame("Return output",valid?"Change is "+(n-fare)+" rupees.":"The machine reports a rejected purchase.",[a,b,c],e,"out","work")];},
  predict:({n,alternate})=>{const fare=alternate?45:32;return {prompt:"Does the machine accept the purchase?",options:["Accept","Reject"],correct:n>=fare?"Accept":"Reject",explanation:"The inserted money must be at least ₹"+fare+"."};}
 },
 {
  id:"GL-001-006",title:"State",skill:"coding.variables",lesson:ct+"variables_and_state.01",
  why:"A game must remember a score after each event. It cannot recompute the score from a single latest event alone.",
  definition:"State is the information retained at a particular moment in a computation.",
  prerequisite:"A value is a piece of information, such as a score. An update replaces or changes the retained value.",
  deep:"Treat state as an immutable snapshot for teaching: old score, event, new score. In an implementation, a variable or object field represents the retained state. No byte width or address is required yet.",
  revision:"Trace score=10, spend 4, gain 7. Then explain why a later update must use the previous result.",
  misconception:"An update uses the most recent value, not the initial value.",
  input:{label:"Initial score",min:0,max:20,initial:8},toggle:"Second event spends 3 instead of gaining 2",
  build:({n,alternate})=>{const f=(v:number,e:string,t:string,desc:string,from?:string)=>frame(t,desc,[source("Previous event",e),middle("score",String(v)),output("Current state",String(v))],[link("in","work"),link("work","out")],"work",from);return [f(n,"Start","Initial state","The score begins with the selected value."),f(n+5,"+5","Collect coins","The score becomes "+n+" + 5 = "+(n+5)+".","in"),f(n+5+(alternate?-3:2),alternate?"−3":"+2","Next event","Use the updated score "+(n+5)+", not the starting value.","in")];},
  predict:({n,alternate})=>{const val=n+5+(alternate?-3:2);return {prompt:"What is the final score?",options:[String(val),String(n+(alternate?-3:2)),String(n+5)],correct:String(val),explanation:"The second event operates on the updated score "+(n+5)+"."};}
 },
 {
  id:"GL-001-007",title:"Sequence",skill:ct+"algorithmic_thinking",lesson:ct+"what_computers_execute.01",
  why:"Two valid instructions can produce different results when their order changes.",
  definition:"Sequential execution carries out instructions in the specified order.",
  prerequisite:"Addition increases a value; doubling multiplies it by two.",
  deep:"Each instruction transforms state s into a new state. These transformations need not commute: double(add(s)) and add(double(s)) can differ.",
  revision:"For starting value 4, compare subtract 1 then triple with triple then subtract 1.",
  misconception:"An instruction sequence is not an unordered collection of operations.",
  input:{label:"Starting value",min:0,max:10,initial:1},toggle:"Add 5 instead of 3",actions:["Add","Double"],
  build:({n,alternate,order})=>{const a=alternate?5:3;let v=n;const f=[frame("Initial value","No instruction has executed yet.",[source("Start",String(n)),middle("Instruction","Pending"),output("Value",String(v))],[link("in","work"),link("work","out")],"in")];for(const cmd of order){const prev=v;v=cmd==="Add"?v+a:v*2;f.push(frame(cmd,prev+(cmd==="Add"?" + "+a:" × 2")+" = "+v+". The result is the next instruction's input.",[source("Before",String(prev)),middle("Instruction",cmd==="Add"?"+"+a:"×2"),output("After",String(v))],[link("in","work"),link("work","out")],"out","work"));}return f;},
  predict:({n,alternate,order})=>{const a=alternate?5:3,first=(n+a)*2,second=n*2+a;return {prompt:"What is the final value in the chosen order?",options:[String(first),String(second)],correct:String(order[0]==="Add"?first:second),explanation:"Apply each transformation to the current value in the displayed order."};}
 },
 {
  id:"GL-001-008",title:"Condition",skill:"coding.conditionals",lesson:ct+"conditional_execution.01",
  why:"A gate must choose between opening and remaining closed. The decision depends on a rule, not on both paths executing.",
  definition:"A condition is an expression whose truth value determines whether a particular action or branch is selected.",
  prerequisite:"A comparison such as score ≥ 40 produces true or false. The ≥ symbol includes equality.",
  deep:"The condition evaluation yields a Boolean; control flow selects exactly one successor in this if/else example. Other program state is unchanged unless the selected branch modifies it.",
  revision:"Explain what changes if the rule is score > 40 instead of score ≥ 40.",
  misconception:"Do not run both branches; check the equality boundary explicitly.",
  input:{label:"Student score",min:0,max:100,initial:40},toggle:"Require strictly greater than 40",
  build:({n,alternate})=>{const pass=alternate?n>40:n>=40;const nodes=[node("in","Score",String(n),52,110,"source"),node("test","Condition",alternate?"> 40":"≥ 40",180,110,"decision"),node("yes","True","Pass",308,50,"result"),node("no","False","Fail",308,170,"result")];const edges=[link("in","test"),link("test","yes"),link("test","no")];return [frame("Read the score","The input is the student's score.",nodes,edges,"in"),frame("Evaluate the condition",n+(alternate?" > 40":" ≥ 40")+" is "+pass+".",[...nodes],edges,"test","in"),frame("Follow one branch",pass?"The condition is true: select Pass.":"The condition is false: select Fail.",nodes,edges,pass?"yes":"no","test")];},
  predict:({n,alternate})=>({prompt:"Which branch executes?",options:["Pass","Fail"],correct:(alternate?n>40:n>=40)?"Pass":"Fail",explanation:"Evaluate the actual comparison; equality passes only with ≥."})
 },
 {
  id:"GL-001-009",title:"Repetition",skill:"coding.loops",lesson:ct+"repetition_and_loops.01",
  why:"A gardener should water each plant exactly once, even if the number of plants changes.",
  definition:"Repetition executes an action multiple times according to a rule or stopping condition.",
  prerequisite:"Counting starts at zero completed actions; each successful watering increments the count by one.",
  deep:"A loop can be modeled as condition → body → update → condition. The invariant here is watered = completed actions. For an empty collection the body executes zero times. This is a logical model, not a memory address trace.",
  revision:"Explain why a loop that stops one action too early leaves a plant unwatered.",
  misconception:"The stopping condition must be checked even when the input contains zero items.",
  input:{label:"Number of plants",min:0,max:8,initial:5},toggle:"Stop one plant early (bug)",
  build:({n,alternate})=>{const count=alternate?Math.max(0,n-1):n;const ns=(done:number):Node[]=>[node("test","Rule",alternate?"Early stop":"All plants",180,42,"decision"),...Array.from({length:n},(_,i)=>node("p"+i,"Plant "+(i+1),i<done?"Watered":"Dry",42+(i%4)*92,110+Math.floor(i/4)*80,i<done?"result":"source")),node("out","Watered",done+" / "+n,180,232,"result")];const es=(i:number):Edge[]=>i>=0?[link("test","p"+i),link("p"+i,"out")]:[link("test","out")];const f=[frame("Check before watering","The count starts at zero; with zero plants, no watering is required.",ns(0),es(-1),"test")];for(let i=0;i<count;i++)f.push(frame("Water plant "+(i+1),"One more plant is watered. The next iteration uses the updated count.",ns(i+1),es(i),"p"+i,"test"));f.push(frame("Stop",count===n?"Every plant is watered.":(n-count)+" plant remains dry because the rule stopped early.",ns(count),es(-1),"out","test"));return f;},
  predict:({n,alternate})=>{const count=alternate?Math.max(0,n-1):n;return {prompt:"How many watering actions execute?",options:[String(count),String(count+1),"None of these"],correct:String(count),explanation:"Count actual body executions; the final condition check is not a watering action."};}
 },
 {
  id:"GL-001-010",title:"Tracing and debugging",skill:ct+"debugging_approach",lesson:ct+"testing_debugging.01",
  why:"A delivery robot travels to the wrong destination. Rather than guessing which instruction failed, trace its actual route and find the first divergence.",
  definition:"Tracing follows execution and state changes; debugging locates and corrects the cause of a defect.",
  prerequisite:"A coordinate (x,y) describes a position. East increases x; north increases y.",
  deep:"Compare expected and observed state after each instruction. The first divergent snapshot narrows the search for the fault; test the repair on other cases as well. These coordinates are logical program state.",
  revision:"Write a second test that would expose a north/south direction error even if the original target happened to match.",
  misconception:"A correct final result for one test does not prove the algorithm correct, and editing the final output may conceal the underlying error.",
  input:{label:"East steps",min:1,max:5,initial:2},toggle:"Bug: last instruction goes south",
  build:({n,alternate})=>{const ns=(x:number,y:number)=>[node("in","Start","(0,0)",52,110,"source"),node("east","After east","("+n+",0)",52+n*36,110,"process"),node("expected","Expected","("+n+",1)",52+n*36,44,"result"),node("actual","Actual","("+x+","+y+")",52+x*36,110-y*66,y===-1?"discard":"result")];const es=[link("in","east"),link("east","expected"),link("east","actual")];return [frame("Set the expected route","Move east "+n+" times, then north once.",ns(0,0).filter(v=>v.id==="in"),[],"in"),frame("Trace east","The horizontal coordinate becomes "+n+"; vertical remains zero.",ns(n,0).filter(v=>v.id==="in"||v.id==="east"),[link("in","east")],"east","in"),frame(alternate?"Find first divergence":"Expected route matches",alternate?"The last command moved south instead of north. Correct that instruction, not the final coordinate.":"North increases y to 1; the actual and expected endpoints match.",ns(n,alternate?-1:1).filter(v=>alternate||v.id!=="expected"),alternate?es:[link("in","east"),link("east","actual")],"actual","east")];},
  predict:({n,alternate})=>({prompt:"What is the robot's actual endpoint?",options:["("+n+",1)","("+n+",-1)","(0,1)"],correct:"("+n+","+(alternate?-1:1)+")",explanation:"East changes x; the selected last command changes y by "+(alternate?"−1":"+1")+"."})
 }
];
export const initialControls=(c:Concept):Controls=>({n:c.input.initial,alternate:false,order:[...(c.actions??[])]});
// Explicit aliases from the existing CT runtime registry. Do not infer from title,
// prefix, or skill alone: several lessons share a skill but teach different ideas.
const RUNTIME_ALIASES: Readonly<Record<string,{skill:string;ids:string[]}>> = {
 "ct-l01-01": {skill:"ct.abstraction",ids:["GL-001-003"]},
 "ct-l02-01": {skill:"ct.problem_decomposition",ids:["GL-001-001"]},
 "ct-l03-01": {skill:"ct.pattern_recognition",ids:["GL-001-002"]},
 "ct-l04-01": {skill:"ct.algorithmic_thinking",ids:["GL-001-004"]},
 "ct-l05-01": {skill:"ct.understanding_problems",ids:["GL-001-010"]},
 "ct-l08-03": {skill:"ct.sequential_execution",ids:["GL-001-005","GL-001-007"]},
};
export function matchingConcepts(skill:string,lesson:string):Concept[]{
 const exact=CT_CONCEPTS.filter(c=>c.skill===skill && c.lesson===lesson);
 if(exact.length)return exact;
 const alias=RUNTIME_ALIASES[lesson];
 return alias?.skill===skill?CT_CONCEPTS.filter(c=>alias.ids.includes(c.id)):[];
}
