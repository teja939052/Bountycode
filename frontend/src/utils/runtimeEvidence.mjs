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
// Async trace and execution responses are only usable for the exact editor
// snapshot that created them. Callers update their current identity during
// render so this guard also covers the interval before a cleanup effect runs.
export function isCurrentEvidenceRequest(requestIdentity,currentIdentity){
 return typeof requestIdentity==="string"&&requestIdentity===currentIdentity;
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
 // Only recognize known guest entry filenames, not arbitrary header or library locations.
 const pattern=language==="python"?/File "(?:<string>|<stdin>|(?:[^"\n]*\/)?main\.py)", line (\d+)/g:
 language==="java"?/(?:^|\n)\s*(?:[^:\n]*\/)?Main\.java:(\d+):/g:
 new RegExp("(?:^|\\n)\\s*(?:[^:\\n]*\\/)?(?:main|source|program)\\."+(language==="c"?"c":"(?:cpp|cc|cxx)")+":(\\d+):","g");
 const lines=[...msg.matchAll(pattern)].map(m=>Number(m[1])).filter(n=>Number.isSafeInteger(n)&&n>=1&&n<=code.split("\n").length);
 const line=lines.length?(language==="python"?lines.at(-1):lines[0]):null;
 return {kind,hint,line,source:"browser-practice",verified:false};
}
