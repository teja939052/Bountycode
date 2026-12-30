import {conservativeNativeSchedule} from "./native-schedule.mjs";
import {verifiedNativeResponse} from "./native-stream.mjs";
import {instrumentSource, terminalRuntimeTrace} from "./runtime-trace.mjs";
const CAP = 65536;
const send = self.postMessage.bind(self);
let active = false;
let originalFetch;
let chunkRuntimePromise;
let runtimeCachePromise;
let runtimeProgress;
let pyodidePromise;
let pythonConsumed = false;
let browserCcPromise;
let wasiPromise;
const preparedNative = new Set();
const CACHE_BUDGET_MS = 1000;
const PYTHON_TRACE_LIMIT = 256;
function initializePython() {
  return pyodidePromise ||= import("./vendor/pyodide/pyodide.mjs").then(({loadPyodide}) =>
    loadPyodide({indexURL:new URL("./vendor/pyodide/", import.meta.url).href}));
}
function enablePythonTrace(py) {
  py.runPython(`
import json as __bf_json
import sys as __bf_sys
__bf_trace_events = []
__bf_trace_previous = {}
__bf_trace_truncated = False
__bf_trace_last_line = None
def __bf_trace_value(value):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)) and len(value) <= 16:
        try:
            return __bf_json.dumps([__bf_trace_value(item) for item in value], separators=(',', ':'))
        except Exception:
            return '<sequence>'
    return '<' + type(value).__name__ + '>'
def __bf_trace(frame, event, arg):
    global __bf_trace_truncated, __bf_trace_last_line, __bf_trace_previous
    if frame.f_code.co_filename != '<student>':
        return __bf_trace
    line = int(frame.f_lineno)
    __bf_trace_last_line = line
    if len(__bf_trace_events) >= ${PYTHON_TRACE_LIMIT}:
        __bf_trace_truncated = True
        return None
    current = {}
    for name, value in frame.f_locals.items():
        if not str(name).startswith('__bf_'):
            try:
                current[str(name)] = __bf_trace_value(value)
            except Exception:
                current[str(name)] = '<unavailable>'
    for name, value in current.items():
        if __bf_trace_previous.get(name, object()) != value:
            if len(__bf_trace_events) >= ${PYTHON_TRACE_LIMIT}:
                __bf_trace_truncated = True
                return None
            __bf_trace_events.append({
                'kind': 'variable-write',
                'line': line,
                'label': 'Set ' + name,
                'payload': {'name': name, 'value': value},
            })
    __bf_trace_previous = current
    if len(__bf_trace_events) < ${PYTHON_TRACE_LIMIT}:
        __bf_trace_events.append({
            'kind': 'operation',
            'line': line,
            'label': 'Executed line ' + str(line),
            'payload': {'phase': str(event)},
        })
    else:
        __bf_trace_truncated = True
        return None
    return __bf_trace
__bf_sys.settrace(__bf_trace)
`);
}
function readPythonTrace(py, started, stdout = "") {
  try {
    py.runPython("__bf_sys.settrace(None)");
    const raw = String(py.runPython("__bf_json.dumps(__bf_trace_events, separators=(',', ':'))"));
    const parsed = JSON.parse(raw);
    const truncated = Boolean(py.runPython("bool(__bf_trace_truncated)"));
    const lastLine = Number(py.runPython("__bf_trace_last_line or 1"));
    const events = Array.isArray(parsed) ? parsed.slice(0, PYTHON_TRACE_LIMIT).filter(item => item && Number.isInteger(item.line) && item.line >= 1).map((item, index) => ({
      id: `runtime-python-full-${index}`,
      kind: ["allocation", "loop-check", "memory-read", "variable-write", "output", "operation", "diagnostic", "complete"].includes(item.kind) ? item.kind : "operation",
      line: item.line,
      label: typeof item.label === "string" ? item.label.slice(0, 180) : "Executed Python instruction",
      evidence: "runtime-trace",
      ...(item.payload && typeof item.payload === "object" ? {payload: item.payload} : {}),
    })) : [];
    if (stdout && events.length < PYTHON_TRACE_LIMIT) events.push({
      id: `runtime-python-full-${events.length}`,
      kind: "output",
      line: Number.isInteger(lastLine) && lastLine >= 1 ? lastLine : 1,
      label: "Write program output",
      evidence: "runtime-trace",
      payload: {value: stdout.slice(0, CAP)},
    });
    return {
      version: "bountyforge-runtime-v1",
      evidence: "runtime-trace",
      complete: !truncated,
      truncated,
      events,
      executionMs: performance.now() - started,
    };
  } catch {
    try { py.runPython("__bf_sys.settrace(None)"); } catch { /* worker will be discarded on a hard fault */ }
    return null;
  }
}
function nativeFlags(language) {
  return language === "c"
    ? ["-std=c17", "-O0", "-Wl,--max-memory=67108864"]
    : ["-std=c++17", "-O0", "-fno-exceptions", "-Wl,--max-memory=67108864"];
}
function withinCacheBudget(promise, fallback = null, budget = CACHE_BUDGET_MS) {
  let timer;
  return Promise.race([promise, new Promise(resolve => {timer=setTimeout(() => resolve(fallback), budget);})]).finally(()=>clearTimeout(timer));
}
function digest(bytes) {
  return crypto.subtle.digest("SHA-256", bytes).then(hash => Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, "0")).join(""));
}
function runtimeCache() {
  if (typeof caches === "undefined") return Promise.resolve(null);
  if (!runtimeCachePromise) {
    runtimeCachePromise = caches.open("bountyforge-runtime-v1").catch(() => {
      runtimeCachePromise = null;
      return null;
    });
  }
  return withinCacheBudget(runtimeCachePromise).catch(() => null);
}
async function installChunkedRuntimeFetch() {
  if (chunkRuntimePromise) return chunkRuntimePromise;
  originalFetch = globalThis.fetch.bind(globalThis);
  chunkRuntimePromise = (async () => {
    const response = await originalFetch("./runtime-chunks.json", {cache: "no-store", signal:AbortSignal.timeout?.(30000)});
    if (!response.ok) throw new Error("Runtime chunk manifest unavailable");
    const manifest = await response.json();
    if (!manifest || ![1,2].includes(manifest.version) || manifest.max_chunk_bytes !== 16 * 1024 * 1024 || !Array.isArray(manifest.assets)) throw new Error("Invalid runtime chunk manifest");
    for (const asset of manifest.assets) {
      if (!asset || typeof asset.asset !== "string" || !/^vendor\/[A-Za-z0-9._+/-]+$/.test(asset.asset) || asset.asset.includes("..") ||
          !Number.isSafeInteger(asset.size) || asset.size <= 0 || !/^[a-f0-9]{64}$/.test(asset.sha256) || !Array.isArray(asset.chunks) || !asset.chunks.length) throw new Error("Invalid runtime asset manifest entry");
      let total = 0;
      for (const chunk of asset.chunks) {
        if (!chunk || typeof chunk.path !== "string" || !/^vendor\/[A-Za-z0-9._+/-]+$/.test(chunk.path) || chunk.path.includes("..") ||
            !Number.isSafeInteger(chunk.size) || chunk.size <= 0 || chunk.size > manifest.max_chunk_bytes || !/^[a-f0-9]{64}$/.test(chunk.sha256)) throw new Error("Invalid runtime chunk manifest entry");
        if (chunk.gzipSize !== undefined && (manifest.version !== 2 || !Number.isSafeInteger(chunk.gzipSize) ||
            chunk.gzipSize <= 0 || chunk.gzipSize >= chunk.size || !/^[a-f0-9]{64}$/.test(chunk.gzipSha256))) throw Error("Invalid gzip chunk");
        total += chunk.size;
      }
      if (total !== asset.size) throw new Error("Runtime chunk lengths do not match manifest");
    }
    const assets = new Map(manifest.assets.map(asset => [asset.asset, asset]));
    runtimeCachePromise = null;
    const required = manifest.assets.filter(a => /\/(clang|lld)\.wasm$/.test(a.asset));
    const runtimeTotal = required.reduce((sum, asset) => sum + asset.size, 0);
    const assetProgress = new Map();
    const reportProgress = (asset, loaded, cached = false) => {
      if (!required.includes(asset)) return;
      assetProgress.set(asset.asset, loaded);
      const totalLoaded = Array.from(assetProgress.values()).reduce((sum, value) => sum + value, 0);
      send({type: "runtime-progress", loaded: totalLoaded, total: runtimeTotal, cached});
    };
    runtimeProgress = {total: runtimeTotal, assetProgress, reportProgress};
    const readCachedAsset = async (requestUrl, asset) => {
      try {
      const cache = await runtimeCache();
      if (!cache) return null;
      const cached = await withinCacheBudget(cache.match(requestUrl.href));
      if (!cached) return null;
      const buffer = await withinCacheBudget(cached.arrayBuffer(), null, 3000);
      if (!buffer) return null;
      const bytes = new Uint8Array(buffer);
      if (bytes.byteLength !== asset.size || await digest(bytes) !== asset.sha256) {
        void withinCacheBudget(cache.delete(requestUrl.href)).catch(() => {});
        return null;
      }
      reportProgress(asset, asset.size, true);
      return bytes;
      } catch { return null; }
    };
    const writeCachedAsset = async (requestUrl, asset, bytes) => {
      const cache = await runtimeCache();
      if (!cache) return;
      await withinCacheBudget(cache.put(requestUrl.href, new Response(bytes, {status: 200, headers: {
        "Content-Type": asset.asset.endsWith(".wasm") ? "application/wasm" : "application/octet-stream",
        "Cache-Control": "public, max-age=31536000, immutable"
      }}))).catch(() => {});
    };
    globalThis.fetch = async (input, init) => {
      const request = input instanceof Request ? input : null;
      const requestUrl = input instanceof URL ? input : new URL(typeof input === "string" ? input : request?.url, self.location.href);
      const method = String(init?.method || request?.method || "GET").toUpperCase();
      if (requestUrl.origin !== self.location.origin || method !== "GET") return originalFetch(input, init);
      const assetPath = requestUrl.pathname.replace(/^\/bountyforge\//, "");
      const asset = assets.get(assetPath);
      if (!asset) {
        if (init?.bountyforgeExpectedSha256 !== undefined) throw Error("Compiler asset missing from verified chunk manifest");
        return originalFetch(input, init);
      }
      if (init?.bountyforgeExpectedSha256 !== undefined && init.bountyforgeExpectedSha256 !== asset.sha256) throw Error("Compiler asset manifest hash differs from toolchain build");
      const conservative = conservativeNativeSchedule(globalThis.navigator);
      // Avoid materializing a second large assembled response in low-memory
      // browsers. Content-addressed chunks still use the browser HTTP cache.
      const cached = conservative ? null : await readCachedAsset(requestUrl, asset);
      if (cached) {
        return new Response(cached, {status: 200, headers: {"Content-Type": asset.asset.endsWith(".wasm") ? "application/wasm" : "application/octet-stream"}});
      }
      const loadChunk = async (chunk,index,signal) => {
          let bytes = await readNativeChunk(new URL("./" + chunk.path, self.location.href),chunk.gzipSize ?? chunk.size,signal);
          if (chunk.gzipSize !== undefined) {
            if (bytes.length !== chunk.gzipSize || await digest(bytes) !== chunk.gzipSha256) throw Error("Compressed compiler chunk failed integrity verification");
            const {readSysroot} = await import("./vendor/browsercc/dist/bountyforge-sysroot.mjs");
            bytes = new Uint8Array(await readSysroot(new Response(bytes), {rawBytes:chunk.size, rawSha256:chunk.sha256}));
          } else if (bytes.byteLength !== chunk.size || await digest(bytes) !== chunk.sha256) throw Error(`Runtime chunk ${index + 1} failed integrity verification`);
          return bytes;
      };
      if (!conservative && init?.bountyforgeStreaming === true && /\/(clang|lld)\.wasm$/.test(asset.asset)) {
        return verifiedNativeResponse({asset,loadChunk,digest,signal:init?.signal,
          onProgress:loaded=>reportProgress(asset,loaded),
          onVerified:bytes=>writeCachedAsset(requestUrl,asset,bytes)});
      }
      let next = 0;
      let loaded = 0;
      const target = new Uint8Array(asset.size);
      const download = async () => {
        while (true) {
          const index = next++;
          if (index >= asset.chunks.length) return;
          const chunk = asset.chunks[index];
          if (init?.signal?.aborted) throw new DOMException("Aborted", "AbortError");
          const bytes = await loadChunk(chunk,index,init?.signal);
          target.set(bytes, index * manifest.max_chunk_bytes);
          loaded += bytes.byteLength;
          reportProgress(asset, loaded);
        }
      };
      await Promise.all(Array.from({length: Math.min(conservative ? 1 : 2, asset.chunks.length)}, download));
      if (await digest(target) !== asset.sha256) throw new Error("Reconstructed runtime failed integrity verification");
      // Do not make a student wait for persistent storage. The bytes are already
      // integrity-verified and ready for the compiler; cache persistence is a
      // best-effort warm-start optimization for the next disposable worker.
      if (!conservative) void writeCachedAsset(requestUrl, asset, target).catch(() => {});
      const contentType = asset.asset.endsWith(".wasm") ? "application/wasm" : "application/octet-stream";
      return new Response(target, {status: 200, headers: {"Content-Type": contentType}});
    };
  })();
  return chunkRuntimePromise;
}
// Bound inactivity, not the total time needed on slow connections.
async function readNativeChunk(url, size, signal) {
  const controller = new AbortController();
  const abort = () => controller.abort();
  if (signal?.aborted) abort();
  signal?.addEventListener("abort",abort,{once:true});
  let timer = setTimeout(abort,30000);
  try {
    const response = await originalFetch(url,{cache:"force-cache",signal:controller.signal});
    if (!response.ok || !response.body) throw Error("Native chunk unavailable");
    const reader = response.body.getReader();
    const bytes = new Uint8Array(size);
    let offset = 0;
    while (true) {
      const {done,value} = await reader.read();
      if (done) break;
      if (offset + value.length > size) throw Error("Oversized native chunk");
      bytes.set(value,offset);
      offset += value.length;
      clearTimeout(timer);
      timer = setTimeout(abort,30000);
    }
    if (offset !== size) throw Error("Truncated native chunk");
    return bytes;
  } catch (error) {
    abort();
    throw error;
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort",abort);
  }
}
self.onmessage = async ({data:{type,language,code,stdin,trace}}) => {
  if (type === "prefetch" && language === "python") {
    if (pythonConsumed) { send({type:"prefetch-failed",language,error:"Python worker already consumed"}); return; }
    try { await initializePython(); send({type:"prefetch-ready", language}); }
    catch (error) { send({type:"prefetch-failed", language, error:String(error?.message || error)}); }
    return;
  }
  if (type === "prefetch" && (language === "c" || language === "cpp")) {
    try {
      if (preparedNative.has(language)) { send({type:"prefetch-ready",language}); return; }
      const started = performance.now();
      browserCcPromise ||= import("./vendor/browsercc/dist/index.js");
      const [{prepareRuntime}] = await Promise.all([browserCcPromise, installChunkedRuntimeFetch()]);
      const phases = await prepareRuntime(stage => send({type:"runtime-stage",language,stage,elapsedMs:Math.round(performance.now()-started)}));
      send({type:"runtime-profile",language,phases});
      preparedNative.add(language);
      send({type:"prefetch-ready", language});
    } catch (error) { send({type:"prefetch-failed", language, error:String(error?.message || error)}); }
    return;
  }
  if (active) return;
  if (language === "python") {
    if (pythonConsumed) { send({type:"unavailable"}); return; }
    pythonConsumed = true;
  }
  active = true;
  const start = performance.now();
  const profile = {language, phases:{}};
  let stdout = "", stderr = "", size = 0;
  const append = (stream, value) => {
    size += value.length;
    if (size > CAP) throw new Error("Output limit exceeded");
    if (stream === "stdout") stdout += value; else stderr += value;
  };
  const result = (exit_code, compile_error, runtimeTrace = null) => {
    active = false;
    send({type:"runtime-profile", language, phases:profile.phases});
    send({type:"result", result:{
    success: exit_code === 0 && !compile_error, stdout, stderr, exit_code,
    ...(compile_error ? {compile_error:compile_error.slice(0,CAP)} : {}),
    execution_time:(performance.now()-start)/1000,
    ...(runtimeTrace ? {trace: runtimeTrace} : {})
    }});
  };
  let running = false;
  const stage = name => send({type:"runtime-stage",language,stage:name,elapsedMs:Math.round(performance.now()-start)});
  try {
    send({type:"phase", phase:"initializing"});
    if (language === "python") {
      const initStart = performance.now();
      const primed = Boolean(pyodidePromise);
      const py = await initializePython();
      profile.phases.runtimeInitializationMs = Math.round(performance.now() - initStart);
      const reused = primed;
      send({type:"runtime-metrics", language, primed, reused, initializationCount:reused ? 0 : 1});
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
      if (trace === true) enablePythonTrace(py);
      try {
        // Compile explicitly, then execute in a fresh Python globals mapping.
        // Only this request can consume the Python worker. The frame
        // terminates it on every terminal outcome, including failures.
        py.globals.set("__bf_source", code);
        const compiled = py.runPython("compile(__bf_source, '<student>', 'exec')");
        py.globals.set("__bf_compiled", compiled);
        try { await py.runPythonAsync("exec(__bf_compiled, {'__name__': '__main__'})"); }
        finally {
          compiled.destroy();
          try { py.globals.delete("__bf_compiled"); py.globals.delete("__bf_source"); } catch { /* best effort */ }
        }
        append("stdout",out.decode()); append("stderr",err.decode());
        result(0, undefined, trace === true ? readPythonTrace(py, start, stdout) : null);
      } catch(error) {
        const message = String(error);
        const runtimeTrace = trace === true ? readPythonTrace(py, start, stdout) : null;
        if (/SyntaxError|IndentationError|TabError/.test(message)) result(1,message,runtimeTrace);
        else { stderr = (stderr+"\n"+message).slice(0,CAP); result(1, undefined, runtimeTrace); }
      }
    } else if (language === "c" || language === "cpp") {
      send({type:"phase", phase:"downloading"});
      const chunkStart = performance.now();
      stage("chunk-manifest:fetch");
      await installChunkedRuntimeFetch();
      stage("chunk-manifest:ready");
      profile.phases.chunkAndIntegrityMs = Math.round(performance.now() - chunkStart);
      send({type:"phase", phase:"compiling"});
      const reused = preparedNative.has(language);
      const moduleStart = performance.now();
      browserCcPromise ||= import("./vendor/browsercc/dist/index.js");
      if (type !== "compile-only") wasiPromise ||= import("./vendor/wasi/dist/index.js");
      stage("modules:import");
      const [{compile},{WASI,File,OpenFile,ConsoleStdout} = {}] = await Promise.all([browserCcPromise, wasiPromise]);
      stage("modules:ready");
      profile.phases.moduleInitializationMs = Math.round(performance.now() - moduleStart);
      send({type:"runtime-metrics", language, reused, initializationCount:reused ? 0 : 1});
      const compileStart = performance.now();
      const sourceForCompile = trace === true ? instrumentSource(language, code) : {source: code, instrumented: false, supported: [], unsupported: []};
      if (trace === true) profile.phases.traceInstrumentationSupported = sourceForCompile.supported.length;
      const build = await compile({source:sourceForCompile.source,fileName:language==="c"?"main.c":"main.cpp",onStage:stage,compileOnly:type==="compile-only",
        flags:nativeFlags(language)});
      profile.phases.browserccCompileAndLinkMs = Math.round(performance.now() - compileStart);
      if (build.profile && typeof build.profile === "object") Object.assign(profile.phases, build.profile);
      if (!build.module && !(type==="compile-only" && build.outputBytes)) { result(1,build.compileOutput||"Compilation failed"); return; }
      preparedNative.add(language);
      if (type==="compile-only") {
        const bytes=build.outputBytes;
        if(!(bytes instanceof Uint8Array)||bytes.length<8||bytes.length>8*1024*1024)throw Error("Compiled program exceeds browser practice bounds");
        active=false;
        send({type:"runtime-profile",language,phases:profile.phases});
        send({type:"compiled-program",bytes},[bytes.buffer]);
        return;
      }
      const out = new TextDecoder(), err = new TextDecoder();
      const fds = [new OpenFile(new File(new TextEncoder().encode(stdin))),
        new ConsoleStdout(b=>append("stdout",out.decode(b,{stream:true}))),
        new ConsoleStdout(b=>append("stderr",err.decode(b,{stream:true})))];
      const wasi = new WASI([],[],fds);
      stage("guest:instantiate");
      const instance = await WebAssembly.instantiate(build.module,{wasi_snapshot_preview1:wasi.wasiImport});
      stage("guest:ready");
      running = true; send({type:"phase", phase:"executing"}); send({type:"running"});
      const status = wasi.start(instance);
      append("stdout",out.decode()); append("stderr",err.decode());
      const exitCode=typeof status==="number"?status:0;
      result(exitCode, undefined, trace === true ? terminalRuntimeTrace({language,stdout,stderr,exitCode,executionMs:performance.now()-start}) : null);
    } else { active = false; send({type:"unavailable"}); }
  } catch(error) {
    if (running) {
      stderr=(stderr+"\n"+String(error)).slice(0,CAP);
      result(1, undefined, trace === true ? terminalRuntimeTrace({language,stdout,stderr,exitCode:1,executionMs:performance.now()-start}) : null);
    }
    else if (type==="compile-only") {active=false;send({type:"unavailable"});}
    else if (language === "c" || language === "cpp") result(1,String(error));
    else { active = false; send({type:"unavailable"}); }
  }
};
