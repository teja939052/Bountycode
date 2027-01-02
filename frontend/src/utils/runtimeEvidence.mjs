// Browser observations are formative only, never evidence of grading or runtime variables.
const languages=new Set(["c","cpp","python","java"]);
const phases=new Set(["connecting","downloading","verifying","initializing","compiling","executing","completed","cancelled","failed"]);
export const MAX_OUTPUT=65536;
export function normalizeRuntimePhase(value){
 return value==="running"?"executing":phases.has(value)?value:null;
}
export function runtimeProfile(message,language){
 if(!message||message.language!==language||!languages.has(language)||!message.phases||typeof message.phases!=="object"||Array.isArray(message.phases))return null;
 const pairs=Object.entries(message.phases);
 if(pairs.length>32||pairs.some(([k,v])=>!/^[A-Za-z][A-Za-z0-9_]{0,63}$/.test(k)||typeof v!=="number"||!Number.isFinite(v)||v<0||v>3600000))return null;
 return {language,phases:Object.fromEntries(pairs)};
}
export function runIdentity(language,code,stdin,cases=null){
 return JSON.stringify([language,code,stdin,cases]);
}
export function normalizeBrowserObservation(value){
 if(!value||typeof value!=="object"||Array.isArray(value))throw Error("Invalid compiler response");
 const r=value;
 if(typeof r.success!=="boolean"||typeof r.stdout!=="string"||typeof r.stderr!=="string"||!Number.isSafeInteger(r.exit_code)||typeof r.execution_time!=="number"||!Number.isFinite(r.execution_time)||r.execution_time<0||(r.compile_error!==undefined&&typeof r.compile_error!=="string"))throw Error("Invalid compiler response");
 const output_truncated=r.stdout.length>MAX_OUTPUT||r.stderr.length>MAX_OUTPUT||(r.compile_error?.length??0)>MAX_OUTPUT||r.output_truncated===true;
 return {success:r.success&&r.exit_code===0&&!r.compile_error,stdout:r.stdout.slice(0,MAX_OUTPUT),stderr:r.stderr.slice(0,MAX_OUTPUT),
  compile_error:r.compile_error?.slice(0,MAX_OUTPUT),exit_code:r.exit_code,execution_time:r.execution_time,output_truncated,source:"browser-practice",verified:false};
}
export function canCompareObservation(result){
 return result?.source==="browser-practice"&&result.verified===false&&result.success===true&&result.output_truncated===false;
}
export function diagnoseObservation(result,language,code){
 if(!result||!languages.has(language)||typeof code!=="string")return null;
 const msg=String(result.compile_error||result.stderr||"").slice(0,MAX_OUTPUT);
 let kind="runtime",hint="Inspect the reported error and reduce the input to a small reproducible case.";
 if(result.output_truncated) {kind="output_limit";hint="The displayed output is incomplete. Reduce output before comparing it with the expected result.";}
 else if(result.exit_code===124){kind="timeout";hint="Check loop termination, recursion base cases and the input size. A timeout alone does not identify the cause.";}
 else if(result.compile_error){kind="compile";hint="Read the first compiler diagnostic, inspect the surrounding statement, and rebuild.";}
 else if(result.success)return null;
 // Only recognize known guest entry filenames, not arbitrary header or
 // library locations. Order is the actual report order, not inferred causality.
 const pattern=language==="python"?/File "(?:<string>|<stdin>|<student>|(?:[^"\n]*\/)?main\.py)", line (\d+)/g:
 language==="java"?/(?:^|\n)\s*(?:[^:\n]*\/)?Main\.java:(\d+):(?:(\d+):)?|\b(?:[\w.$]+)\(Main\.java:(\d+)\)/g:
 new RegExp("(?:^|\\n)\\s*(?:[^:\\n]*\\/)?(?:main|source|program)\\."+(language==="c"?"c":"(?:cpp|cc|cxx)") + ":(\\d+):(?:(\\d+):)?","g");
 const sourceLines=code.split("\n"),locations=[];
 for(const match of msg.matchAll(pattern)){
  const line=Number(match[1]??match[3]),column=Number(match[2]);
  if(!Number.isSafeInteger(line)||line<1||line>sourceLines.length)continue;
  const loc={line,column:Number.isSafeInteger(column)&&column>=1&&column<=sourceLines[line-1].length+1?column:null};
  // Keep repeated recursive frames, but bound the report.
  if(locations.length<12)locations.push(loc);
 }
 const line=locations.length?(language==="python"?locations.at(-1).line:locations[0].line):null;
 const reportedType=language==="python"?msg.match(/(?:^|\n)([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception))(?::|\s*$)/)?.[1]:
  language==="java"?msg.match(/(?:Exception in thread "[^"\n]+" |Caused by:\s*)([\w.$]+)(?::|\s|$)/)?.[1]:undefined;
 // Specific guidance is keyed to an explicitly reported exception, never a
 // guessed misconception or a claim that the suggested cause is proven.
 const simple=reportedType?.split(".").at(-1);
 const specific={
  ZeroDivisionError:"Inspect the divisor at the reported line. Test a nonzero value and the zero case.",
  IndexError:"Inspect the index and the collection length at the reported line.",
  ArrayIndexOutOfBoundsException:"Inspect the array length and index at the reported line.",
  NameError:"Check the reported name, scope and whether its definition ran.",
  UnboundLocalError:"Check which branch assigns the local variable before it is read.",
  TypeError:"Inspect the operand or argument types at the reported operation.",
  NullPointerException:"Inspect the reference used at the reported line; check when it is initialized.",
  NumberFormatException:"Check the input string against the required numeric format.",
  ValueError:"Check the accepted values or input format of the reported operation.",
 }[simple??""];
 return {kind,hint:kind==="runtime"?(specific??hint):hint,line,locations,reportedType:reportedType?.slice(0,100),source:"browser-practice",verified:false};
}

/*
 * Project the existing runtime-v1 event protocol, identically for Quick and Full
 * transports. A limited prefix is not a complete trace. Reject malformed events
 * rather than silently dropping an event and thereby inventing adjacency.
 * A source line bound constrains locations; it does not prove AST attribution.
 */
const TRACE_KINDS = new Set(["allocation","loop-check","memory-read","variable-write","output","operation","call","diagnostic","complete"]);
export const MAX_RUNTIME_EVENTS = 256;

// Only exact-source, bounded, parent-before-child parser evidence. A malformed
// AST is omitted independently; it must not invalidate actual runtime events.
function normalizeParsedSyntax(raw,sourceCode){
 if(typeof sourceCode!=="string"||sourceCode.length>65536||!raw||
    raw.version!=="bountyforge-parsed-ast-v1"||raw.evidence!=="parsed-ast"||
    raw.language!=="python"||raw.parser!=="CPython ast"||raw.sourceLength!==sourceCode.length||
    typeof raw.truncated!=="boolean"||!Array.isArray(raw.nodes)||raw.nodes.length<1||raw.nodes.length>256)return undefined;
 let hash=2166136261;for(let i=0;i<sourceCode.length;i++){hash^=sourceCode.charCodeAt(i);hash=Math.imul(hash,16777619);}
 if(raw.sourceHash!==(hash>>>0).toString(16).padStart(8,"0"))return undefined;
 const lines=sourceCode.split(/\r\n|\r|\n/),nodes=[],depth=[];
 const coordinate=(line,col)=>{
  if(!Number.isSafeInteger(line)||line<1||line>lines.length||!Number.isSafeInteger(col)||col<1||col>lines[line-1].length+1)return false;
  // Never accept an end/start in the middle of a surrogate pair.
  const ch=lines[line-1].charCodeAt(col-1),previous=lines[line-1].charCodeAt(col-2);
  return !(ch>=0xdc00&&ch<=0xdfff&&previous>=0xd800&&previous<=0xdbff);
 };
 for(const n of raw.nodes){
  const id=nodes.length;
  if(!n||n.id!==id||typeof n.kind!=="string"||!/^\w{1,64}$/.test(n.kind)||
     typeof n.field!=="string"||!/^[A-Za-z_]\w{0,47}(?:\[\d{1,6}\])?$/.test(n.field)||
     (id===0?n.kind!=="Module"||n.parent!==null||n.field!=="root":!Number.isSafeInteger(n.parent)||n.parent<0||n.parent>=id))return undefined;
  depth[id]=id===0?0:depth[n.parent]+1;if(depth[id]>32)return undefined;
  let span;
  if(n.span!==undefined){
   if(!n.span||typeof n.span!=="object")return undefined;
   const {startLine,startColumn,endLine,endColumn}=n.span;
   if(!coordinate(startLine,startColumn)||!coordinate(endLine,endColumn)||endLine<startLine||endLine===startLine&&endColumn<startColumn)return undefined;
   span={startLine,startColumn,endLine,endColumn};
  }
  nodes.push({id,parent:n.parent,field:n.field,kind:n.kind,...(span?{span}:{})});
 }
 return {version:"bountyforge-parsed-ast-v1",evidence:"parsed-ast",language:"python",parser:"CPython ast",sourceHash:raw.sourceHash,sourceLength:sourceCode.length,truncated:raw.truncated,nodes};
}

export function normalizeRuntimeTrace(value, sourceCode) {
 const raw=value && typeof value==="object" && !Array.isArray(value) ? value.trace : undefined;
 if(!raw || typeof raw!=="object" || Array.isArray(raw) ||
    raw.version!=="bountyforge-runtime-v1" || raw.evidence!=="runtime-trace" ||
    typeof raw.complete!=="boolean" || typeof raw.truncated!=="boolean" ||
    typeof raw.executionMs!=="number" || !Number.isFinite(raw.executionMs) || raw.executionMs<0 ||
    !Array.isArray(raw.events) || !raw.events.length) return undefined;
 const maxLine=typeof sourceCode==="string" ? sourceCode.split(/\r\n|\r|\n/).length : Infinity;
 let truncated=raw.truncated || raw.events.length>MAX_RUNTIME_EVENTS;
 const events=[],seen=new Set();
 for(const item of raw.events.slice(0,MAX_RUNTIME_EVENTS)){
  if(!item || typeof item!=="object" || Array.isArray(item) ||
     typeof item.id!=="string" || !item.id.trim() || item.id.length>120 || seen.has(item.id) ||
     !TRACE_KINDS.has(item.kind) || typeof item.label!=="string" || item.evidence!=="runtime-trace" ||
     (item.line!==undefined && (!Number.isSafeInteger(item.line) || item.line<1 || item.line>maxLine))) return undefined;
  seen.add(item.id);
  if(item.label.length>180) truncated=true;
  let payload;
  if(item.payload!==undefined){
   if(item.payload && typeof item.payload==="object" && !Array.isArray(item.payload)){
    const pairs=Object.entries(item.payload);
    const accepted=pairs.slice(0,16).filter(([key,value])=>
      /^[A-Za-z_][A-Za-z0-9_.-]{0,63}$/.test(key) &&
      !["__proto__","constructor","prototype"].includes(key) &&
      ((typeof value==="string" && value.length<=240) ||
       (typeof value==="number" && Number.isFinite(value) && Math.abs(value)<=1_000_000_000)));
    if(accepted.length!==pairs.length) truncated=true;
    if(accepted.length) payload=Object.fromEntries(accepted);
   }else truncated=true;
  }
  events.push({id:item.id,kind:item.kind,label:item.label.slice(0,180),evidence:"runtime-trace",
    ...(item.line!==undefined?{line:item.line}:{}),...(payload?{payload}:{})});
 }
 const parsedSyntax=normalizeParsedSyntax(raw.parsedSyntax,sourceCode);
 return {version:"bountyforge-runtime-v1",evidence:"runtime-trace",complete:raw.complete&&!truncated,
  truncated,executionMs:raw.executionMs,events,...(parsedSyntax?{parsedSyntax}:{})};
}

/** A trace belongs to the submitted draft revision, not just equal text.
 * A later edit (including edit-and-revert) invalidates replay attachment. */
export function traceForActiveDraft(result, sourceCode, submittedRevision, activeRevision) {
 if(!Number.isSafeInteger(submittedRevision)||submittedRevision<0||submittedRevision!==activeRevision)return undefined;
 return normalizeRuntimeTrace(result,sourceCode);
}

// Observed control-flow projection for validated runtime events. Consecutive
// line callbacks within one recorded activation are evidence of a transition
// between callbacks, not a static CFG edge or proof of an expression executing.
// A call/resume or return/yield discards continuity for that activation.
export function observedLinePath(events,index) {
 const latest=new Map(),visits=[],edges=new Map();
 if(!Array.isArray(events)||!Number.isSafeInteger(index)||index<0)return {visits,edges:[]};
 for(let step=0;step<=index&&step<events.length&&step<MAX_RUNTIME_EVENTS;step++){
  const event=events[step],p=event?.payload;
  if(event?.evidence!=="runtime-trace"||typeof p?.frame!=="string"||typeof p.function!=="string")continue;
  if((event.kind==="call"&&p.phase==="call-or-resume")||(event.kind==="operation"&&p.phase==="return-or-yield")){
   latest.delete(p.frame);continue;
  }
  if(event.kind!=="operation"||p.phase!=="line-before"||!Number.isSafeInteger(event.line)||event.line<1)continue;
  const previous=latest.get(p.frame);
  const visit={step,line:event.line,frame:p.frame,functionName:p.function};
  if(previous?.functionName===p.function){
   visit.fromLine=previous.line;
   const key=JSON.stringify([p.frame,p.function,previous.line,event.line]);
   const edge=edges.get(key);
   edges.set(key,{frame:p.frame,functionName:p.function,fromLine:previous.line,toLine:event.line,count:(edge?.count??0)+1,lastStep:step});
  }
  visits.push(visit);latest.set(p.frame,visit);
 }
 return {visits,edges:[...edges.values()].sort((a,b)=>b.lastStep-a.lastStep)};
}

// Ephemeral user-pinned observation, not a hidden solution, a trusted grade,
// or a trace comparison. Do not accept truncated/terminated/foreign results.
export function capturePracticeRun(language,code,stdin,result){
 if(!languages.has(language)||typeof code!=="string"||code.length>120000||typeof stdin!=="string"||stdin.length>50000||
    result?.source!=="browser-practice"||result.verified!==false||result.output_truncated!==false||
    result.exit_code===124||result.engine==="quick"||result.engine==="server")return null;
 let observed;
 try{observed=normalizeBrowserObservation(result);}catch{return null;}
 if(observed.output_truncated)return null;
 return {language,code,stdin,stdout:observed.stdout,stderr:observed.stderr,compileError:observed.compile_error??"",exitCode:observed.exit_code,success:observed.success};
}
// Exact captured text (including whitespace/line endings). Code-point and LF
// coordinates refer to the compared stream, never a source line or chronology.
export function compareCapturedRuns(reference,current){
 if(!reference||!current)return {kind:"unavailable"};
 if(reference.language!==current.language||reference.stdin!==current.stdin)return {kind:"different-input"};
 for(const [field,label] of [["stdout","stdout"],["stderr","stderr"],["compileError","compiler diagnostic"]]){
  const a=Array.from(reference[field]),b=Array.from(current[field]);let offset=0,line=1,column=1;
  while(offset<a.length&&offset<b.length&&a[offset]===b[offset]){
   if(a[offset]==="\n"){line++;column=1;}else column++;
   offset++;
  }
  if(offset!==a.length||offset!==b.length)return {kind:"stream-difference",stream:label,line,column,offset,reference:a[offset]??null,current:b[offset]??null};
 }
 if(reference.exitCode!==current.exitCode||reference.success!==current.success)
  return {kind:"status-difference",reference:`${reference.success?"success":"failure"} (exit ${reference.exitCode})`,current:`${current.success?"success":"failure"} (exit ${current.exitCode})`};
 return {kind:"match"};
}
