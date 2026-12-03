// Formative simulation only. No grading authority, persistence, arbitrary code execution or mastery writes.
export function controls(kind) {
  if(kind==="sum")return [{key:"start",label:"Start",min:0,max:6,initial:1},{key:"end",label:"Upper boundary",min:0,max:12,initial:5},{key:"stride",label:"Increment",min:1,max:3,initial:1}];
  if(kind==="count")return [{key:"size",label:"Array length",min:2,max:9,initial:6},{key:"threshold",label:"Threshold",min:0,max:12,initial:5},{key:"seed",label:"Array variation",min:0,max:9,initial:2}];
  if(kind==="search")return [{key:"size",label:"Sorted array length",min:2,max:10,initial:7},{key:"target",label:"Search target",min:0,max:22,initial:8},{key:"offset",label:"First array value",min:0,max:3,initial:0}];
  throw Error("Unknown lab");
}

function inputs(kind,raw={}) {
  return Object.fromEntries(controls(kind).map(c=>{const v=raw[c.key]??c.initial;if(!Number.isInteger(v)||v<c.min||v>c.max)throw Error("Invalid "+c.key);return [c.key,v]}));
}

function program(kind,p,mutation="reference") {
  const v=name=>({var:name}),b=(op,a,c)=>({op,a,b:c}),idx=(a,i)=>({index:[a,i]});
  const set=(name,value,line)=>({type:"set",name,value,line});
  const branch=(test,yes,no,line)=>({type:"branch",test,yes,no,line});
  const jump=(to,line)=>({type:"jump",to,line});
  const stop=(value,line)=>({type:"stop",value,line});
  const mutations={
    sum:[{id:"exclusive",label:"excludes the upper boundary"},{id:"overwrite",label:"replaces rather than accumulates"},{id:"skip",label:"skips the first iteration"}],
    count:[{id:"strict",label:"excludes values equal to the threshold"},{id:"overwrite",label:"resets the count instead of accumulating"},{id:"skip",label:"skips array index zero"}],
    search:[{id:"exclusive",label:"stops before checking a single remaining element"},{id:"reverse",label:"eliminates the wrong half"},{id:"skip",label:"starts after array index zero"}]
  }[kind];
  if(!mutations||mutation!=="reference"&&!mutations.some(m=>m.id===mutation))throw Error("Unknown mutation");
  if(kind==="sum"){
    const op=mutation==="exclusive"?"<":"<=";
    return {title:"Loop boundary & accumulation",skill:"Loop reasoning",prompt:"What is the final value of sum?",initial:{start:p.start,end:p.end,stride:p.stride},mutations,code:[
      set("sum",0,"sum = 0"),
      set("i",mutation==="skip"?b("+",v("start"),v("stride")):v("start"),mutation==="skip"?"i = start + stride":"i = start"),
      branch(b(op,v("i"),v("end")),3,6,"WHILE i "+op+" end"),
      set("sum",mutation==="overwrite"?v("i"):b("+",v("sum"),v("i")),mutation==="overwrite"?"  sum = i":"  sum = sum + i"),
      set("i",b("+",v("i"),v("stride")),"  i = i + stride"),
      jump(2,"END WHILE"),stop(v("sum"),"RETURN sum")]};
  }
  if(kind==="count"){
    const array=Array.from({length:p.size},(_,i)=>(p.seed+7*i+3*i*i)%13);
    const op=mutation==="strict"?">":">=";
    return {title:"Count qualifying array values",skill:"Array traversal",prompt:"How many array values meet the threshold?",initial:{array,n:array.length,threshold:p.threshold},mutations,code:[
      set("count",0,"count = 0"),set("i",mutation==="skip"?1:0,mutation==="skip"?"i = 1":"i = 0"),
      branch(b("<",v("i"),v("n")),3,7,"WHILE i < n"),
      branch(b(op,idx(v("array"),v("i")),v("threshold")),4,5,"  IF array[i] "+op+" threshold"),
      set("count",mutation==="overwrite"?1:b("+",v("count"),1),mutation==="overwrite"?"    count = 1":"    count = count + 1"),
      set("i",b("+",v("i"),1),"  i = i + 1"),jump(2,"END WHILE"),stop(v("count"),"RETURN count")]};
  }
  const array=Array.from({length:p.size},(_,i)=>p.offset+2*i);
  const op=mutation==="exclusive"?"<":"<=";
  return {title:"Binary search — eliminate the right range",skill:"Binary search",prompt:"What index is returned? Use -1 if absent.",initial:{array,n:array.length,target:p.target},mutations,code:[
    set("lo",mutation==="skip"?1:0,mutation==="skip"?"lo = 1":"lo = 0"),set("hi",b("-",v("n"),1),"hi = n - 1"),
    branch(b(op,v("lo"),v("hi")),3,9,"WHILE lo "+op+" hi"),
    set("mid",b("floorDiv",b("+",v("lo"),v("hi")),2),"  mid = floor((lo + hi) / 2)"),
    branch(b("==",idx(v("array"),v("mid")),v("target")),10,5,"  IF array[mid] == target: RETURN mid"),
    branch(b(mutation==="reverse"?">":"<",idx(v("array"),v("mid")),v("target")),6,7,mutation==="reverse"?"  IF array[mid] > target":"  IF array[mid] < target"),
    {type:"setJump",name:"lo",value:b("+",v("mid"),1),to:8,line:"    lo = mid + 1"},
    set("hi",b("-",v("mid"),1),"  ELSE hi = mid - 1"),
    jump(2,"END WHILE"),stop(-1,"RETURN -1"),stop(v("mid"),"RETURN mid")]};
}

function evaluate(e,vars) {
  if(typeof e==="number")return e;
  if("var" in e){if(!Object.hasOwn(vars,e.var))throw Error("Undefined variable: "+e.var);return vars[e.var]}
  if("index" in e){const [a,i]=e.index.map(x=>evaluate(x,vars));if(!Array.isArray(a)||!Number.isInteger(i)||i<0||i>=a.length)throw Error("Index out of bounds");return a[i]}
  const a=evaluate(e.a,vars),b=evaluate(e.b,vars);
  switch(e.op){case "+":return a+b;case "-":return a-b;case "<":return a<b;case "<=":return a<=b;case ">":return a>b;case ">=":return a>=b;case "==":return a===b;case "floorDiv":if(b===0)throw Error("Division by zero");return Math.floor(a/b);default:throw Error("Unsupported operator")}
}

function describe(e,vars) {
  if(typeof e==="number")return String(e);
  if("var" in e)return e.var+" ("+String(vars[e.var])+")";
  if("index" in e){const i=evaluate(e.index[1],vars);return "array["+i+"] ("+evaluate(e,vars)+")"}
  return describe(e.a,vars)+" "+(e.op==="floorDiv"?"DIV":e.op)+" "+describe(e.b,vars);
}

function execute(spec) {
  let vars={...spec.initial},pc=0;
  const frames=[{line:-1,next:0,vars:{...vars},event:"ready",detail:"Initial inputs",changed:[]}];
  for(let t=0;t<256;t++){
    const ins=spec.code[pc];if(!ins)throw Error("Invalid control flow");
    const line=pc;let changed=[],event=ins.type,detail="",result;
    if(ins.type==="set"||ins.type==="setJump"){
      const value=evaluate(ins.value,vars);detail=ins.name+" = "+describe(ins.value,vars)+" → "+value;vars={...vars,[ins.name]:value};changed=[ins.name];pc=ins.type==="setJump"?ins.to:pc+1;
    }else if(ins.type==="branch"){
      const yes=evaluate(ins.test,vars);if(typeof yes!=="boolean")throw Error("Invalid condition");detail=describe(ins.test,vars)+" → "+(yes?"true":"false");pc=yes?ins.yes:ins.no;
    }else if(ins.type==="jump"){pc=ins.to;detail="Continue at line "+(pc+1)}
    else if(ins.type==="stop"){result=evaluate(ins.value,vars);detail="Return "+result;pc=-1}
    else throw Error("Unknown instruction");
    frames.push({line,next:pc,vars:{...vars},event,detail,changed,...(ins.type==="stop"?{result}:{})});
    if(ins.type==="stop")return {frames,result};
  }
  throw Error("Instruction budget exceeded");
}

export function buildLab(kind,raw={},mutation="reference") {
  const params=inputs(kind,raw),spec=program(kind,params,mutation),run=execute(spec);
  return {kind,params,mutation,title:spec.title,skill:spec.skill,prompt:spec.prompt,code:spec.code.map(x=>x.line),frames:run.frames,result:run.result,mutations:spec.mutations};
}

function firstDivergence(a,b) {
  for(let i=1;i<Math.min(a.frames.length,b.frames.length);i++){
    const x=a.frames[i],y=b.frames[i];
    if(x.next!==y.next||JSON.stringify(x.vars)!==JSON.stringify(y.vars)||x.result!==y.result)return {index:i,reference:x,alternative:y};
  }
  return null;
}

export function diagnose(lab,answer) {
  if(typeof answer!=="number"||!Number.isFinite(answer)||!Number.isInteger(answer))throw Error("Enter an integer");
  if(answer===lab.result)return {correct:true,hypotheses:[],message:"Your prediction matches this execution. A new input is needed to test whether the reasoning transfers.",discriminator:null};
  const hypotheses=lab.mutations.filter(m=>m.id!==lab.mutation).map(m=>({...m,run:buildLab(lab.kind,lab.params,m.id)})).filter(m=>m.run.result===answer);
  const primary=hypotheses[0],divergence=primary?firstDivergence(lab,primary.run):null;
  return {correct:false,hypotheses:hypotheses.map(({id,label})=>({id,label})),divergence,message:hypotheses.length===0?"This prediction does not match the modeled alternatives. Explain how you reached it; a single wrong number is not a diagnosis.":hypotheses.length>1?"Several reasoning models produce your answer. Use a contrasting input before deciding which explains your reasoning.":"Your prediction is consistent with a model that "+primary.label+". That is a hypothesis, not a confirmed misconception.",discriminator:nextChallenge(lab,hypotheses.map(m=>m.id))};
}

export function nextChallenge(lab,hypotheses=[]) {
  const cs=controls(lab.kind),candidates=[];
  for(const c of cs)for(let n=c.min;n<=c.max;n++){if(n!==lab.params[c.key])candidates.push({...lab.params,[c.key]:n})}
  for(let k=0;k<24;k++){const p=Object.fromEntries(cs.map((c,j)=>[c.key,c.min+((k*(j*2+3)+j+1)%(c.max-c.min+1))]));if(JSON.stringify(p)!==JSON.stringify(lab.params))candidates.push(p)}
  let best=null,bestScore=-1;
  for(const p of candidates){
    const run=buildLab(lab.kind,p,lab.mutation),outcomes=[run.result,...hypotheses.map(id=>buildLab(lab.kind,p,id).result)];
    const score=new Set(outcomes).size*10+(outcomes[0]!==lab.result?1:0);
    if(score>bestScore){bestScore=score;best={params:p,distinguishes:new Set(outcomes).size>1}}
  }
  return best;
}

export function contextualHint(lab,cursor,attempt,level=1) {
  const frame=lab.frames[Math.max(0,Math.min(cursor,lab.frames.length-1))];
  if(attempt?.divergence&&level>=2){const d=attempt.divergence;return "Compare line "+(d.reference.line+1)+": the reference continues at "+(d.reference.next<0?"return":"line "+(d.reference.next+1))+". Your matching alternative takes "+(d.alternative.next<0?"return":"line "+(d.alternative.next+1))+". What changes in the state?"}
  const next=lab.code[frame.next];
  if(frame.next<0)return "The trace has ended. Try a contrasting input and predict before stepping.";
  if(level===1)return "Inspect line "+(frame.next+1)+": "+next+". Which existing values determine what happens next?";
  return "Current state: "+Object.entries(frame.vars).filter(([,v])=>!Array.isArray(v)).map(([k,v])=>k+"="+v).join(", ")+". Apply only the next instruction, then check your prediction.";
}

// Within-session formative evidence only: one unassisted first prediction per distinct input.
export function modelFromObservations(kind,observations) {
  const reference=buildLab(kind);
  const models=[{id:"reference",label:"reference execution"},...reference.mutations];
  const firstByInput=new Map();
  for(const observation of observations){
    if(observation.kind!==kind||!Number.isSafeInteger(observation.answer))continue;
    const p=inputs(kind,observation.params),key=JSON.stringify(p);
    if(!firstByInput.has(key))firstByInput.set(key,{...observation,params:p});
  }
  const usable=[...firstByInput.values()].filter(o=>!o.assisted);
  const fits=models.map(m=>({...m,matches:usable.filter(o=>buildLab(kind,o.params,m.id).result===o.answer).length}));
  // Keep multiple candidates, including the reference. No Bayesian mastery claims.
  // A mismatch can also be a slip, so show support counts rather than asserting diagnosis.
  const best=Math.max(...fits.map(m=>m.matches));
  return {observations:usable.length,models:fits,leading:usable.length?fits.filter(m=>m.matches===best&&best>0):[],unexplained:usable.filter(o=>!models.some(m=>buildLab(kind,o.params,m.id).result===o.answer)).length};
}

export function selectContrast(lab,observations) {
  const state=modelFromObservations(lab.kind,observations);
  const seen=new Set(observations.filter(o=>o.kind===lab.kind).map(o=>JSON.stringify(inputs(lab.kind,o.params))));
  seen.add(JSON.stringify(lab.params));
  const cs=controls(lab.kind),candidateParams=[];
  const expand=(i,p)=>{if(i===cs.length){if(!seen.has(JSON.stringify(p)))candidateParams.push(p);return}const c=cs[i];for(let n=c.min;n<=c.max;n++)expand(i+1,{...p,[c.key]:n})};
  expand(0,{});
  const candidates=state.leading.length?state.leading.map(m=>m.id):["reference",...lab.mutations.map(m=>m.id)];
  const compare=[...new Set(["reference",...candidates])];
  let best=null,score=-Infinity;
  for(const p of candidateParams){
    const outcomes=compare.map(id=>buildLab(lab.kind,p,id).result);
    let pairwise=0;for(let i=0;i<outcomes.length;i++)for(let j=i+1;j<outcomes.length;j++)if(outcomes[i]!==outcomes[j])pairwise++;
    const changed=cs.filter(c=>p[c.key]!==lab.params[c.key]).length;
    const s=pairwise*100+(outcomes[0]!==lab.result?10:0)-changed;
    if(s>score){score=s;best={params:p,distinguishes:pairwise>0}}
  }
  return best;
}
