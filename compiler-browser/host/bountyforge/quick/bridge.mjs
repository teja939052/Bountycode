import {allowedParents} from "../config.mjs";

const protocol = "bountyforge-quick-v1";
let active, worker;
function drop() {
  if (active) clearTimeout(active.timer);
  active = undefined;
  worker?.terminate();
  worker = undefined;
}
function finish(result) {
  if (!active) return;
  const {origin,id} = active;
  clearTimeout(active.timer);
  active = undefined;
  parent.postMessage({protocol,id,type:"complete",result},origin);
}
function prepare() {
  if (worker) return;
  const fresh = new Worker(new URL("./compiler.mjs",import.meta.url),{type:"module"});
  worker = fresh;
  fresh.onmessage = e => { if (fresh === worker) finish(e.data); };
  fresh.onerror = fresh.onmessageerror = () => {
    if (fresh !== worker) return;
    worker = undefined;
    finish(null);
  };
}
addEventListener("message",({source,origin,data:m})=>{
  if (source !== parent || !allowedParents.includes(origin) || m?.protocol !== protocol) return;
  if (m.type==="hello") {
    parent.postMessage({protocol,type:"ready"},origin);
    return;
  }
  if (typeof m.id !== "string" || !m.id || m.id.length>80) return;
  if (m.type==="cancel" && active?.id===m.id) { drop(); return; }
  if (m.type!=="run" || active || typeof m.code!=="string" || m.code.length>8192 ||
      typeof m.stdin!=="string" || m.stdin.length>50000 ||
      !["c","cpp","python","java"].includes(m.language)) return;
  active={id:m.id,origin,timer:setTimeout(()=>finish(null),1800)};
  try {
    prepare();
    worker.postMessage({language:m.language,code:m.code,stdin:m.stdin,trace:m.trace === true});
  } catch { finish(null); }
});
addEventListener("pagehide",drop);
try { prepare(); } catch { /* On-demand retry or full compiler. */ }
