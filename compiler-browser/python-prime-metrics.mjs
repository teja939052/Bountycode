// Prepared samples are actual fresh, single-use interpreters, never a previous
// student's globals. Preparation is excluded only if readiness preceded Run.
export const PYTHON_WARM_PREFIX="python:prepared ";
export const pythonWarmInput=i=>i%2===0?-1000-i:1000+i;
const finite=n=>typeof n==="number"&&Number.isFinite(n)&&n>=0;
export function assertPythonReadyProfile(profile){
  if(profile?.pythonReadyAtRun!==1||profile.pythonPendingAtRun!==0||profile.pythonColdAtRun!==0||
     !finite(profile.runtimeInitializationMs)||!finite(profile.pythonInitializationTotalMs)||
     !finite(profile.pythonLoaderImportMs)||!finite(profile.pythonLoadPyodideMs))throw Error("Python interpreter was not observed ready before Run");
}
export function summarizePythonWarm(evidence,count,targetMs=250){
  if(!Number.isSafeInteger(count)||count<20||count>100||!finite(targetMs)||targetMs===0)throw Error("Invalid Python prepared-speed gate");
  const rows=evidence.filter(r=>r.label.startsWith(PYTHON_WARM_PREFIX)),unique=new Set(),times=[];
  for(const row of rows){
    const i=Number(row.label.slice(PYTHON_WARM_PREFIX.length));
    if(!Number.isSafeInteger(i)||i<1||i>count||row.label!==PYTHON_WARM_PREFIX+i||unique.has(i))continue;
    unique.add(i);
    try{assertPythonReadyProfile(row.profile);}catch{continue;}
    if(row.language==="python"&&row.pass===true&&row.result?.success===true&&row.result.exit_code===0&&
       row.result.stdout?.trim()===String(pythonWarmInput(i)+1)&&finite(row.browserRunMs))times.push(row.browserRunMs);
  }
  times.sort((a,b)=>a-b);
  const complete=rows.length===count&&unique.size===count&&times.length===count;
  const q=p=>complete?times[Math.ceil(p*count)-1]:null;
  return {metric:"browser-message-run-to-result-ms",scheduler:"pristine Python interpreter ready before Run / changed stdin",
    scheduled:count,attempted:rows.length,qualified:times.length,complete,p50Ms:q(.5),p95Ms:q(.95),maxMs:complete?times.at(-1):null,
    targetMs,speedPass:complete&&q(.95)<targetMs};
}
