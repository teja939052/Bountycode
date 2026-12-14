import { allowedParents, allowedParentSuffixes } from "./config.mjs";
const protocol = "bountyforge-v1";
let active = false;
let worker;
function isAllowedParent(origin) {
  if (allowedParents.includes(origin)) return true;
  if (!origin.startsWith("https://")) return false;
  try {
    const host = new URL(origin).hostname.toLowerCase();
    return allowedParentSuffixes.some((suffix) => host.endsWith(suffix));
  } catch { return false; }
}
function send(origin, message) { parent.postMessage({protocol, ...message}, origin); }
addEventListener("message", (event) => {
  const m = event.data;
  if (!active && event.source === parent && isAllowedParent(event.origin) && m?.protocol === protocol && m.type === "hello") {
    send(event.origin, {type:"ready"});
    return;
  }
  if (!active && event.source === parent && isAllowedParent(event.origin) && m?.protocol === protocol && m.type === "prefetch" && ["c","cpp"].includes(m.language) && typeof m.id === "string") {
    const origin = event.origin;
    try {
      if (!worker) worker = new Worker(new URL("./worker.mjs", import.meta.url), {type:"module"});
      worker.onmessage = ({data}) => {
        if (data?.type === "prefetch-ready" || data?.type === "prefetch-failed") send(origin, {id:m.id, ...data});
        else if (data?.type === "runtime-progress") send(origin, {id:m.id, ...data});
      };
      worker.onerror = () => { worker = undefined; send(origin, {id:m.id, type:"prefetch-failed"}); };
      worker.postMessage({type:"prefetch", language:m.language});
    } catch { send(origin, {id:m.id, type:"prefetch-failed"}); }
    return;
  }
  if (active || event.source !== parent || !isAllowedParent(event.origin) ||
      m?.protocol !== protocol || m.type !== "run" || !["c","cpp","python"].includes(m.language) ||
      typeof m.id !== "string" || typeof m.code !== "string" || typeof m.stdin !== "string" ||
      m.code.length > 120000 || m.stdin.length > 50000) return;
  active = true;
  const origin = event.origin;
  let timer;
  let finished = false;
  function finish(message, terminateWorker = false) {
    if (finished) return;
    finished = true;
    clearTimeout(timer);
    if (terminateWorker) { worker?.terminate(); worker = undefined; }
    active = false;
    send(origin, {id:m.id, ...message});
  }
  try {
    if (!worker) worker = new Worker(new URL("./worker.mjs", import.meta.url), {type:"module"});
    send(origin, {id:m.id, type:"phase", phase:"initializing"});
    timer = setTimeout(() => finish({type:"result", result:{success:false, stdout:"", stderr:"Time Limit: browser runtime exceeded its deadline", exit_code:124, execution_time:240}}, true), 240000);
    worker.onmessage = ({data}) => {
      if (data?.type === "result" || data?.type === "unavailable") finish(data);
      else if (data?.type === "runtime-progress") send(origin, {id:m.id, ...data});
      else if (data?.type === "runtime-metrics") send(origin, {id:m.id, ...data});
      else if (data?.type === "runtime-profile") send(origin, {id:m.id, ...data});
      else if (data?.type === "runtime-stage" && typeof data.stage==="string" && data.stage.length<=100 && Number.isFinite(data.elapsedMs)) send(origin, {id:m.id, ...data});
      else if (data?.type === "phase") send(origin, {id:m.id, type:"phase", phase:data.phase});
      else if (data?.type === "running") {
        clearTimeout(timer);
        timer = setTimeout(() => finish({type:"result", result:{success:false, stdout:"", stderr:"Time Limit: execution exceeded 10 seconds", exit_code:124, execution_time:10}}, true), 10000);
        send(origin, {id:m.id, type:"phase", phase:"executing"});
      }
    };
    worker.onerror = () => { worker = undefined; finish({type:"unavailable"}); };
    worker.postMessage({language:m.language, code:m.code, stdin:m.stdin});
  } catch { finish({type:"unavailable"}); }
});
for (const origin of allowedParents) send(origin, {type:"ready"});
