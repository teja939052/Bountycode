import {readFileSync, writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {dirname,join} from "node:path";
import {practicePchCandidate} from "./cc-pch-policy.mjs";

// BrowserCC 0.1.1 patch. Keep this deliberately narrow: immutable WASM
// modules and sysroot bytes are shared; every compile still receives fresh
// Emscripten instances and fresh virtual filesystems.
export function patchBrowserCc(path, {serialInit = false, sysrootDescriptor = null, refreshModuleHashes = null, enablePch = false, lldLibOnly = false} = {}) {
  const source = readFileSync(path, "utf8");
  const refresh=refreshModuleHashes!==null;
  const refreshAnchor='import {createDriverInvocationCache} from "./bountyforge-driver-cache.mjs";';
  const start = source.indexOf(refresh?'import {createSysrootInstaller} from "./bountyforge-sysroot-index.mjs";':"export async function getCompilerInvocation");
  const replaceStart=refresh&&start<0?source.indexOf(refreshAnchor):start;
  const end = source.indexOf("const compatibleWithPCH", replaceStart);
  if (replaceStart < 0 || end < 0 || source.includes("const bountyForgeRuntimeCache")!==refresh) {
    throw new Error("BrowserCC 0.1.1 patch anchors changed or unexpected patch state");
  }
  if(refresh){
    const serial=source.match(/^const BOUNTYFORGE_SERIAL_INIT = (true|false);$/m);
    const sysroot=source.match(/^const BOUNTYFORGE_SYSROOT = (.+);$/m);
    if(!serial||!sysroot)throw Error("Missing previous build configuration");
    serialInit=serial[1]==="true";
    if (sysrootDescriptor == null) sysrootDescriptor=JSON.parse(sysroot[1]);
  }
  const moduleHashes=refresh?refreshModuleHashes:Object.fromEntries(["clang.wasm","lld.wasm"].map(name=>[name,createHash("sha256").update(readFileSync(join(dirname(path),name))).digest("hex")]));
  for(const name of ["clang.wasm","lld.wasm"])if(!/^[a-f0-9]{64}$/.test(moduleHashes[name]||""))throw Error("Invalid verified module hash");
  const replacement = String.raw`const bountyForgeRuntimeCache = {
    sysroot: null,
    clangModule: null,
    lldModule: null,
    moduleCacheHits: 0,
};
const bountyForgeFetchArrayBuffer = async (url) => {
    const response = await fetch(url);
    if (!response.ok)
        throw new Error("BrowserCC runtime asset unavailable: " + response.status);
    return response.arrayBuffer();
};
const bountyForgeHexToBase64 = hex => {
    let binary = "";
    for (let offset = 0; offset < hex.length; offset += 2)
        binary += String.fromCharCode(parseInt(hex.slice(offset, offset + 2), 16));
    return btoa(binary);
};
const bountyForgeDigest = bytes => crypto.subtle.digest("SHA-256", bytes).then(value => Array.from(new Uint8Array(value), byte => byte.toString(16).padStart(2, "0")).join(""));
const bountyForgeFetchSysroot = async (url, stage = () => {}) => {
    const integrity = BOUNTYFORGE_SYSROOT?.transferSha256
        ? "sha256-" + bountyForgeHexToBase64(BOUNTYFORGE_SYSROOT.transferSha256)
        : undefined;
    const cacheKey = BOUNTYFORGE_SYSROOT?.rawSha256
        ? new Request(new URL("sysroot-cache-" + BOUNTYFORGE_SYSROOT.rawSha256 + ".gzip.bin", url).href)
        : null;
    if (cacheKey && typeof caches !== "undefined") {
        try {
            const cache = await Promise.race([
                caches.open("bountyforge-sysroot-v1"),
                new Promise(resolve => setTimeout(() => resolve(null), 800)),
            ]);
            const cached = cache ? await Promise.race([
                cache.match(cacheKey),
                new Promise(resolve => setTimeout(() => resolve(null), 800)),
            ]) : null;
            if (cached?.ok && cached.headers.get("X-BountyForge-Verified-Transfer") === BOUNTYFORGE_SYSROOT.transferSha256) {
                const bytes = await Promise.race([cached.arrayBuffer(), new Promise(resolve => setTimeout(() => resolve(null), 1500))]);
                if (bytes?.byteLength === BOUNTYFORGE_SYSROOT.transferBytes && await bountyForgeDigest(bytes) === BOUNTYFORGE_SYSROOT.transferSha256)
                    return {response:new Response(bytes), transferVerified:true, cached:true};
                stage("sysroot:cache-rejected");
            }
        } catch {}
    }
    let response;
    if (Array.isArray(BOUNTYFORGE_SYSROOT?.chunks) && BOUNTYFORGE_SYSROOT.chunks.length) {
        stage("sysroot:chunks-fetch");
        const chunks = await Promise.all(BOUNTYFORGE_SYSROOT.chunks.map(async (chunk, index) => {
            if (!chunk || typeof chunk.file !== "string" || !Number.isSafeInteger(chunk.bytes) || chunk.bytes <= 0 || !/^[a-f0-9]{64}$/.test(chunk.sha256))
                throw new Error("Invalid sysroot chunk descriptor");
            const chunkResponse = await fetch(new URL(chunk.file, url).href, {integrity: "sha256-" + bountyForgeHexToBase64(chunk.sha256),signal:AbortSignal.timeout?.(60000)});
            if (!chunkResponse.ok) throw new Error("Sysroot chunk " + (index + 1) + " unavailable: " + chunkResponse.status);
            const bytes = new Uint8Array(await chunkResponse.arrayBuffer());
            if (bytes.byteLength !== chunk.bytes || await bountyForgeDigest(bytes) !== chunk.sha256)
                throw new Error("Sysroot chunk " + (index + 1) + " failed integrity verification");
            return bytes;
        }));
        const compressed = new Uint8Array(chunks.reduce((total, bytes) => total + bytes.byteLength, 0));
        let offset = 0;
        for (const bytes of chunks) { compressed.set(bytes, offset); offset += bytes.byteLength; }
        if (offset !== BOUNTYFORGE_SYSROOT.transferBytes || await bountyForgeDigest(compressed) !== BOUNTYFORGE_SYSROOT.transferSha256)
            throw new Error("Reconstructed sysroot transfer failed integrity verification");
        stage("sysroot:chunks-ready");
        response = new Response(compressed, {status: 200, headers: {"Content-Type": "application/octet-stream"}});
    } else {
        response = await fetch(url, integrity ? {integrity} : undefined);
    }
    // Clone before the decoder receives the original body. Cloning later is
    // invalid once readSysroot starts consuming response.body and silently
    // defeated persistent sysroot caching with "body is already used".
    const cacheResponse = cacheKey && response.ok && integrity && typeof caches !== "undefined"
        ? response.clone()
        : null;
    let cacheWrite = null;
    if (cacheKey && response.ok && integrity && typeof caches !== "undefined") {
        // Keep this promise observable by the runtime. A fire-and-forget write
        // can be abandoned when the disposable iframe is released, which made
        // the cache appear healthy while never storing the 5.8 MiB transfer.
        cacheWrite = (async () => {
            try {
                const cache = await Promise.race([
                    caches.open("bountyforge-sysroot-v1"),
                    new Promise(resolve => setTimeout(() => resolve(null), 2000)),
                ]);
                if (!cache) return false;
                await cache.put(cacheKey, new Response(cacheResponse.body, {status:200, headers:{
                    "Content-Type":"application/octet-stream",
                    "X-BountyForge-Verified-Transfer":BOUNTYFORGE_SYSROOT.transferSha256,
                }}));
                return true;
            } catch { return false; }
        })();
    }
    return {response, transferVerified: Boolean(integrity), cacheWrite};
};
const bountyForgeMemoize = (key, loader) => {
    if (!bountyForgeRuntimeCache[key]) {
        bountyForgeRuntimeCache[key] = loader().catch((error) => {
            bountyForgeRuntimeCache[key] = null;
            throw error;
        });
    }
    return bountyForgeRuntimeCache[key];
};
const bountyForgeOpenModuleDb = () => new Promise((resolve) => {
    let settled = false;
    const finish = (db = null) => {
        if (settled) { if (db) db.close(); return; }
        settled = true; clearTimeout(timer); resolve(db);
    };
    const timer = setTimeout(() => finish(), 800);
    try {
        if (typeof indexedDB === "undefined") return finish();
        const request = indexedDB.open("bountyforge-browsercc-0.1.1", 1);
        request.onupgradeneeded = () => {
            if (!request.result.objectStoreNames.contains("modules")) request.result.createObjectStore("modules");
        };
        request.onsuccess = () => finish(request.result);
        request.onerror = request.onblocked = () => finish();
    } catch { finish(); }
});
const bountyForgeModuleTransaction = async (mode, operation) => {
    const db = await bountyForgeOpenModuleDb();
    if (!db) return null;
    return new Promise(resolve => {
        let settled = false, tx, value = null;
        const finish = (result = null) => {
            if (settled) return;
            settled = true; clearTimeout(timer); db.close(); resolve(result);
        };
        const timer = setTimeout(() => {
            try { tx?.abort(); } catch {}
            finish();
        }, 800);
        try {
            tx = db.transaction("modules", mode);
            const request = operation(tx.objectStore("modules"));
            request.onsuccess = () => { value = request.result; };
            tx.oncomplete = () => finish(value);
            tx.onerror = tx.onabort = () => finish();
        } catch { finish(); }
    });
};
const bountyForgeStoredModule = key => bountyForgeModuleTransaction("readonly", store => store.get(key));
const bountyForgeStoreModule = (key, module) => bountyForgeModuleTransaction("readwrite", store => store.put(module, key));
const bountyForgeLoadModule = async (name, stage) => {
    stage(name + ":cache-lookup");
    const key = "browsercc-0.1.1-" + name + ":" + BOUNTYFORGE_MODULE_HASHES[name];
    const stored = await bountyForgeStoredModule(key);
    if (stored instanceof WebAssembly.Module) {
        bountyForgeRuntimeCache.moduleCacheHits += 1;
        stage(name + ":cache-hit");
        return stored;
    }
    stage(name + ":fetch");
    const url = new URL(name, import.meta.url).href;
    // Only use the new streamed path on non-conservative browsers. The worker
    // verifies every chunk and the full asset before stream completion.
    const streaming = !BOUNTYFORGE_SERIAL_INIT && !conservativeNativeSchedule(globalThis.navigator) && typeof WebAssembly.compileStreaming === "function";
    let module;
    if (streaming) {
        stage(name + ":wasm-streaming");
        const response = await fetch(url, {bountyforgeStreaming:true,bountyforgeExpectedSha256:BOUNTYFORGE_MODULE_HASHES[name]});
        module = await WebAssembly.compileStreaming(response);
    } else {
        const response = await fetch(url,{bountyforgeExpectedSha256:BOUNTYFORGE_MODULE_HASHES[name]});
        if (!response.ok) throw Error("BrowserCC runtime asset unavailable: "+response.status);
        const bytes = await response.arrayBuffer();
        stage(name + ":wasm-compile");
        module = await WebAssembly.compile(bytes);
    }
    stage(name + ":wasm-ready");
    void bountyForgeStoreModule(key, module).catch(() => {});
    return module;
};
const bountyForgeRuntime = async (stage, serial) => {
    const started = performance.now();
    bountyForgeMemoize("sysroot", async () => {
        stage("sysroot:fetch");
        const sysroot = BOUNTYFORGE_SYSROOT
            ? await bountyForgeFetchSysroot(new URL(BOUNTYFORGE_SYSROOT.file || BOUNTYFORGE_SYSROOT.chunks?.[0]?.file, import.meta.url).href, stage)
            : null;
        if (sysroot?.cached) stage("sysroot:cache-hit");
        const bytes = BOUNTYFORGE_SYSROOT ? await bountyForgeReadSysroot(sysroot.response,{...BOUNTYFORGE_SYSROOT,transferVerified:sysroot.transferVerified},stage) : await bountyForgeFetchArrayBuffer(new URL("sysroot.tar", import.meta.url).href);
        if (sysroot?.cacheWrite) {
            const stored = await Promise.race([
                sysroot.cacheWrite,
                new Promise(resolve => setTimeout(() => resolve(false), 2000)),
            ]);
            stage(stored ? "sysroot:cache-stored" : "sysroot:cache-store-pending");
        }
        stage("sysroot:ready");
        return bytes;
    });
    if (serial) await bountyForgeRuntimeCache.sysroot;
    bountyForgeMemoize("clangModule", () => bountyForgeLoadModule("clang.wasm", stage));
    if (serial) await bountyForgeRuntimeCache.clangModule;
    bountyForgeMemoize("lldModule", () => bountyForgeLoadModule("lld.wasm", stage));
    const [sysroot, clangModule, lldModule] = await Promise.all([
        bountyForgeRuntimeCache.sysroot,
        bountyForgeRuntimeCache.clangModule,
        bountyForgeRuntimeCache.lldModule,
    ]);
    return {
        sysroot,
        clangModule,
        lldModule,
        preparationMs: Math.round(performance.now() - started),
        moduleCacheHits: bountyForgeRuntimeCache.moduleCacheHits,
    };
};
const bountyForgeFactoryOptions = (wasmModule, thisProgram, printErr) => ({
    thisProgram,
    printErr,
    bountyForgeWasmModule: wasmModule,
});
const bountyForgeDriverProgram = fileName => /\.c$/i.test(fileName) ? "clang" : "clang++";
export async function getCompilerInvocation(inputName, inputFile, flags, runtime, stage = () => {}) {
    stage("driver:instantiate");
    let stderr = "";
    const clang = await Clang(bountyForgeFactoryOptions(runtime.clangModule, bountyForgeDriverProgram(inputName), (data) => {
        stderr += data + "\n";
    }));
    stage("driver:ready");
    clang.FS.writeFile(inputName, inputFile);
    clang.FS.mkdirTree("/lib/wasm32-wasi");
    clang.FS.mkdirTree("/include/c++/v1");
    clang.FS.writeFile("/lib/wasm32-wasi/crt1-command.o", new Uint8Array(0));
    clang.FS.writeFile("/lib/wasm32-wasi/crt1-reactor.o", new Uint8Array(0));
    stage("driver:call");
    const ret = clang.callMain([inputName, ...flags, "-###"]);
    stage("driver:returned");
    if (ret !== 0) {
        console.error(stderr);
        throw new Error("Clang driver failed with code " + ret);
    }
    const lines = stderr.split("\n");
    const getArgs = (key) => {
        const line = lines.find((line) => line.includes(key)) ?? "";
        const args = line.match(/"([^"]*)"/g).map((s) => s.slice(1, -1)).slice(1);
        const oIndex = args.findIndex((arg) => arg === "-o");
        return { args, outputFileName: args[oIndex + 1] };
    };
    const cc1line = getArgs("-cc1");
    const linkerLine = getArgs("wasm-ld");
    return {
        compilerArgs: cc1line.args,
        compilerArtifact: cc1line.outputFileName,
        linkerArgs: linkerLine.args,
        linerArtifact: linkerLine.outputFileName,
    };
}
const bountyForgeDriverCache = createDriverInvocationCache();
const bountyForgeInstallSysroot = createSysrootInstaller(setUpSysroot);
const bountyForgePchCache = new Map();
const BOUNTYFORGE_PCH_MAX_ENTRIES = 4;
const BOUNTYFORGE_PCH_MAX_BYTES = 64 * 1024 * 1024;
let bountyForgePchBytes = 0;
const bountyForgePchCandidate = ${practicePchCandidate.toString()};
const bountyForgeDropPch = key => {
    const old = bountyForgePchCache.get(key);
    if(old){bountyForgePchCache.delete(key);bountyForgePchBytes-=old.bytes||0;}
};
const bountyForgeGetPch = async (runtime, fileName, flags, source, extraFiles, stage, allowBuild) => {
    if(!BOUNTYFORGE_PCH)return null;
    const candidate = bountyForgePchCandidate(source, fileName, flags, extraFiles);
    if (!candidate) return null;
    const key = JSON.stringify([fileName, flags, candidate.key]);
    let entry = bountyForgePchCache.get(key);
    const hit = Boolean(entry);
    if (entry) {
        bountyForgePchCache.delete(key);
        bountyForgePchCache.set(key, entry);
    } else {
        // Never introduce a PCH construction penalty on a foreground Run.
        // Known constrained/unknown devices and non-draft calls use ordinary Clang.
        if(!allowBuild){stage("pch:deferred");return null;}
        const promise = (async () => {
            stage("pch:build");
            let stderr = "";
            const pch = await Clang(bountyForgeFactoryOptions(runtime.clangModule, "clang++", data => { stderr += data + "\\n"; }));
            bountyForgeInstallSysroot(pch, runtime.sysroot);
            pch.FS.writeFile("/bountyforge-pch.hpp", candidate.source);
            const pchFlags = flags.filter(flag => !flag.startsWith("-Wl,"));
            const exitCode = pch.callMain(["-x", "c++-header", ...pchFlags, "-Xclang", "-fno-pch-timestamp", "-o", "/bountyforge.pch", "/bountyforge-pch.hpp"]);
            if (exitCode !== 0) return null;
            const bytes = pch.FS.readFile("/bountyforge.pch", {encoding: "binary"}).slice();
            return bytes.length > 16 ? bytes : null;
        })().catch(() => null);
        entry = {promise, bytes: 0};
        bountyForgePchCache.set(key, entry);
    }
    const bytes = await entry.promise;
    if (!bytes) {
        bountyForgePchCache.delete(key);
    } else if (!entry.bytes) {
        entry.bytes = bytes.byteLength;
        bountyForgePchBytes += entry.bytes;
        while (bountyForgePchCache.size > BOUNTYFORGE_PCH_MAX_ENTRIES || bountyForgePchBytes > BOUNTYFORGE_PCH_MAX_BYTES) {
            const oldestKey = bountyForgePchCache.keys().next().value;
            const oldest = bountyForgePchCache.get(oldestKey);
            bountyForgePchCache.delete(oldestKey);
            bountyForgePchBytes -= oldest?.bytes || 0;
        }
    }
    if (bytes) stage(hit ? "pch:cache-hit" : "pch:ready");
    return bytes ? {bytes: bytes.slice(), source: candidate.source, hit, key} : null;
};
export async function prepareRuntime(stage) {
    const serial = BOUNTYFORGE_SERIAL_INIT || conservativeNativeSchedule(globalThis.navigator);
    stage(serial ? "startup:serial" : "startup:parallel");
    const runtime = await bountyForgeRuntime(stage, serial);
    stage("runtime:ready");
    return {runtimePreparationMs:runtime.preparationMs, wasmModuleCacheHits:runtime.moduleCacheHits};
}
export async function compile({ source, fileName, flags, extraFiles, onStage, compileOnly = false, preparePch = false, }) {
    const stage = name => { try { onStage?.(name); } catch {} };
    const serial = BOUNTYFORGE_SERIAL_INIT || conservativeNativeSchedule(globalThis.navigator);
    stage(serial ? "startup:serial" : "startup:parallel");
    const profile = {};
    const runtimeStart = performance.now();
    const runtime = await bountyForgeRuntime(stage, serial);
    stage("runtime:ready");
    profile.runtimePreparationMs = Math.round(performance.now() - runtimeStart);
    profile.wasmModuleCacheHits = runtime.moduleCacheHits;
    profile.conservativeNativeSchedule = serial ? 1 : 0;
    let stderr = "";
    const clangStart = performance.now();
    const makeClang = () => { stage("clang:instantiate"); return Clang(bountyForgeFactoryOptions(runtime.clangModule, bountyForgeDriverProgram(fileName), data => { stderr += data + "\n"; })).then(value => {stage("clang:ready"); return value;}); };
    const makeLld = () => { stage("lld:instantiate"); return LLD(bountyForgeFactoryOptions(runtime.lldModule, "wasm-ld", data => { stderr += data + "\n"; })).then(value => {stage("lld:ready"); return value;}); };
    let clangPromise, lldPromise;
    if (!serial) {
        clangPromise = makeClang(); lldPromise = makeLld();
        // Observe early rejection even while the driver is still initializing.
        void clangPromise.catch(() => {}); void lldPromise.catch(() => {});
    }
    const invocationStart = performance.now();
    // The -### driver prints its plan without preprocessing or executing source.
    // Only cache the two controlled practice profiles, never arbitrary flags.
    const {invocation, hit} = await bountyForgeDriverCache.get(fileName, flags,
        () => getCompilerInvocation(fileName, source, flags, runtime, stage), extraFiles == null);
    profile.driverCacheHit = hit ? 1 : 0;
    profile.driverMs = Math.round(performance.now() - invocationStart);
    let clang = await (clangPromise ?? makeClang());
    clangPromise = null;
    clang.FS.writeFile(fileName, source);
    const clangSysrootStart = performance.now();
    stage("clang:sysroot");
    bountyForgeInstallSysroot(clang, runtime.sysroot, extraFiles);
    stage("clang:sysroot-ready");
    profile.clangSysrootMs = Math.round(performance.now() - clangSysrootStart);
    const pchStart = performance.now();
    const device = globalThis.navigator;
    const allowPchBuild = compileOnly && preparePch && !serial && (device?.deviceMemory??0)>=8 && (device?.hardwareConcurrency??0)>=4;
    const pch = invocation.compilerArgs[0]==="-cc1" ? await bountyForgeGetPch(runtime, fileName, flags, source, extraFiles, stage, allowPchBuild) : null;
    if (pch) {
        clang.FS.writeFile("/bountyforge-pch.hpp", pch.source);
        clang.FS.writeFile("/bountyforge.pch", pch.bytes);
        profile.pchCacheHit = pch.hit ? 1 : 0;
        profile.pchBytes = pch.bytes.length;
        profile.pchPreparationMs = Math.round(performance.now() - pchStart);
    }
    const clangCompileStart = performance.now();
    stage("clang:compile");
    const compilerArgs = pch && invocation.compilerArgs[0] === "-cc1"
        ? ["-cc1", "-include-pch", "/bountyforge.pch", ...invocation.compilerArgs.slice(1)]
        : invocation.compilerArgs;
    const beforePchDiagnostics = stderr;
    let exitCode;
    try{exitCode=clang.callMain(compilerArgs);}catch(error){if(!pch)throw error;exitCode=1;}
    if(exitCode!==0 && pch && compilerArgs!==invocation.compilerArgs){
        // Compilation, not execution: retry exactly the original source and
        // driver arguments in a new compiler instance. An incompatible PCH
        // must not change student diagnostics or cause a false failure.
        stage("pch:rejected");
        profile.pchRejected=1;
        bountyForgeDropPch(pch.key);
        stderr=beforePchDiagnostics;
        clang=null;
        const retryStart=performance.now();
        clang=await makeClang();
        clang.FS.writeFile(fileName,source);
        const sysrootStart=performance.now();
        bountyForgeInstallSysroot(clang,runtime.sysroot,extraFiles);
        profile.clangSysrootMs+=Math.round(performance.now()-sysrootStart);
        exitCode=clang.callMain(invocation.compilerArgs);
        profile.pchRetryMs=Math.round(performance.now()-retryStart);
    }
    stage("clang:compiled");
    profile.clangCompileMs = Math.round(performance.now() - clangCompileStart);
    if (exitCode !== 0)
        return { compileOutput: stderr, module: null, profile };
    const binary = clang.FS.readFile(invocation.compilerArtifact, { encoding: "binary" }).slice();
    clang = null;
    const lld = await (lldPromise ?? makeLld());
    lldPromise = null;
    lld.FS.writeFile(invocation.compilerArtifact, binary);
    const lldSysrootStart = performance.now();
    stage("lld:sysroot");
    bountyForgeInstallSysroot(lld, runtime.sysroot, extraFiles,
      BOUNTYFORGE_LLD_LIB_ONLY && extraFiles == null
        ? {prefixes: ["lib/wasm32-wasi/", "lib/clang/20/lib/"]}
        : undefined);
    stage("lld:sysroot-ready");
    profile.lldSysrootMs = Math.round(performance.now() - lldSysrootStart);
    const lldLinkStart = performance.now();
    stage("lld:link");
    exitCode = lld.callMain(invocation.linkerArgs);
    stage("lld:linked");
    profile.lldLinkMs = Math.round(performance.now() - lldLinkStart);
    if (exitCode !== 0)
        return { compileOutput: stderr, module: null, profile };
    const output = lld.FS.readFile(invocation.linerArtifact, { encoding: "binary" });
    if (compileOnly) {
        // The disposable guest worker validates and compiles these bytes under
        // its execution deadline. No redundant WASM compilation here.
        if (!validProgram(output)) throw Error("Invalid or oversized compiled program");
        stage("output:bytes-ready");
        return { compileOutput: stderr, module: null, profile, outputBytes: output.slice() };
    }
    const wasmCompileStart = performance.now();
    stage("output:wasm-compile");
    const module = await WebAssembly.compile(output);
    stage("output:wasm-ready");
    profile.outputWasmCompileMs = Math.round(performance.now() - wasmCompileStart);
    return { compileOutput: stderr, module, profile, outputBytes: output.slice() };
}
`;
  writeFileSync(path, source.slice(0, replaceStart) + "import {createSysrootInstaller} from \"./bountyforge-sysroot-index.mjs\";\nimport {createDriverInvocationCache} from \"./bountyforge-driver-cache.mjs\";\nimport {validProgram} from \"./bountyforge-program-cache.mjs\";\nimport {conservativeNativeSchedule} from \"./bountyforge-native-schedule.mjs\";\nimport {readSysroot as bountyForgeReadSysroot} from \"./bountyforge-sysroot.mjs\";\nconst BOUNTYFORGE_SERIAL_INIT = "+JSON.stringify(Boolean(serialInit))+";\nconst BOUNTYFORGE_SYSROOT = "+JSON.stringify(sysrootDescriptor)+";\nconst BOUNTYFORGE_MODULE_HASHES = "+JSON.stringify(moduleHashes)+";\nconst BOUNTYFORGE_PCH = "+JSON.stringify(Boolean(enablePch))+";\nconst BOUNTYFORGE_LLD_LIB_ONLY = "+JSON.stringify(Boolean(lldLibOnly))+";\n" + replacement + source.slice(end));
  for (const sibling of ["clang.js", "lld.js"]) {
    const factoryPath = path.replace(/[\\/]index\.js$/, `/${sibling}`);
    const factorySource = readFileSync(factoryPath, "utf8");
    const anchor = 'if(Module["instantiateWasm"])';
    if(refresh){
      if(!factorySource.includes('Module["bountyForgeWasmModule"]')||!factorySource.includes(anchor))throw Error("Previous factory patch missing: "+sibling);
      continue;
    }
    if (!factorySource.includes(anchor) || factorySource.includes('Module["bountyForgeWasmModule"]')) {
      throw new Error(`BrowserCC Emscripten ${sibling} patch anchor changed or patch already applied`);
    }
    const hook = 'if(Module["bountyForgeWasmModule"]){return new Promise((resolve,reject)=>{WebAssembly.instantiate(Module["bountyForgeWasmModule"],info).then(instance=>resolve(receiveInstance(instance))).catch(reason=>{readyPromiseReject(reason);reject(reason)})})}';
    writeFileSync(factoryPath, factorySource.replace(anchor, hook + anchor));
  }
}
