// Never infer execution provenance from a response that merely contains steps.
const clean=(x,max=500)=>typeof x==="string"?x.slice(0,max):"";
function valueText(value){
 if(typeof value==="string")return value.slice(0,180);
 if(typeof value==="number"||typeof value==="boolean"||value===null)return String(value);
 if(Array.isArray(value)&&value.length<=20&&value.every(v=>v===null||["string","number","boolean"].includes(typeof v)))return JSON.stringify(value).slice(0,180);
 return "[unsupported value]";
}
function sourceStructure(raw,line,lineCount){
 if(!raw||typeof raw!=="object"||Array.isArray(raw)||line===null)return undefined;
 const {depth,end_line,parent_line,parent_kind,node_id,parent_id}=raw;
 if(!Number.isSafeInteger(depth)||depth<0||depth>500||!Number.isSafeInteger(end_line)||end_line<line||end_line>lineCount)return undefined;
 if(depth===0){
  if(parent_line!==null||parent_kind!==null)return undefined;
 }else if(!Number.isSafeInteger(parent_line)||parent_line<1||parent_line>line||typeof parent_kind!=="string"||!parent_kind.trim())return undefined;
 const ids=Number.isSafeInteger(node_id)&&node_id>=1&&node_id<=200&&
  (depth===0?parent_id===null:Number.isSafeInteger(parent_id)&&parent_id>=1&&parent_id<node_id);
 return {depth,endLine:end_line,parentLine:parent_line,parentKind:parent_kind===null?null:clean(parent_kind,80),
  ...(ids?{nodeId:node_id,parentId:parent_id}:{})};
}
function observedContext(s,line,lineCount){
 const f=s.observed_frame,stack=s.observed_stack;
 if(!Number.isSafeInteger(f)||f<1||f>640||!Array.isArray(stack)||stack.length<1||stack.length>8||
  stack.some(x=>!x||!Number.isSafeInteger(x.id)||x.id<1||x.id>640||!Number.isSafeInteger(x.line)||x.line<1||x.line>lineCount||
   typeof x.scope!=="string"||!x.scope||x.scope.length>64)||new Set(stack.map(x=>x.id)).size!==stack.length||
  stack.at(-1).id!==f||stack.at(-1).line!==line||!["line","return","exception"].includes(s.observed_event))return undefined;
 return {frameId:f,event:s.observed_event,stack:stack.map(({id,line,scope})=>({id,line,scope})),
  stackTruncated:s.observed_stack_truncated===true,
  ...(s.observed_event==="exception"&&typeof s.observed_exception==="string"?{exception:clean(s.observed_exception,80)}:{})};
}
export function normalizeTrace(raw,lineCount){
 const empty=(message,kind="unavailable")=>({kind,steps:[],output:null,message,source:"unavailable"});
 if(!raw||typeof raw!=="object")return empty("Trace response unavailable.");
 if(raw.status==="queued")return empty("Trace queued. No execution result has been returned yet.","queued");
 if(raw.success!==true){
  const d=raw.diagnostic;
  const result=empty(clean(raw.error)||"Trace unavailable.");
  if(d&&d.kind==="syntax")return {...result,diagnostic:{line:Number.isInteger(d.line)&&d.line>=1&&d.line<=lineCount?d.line:null,message:clean(d.message,240),...(Number.isSafeInteger(d.column)&&d.column>0&&d.column<=20001?{column:d.column}:{})}};
  return result;
 }
 const recorded=(raw.source==="ast_trace"||raw.source==="runtime_trace")&&raw.execution_verified===true;
 const observed=raw.source==="browser_instrumented"&&raw.execution_verified===false;
 const illustrative=raw.source==="ai_trace"&&raw.execution_verified!==true;
 const staticAnalysis=(raw.source==="static_ast"||raw.source==="static_lexical")&&raw.execution_verified===false;
 if(!recorded&&!observed&&!illustrative&&!staticAnalysis)return empty("Trace provenance is missing or unsupported.");
 if(!Array.isArray(raw.steps)||!raw.steps.length)return empty("No trace events were captured.");
 const steps=[];
 for(const s of raw.steps.slice(0,200)){
  if(!s||typeof s!=="object"||Array.isArray(s))return empty("Invalid trace event.");
  const line=Number.isInteger(s.line)&&s.line>=1&&s.line<=lineCount?s.line:null;
  const vars=s.variables??s.vars;
  const cells=!staticAnalysis&&vars&&typeof vars==="object"&&!Array.isArray(vars)?Object.entries(vars).slice(0,12).map(([label,v])=>({label:label.slice(0,80),value:valueText(v)})):[];
  const structure=raw.source==="static_ast"&&staticAnalysis?sourceStructure(s.source_structure,line,lineCount):undefined;
  const observation=observed?observedContext(s,line,lineCount):undefined;
  steps.push({line,action:clean(s.action)||clean(s.explanation)||"Trace event",explanation:clean(s.explanation),cells,...(structure?{structure}:{}),...(observation?{observation}:{})});
 }
 const complete=recorded&&raw.complete===true&&raw.truncated!==true&&raw.steps.length<=200;
 return {kind:recorded?"recorded":observed?"observed":staticAnalysis?"static":"illustrative",source:raw.source,steps,
  output:(recorded||observed)&&typeof (raw.stdout??raw.output)==="string"?clean(raw.stdout??raw.output,12000):null,
  guestError:observed&&typeof raw.guest_error==="string"?clean(raw.guest_error,80):undefined,
  guestStderr:observed&&typeof raw.guest_stderr==="string"?clean(raw.guest_stderr,3000):undefined,
  message:observed?"Instrumented browser practice — line events show state before execution. Not tamper-proof or verified grading evidence.":recorded?(complete?"Recorded execution events.":"Recorded events; completeness has not been established."):staticAnalysis?(raw.source==="static_lexical"?"Lexical source landmarks — not an AST, execution order or runtime values.":"Static AST structure — not execution order or runtime values."):"Illustrative AI analysis — not measured execution, output or proof of correctness.",
  truncated:raw.truncated===true||raw.steps.length>200};
}
