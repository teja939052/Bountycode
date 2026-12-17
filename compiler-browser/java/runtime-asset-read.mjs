// Optional cache reads must not delay a verified network fallback indefinitely.
// Network reads have a progress deadline and an independent total deadline.
export async function readVerifiedRuntimeAsset({entry, url, cachedResponse, fetchImpl = fetch, report = () => {}, cacheBudgetMs = 3000, idleMs = 30000, totalMs = 180000}) {
  async function read(response, signal, controller, budget, idle) {
    if (!response?.ok || !response.body) throw Error('Runtime asset response unavailable');
    const reader = response.body.getReader();
    const bytes = new Uint8Array(entry.size);
    let used = 0, timer, idleTimer, completed = false;
    let rejectDeadline;
    const deadline = new Promise((_, reject) => { rejectDeadline = reject; });
    // A rejection is always observed, including when no read is pending.
    void deadline.catch(() => {});
    const stop = () => { controller?.abort(); rejectDeadline(Error('Runtime asset read deadline exceeded')); };
    const arm = () => { clearTimeout(idleTimer); idleTimer = setTimeout(stop, idle); };
    const aborted = () => rejectDeadline(Error('Runtime asset fetch aborted'));
    signal?.addEventListener('abort', aborted, {once:true});
    timer = setTimeout(stop, budget);
    arm();
    try {
      if (signal?.aborted) throw Error('Runtime asset fetch aborted');
      for (;;) {
        const {done,value} = await Promise.race([reader.read(),deadline]);
        if (done) break;
        if (used + value.byteLength > bytes.length) throw Error('Runtime asset exceeds declared size');
        bytes.set(value,used); used += value.byteLength; report(used); arm();
      }
      if (used !== bytes.length) throw Error('Runtime asset length mismatch');
      const digest = await Promise.race([crypto.subtle.digest('SHA-256',bytes),deadline]);
      const hash = Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('');
      if (hash !== entry.sha256) throw Error('Runtime asset integrity mismatch');
      completed = true;
      return bytes;
    } finally {
      clearTimeout(timer); clearTimeout(idleTimer); signal?.removeEventListener('abort',aborted);
      if (!completed) { try { void reader.cancel().catch(()=>{}); } catch {} }
    }
  }
  if (cachedResponse) {
    try { return {bytes:await read(cachedResponse,undefined,undefined,cacheBudgetMs,cacheBudgetMs),cached:true}; }
    catch { report(0); }
  }
  const controller = new AbortController();
  let timer;
  const deadline = new Promise((_,reject)=>{timer=setTimeout(()=>{controller.abort();reject(Error('Runtime asset fetch deadline exceeded'));},totalMs);});
  void deadline.catch(()=>{});
  try {
    const response = await Promise.race([fetchImpl(url,{signal:controller.signal,cache:cachedResponse?'reload':'default'}),deadline]);
    return {bytes:await Promise.race([read(response,controller.signal,controller,totalMs,idleMs),deadline]),cached:false};
  } finally {clearTimeout(timer);controller.abort();}
}
