// Public interview reasoning exercises. No rubric, grading or mastery authority.
function whole(v,min=0,max=1000){const n=Number(v);if(String(v).trim()===""||!Number.isSafeInteger(n)||n<min||n>max)throw Error(`Use a whole number from ${min} to ${max}.`);return n;}
function choice(v,options){const s=String(v).trim().toLowerCase();if(!options.includes(s))throw Error("Choose "+options.join(" or ")+".");return s;}
function numbers(raw,empty=false){const s=String(raw??"").trim();if(!s&&empty)return [];const values=s.split(",").map(v=>whole(v,-1000,1000));if(values.length>32)throw Error("Use at most 32 integers.");return values;}
const step=(title,detail,values)=>({title,detail,cells:Object.entries(values).map(([label,value])=>({label,value:String(value)}))});
function pairContract(input){
 const a=numbers(input.values,true),target=whole(input.target,-2000,2000),mode=choice(input.mode,["indices","values"]);
 let pair=null;for(let i=0;i<a.length&&!pair;i++)for(let j=i+1;j<a.length;j++)if(a[i]+a[j]===target){pair=[i,j];break;}
 const result=pair?(mode==="indices"?pair:pair.map(i=>a[i])).join(","):"none";
 return {frames:[step("Declare output and tie rules","Choose zero-based distinct indices or their values. This example picks the lexicographically first index pair, or none.",{Input:a.join(","),Target:target,Output:mode}),step("Search distinct pairs","Enumerate pairs with i < j in declared order.",{Pair:pair?.join(",")??"none",Result:result})],result};
}
function pairBaseline(input){
 const a=numbers(input.values,true),target=whole(input.target,-2000,2000);
 let count=0,first=null;for(let i=0;i<a.length;i++)for(let j=i+1;j<a.length;j++){count++;if(!first&&a[i]+a[j]===target)first=[i,j]}
 const earliest=new Map(),candidates=[];for(let j=0;j<a.length;j++){const i=earliest.get(target-a[j]);if(i!==undefined)candidates.push([i,j]);if(!earliest.has(a[j]))earliest.set(a[j],j)}
 candidates.sort((x,y)=>x[0]-y[0]||x[1]-y[1]);const fast=candidates[0]??null,agreement=JSON.stringify(first)===JSON.stringify(fast);
 return {frames:[step("Run the reference enumeration","The baseline checks every distinct pair and retains the first under the contract.",{Comparisons:count,Pair:first?.join(",")??"none"}),step("Compare hash-based lookup","Keep the earliest previous index for each value and choose the lexicographically earliest matching pair.",{Lookups:a.length,Pair:fast?.join(",")??"none",Agreement:agreement?"yes":"no"})],result:agreement?"matches":"mismatch"};
}
function shippingFeasibility(input){
 const weights=numbers(input.weights),days=whole(input.days,1,32),capacity=whole(input.capacity,1,32000);
 if(weights.some(x=>x<=0))throw Error("Use positive package weights.");
 let usedDays=1,load=0;const frames=[step("Check capacity against ordered packages","The greedy feasibility check must preserve package order.",{Capacity:capacity,Days:days})];
 if(weights.some(x=>x>capacity))return {frames:[...frames,step("Reject too-heavy item","A package cannot fit in any day.",{Feasible:"no"})],result:"no"};
 for(const weight of weights){if(load+weight>capacity){usedDays++;load=0}load+=weight;frames.push(step("Place next package","Start a new day only when the next package would exceed the capacity.",{Weight:weight,Day:usedDays,Load:load}))}
 return {frames,result:usedDays<=days?"yes":"no"};
}
function interviewPrefixInvariant(input){
 const a=numbers(input.values,true),threshold=whole(input.threshold,-1000,1000),frames=[step("Initialize invariant","Before the loop, the empty prefix contains zero qualifying values.",{Processed:0,Count:0})];let c=0;
 for(let i=0;i<a.length;i++){if(a[i]>=threshold)c++;frames.push(step("Extend the processed prefix","Increment exactly when the next value meets the threshold.",{Value:a[i],Processed:i+1,Count:c}))}
 return {frames,result:c};
}
function maxEarliest(input){
 const a=numbers(input.values,true),mode=choice(input.mode,["value","index"]);
 let best=-1;const frames=[step("Declare absence and tie rules","An empty array has no maximum; ties retain the earliest position.",{Input:a.join(",")||"empty"})];
 for(let i=0;i<a.length;i++){if(best<0||a[i]>a[best])best=i;frames.push(step("Inspect next value","Only a strictly larger value replaces the current candidate.",{Index:i,Value:a[i],BestIndex:best}))}
 return {frames,result:best<0?"none":mode==="index"?best:a[best]};
}
function safeSquare(input){
 const m=whole(input.m,1,2147483647),x=whole(input.x,1,2147483647),exact=BigInt(m)*BigInt(m)<=BigInt(x),division=m<=Math.floor(x/m);
 return {frames:[step("Compare exact intermediate magnitude","Signed 32-bit multiplication may overflow although both inputs fit.",{m,x,"Exact square":String(BigInt(m)*BigInt(m)),"32-bit product":Math.imul(m,m)}),step("Use division guard","For positive integers, m <= floor(x/m) is equivalent to m² <= x without multiplying in a fixed-width integer.",{DivisionGuard:division?"true":"false",Agreement:exact===division?"yes":"no"})],result:division?"true":"false"};
}
function pivotComparisons(input){
 const a=numbers(input.values,true),frames=[];let comparisons=0;
 function sort(v){if(v.length<=1)return v;const pivot=v[0],left=[],right=[];for(const x of v.slice(1)){comparisons++;(x<pivot?left:right).push(x)}frames.push(step("Partition around first pivot","This explicit first-pivot variant sends equal values to the right; sorted or equal values can produce unbalanced partitions.",{Pivot:pivot,Left:left.length,Right:right.length,Comparisons:comparisons}));return [...sort(left),pivot,...sort(right)]}
 const out=sort(a);if(!frames.length)frames.push(step("Base case","No partition comparisons are needed.",{Length:a.length}));frames.push(step("Inspect sorted result","Count actual comparisons in this example, not a runtime benchmark.",{Sorted:out.join(","),Comparisons:comparisons}));return {frames,result:comparisons};
}
function storageAccounting(input){
 const n=whole(input.n,0,1000),workspace=whole(input.workspace,0,1000);
 return {frames:[step("Separate space categories","Assume an output array of n items plus the supplied auxiliary slots.",{Output:n,Auxiliary:workspace}),step("Report both costs","The convention should state which slots are included.",{Total:n+workspace})],result:workspace+","+n};
}
function stackDepth(input){
 const n=whole(input.n,0,32),shape=choice(input.shape,["chain","star"]),depth=n===0?0:shape==="chain"?n:Math.min(n,2);
 return {frames:[step("Read DFS tree shape","A recursive DFS keeps one active call frame per ancestor on the current traversal path.",{Nodes:n,Shape:shape}),step("Count maximum active depth","The example excludes separate traversal arrays and assumes no guaranteed tail-call elimination.",{Depth:depth})],result:depth};
}
function dynamicAppend(input){
 const n=whole(input.n,0,100),start=whole(input.capacity,1,16);let capacity=start,size=0,copies=0,maxCost=0;const frames=[step("Initialize dynamic array","Append writes one item; resizing doubles capacity and copies existing items.",{Capacity:capacity})];
 for(let i=0;i<n;i++){let cost=1;if(size===capacity){cost+=size;copies+=size;capacity*=2;frames.push(step("Grow array","This append pays an extra copy per stored item.",{Size:size,Capacity:capacity,Cost:cost}))}size++;maxCost=Math.max(maxCost,cost)}
 frames.push(step("Inspect aggregate versus worst append","Count writes plus copies across this sequence; geometric growth yields amortized constant cost.",{Appends:n,Copies:copies,"Largest append cost":maxCost,"Aggregate cost":n+copies}));return {frames,result:n+copies};
}
function nestedDimensions(input){
 const n=whole(input.n,0,1000),m=whole(input.m,0,1000);
 return {frames:[step("Read independent input dimensions","The inner loop has m iterations for each of n outer iterations.",{Outer:n,Inner:m}),step("Multiply counts","Neither dimension can be replaced by the other without a stated bound.",{Iterations:n*m})],result:n*m};
}
function shrinkTie(input){
 let a=numbers(input.values,true);const failure=v=>v.length>1&&v.filter(x=>x===Math.max(...v)).length>1;
 const frames=[step("Run the tie fixture","The example bug replaces the earliest maximum on equality, choosing the last maximum instead.",{Input:a.join(",")||"empty",Failure:failure(a)?"yes":"no"})];
 if(!failure(a))return {frames,result:"no failure"};
 for(let i=0;i<a.length;){const candidate=a.filter((_,j)=>j!==i);if(failure(candidate)){a=candidate;frames.push(step("Remove an irrelevant value","The smaller input still reproduces the tie failure.",{Input:a.join(",")}));i=0}else i++}
 return {frames,result:a.join(",")};
}
function firstDivergence(input){
 const expected=numbers(input.expected,true),actual=numbers(input.actual,true),n=Math.max(expected.length,actual.length),frames=[];let first=-1;
 for(let i=0;i<n;i++){const same=expected[i]===actual[i];frames.push(step("Compare intermediate state","Stop at the earliest divergent transition.",{Index:i,Expected:expected[i]??"absent",Actual:actual[i]??"absent"}));if(!same){first=i;break}}
 if(!frames.length)frames.push(step("Compare empty traces","There are no divergent transitions.",{Result:"none"}));
 return {frames,result:first<0?"none":first};
}
function regressionLengths(input){
 const mode=choice(input.mode,["buggy","fixed"]),lengths=numbers(input.lengths);if(lengths.some(n=>n<0))throw Error("Lengths must be nonnegative.");
 let fails=0;const frames=[];for(const n of lengths){const expected=n,actual=mode==="buggy"?Math.max(0,n-1):n;if(actual!==expected)fails++;frames.push(step("Check a boundary length","This fixture counts array visits and compares a loop that stops one index early with the corrected loop.",{Length:n,Expected:expected,Actual:actual,Pass:actual===expected?"yes":"no"}))}
 return {frames,result:fails};
}
const professionalCases={
  "020": [
    "Prototype delivery context",
    "The team had one week to deliver a prototype.",
    "specific",
    "We had one week to deliver a prototype.",
    "vague",
    "We worked together on a project.",
    "time constraint visible",
    "time constraint absent",
    "Context should include the constraint needed to understand the challenge."
  ],
  "021": [
    "Assigned responsibility",
    "The candidate owned data import and its Friday deadline.",
    "individual",
    "I owned data import due Friday.",
    "team",
    "We were responsible for the whole prototype.",
    "personal ownership visible",
    "ownership ambiguous",
    "Describe the candidate’s assigned responsibility distinctly from the team result."
  ],
  "022": [
    "Describe individual decisions",
    "The candidate reproduced a bug, added validation and reviewed the change.",
    "steps",
    "I reproduced the bug, added validation and reviewed it.",
    "claim",
    "I solved everything on my own.",
    "decisions traceable",
    "decisions absent",
    "Trace specific actions; do not claim work beyond the given facts."
  ],
  "023": [
    "Evidence of an observed outcome",
    "The import passed twelve documented cases; no user usage was measured.",
    "evidence",
    "Twelve cases passed; usage was not measured.",
    "invent",
    "The import increased user engagement by 30%.",
    "supported evidence",
    "unsupported metric",
    "Report observed results and explicitly name missing measurements."
  ],
  "024": [
    "Separate individual and team contributions",
    "The team built a site; the candidate implemented login and tests.",
    "credit",
    "The team built the site; I implemented login and tests.",
    "claim",
    "I built the whole site alone.",
    "attribution clear",
    "attribution unsupported",
    "Distinguish personal contribution from the shared result."
  ],
  "025": [
    "Support a blocked teammate",
    "A teammate owns a failing fixture and needs help reproducing it.",
    "assist",
    "Reproduce the fixture together and agree the next step.",
    "takeover",
    "Replace the owner's work without discussion.",
    "ownership preserved",
    "ownership unclear",
    "Help isolate the obstacle while keeping ownership and follow-up explicit."
  ],
  "026": [
    "Agree a dependency contract",
    "Frontend delivery depends on backend JSON and delivery timing.",
    "contract",
    "Agree JSON shape, delivery date and check-in.",
    "assume",
    "Assume the endpoint will have the expected shape.",
    "dependency explicit",
    "dependency ambiguous",
    "Interfaces and timing make dependency coordination testable."
  ],
  "027": [
    "Negotiate workload",
    "One teammate has more assigned work than available capacity.",
    "capacity",
    "Review actual availability and redistribute agreed tasks.",
    "blame",
    "Assume the teammate is not trying.",
    "capacity discussed",
    "capacity unknown",
    "Discuss constraints and renegotiate workload using facts."
  ],
  "028": [
    "Compare technical proposals",
    "Two cache designs are being compared.",
    "measure",
    "Agree latency, correctness and cost criteria and test both.",
    "preference",
    "Choose the design I personally prefer.",
    "criteria defined",
    "criteria absent",
    "Use agreed evidence and tradeoffs to resolve technical disagreement."
  ],
  "029": [
    "Receive actionable feedback",
    "A reviewer says the error messages are poor.",
    "examples",
    "Ask for failing examples and improve justified cases.",
    "dismiss",
    "Dismiss the feedback without examining examples.",
    "feedback actionable",
    "feedback unresolved",
    "Specific examples separate the work concern from personal judgment."
  ],
  "030": [
    "Escalate unresolved dependency risk",
    "A dependency has missed its deadline twice.",
    "impact",
    "Report impact, prior attempts, options and needed decision to lead.",
    "silent",
    "Keep the risk private until the release date.",
    "risk visible",
    "risk hidden",
    "Escalate material unresolved risk with facts and feasible options."
  ],
  "031": [
    "Resolve a due-date misunderstanding",
    "Two people understood the same due date differently.",
    "confirm",
    "Compare interpretations and record the corrected date.",
    "assume",
    "Keep both existing interpretations.",
    "agreement explicit",
    "agreement unresolved",
    "Confirm the corrected shared understanding."
  ],
  "032": [
    "Own an implementation mistake",
    "A missing edge case caused a failure.",
    "repair",
    "State the mistake, add a regression and inform the reviewer.",
    "shift",
    "Blame the tester without checking the missed case.",
    "repair traceable",
    "repair absent",
    "Explain impact, correction and prevention."
  ],
  "033": [
    "Communicate delay risk",
    "An estimate was wrong and the original deadline is at risk.",
    "revise",
    "Communicate the risk and propose realistic reviewed scope.",
    "promise",
    "Promise the original deadline despite contrary evidence.",
    "risk communicated",
    "risk concealed",
    "Raise credible schedule risks early and offer a revised plan."
  ],
  "034": [
    "Learn from a failed optimization",
    "A measured cache optimization worsened latency.",
    "revise",
    "Remove the optimization and record the measured reason.",
    "retain",
    "Keep it because the original idea sounded good.",
    "evidence changes plan",
    "evidence ignored",
    "Explain a failed premise and what changed in response."
  ],
  "035": [
    "Avoid fabricated impact",
    "The prototype passed tests but had no user study.",
    "limited",
    "Report test results and state user impact is unknown.",
    "invent",
    "Claim a user satisfaction improvement without a study.",
    "evidence bounded",
    "unsupported metric",
    "An unmeasured benefit is unknown, not an achievement."
  ],
  "036": [
    "Coordinate without formal authority",
    "A student organizes reviews and clarifies responsibilities.",
    "enable",
    "Describe the review meetings and clarified ownership.",
    "title",
    "Claim a formal leadership title not assigned.",
    "contribution visible",
    "title unsupported",
    "Describe actual enabling actions instead of inventing authority."
  ],
  "037": [
    "Delegate a measurable outcome",
    "A lead needs another person to own a task.",
    "agree",
    "Agree outcome, acceptance tests, availability and support.",
    "assign",
    "Assign the task without defining success or capacity.",
    "acceptance defined",
    "acceptance ambiguous",
    "Delegation includes a defined outcome and support."
  ],
  "038": [
    "Credit collaborators accurately",
    "A teammate designed the schema used in the project.",
    "credit",
    "Name the teammate's schema contribution and my own role.",
    "claim",
    "Claim the schema as my own work.",
    "attribution clear",
    "attribution false",
    "Attribute shared success to actual contributors."
  ],
  "039": [
    "Make a reversible decision",
    "Storage capacity needs a decision before load measurements exist.",
    "revisit",
    "Choose temporary storage, record assumptions and schedule a load test.",
    "commit",
    "Make an irreversible scaling decision without measurements.",
    "revisit planned",
    "uncertainty unresolved",
    "Record assumptions and plan evidence before scaling."
  ],
  "040": [
    "Prioritize competing tasks",
    "A broken build blocks teammates; cosmetic polish is also pending.",
    "blocker",
    "Fix the blocking build, then return to cosmetic polish.",
    "polish",
    "Polish cosmetics while the build stays broken.",
    "dependency addressed",
    "dependency blocked",
    "Consider deadlines, impact and dependencies."
  ],
  "041": [
    "Plan verifiable milestones",
    "Authentication, permissions and integration checks are needed.",
    "steps",
    "Split the work into individually testable milestones.",
    "single",
    "Set one final milestone with no intermediate verification.",
    "early evidence possible",
    "risk deferred",
    "Milestones should expose progress and risk with concrete checks."
  ],
  "042": [
    "Protect focus with communication",
    "Coding needs focused time but urgent team messages remain possible.",
    "channel",
    "Agree focus blocks and an urgent channel with periodic check-ins.",
    "disconnect",
    "Disable all communication without informing the team.",
    "urgent path agreed",
    "urgent path absent",
    "Protect focus while maintaining agreed urgent communication."
  ],
  "043": [
    "Estimate with uncertainty",
    "Migration involves inspection and potentially failed tests.",
    "buffer",
    "Estimate inspection, migration, test failure recovery and buffer.",
    "exact",
    "Promise a precise delivery time without inspecting dependencies.",
    "unknowns included",
    "unknowns hidden",
    "Include uncertainties and dependencies in estimates."
  ],
  "044": [
    "Clarify changed requirements",
    "A stakeholder changes the requested export format.",
    "clarify",
    "Confirm format, update acceptance tests, assess timing.",
    "implement",
    "Implement immediately without confirming criteria.",
    "criteria updated",
    "criteria ambiguous",
    "Clarify the change and assess schedule impact before implementing."
  ],
  "045": [
    "Learn unfamiliar tooling safely",
    "The team needs a new database driver.",
    "example",
    "Read documentation and test a minimal connection before adoption.",
    "adopt",
    "Replace production integration before testing the driver.",
    "capability checked",
    "capability unverified",
    "Use a small verified example to learn unfamiliar tooling."
  ],
  "046": [
    "Revise a disproven assumption",
    "Measurements show batching hurts small requests.",
    "revise",
    "Revisit batching strategy based on the measurements.",
    "ignore",
    "Continue with batching unchanged despite the measurements.",
    "assumption revised",
    "assumption retained",
    "Change the plan when evidence contradicts it."
  ],
  "047": [
    "Clarify ambiguous duplicate handling",
    "The input contract does not specify duplicate ID behavior.",
    "ask",
    "Ask whether duplicate IDs should be rejected or merged.",
    "guess",
    "Pick a behavior silently and treat it as specified.",
    "contract clarified",
    "contract ambiguous",
    "Resolve ambiguity that affects outcomes."
  ],
  "048": [
    "Identify the underlying user goal",
    "A user asks for PDF output to submit records elsewhere.",
    "goal",
    "Ask what the submission system accepts and what blocks the user.",
    "feature",
    "Assume a PDF is the only possible solution.",
    "goal explored",
    "goal unknown",
    "Understand the objective and obstacle before choosing a feature."
  ],
  "049": [
    "Design actionable error recovery",
    "A form has an invalid field while other values are valid.",
    "recover",
    "Identify the invalid field and retain other form values.",
    "reset",
    "Clear the form and display a generic error.",
    "recovery path visible",
    "recovery path absent",
    "Accessible errors explain correction and preserve valid work."
  ],
  "050": [
    "Manage expectations honestly",
    "Export is unavailable; CSV is supported.",
    "honest",
    "State the limitation and explain the CSV workaround.",
    "promise",
    "Promise unsupported export functionality.",
    "capability accurate",
    "capability overstated",
    "Represent actual available capabilities accurately."
  ],
  "051": [
    "Measure the user outcome",
    "A simpler form is intended to increase completed submissions.",
    "measure",
    "Compare completion rate against a suitable baseline.",
    "vanity",
    "Count unrelated page views without measuring completion.",
    "goal-linked metric",
    "goal-linked metric absent",
    "Choose evidence tied to the actual objective."
  ],
  "052": [
    "Follow a bug through closure",
    "A reported bug has been fixed in code.",
    "verify",
    "Add a regression, verify deployment and communicate evidence.",
    "close",
    "Close the issue before verifying the fix.",
    "closure evidence",
    "closure unverified",
    "Confirm the resolution and communicate evidence."
  ],
  "053": [
    "Protect data while diagnosing",
    "A bug can be reproduced without personal accounts or tokens.",
    "safe",
    "Use a synthetic test account and redact tokens.",
    "expose",
    "Paste real tokens and account data into a shared report.",
    "data minimized",
    "unnecessary exposure",
    "Use synthetic or authorized redacted examples."
  ],
  "054": [
    "Limit rollout exposure",
    "A risky feature is ready for controlled evaluation.",
    "cohort",
    "Enable for a small agreed cohort, monitor and keep recovery.",
    "all",
    "Enable for everyone without monitoring or recovery.",
    "controlled exposure",
    "uncontrolled exposure",
    "Limit exposure and monitor relevant health with recovery options."
  ],
  "055": [
    "Provide reproducible handover",
    "A task has a failing test and a follow-up owner.",
    "context",
    "Record setup, reproduction, evidence, risks and owner.",
    "vague",
    "Say the task is unfinished without reproducible details.",
    "handover actionable",
    "handover incomplete",
    "Document current state and next action so another person can resume."
  ]
};
function professionalCase(id,input) {
 const [title,scenario,a,actionA,b,actionB,outcomeA,outcomeB,lesson]=professionalCases[id];
 const selected=choice(input.action,[a,b]),first=selected===a;
 return {frames:[
   step("Read the hypothetical work situation",scenario,{Focus:title}),
   step("Compare the selected action",lesson,{Action:first?actionA:actionB,Alternative:first?actionB:actionA}),
   step("Inspect what the action establishes","This fixture shows the stated evidence or process consequence. It is formative feedback, not an interview score.",{Consequence:first?outcomeA:outcomeB,"Alternative consequence":first?outcomeB:outcomeA})
 ],result:first?outcomeA:outcomeB};
}
const professionalModels=Object.fromEntries(Object.keys(professionalCases).map(id=>["interviewCase"+id,input=>professionalCase(id,input)]));
export const interviewModels={...professionalModels,pairContract,pairBaseline,shippingFeasibility,interviewPrefixInvariant,maxEarliest,safeSquare,pivotComparisons,storageAccounting,stackDepth,dynamicAppend,nestedDimensions,shrinkTie,firstDivergence,regressionLengths};
