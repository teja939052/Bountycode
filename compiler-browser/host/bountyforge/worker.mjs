const CAP = 65536;
const send = self.postMessage.bind(self);
let active = false;
let originalFetch;
let chunkRuntimePromise;
let runtimeCachePromise;
let progressByAsset = new Map();
let totalRuntimeBytes = 0;
function reportAssetProgress(asset, loaded, cached = false) {
  progressByAsset.set(asset.asset, Math.max(progressByAsset.get(asset.asset) || 0, Math.min(loaded, asset.size)));
  send({type:"runtime-progress", loaded:[...progressByAsset.values()].reduce((a,b)=>a+b,0), total:totalRuntimeBytes, cached});
}
let pyodidePromise;
let browserCcPromise;
let wasiPromise;
const CACHE_BUDGET_MS = 1000;
function withinCacheBudget(promise, fallback = null) {
  let timer;
  return Promise.race([Promise.resolve(promise).catch(() => fallback), new Promise(resolve => { timer = setTimeout(() => resolve(fallback), CACHE_BUDGET_MS); })]).finally(() => clearTimeout(timer));
}
function digest(bytes) {
  return crypto.subtle.digest("SHA-256", bytes).then(hash => Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, "0")).join(""));
}
async function installChunkedRuntimeFetch() {
  if (chunkRuntimePromise) return chunkRuntimePromise;
  originalFetch = globalThis.fetch.bind(globalThis);
  chunkRuntimePromise = (async () => {
    const response = await originalFetch("./runtime-chunks.json", {cache: "no-store"});
    if (!response.ok) throw new Error("Runtime chunk manifest unavailable");
    const manifest = await response.json();
    if (!manifest || manifest.version !== 1 || manifest.max_chunk_bytes !== 16 * 1024 * 1024 || !Array.isArray(manifest.assets)) throw new Error("Invalid runtime chunk manifest");
    for (const asset of manifest.assets) {
      if (!asset || typeof asset.asset !== "string" || !/^vendor\/[A-Za-z0-9._+/-]+$/.test(asset.asset) || asset.asset.includes("..") ||
          !Number.isSafeInteger(asset.size) || asset.size <= 0 || !/^[a-f0-9]{64}$/.test(asset.sha256) || !Array.isArray(asset.chunks) || !asset.chunks.length) throw new Error("Invalid runtime asset manifest entry");
      let total = 0;
      for (const chunk of asset.chunks) {
        if (!chunk || typeof chunk.path !== "string" || !/^vendor\/[A-Za-z0-9._+/-]+$/.test(chunk.path) || chunk.path.includes("..") ||
            !Number.isSafeInteger(chunk.size) || chunk.size <= 0 || chunk.size > manifest.max_chunk_bytes || !/^[a-f0-9]{64}$/.test(chunk.sha256)) throw new Error("Invalid runtime chunk manifest entry");
        total += chunk.size;
      }
      if (total !== asset.size) throw new Error("Runtime chunk lengths do not match manifest");
    }
    const assets = new Map(manifest.assets.map(asset => [asset.asset, asset]));
    totalRuntimeBytes = manifest.assets.reduce((sum, asset) => sum + asset.size, 0);
    runtimeCachePromise = typeof caches === "undefined"
      ? Promise.resolve(null)
      : Promise.resolve().then(() => caches.open(`bountyforge-runtime-v${manifest.version}`)).catch(() => null);
    const readCachedAsset = async (requestUrl, asset) => {
      const cache = await withinCacheBudget(runtimeCachePromise);
      if (!cache) return null;
      const cached = await withinCacheBudget(cache.match(requestUrl.href));
      if (!cached) return null;
      const buffer = await withinCacheBudget(cached.arrayBuffer());
      if (!buffer) return null;
      const bytes = new Uint8Array(buffer);
      if (bytes.byteLength !== asset.size || await digest(bytes) !== asset.sha256) {
        void withinCacheBudget(cache.delete(requestUrl.href)).catch(() => {});
        return null;
      }
      reportAssetProgress(asset, asset.size, true);
      return bytes;
    };
    const writeCachedAsset = async (requestUrl, asset, bytes) => {
      const cache = await withinCacheBudget(runtimeCachePromise);
      if (!cache) return;
      await withinCacheBudget(cache.put(requestUrl.href, new Response(bytes, {status: 200, headers: {
        "Content-Type": asset.asset.endsWith(".wasm") ? "application/wasm" : "application/octet-stream",
        "Cache-Control": "public, max-age=31536000, immutable"
      }})));
    };
    globalThis.fetch = async (input, init) => {
      const request = input instanceof Request ? input : null;
      const requestUrl = input instanceof URL ? input : new URL(typeof input === "string" ? input : request?.url, self.location.href);
      const method = String(init?.method || request?.method || "GET").toUpperCase();
      if (requestUrl.origin !== self.location.origin || method !== "GET") return originalFetch(input, init);
      const assetPath = requestUrl.pathname.replace(/^\/bountyforge\//, "");
      const asset = assets.get(assetPath);
      if (!asset) return originalFetch(input, init);
      const cached = await readCachedAsset(requestUrl, asset);
      if (cached) {
        return new Response(cached, {status: 200, headers: {"Content-Type": asset.asset.endsWith(".wasm") ? "application/wasm" : "application/octet-stream"}});
      }
      const target = new Uint8Array(asset.size);
      const offsets = []; let position = 0;
      for (const chunk of asset.chunks) { offsets.push(position); position += chunk.size; }
      let next = 0;
      let loaded = 0;
      const download = async () => {
        while (true) {
          const index = next++;
          if (index >= asset.chunks.length) return;
          const chunk = asset.chunks[index];
          if (init?.signal?.aborted) throw new DOMException("Aborted", "AbortError");
          const chunkResponse = await originalFetch(new URL("./" + chunk.path, self.location.href), {cache: "force-cache", signal: init?.signal});
          if (!chunkResponse.ok) throw new Error(`Runtime chunk ${index + 1} unavailable`);
          const bytes = target.subarray(offsets[index], offsets[index] + chunk.size);
          if (chunkResponse.body) {
            const reader = chunkResponse.body.getReader();
            let written = 0;
            try {
              while (true) {
                const {done,value} = await reader.read();
                if (done) break;
                if (written + value.byteLength > chunk.size) throw new Error("Runtime chunk exceeds declared length");
                bytes.set(value, written); written += value.byteLength;
                loaded += value.byteLength; reportAssetProgress(asset, loaded);
              }
              if (written !== chunk.size) throw new Error("Runtime chunk is truncated");
            } finally { await reader.cancel().catch(() => {}); reader.releaseLock(); }
          } else {
            const buffer = new Uint8Array(await chunkResponse.arrayBuffer());
            if (buffer.byteLength !== chunk.size) throw new Error("Runtime chunk length mismatch");
            bytes.set(buffer); loaded += buffer.byteLength; reportAssetProgress(asset, loaded);
          }
          if (await digest(bytes) !== chunk.sha256) throw new Error(`Runtime chunk ${index + 1} failed integrity verification`);
        }
      };
      await Promise.all(Array.from({length: Math.min(2, asset.chunks.length)}, download));
      if (await digest(target) !== asset.sha256) throw new Error("Reconstructed runtime failed integrity verification");
      // Do not make a student wait for persistent storage. The bytes are already
      // integrity-verified and ready for the compiler; cache persistence is a
      // best-effort warm-start optimization for the next disposable worker.
      void writeCachedAsset(requestUrl, asset, target).catch(() => {});
      const contentType = asset.asset.endsWith(".wasm") ? "application/wasm" : "application/octet-stream";
      return new Response(target, {status: 200, headers: {"Content-Type": contentType}});
    };
  })();
  return chunkRuntimePromise;
}
self.onmessage = async ({data:{language,code,stdin}}) => {
  if (active) return;
  active = true;
  progressByAsset = new Map();
  const start = performance.now();
  const profile = {language, phases:{}};
  let stdout = "", stderr = "", size = 0;
  const append = (stream, value) => {
    size += value.length;
    if (size > CAP) throw new Error("Output limit exceeded");
    if (stream === "stdout") stdout += value; else stderr += value;
  };
  const result = (exit_code, compile_error) => {
    active = false;
    send({type:"runtime-profile", language, phases:profile.phases});
    send({type:"result", result:{
    success: exit_code === 0 && !compile_error, stdout, stderr, exit_code,
    ...(compile_error ? {compile_error:compile_error.slice(0,CAP)} : {}),
    execution_time:(performance.now()-start)/1000
    }});
  };
  let running = false;
  try {
    send({type:"phase", phase:"initializing"});
    if (language === "python") {
      send({type:"phase", phase:"initializing"});
      pyodidePromise ||= import("./vendor/pyodide/pyodide.mjs").then(({loadPyodide}) =>
        loadPyodide({indexURL:new URL("./vendor/pyodide/", import.meta.url).href}));
      const initStart = performance.now();
      const py = await pyodidePromise;
      profile.phases.runtimeInitializationMs = Math.round(performance.now() - initStart);
      send({type:"runtime-metrics", language, reused:false, initializationCount:1});
      const bytes = new TextEncoder().encode(stdin);
      let offset = 0;
      py.setStdin({read(buffer) {
        const chunk = bytes.subarray(offset, offset+buffer.length);
        buffer.set(chunk); offset += chunk.length; return chunk.length;
      }});
      const out = new TextDecoder(), err = new TextDecoder();
      py.setStdout({write(buffer){append("stdout",out.decode(buffer,{stream:true}));return buffer.length;}});
      py.setStderr({write(buffer){append("stderr",err.decode(buffer,{stream:true}));return buffer.length;}});
      // Guest Python can bridge to JS. No credentials live on this origin; additionally
      // disable network, persistent storage and nested-worker entry points after initialization.
      for (const key of ["fetch","XMLHttpRequest","WebSocket","EventSource","WebTransport","Worker","SharedWorker","BroadcastChannel","indexedDB","caches","importScripts","postMessage"]) {
        try { Object.defineProperty(self,key,{value:undefined,writable:false,configurable:false}); } catch { /* CSP remains the network boundary */ }
      }
      running = true; send({type:"phase", phase:"executing"}); send({type:"running"});
      try {
        // Compile explicitly, then execute in fresh Python globals.
        py.globals.set("__bf_source", code);
        const compiled = py.runPython("compile(__bf_source, '<student>', 'exec')");
        py.globals.set("__bf_compiled", compiled);
        try { await py.runPythonAsync("exec(__bf_compiled, {'__name__': '__main__'})"); }
        finally { compiled.destroy(); }
        append("stdout",out.decode()); append("stderr",err.decode()); result(0);
      } catch(error) {
        const message = String(error);
        if (/SyntaxError|IndentationError|TabError/.test(message)) result(1,message);
        else { stderr = (stderr+"\n"+message).slice(0,CAP); result(1); }
      }
    } else if (language === "c" || language === "cpp") {
      send({type:"phase", phase:"downloading"});
      const chunkStart = performance.now();
      await installChunkedRuntimeFetch();
      profile.phases.manifestSetupMs = Math.round(performance.now() - chunkStart);
      send({type:"phase", phase:"compiling"});
      const reused = Boolean(browserCcPromise && wasiPromise);
      const moduleStart = performance.now();
      browserCcPromise ||= import("./vendor/browsercc/dist/index.js");
      wasiPromise ||= import("./vendor/wasi/dist/index.js");
      const [{compile},{WASI,File,OpenFile,ConsoleStdout}] = await Promise.all([browserCcPromise, wasiPromise]);
      profile.phases.moduleInitializationMs = Math.round(performance.now() - moduleStart);
      send({type:"runtime-metrics", language, reused, initializationCount:reused ? 0 : 1});
      const compileStart = performance.now();
      const build = await compile({source:code,fileName:language==="c"?"main.c":"main.cpp",
        flags:language==="c"?["-std=c17","-O0","-Wl,--max-memory=67108864"]:["-std=c++17","-O0","-fno-exceptions","-Wl,--max-memory=67108864"]});
      profile.phases.browserccCompileAndLinkMs = Math.round(performance.now() - compileStart);
      if (build.profile && typeof build.profile === "object") Object.assign(profile.phases, build.profile);
      if (!build.module) { result(1,build.compileOutput||"Compilation failed"); return; }
      const out = new TextDecoder(), err = new TextDecoder();
      const fds = [new OpenFile(new File(new TextEncoder().encode(stdin))),
        new ConsoleStdout(b=>append("stdout",out.decode(b,{stream:true}))),
        new ConsoleStdout(b=>append("stderr",err.decode(b,{stream:true})))];
      const wasi = new WASI([],[],fds);
      const instance = await WebAssembly.instantiate(build.module,{wasi_snapshot_preview1:wasi.wasiImport});
      running = true; send({type:"phase", phase:"executing"}); send({type:"running"});
      const status = wasi.start(instance);
      append("stdout",out.decode()); append("stderr",err.decode());
      result(typeof status==="number"?status:0);
    } else { active = false; send({type:"unavailable"}); }
  } catch(error) {
    if (running) { stderr=(stderr+"\n"+String(error)).slice(0,CAP); result(1); }
    else if (language === "c" || language === "cpp") { active = false; send({type:"unavailable"}); }
    else { active = false; send({type:"unavailable"}); }
  }
};
