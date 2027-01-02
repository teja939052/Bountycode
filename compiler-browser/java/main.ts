import { loadRuntime } from "../shared/runtime";
import { loadWorker } from "../shared/worker-client";
import type { Event, Request } from "../shared/protocol";
import { instrumentedRuntimeTrace, instrumentSource, terminalRuntimeTrace } from "./runtime-trace.mjs";
const allowedParents: string[] = __BOUNTYFORGE_PARENTS__;
const allowedParentSuffixes: string[] = __BOUNTYFORGE_PARENT_SUFFIXES__;
const protocol = "bountyforge-v1";
let started = false;
function isAllowedParent(origin: string) {
  if (allowedParents.includes(origin)) return true;
  if (!origin.startsWith("https://")) return false;
  try { return allowedParentSuffixes.some((suffix: string) => new URL(origin).hostname.toLowerCase().endsWith(suffix)); }
  catch { return false; }
}
addEventListener("message", async (event: MessageEvent) => {
  const m = event.data;
  if (!started && event.source === parent && isAllowedParent(event.origin) && m?.protocol === protocol && m.type === "hello") {
    parent.postMessage({protocol, type:"ready"}, event.origin);
    return;
  }
  if (started || event.source !== parent || !isAllowedParent(event.origin) ||
      m?.protocol !== protocol || m.type !== "run" || m.language !== "java" ||
      typeof m.id !== "string" || typeof m.code !== "string" || typeof m.stdin !== "string" ||
      m.code.length > 120000 || m.stdin.length > 50000) return;
  started = true;
  let worker: Worker | undefined;
  let finished = false;
  let timer: ReturnType<typeof setTimeout>;
  let stdout = "", stderr = "", phase = "loading", outputTruncated=false;
  const traceSource=m.trace===true?instrumentSource("java",m.code):null;
  const start = performance.now();
  const profile: Record<string, number> = {};
  let phaseStarted = start;
  let executionStarted = false;
  let compilationStarted = false;
  function recordPhase(next: string) {
    const now = performance.now();
    profile[phase + "Ms"] = (profile[phase + "Ms"] || 0) + Math.round(now - phaseStarted);
    phaseStarted = now; phase = next;
  }
  function finish(type: "result" | "unavailable", exit_code = 1, compile_error?: string) {
    if (finished) return;
    finished = true;
    clearTimeout(timer);
    worker?.terminate();
    recordPhase("finished");
    parent.postMessage({protocol,type:"runtime-profile",id:m.id,language:"java",phases:profile},event.origin);
    const executionMs=performance.now()-start;
    const observedTrace=m.trace===true&&!compile_error
      ? instrumentedRuntimeTrace({language:"java",stdout,stderr,exitCode:exit_code,executionMs,instrumented:traceSource?.instrumented===true,truncated:outputTruncated})
      : null;
    if (observedTrace) stderr=observedTrace.stderr;
    parent.postMessage({protocol, type, id:m.id, result:{success:exit_code===0 && !compile_error,
      stdout, stderr, exit_code, ...(outputTruncated?{output_truncated:true}:{}), compile_error, execution_time:executionMs/1000,
      ...(m.trace===true&&!compile_error?{trace:observedTrace?.trace || terminalRuntimeTrace({language:"java",stdout,stderr,exitCode:exit_code,executionMs})}: {})}},event.origin);
  }
  function deadline(ms: number) {
    clearTimeout(timer);
    timer = setTimeout(() => {
      if (phase === "compiling") {
        stderr = (stderr + "\nJava compilation timed out before diagnostics were returned.").slice(0,65536);
        finish("result", 124);
        return;
      }
      stderr += "Time Limit: Java browser runtime exceeded its deadline";
      finish("result",124);
    },ms);
  }
  parent.postMessage({protocol, type:"phase", id:m.id, phase:"initializing"},event.origin);
  deadline(240000);
  try {
    const [url, assets] = await Promise.all([loadWorker().then(value => { profile.workerAssetLoadMs = Math.round(performance.now()-start); return value; }),loadRuntime(21,({loaded,total}) => {
      parent.postMessage({protocol, type:"runtime-progress", id:m.id, loaded, total}, event.origin);
    },"java").then(value => { profile.jdkAssetLoadMs = Math.round(performance.now()-start); return value; })]);
    if (finished) return;
    worker = new Worker(url,{type:"module"});
    worker.onerror = () => finish("unavailable");
    worker.onmessageerror = () => finish("unavailable");
    worker.onmessage = ({data:e}:MessageEvent<Event>) => {
      if(e.id!==1 || finished) return;
      if(e.type==="phase") {
        if (phase !== e.phase) recordPhase(e.phase);
        parent.postMessage({protocol, type:"phase", id:m.id, phase:e.phase},event.origin);
        // The certification baseline shows occasional compiler JVM startup/compile
        // phases just above 90s. Keep the bounded outer preparation deadline, but
        // give diagnostics a measured 120s window so valid programs are not
        // misclassified as compilation failures at the observed p95.
        if(phase==="compiling" && !compilationStarted && !executionStarted) { compilationStarted = true; deadline(120000); }
        if(phase==="running" && !executionStarted) { executionStarted = true; deadline(10000); }
      } else if(e.type==="output") {
        if(stdout.length+stderr.length+e.text.length>65536) {
          outputTruncated=true; stderr=(stderr+"\nOutput limit exceeded").slice(0,65536); finish("result",1); return;
        }
        if(e.stream==="stdout") stdout+=e.text; else stderr+=e.text;
      } else if(e.type==="done") {
        finish("result",e.exitCode??0);
      } else if(e.type==="error") {
        if(!e.reported) stderr=(stderr+"\n"+e.message).slice(0,65536);
        if(phase==="compiling" && !e.fatal) finish("result",1,stderr||"Compilation failed");
        else if(e.fatal) finish("unavailable");
        else if(phase==="loading") finish("unavailable");
        else finish("result",1);
      }
    };
    // Standard Main.java contract, same as BountyCode's existing Java starter.
    const request: Request = {id:1,action:"run",language:"java",javaVersion:21,
      className:"Main",source:traceSource?.source??m.code,stdin:m.stdin,includeBytecode:false};
    // Each iframe owns a fresh worker; transfer, rather than duplicate, the runtime archives.
    const transfer = [...new Set(assets.map(([,bytes]) => bytes.buffer))];
    worker.postMessage({request,assets}, transfer);
  } catch { finish("unavailable"); }
});
for(const origin of allowedParents) parent.postMessage({protocol,type:"ready"},origin);
