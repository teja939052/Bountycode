// Transport only. Student source is parsed and executed on the isolated host.
const protocol = "bountyforge-quick-v1";
let bridge: HTMLIFrameElement | undefined;
let busy = false;

export function prepareQuickFrame(origin: string) {
  if (bridge?.isConnected && new URL(bridge.src).origin === origin) return bridge;
  const early = document.querySelector<HTMLIFrameElement>("iframe[data-bf-quick]");
  if (early && early.src===origin+"/bountyforge/quick/" && early.hidden &&
      early.referrerPolicy==="no-referrer" && early.getAttribute("sandbox")==="allow-scripts allow-same-origin") {
    bridge=early;
    return early;
  }
  const frame = document.createElement("iframe");
  frame.sandbox.add("allow-scripts","allow-same-origin");
  frame.hidden = true;
  frame.referrerPolicy = "no-referrer";
  frame.title = "Isolated quick practice";
  frame.src = origin + "/bountyforge/quick/";
  document.body.appendChild(frame);
  bridge = frame;
  return frame;
}

export function releaseQuickFrame() {
  if (!busy) { bridge?.remove(); bridge = undefined; }
}

export function runQuick(origin:string,language:string,code:string,stdin:string,signal?:AbortSignal,trace=false):Promise<unknown> {
  if (busy || code.length>8192 || signal?.aborted) return Promise.resolve(null);
  const frame=prepareQuickFrame(origin);
  const id=crypto.randomUUID();
  busy=true;
  return new Promise(resolve=>{
    let sent=false, settled=false;
    const post=(message:Record<string,unknown>)=>frame.contentWindow?.postMessage({protocol,id,...message},origin);
    // The bridge is intentionally retained between Quick runs. Re-handshake
    // every run instead of checking contentDocument, because an already
    // loaded iframe otherwise never receives a second hello and waits for the
    // deadline before falling back to the full compiler.
    const hello=()=>{ if (!sent) post({type:"hello"}); };
    const finish=(result:unknown,discard=false)=>{
      if (settled) return;
      settled=true;
      busy=false;
      clearTimeout(deadline);
      clearInterval(retry);
      window.removeEventListener("message",receive);
      frame.removeEventListener("load",hello);
      signal?.removeEventListener("abort",cancel);
      if (discard) {
        if (sent) post({type:"cancel"});
        frame.remove();
      }
      resolve(result);
    };
    const cancel=()=>finish(null,true);
    const receive=({origin:sender,source,data}:MessageEvent)=>{
      if (sender!==origin || source!==frame.contentWindow || data?.protocol!==protocol) return;
      if (!sent && data.type==="ready") {
        sent=true;
        post({type:"run",language,code,stdin,trace});
      } else if (sent && data.type==="complete" && data.id===id) finish(data.result);
    };
    const device=navigator as Navigator & {deviceMemory?:number};
    // A full compiler prewarm may share CPU with this isolated Quick frame on
    // low-end devices. Give Quick enough room to finish instead of converting
    // a transient scheduling delay into a heavyweight full-runtime fallback.
    const constrained=(device.deviceMemory !== undefined && device.deviceMemory <= 2) || (navigator.hardwareConcurrency || Infinity) <= 2;
    const deadline=window.setTimeout(cancel,constrained ? 10000 : 3500);
    const retry=window.setInterval(hello,250);
    window.addEventListener("message",receive);
    frame.addEventListener("load",hello);
    signal?.addEventListener("abort",cancel,{once:true});
    hello();
    if (signal?.aborted) cancel();
  });
}
