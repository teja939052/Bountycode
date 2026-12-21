// Pure shared cursor, hints, and safe state differences. No grading or execution.
export function clampCursor(position,length){
 if(!Number.isSafeInteger(length)||length<=0)return 0;
 return Math.min(length-1,Math.max(0,Number.isFinite(position)?Math.trunc(position):0));
}
export function nextCursor(position,length,delta){
 return clampCursor(clampCursor(position,length)+(Number.isFinite(delta)?Math.trunc(delta):0),length);
}
export function revealHints(hints,count){
 if(!Array.isArray(hints))return [];
 return hints.filter(h=>typeof h==="string"&&h.trim()).slice(0,20).slice(0,Math.max(0,Number.isFinite(count)?Math.trunc(count):0));
}
export function changedCells(before,after){
 const prior=new Map();
 // Duplicate labels are legitimate in relations. Match by label occurrence.
 for(const c of before){const queue=prior.get(c.label)||[];queue.push(c.value);prior.set(c.label,queue);}
 return after.map(c=>({...c,active:(prior.get(c.label)||[]).shift()!==c.value}));
}
// Compare adjacent immutable snapshots by occurrence, not just by variable name.
export function snapshotDelta(before,after){
 const queues=new Map();
 for(const c of before){const q=queues.get(c.label)||[];q.push(c.value);queues.set(c.label,q);}
 const changes=[];
 for(const c of after){
  const q=queues.get(c.label);
  if(!q||!q.length){changes.push({label:c.label,kind:"added",before:null,after:c.value});continue;}
  const old=q.shift();
  if(old!==c.value)changes.push({label:c.label,kind:"changed",before:old,after:c.value});
 }
 for(const [label,q] of queues)for(const old of q)changes.push({label,kind:"removed",before:old,after:null});
 return changes;
}
const nonblank=(s,max)=>typeof s==="string"&&s.length<=max&&s.trim().length>0;
const distinctChoices=options=>new Set(options.map(s=>s.trim().replace(/\s+/g," ").toLowerCase())).size===options.length;
const validCells=cells=>Array.isArray(cells)&&cells.length<=100&&cells.every(c=>c&&nonblank(c.label,80)&&typeof c.value==="string"&&c.value.length<=180);
export function validGuidedLab(lab){
 if(!lab||lab.version!=="guided-trace-v1"||!nonblank(lab.title,120)||!nonblank(lab.goal,500)||!Array.isArray(lab.scenarios)||lab.scenarios.length<1||lab.scenarios.length>12)return false;
 const labels=new Set();
 for(const s of lab.scenarios){
  if(!s||!nonblank(s.label,80)||!nonblank(s.setup,500)||labels.has(s.label)||!Array.isArray(s.steps)||s.steps.length<1||s.steps.length>100)return false;
  labels.add(s.label);
  for(const st of s.steps){
   if(!st||!nonblank(st.prompt,500)||!nonblank(st.explanation,600)||!Array.isArray(st.options)||st.options.length<2||st.options.length>6||!st.options.every(o=>nonblank(o,180))||!distinctChoices(st.options)||!Number.isInteger(st.correct_index)||st.correct_index<0||st.correct_index>=st.options.length||!validCells(st.state)||!validCells(st.next_state))return false;
  }
 }
 return true;
}

 // Suggestions are keyed by an explicit reported category, not guessed from source or stderr.
export function diagnosticHints(kind){
 switch(kind){
 case "syntax":return ["Read the parser message and inspect the reported line and the preceding line.","Check delimiters, indentation and the language syntax before requesting analysis again."];
 case "compile":return ["Read the first compiler error; later messages may be consequences.","Check the reported declaration, type or syntax against the language rules, then compile again."];
 case "runtime":return ["Identify the smallest input that reproduces the reported failure.","Inspect the state near the failing operation and test one correction at a time."];
 case "output_limit":return ["Reduce the amount of printed output before comparing results.","Use a small input and print only the state needed to inspect the problem."];
 case "timeout":
 case "tle":return ["Check whether the loop or recursion makes progress on every iteration.","Compare growth in operations as input size increases; do not infer complexity from a single timeout."];
 case "mle":return ["Check the size of allocated collections and recursive call depth.","Compare memory requirements with the stated limits using a smaller input."];
 case "network":return ["Check whether the execution or analysis service is reachable.","Retry only when the connection is available; a network error is not evidence of a code defect."];
 case "validation":return ["Compare the input with the stated contract.","Check required fields, delimiters and permitted ranges."];
 default:return [];
 }
}
