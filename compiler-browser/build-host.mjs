// Run on a networked Linux builder. No credentials or backend are required.
import {execFileSync} from "node:child_process";
import {prepareVm} from "./java/prepare-vm.mjs";
import {cpSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync, rmSync, existsSync, readdirSync, statSync} from "node:fs";
import {createHash} from "node:crypto";
import {join, resolve, dirname} from "node:path";
import {tmpdir} from "node:os";
import {fileURLToPath} from "node:url";
import {patchBrowserCc} from "./browsercc-patch.mjs";
import {packSysroot} from "./sysroot-pack.mjs";
import {patchJavaFileManager} from "./java/file-manager-patch.mjs";
import {loadCertifiedCompiler,installCertifiedCompiler} from "./java/certified-static-compiler.mjs";
import {matchCachedRunner, addNoJshellGuard} from "./java/runtime-stamp.mjs";
const root=dirname(fileURLToPath(import.meta.url));
const out=resolve(process.argv[2]||join(root,"dist"));
const skipJava=process.env.BOUNTYFORGE_SKIP_JAVA==="true";
const splitCc=process.env.BOUNTYFORGE_CC_SPLIT_WORKERS==="true";
const reuseRistrettoRuntime=process.env.BOUNTYFORGE_REUSE_RISTRETTO_RUNTIME==="true";
const splitJava=process.env.BOUNTYFORGE_JAVA_SPLIT_WORKERS==="true";
const batchJavaPolls=process.env.BOUNTYFORGE_JAVA_BATCH_POLLS==="true";
const freshJava=process.env.BOUNTYFORGE_JAVA_FRESH_REACTOR==="true";
const persistentJavaAssets=process.env.BOUNTYFORGE_JAVA_PERSISTENT_ASSETS==="true";
const prepareJavaExecutor=process.env.BOUNTYFORGE_JAVA_PREPARE_EXECUTOR==="true";
const preparePristineVm=process.env.BOUNTYFORGE_JAVA_PREPARE_VM==="true";
if(preparePristineVm && !prepareJavaExecutor) throw Error("Pristine JVM preparation requires single-use executors");
const limitJava=process.env.BOUNTYFORGE_JAVA_RESOURCE_LIMITS==="true";
if(limitJava && (!splitJava || skipJava)) throw Error("Java resource-limit experiment requires split workers");
const shareJavaModules=process.env.BOUNTYFORGE_JAVA_SHARE_MODULES==="true";
if(shareJavaModules && (!splitJava || freshJava || skipJava)) throw Error("Module handoff requires persistent split compiler workers");
const reuseJavaFileManager=process.env.BOUNTYFORGE_JAVA_REUSE_FILE_MANAGER==="true";
const profileJava=process.env.BOUNTYFORGE_JAVA_PROFILE_METHODS==="true";
if(profileJava && (!splitJava || freshJava || skipJava)) throw Error("Java method profiling requires persistent split compiler workers");
if(reuseJavaFileManager && (!splitJava || freshJava || skipJava)) throw Error("Java file-manager reuse requires persistent split compiler workers");
if(freshJava && !splitJava) throw Error("Fresh Java reactors require split workers");
if(persistentJavaAssets && (!splitJava || freshJava || shareJavaModules)) throw Error("Persistent Java asset workers require split Java without fresh-reactor or module-handoff experiments");
if(batchJavaPolls && !splitJava) throw Error("Java poll batching requires split workers");
const reuseJdkImage=process.env.BOUNTYFORGE_REUSE_JDK_IMAGE==="true";
const noJshellGuard=reuseJdkImage || process.env.BOUNTYFORGE_JAVA_NO_JSHELL==="true";
if(reuseJdkImage && reuseRistrettoRuntime) throw Error("JDK-only reuse requires rebuilding the WASM runtime");
if(splitJava && skipJava) throw Error("Split Java requires Java runtime");
const staticCertDir=process.env.BOUNTYFORGE_TEAVM_CERT_DIR;
if (prepareJavaExecutor && (!staticCertDir || persistentJavaAssets)) throw Error("Executor preparation requires static Java and disposable workers");
if(staticCertDir&&(!splitJava||skipJava||freshJava||shareJavaModules||profileJava||reuseJavaFileManager))throw Error("Static compiler requires persistent split Java without legacy compiler experiments");
const staticCandidate=staticCertDir?loadCertifiedCompiler(staticCertDir,process.env.BOUNTYFORGE_NATIVE_ORACLE,process.env.BOUNTYFORGE_TEAVM_SDK_SHA256):null;
const staticCompilerPath=staticCandidate?"./teavm-"+staticCandidate.inventorySha256+"/worker.mjs":null;
const npmCommand=process.platform==="win32"?(process.env.ComSpec||"cmd.exe"):"npm";
const npmPrefix=process.platform==="win32"?["/d","/s","/c","npm.cmd"]:[];
const MAX_CHUNK_BYTES=16*1024*1024;
const RISTRETTO_REF=process.env.BOUNTYFORGE_RISTRETTO_REF||"82242635974da370ba18b7feda579d282ed573e5";
const RISTRETTO_ROOT=process.env.BOUNTYFORGE_RISTRETTO_ROOT||join(process.env.LOCALAPPDATA||tmpdir(),"bountyforge","ristretto");
const parents=(process.env.BOUNTYFORGE_PARENTS||"").split(",").filter(Boolean).map(value=>{
  const url=new URL(value);
  if(url.protocol!=="https:" || url.href!==url.origin+"/") throw new Error("Expected exact HTTPS parent origin");
  return url.origin;
});
const parentSuffixes=(process.env.BOUNTYFORGE_PARENT_SUFFIXES||"").split(",").filter(Boolean).map(value=>{
  if(!/^\.[a-z0-9.-]+$/i.test(value)) throw new Error("Expected a DNS host suffix beginning with a dot");
  return value.toLowerCase();
});
if(!parents.length) throw new Error("Set BOUNTYFORGE_PARENTS to allowed application origins.");
if (existsSync(out) && readdirSync(out).length) throw new Error("Build into a new or empty output directory.");
mkdirSync(out,{recursive:true});
cpSync(join(root,"host"),out,{recursive:true});
const host=join(out,"bountyforge");
writeFileSync(join(host,"config.mjs"),"export const allowedParents = "+JSON.stringify(parents)+";\nexport const allowedParentSuffixes = "+JSON.stringify(parentSuffixes)+";\nexport const splitCc = "+JSON.stringify(splitCc)+";\n");
const tmp=mkdtempSync(join(tmpdir(),"bountyforge-"));
function run(cmd,args,cwd=tmp){return execFileSync(cmd,args,{cwd,stdio:"inherit"});}
function pack(spec,folder){
  const name=JSON.parse(execFileSync(npmCommand,[...npmPrefix,"pack",spec,"--ignore-scripts","--json"],{cwd:tmp,encoding:"utf8"}))[0].filename;
  const dest=join(host,"vendor",folder);mkdirSync(dest,{recursive:true});
  run("tar",["-xzf",join(tmp,name),"--strip-components=1","-C",dest]);
}
function replaceOnce(path,oldValue,newValue){
  const source=readFileSync(path,"utf8");
  const candidates=[oldValue,oldValue.replace(/\n/g,"\r\n")];
  const match=candidates.find(candidate=>source.split(candidate).length===2);
  if(!match) throw new Error("Upstream patch anchor changed: "+path);
  writeFileSync(path,source.replace(match,newValue));
}
try {
  pack("browsercc@0.1.1","browsercc");
  // BrowserCC hardcodes the clang++ driver even for .c input. Select driver mode explicitly.
  const cc=join(host,"vendor/browsercc/dist/index.js");
  const serialInit=process.env.BOUNTYFORGE_BROWSERCC_SERIAL_INIT==="true";
  const gzipSysroot=process.env.BOUNTYFORGE_BROWSERCC_GZIP_SYSROOT==="true";
  const enablePch=process.env.BOUNTYFORGE_BROWSERCC_PCH==="true";
  const lldLibOnly=process.env.BOUNTYFORGE_BROWSERCC_LLD_LIB_ONLY==="true";
  if(serialInit&&gzipSysroot)throw Error("Evaluate gzip sysroot with the parallel control, not serial initialization");
  const sysrootDescriptor=gzipSysroot?packSysroot(dirname(cc)):null;
  cpSync(join(root,"sysroot-reader.mjs"),join(dirname(cc),"bountyforge-sysroot.mjs"));
  cpSync(join(root,"sysroot-index.mjs"),join(dirname(cc),"bountyforge-sysroot-index.mjs"));
  cpSync(join(root,"host/bountyforge/native-schedule.mjs"),join(dirname(cc),"bountyforge-native-schedule.mjs"));
  cpSync(join(root,"host/bountyforge/cc-driver-cache.mjs"),join(dirname(cc),"bountyforge-driver-cache.mjs"));
  cpSync(join(root,"host/bountyforge/cc-program-cache.mjs"),join(dirname(cc),"bountyforge-program-cache.mjs"));
  patchBrowserCc(cc,{serialInit,sysrootDescriptor,enablePch,lldLibOnly});
  const patched=readFileSync(cc,"utf8").replace(/clang\.callMain\(\[inputName,\s*\.\.\.flags,\s*["\']-###["\']\]\)/,'clang.callMain(["-x", inputName.endsWith(".c") ? "c" : "c++", inputName, ...flags, "-###"])');
  if(patched===readFileSync(cc,"utf8")) throw new Error("BrowserCC driver patch anchor changed");
  writeFileSync(cc,patched);
  pack("@bjorn3/browser_wasi_shim@0.4.2","wasi");
  pack("pyodide@0.27.7","pyodide");
  let required=["bountyforge/vendor/browsercc/dist/index.js","bountyforge/vendor/wasi/dist/index.js","bountyforge/vendor/pyodide/pyodide.mjs","bountyforge/vendor/pyodide/pyodide.asm.wasm","bountyforge/vendor/pyodide/python_stdlib.zip"];
  if(!skipJava){
    const upstream=RISTRETTO_ROOT;
    mkdirSync(upstream,{recursive:true});
    if(!existsSync(join(upstream,".git"))) run("git",["init"],upstream);
    try { run("git",["remote","get-url","origin"],upstream); } catch { run("git",["remote","add","origin","https://github.com/theseus-rs/ristretto.git"],upstream); }
    run("git",["fetch","--depth=1","origin",RISTRETTO_REF],upstream);
    run("git",["checkout","--detach","FETCH_HEAD"],upstream);
    // The checkout is persistent for Cargo/npm caches, but generated bridge files
    // and prior patch edits must not become patch anchors on the next run.
    run("git",["restore","--source=HEAD","--","web/runner/src/lib.rs","web/shared/protocol.ts","web/shared/manifest.ts","web/shared/runtime.ts","web/shared/worker-client.ts","web/shared/engine.ts","web/shared/runner.worker.ts","web/shared/assets.ts","web/scripts/install-jdks.mjs","web/scripts/build-runtime.mjs","web/vite.config.ts","web/tsconfig.json","web/jdks.json","web/languages.json"],upstream);
    rmSync(join(upstream,"web/bountyforge"),{recursive:true,force:true});
    const web=join(upstream,"web");
    const rust=join(web,"runner/src/lib.rs");
    const profileSource="ristretto_vm/src/execution_profile.rs";
    const runnerCargo="web/runner/Cargo.toml";
    run("git",["restore","--source=HEAD","--",profileSource,runnerCargo],upstream);
    if(profileJava){
      if(RISTRETTO_REF!=="bbdaa31e1c0761cb10c019d67e80d3484429f4e0") throw Error("Method profiling requires pinned bbdaa31");
      replaceOnce(join(upstream,runnerCargo),
        'ristretto_vm = { path = "../../ristretto_vm", default-features = false }',
        'ristretto_vm = { path = "../../ristretto_vm", default-features = false, features = ["execution-profile"] }');
      // The upstream recorder retains method metadata. Bound the number of
      // retained records and explicitly report when the cap may omit activity.
      replaceOnce(join(upstream,profileSource),
        '        let mut records = self.records.lock();\n        #[cfg(all(feature = "execution-measurement", target_has_atomic = "64"))]',
        '        let mut records = self.records.lock();\n        if records.len() >= 8192 && !records.contains_key(&(Arc::as_ptr(method) as usize)) { return; }\n        #[cfg(all(feature = "execution-measurement", target_has_atomic = "64"))]');
    }
    // Restore only the embedded bridge files this experiment owns. The upstream
    // directory must be an isolated, disposable BountyForge build checkout.
    const bridgeRelative="ristretto_javac/src/bridge";
    const bridge=join(upstream,bridgeRelative);
    run("git",["restore","--source=HEAD","--",bridgeRelative+"/java",bridgeRelative+"/classes"],upstream);
    const bridgeSource=join(bridge,"java/org/ristretto/compiler/CompilerBridge.java");
    if(reuseJavaFileManager){
      if(!/^[a-f0-9]{40}$/.test(RISTRETTO_REF) || RISTRETTO_REF!=="bbdaa31e1c0761cb10c019d67e80d3484429f4e0") throw Error("File-manager experiment is pinned to bbdaa31");
      const original=readFileSync(bridgeSource,"utf8").replace(/\r\n/g,"\n");
      writeFileSync(bridgeSource,patchJavaFileManager(original));
      run(process.env.BOUNTYFORGE_BRIDGE_JAVAC||"javac",["--release","8","-d",join(bridge,"classes"),bridgeSource],upstream);
    }
    replaceOnce(join(web,"shared/protocol.ts"),"  source: string;\n  files?: SourceFile[];","  source: string;\n  stdin?: string;\n  files?: SourceFile[];");
    // The Java-only package intentionally carries no Kotlin/Groovy/Scala/Clojure
    // archives. Keep the upstream manifest type while making that scope explicit
    // instead of fabricating downloadable language entries.
    replaceOnce(join(web,"shared/runtime.ts"),"import manifest from '../generated/runtime-manifest.json';","import manifestJson from '../generated/runtime-manifest.json';\nimport type { RuntimeManifest } from './manifest';\n\nconst manifest = manifestJson as unknown as RuntimeManifest;");
    // BountyForge uses disposable Java workers. Forward a decoded terminal error
    // immediately instead of waiting for component polling / stream shutdown.
    // Never synthesize a diagnostic: if javac emits none, the watchdog remains a failure.
    const engine=join(web,"shared/engine.ts");
    replaceOnce(engine,"  let terminal: Event | undefined;","  let terminal: Event | undefined;\n  let terminalForwarded = false;");
    replaceOnce(engine,"      terminal = event;\n      notifyTerminal?.();","      terminal = event;\n      if (event.type === 'error') {\n        terminalForwarded = true;\n        emit(stopped ? { ...event, fatal: true } : event);\n      }\n      notifyTerminal?.();");
    replaceOnce(engine,"      terminal = undefined;","      terminal = undefined;\n      terminalForwarded = false;");
    replaceOnce(engine,"      if (finalEvent) {","      if (finalEvent && !terminalForwarded) {");
    // BountyForge only exposes compile/run. Explicitly reject the optional JShell
    // action in Rust when reusing the compile/run JDK image.
    if(noJshellGuard) writeFileSync(rust,addNoJshellGuard(readFileSync(rust,"utf8")));
    // Stock playground sets stdin to io::empty(); supply bytes at the actual JVM boundary.
    const rustSource=readFileSync(rust,"utf8");
    if(!rustSource.includes("stdin: String")) replaceOnce(rust,"    source: String,\n    #[serde(default)]\n    files: Vec<SourceFile>,",
      "    source: String,\n    #[serde(default)]\n    stdin: String,\n    #[serde(default)]\n    files: Vec<SourceFile>,");
    if(!rustSource.includes("request.stdin.as_bytes()")) replaceOnce(rust,"        let config = configuration(&output_id, &written, paths)\n            .main_class(&request.class_name)",
      "        let config = configuration(&output_id, &written, paths)\n            .stdin(Arc::new(Mutex::new(io::Cursor::new(request.stdin.as_bytes().to_vec()))))\n            .main_class(&request.class_name)");
    if(splitJava){
      cpSync(join(root,"java/wasm-cache.ts"),join(web,"shared/bountyforge-wasm-cache.ts"));
      cpSync(join(root,"java/storage-budget.mjs"),join(web,"shared/storage-budget.mjs"));
      cpSync(join(root,"java/storage-budget.d.mts"),join(web,"shared/storage-budget.d.mts"));
      cpSync(join(root,"java/runtime-asset-read.mjs"),join(web,"shared/bountyforge-runtime-asset-read.mjs"));
      cpSync(join(root,"java/runtime-asset-read.d.mts"),join(web,"shared/bountyforge-runtime-asset-read.d.mts"));
      // A same-origin immutable module worker avoids a redundant fetch/text/Blob
      // conversion and browser-specific Blob worker startup behavior.
      const workerClient=join(web,"shared/worker-client.ts");
      if(!readFileSync(workerClient,"utf8").includes("import workerScript from './runner.worker?worker&url';")) throw Error("Upstream worker-client anchor changed");
      writeFileSync(workerClient,[
        "import workerScript from './runner.worker?worker&url';",
        "export function loadWorker() {",
        "  const url = new URL(workerScript, location.href);",
        "  if (url.origin !== location.origin) throw new Error('Unexpected Java worker origin');",
        "  return Promise.resolve(url.href);",
        "}"
      ].join("\n")+"\n");
      const assetLoader=join(web,"shared/assets.ts");
      replaceOnce(assetLoader,"import type { JavaVersion, Target } from './protocol';","import type { JavaVersion, Target } from './protocol';\nimport { withinStorageBudget } from './storage-budget.mjs';");
      replaceOnce(assetLoader,"cache = await storage?.open(cacheName);","cache = await withinStorageBudget(() => storage?.open(cacheName));");
      replaceOnce(assetLoader,"response = await cache?.match(url);","response = await withinStorageBudget(() => cache?.match(url));");
      const assetSource=readFileSync(assetLoader,"utf8");
      const assetStart=assetSource.indexOf("    const cached = !!response;");
      const assetEnd=assetSource.indexOf("    return bytes;",assetStart);
      if(assetStart<0||assetEnd<0)throw Error("Upstream runtime asset read anchor changed");
      const readReplacement=[
        "    const {bytes,cached} = await readVerifiedRuntimeAsset({entry,url,cachedResponse:response,fetchImpl,report});",
        "    if (!cached && cache) void withinStorageBudget(() => cache?.put(url,new Response(bytes)));",
        "    return bytes;"
      ].join("\n");
      writeFileSync(assetLoader,"import { readVerifiedRuntimeAsset } from './bountyforge-runtime-asset-read.mjs';\n"+assetSource.slice(0,assetStart)+readReplacement+assetSource.slice(assetEnd+"    return bytes;".length));
      cpSync(join(root,"java/guest-scheduler.mjs"),join(web,"shared/guest-scheduler.mjs"));
      cpSync(join(root,"java/guest-scheduler.d.mts"),join(web,"shared/guest-scheduler.d.mts"));
      replaceOnce(engine,"import { filesystem, http } from '@bytecodealliance/preview2-shim';","import { filesystem, http } from '@bytecodealliance/preview2-shim';\nimport { driveGuest } from './guest-scheduler.mjs';");
      replaceOnce(engine,[
        "          while (!outputLimitExceeded && !(await component.pollRequest())) {",
        "            await new Promise<void>((resume) => {",
        "              turns.port1.onmessage = () => resume();",
        "              turns.port2.postMessage(null);",
        "            });",
        "          }"
      ].join("\n"),[
        "          await driveGuest(async () => await component.pollRequest(), () => outputLimitExceeded,",
        "            () => new Promise<void>((resume) => {",
        "              turns.port1.onmessage = () => resume();",
        "              turns.port2.postMessage(null);",
        "            }), () => performance.now(), {batch: "+(batchJavaPolls?8:1)+", budgetMs: 12,",
        "              report: (profile) => emit({id: request.id, type: 'guest-profile', profile})});"
      ].join("\n"));
      replaceOnce(engine,"import { filesystem, http } from '@bytecodealliance/preview2-shim';","import { filesystem, http } from '@bytecodealliance/preview2-shim';\nimport { compileCachedModule } from './bountyforge-wasm-cache';");
      replaceOnce(engine,"    return WebAssembly.compile(bytes);",freshJava?"    return getModule ? getModule(name, bytes) : WebAssembly.compile(bytes);":"    return compileCachedModule(name, bytes);");
      if(persistentJavaAssets){
        replaceOnce(engine,"export async function createEngine(assets: Assets, emit: (event: Event) => void) {",
          "export async function createEngine(assets: Assets, emit: (event: Event) => void, getModule?: (name:string, bytes:Uint8Array<ArrayBuffer>) => Promise<WebAssembly.Module>) {");
        replaceOnce(engine,"    return compileCachedModule(name, bytes);","    return getModule ? getModule(name, bytes) : compileCachedModule(name, bytes);");
        replaceOnce(engine,"  const root: Tree = {\n    dir: {\n      jdk: mergeArchives([jdk]),\n      languages: extractLanguageTree(assets),\n      workspace: { dir: {} },\n      tmp: { dir: {} },\n    },\n  };\n  filesystem._setFileData(root);\n  filesystem._setPreopens({ '/': root });",
          "  const createRoot = (): Tree => ({\n    dir: {\n      jdk: mergeArchives([jdk]),\n      languages: extractLanguageTree(assets),\n      workspace: { dir: {} },\n      tmp: { dir: {} },\n    },\n  });\n  let root = createRoot();\n  filesystem._setFileData(root);\n  filesystem._setPreopens({ '/': root });");
        replaceOnce(engine,"      outputLimitExceeded = false;\n      try {",
          "      outputLimitExceeded = false;\n      root = createRoot();\n      filesystem._setFileData(root);\n      filesystem._setPreopens({ '/': root });\n      try {");
        replaceOnce(engine,"      return !stopped;\n    },\n  };",
          "      return !stopped;\n    },\n    dispose() {\n      stopped = true;\n      stopComponent?.();\n    },\n  };");
        cpSync(join(root,"java/persistent-assets-worker.ts"),join(web,"shared/runner.worker.ts"));
      }
      if(shareJavaModules){
        replaceOnce(engine,"export async function createEngine(assets: Assets, emit: (event: Event) => void) {",
          "export async function createEngine(assets: Assets, emit: (event: Event) => void, getModule?: (name:string, bytes:Uint8Array<ArrayBuffer>) => Promise<WebAssembly.Module>) {");
        replaceOnce(engine,"    return compileCachedModule(name, bytes);",
          "    return getModule ? getModule(name, bytes) : compileCachedModule(name, bytes);");
        cpSync(join(root,"java/module-sharing-worker.ts"),join(web,"shared/runner.worker.ts"));
        cpSync(join(root,"java/module-handoff.mjs"),join(web,"shared/module-handoff.mjs"));
        cpSync(join(root,"java/module-handoff.d.mts"),join(web,"shared/module-handoff.d.mts"));
      }
      if(freshJava){
        replaceOnce(engine,"export async function createEngine(assets: Assets, emit: (event: Event) => void) {","export async function createEngine(assets: Assets, emit: (event: Event) => void, getModule?: (name:string, bytes:Uint8Array<ArrayBuffer>) => Promise<WebAssembly.Module>, reportStage?: (stage:string) => void) {");
        replaceOnce(engine,"  const root: Tree = {","  reportStage?.('archive-extraction');\n  const root: Tree = {");
        replaceOnce(engine,"  const component = await instantiate(async (name) => {","  reportStage?.('wasm-instantiation');\n  const component = await instantiate(async (name) => {");
        replaceOnce(engine,"  stopComponent = () =>","  reportStage?.('wasm-ready');\n  stopComponent = () =>");
        // The runner emits ordered NDJSON and EventDecoder flushes both Java
        // output streams before the terminal event. For single-use workers only,
        // deliver that actual terminal event without waiting for a potentially
        // stalled WASI stream shutdown. The parent immediately destroys the
        // worker; persistent sessions still require full request cleanup.
        replaceOnce(engine,"      if (event.type === 'error') {","      if (event.type === 'error' || (event.type === 'done' && request.language === 'java' && (request.action === 'compile' && request.emitClassFiles || request.action === 'run' && request.classBytes?.length))) {");
        // The only reusable objects are immutable WebAssembly.Module instances.
        // A fresh worker uses the trusted parent-supplied modules rather than
        // IndexedDB structured cloning on every request.
        cpSync(join(root,"java/fresh-worker.ts"),join(web,"shared/runner.worker.ts"));
      }
      if (prepareJavaExecutor) {
        replaceOnce(engine,"export async function createEngine(assets: Assets, emit: (event: Event) => void) {",
          "export async function createEngine(assets: Assets, emit: (event: Event) => void, getModule?: (name:string, bytes:Uint8Array<ArrayBuffer>) => Promise<WebAssembly.Module>) {");
        replaceOnce(engine,"    return compileCachedModule(name, bytes);","    return getModule ? getModule(name, bytes) : compileCachedModule(name, bytes);");
        cpSync(join(root,"java/single-use-worker.ts"),join(web,"shared/runner.worker.ts"));
        replaceOnce(join(web,"shared/protocol.ts"),"action: 'compile' | 'check' | 'run' | 'jshell';","action: 'compile' | 'check' | 'run' | 'jshell' | 'prepare';");
      }
      // Compile-only workers never execute student bytecode. A disposable second
      // worker loads verified class bytes into a fresh VM and virtual filesystem.
      const protocolPath=join(web,"shared/protocol.ts");
      replaceOnce(protocolPath,"  stdin?: string;\n  files?: SourceFile[];","  stdin?: string;\n  classBytes?: number[][];\n  emitClassFiles?: boolean;\n  files?: SourceFile[];");
      replaceOnce(protocolPath,"  | { id: number; type: 'compiled'; classes: number }","  | { id: number; type: 'compiled'; classes: number }\n  | { id: number; type: 'class-files'; classes: number[][] }\n  | { id: number; type: 'guest-profile'; profile: {polls:number; yields:number; pollMs:number; yieldMs:number} }");
      replaceOnce(rust,"    stdin: String,\n    #[serde(default)]\n    files: Vec<SourceFile>,","    stdin: String,\n    #[serde(default)]\n    class_bytes: Vec<Vec<u8>>,\n    #[serde(default)]\n    emit_class_files: bool,\n    #[serde(default)]\n    files: Vec<SourceFile>,");
      replaceOnce(rust,'    emit(&json!({"id": id, "type": "phase", "phase": "compiling"}))?;',[
        '    if request.action == Action::Run && !request.class_bytes.is_empty() {',
        '        if request.class_bytes.len() > 256 || request.class_bytes.iter().map(Vec::len).sum::<usize>() > 262144 {',
        '            return Err("Compiled classes exceed browser practice limits".into());',
        '        }',
        '        let output_id = Arc::new(AtomicU32::new(id));',
        '        let written = Arc::new(AtomicUsize::new(0));',
        '        let memory = Memory::new("bountyforge-execution");',
        '        for bytecode in &request.class_bytes { memory.add_class(bytecode).await?; }',
        '        let config = configuration(&output_id, &written, paths)',
        '            .stdin(Arc::new(Mutex::new(io::Cursor::new(request.stdin.as_bytes().to_vec()))))',
        '            .main_class(&request.class_name)',
        '            .class_path(ClassPath::new(vec![ClassPathEntry::Memory(memory)]))',
        '            .build()?;',
        '        let vm = VM::new(config).await?;',
        '        emit(&json!({"id": id, "type": "phase", "phase": "running"}))?;',
        '        if let Err(error) = vm.invoke_main(&[] as &[&str]).await {',
        '            return report_vm_error(id, &vm, error).await;',
        '        }',
        '        emit(&json!({"id": id, "type": "done", "exitCode": 0}))?;',
        '        return Ok(());',
        '    }',
        '    emit(&json!({"id": id, "type": "phase", "phase": "compiling"}))?;'
      ].join("\n"));
      replaceOnce(rust,'    if request.include_bytecode {',[
        '    if request.action == Action::Compile && request.emit_class_files {',
        '        if classes.len() > 256 || classes.iter().map(|(_, bytes)| bytes.len()).sum::<usize>() > 262144 {',
        '            return Err("Compiled classes exceed browser practice limits".into());',
        '        }',
        '        let bytes: Vec<&[u8]> = classes.iter().map(|(_, bytes)| bytes).collect();',
        '        emit(&json!({"id": id, "type": "class-files", "classes": bytes}))?;',
        '    }',
        '    if request.include_bytecode {'
      ].join("\n"));
    }
    if(profileJava) replaceOnce(rust,"    let classes = match session\n        .compiler\n        .compile_sources(&sources, &[\"-proc:none\", \"-g\"])\n        .await\n    {","    // Diagnostic only: per-request method-entry deltas, not CPU attribution.\n    let vm = session.compiler.vm();\n    let checkpoint = vm.execution_profile_checkpoint(\"bountyforge-javac\");\n    let gc_before = vm.garbage_collector().statistics().ok();\n    let compile_result = session.compiler.compile_sources(&sources, &[\"-proc:none\", \"-g\"]).await;\n    let gc_after = vm.garbage_collector().statistics().ok();\n    let snapshot = vm.execution_profile_since(checkpoint);\n    match snapshot {\n        Ok(mut interval) => {\n            let recorded = interval.methods.len();\n            let interpreter_entries: u64 = interval.methods.iter().map(|m| m.activity.interpreter_entries).sum();\n            let intrinsic_entries: u64 = interval.methods.iter().map(|m| m.activity.intrinsic_entries).sum();\n            interval.methods.sort_unstable_by_key(|m| std::cmp::Reverse(m.activity.interpreter_entries.saturating_add(m.activity.intrinsic_entries)));\n            let top: Vec<_> = interval.methods.iter().take(24).filter(|m| m.activity.interpreter_entries > 0 || m.activity.intrinsic_entries > 0).map(|m| {\n                let a = &m.activity;\n                json!({\"class\": a.class.chars().take(160).collect::<String>(), \"name\": a.name.chars().take(96).collect::<String>(), \"descriptor\": a.descriptor.chars().take(160).collect::<String>(),\n                    \"interpreterEntries\": a.interpreter_entries, \"intrinsicEntries\": a.intrinsic_entries})\n            }).collect();\n            let gc = match (gc_before, gc_after) {\n                (Some(a), Some(b)) => json!({\"collectionsBefore\": a.collections_completed, \"collectionsAfter\": b.collections_completed,\n                    \"liveBytesBefore\": a.bytes_live, \"liveBytesAfter\": b.bytes_live, \"bytesFreedBefore\": a.bytes_freed, \"bytesFreedAfter\": b.bytes_freed}),\n                _ => serde_json::Value::Null,\n            };\n            emit(&json!({\"id\": id, \"type\": \"compiler-method-profile\", \"diagnosticOnly\": true, \"qualification\": false,\n                \"recordedMethods\": recorded, \"recordCap\": 8192, \"possiblyTruncated\": recorded >= 8192, \"interpreterEntries\": interpreter_entries,\n                \"intrinsicEntries\": intrinsic_entries, \"gc\": gc, \"top\": top}))?;\n        }\n        Err(_) => emit(&json!({\"id\": id, \"type\": \"compiler-method-profile\", \"diagnosticOnly\": true, \"qualification\": false, \"profileError\": true}))?,\n    }\n    let classes = match compile_result {");
    if(limitJava){
      if(RISTRETTO_REF!=="bbdaa31e1c0761cb10c019d67e80d3484429f4e0")throw Error("Java resource-limit experiment requires pinned bbdaa31");
      // The compiler and disposable execution VM have separate managed budgets.
      // These do not cap all browser allocations or WASM linear memory.
      replaceOnce(rust,"let config = configuration(&id, &written, paths).build()?;",
        "let config = configuration(&id, &written, paths).max_heap_size(256 * 1024 * 1024).max_metaspace_size(128 * 1024 * 1024).build()?;");
      const boundary='        let config = configuration(&output_id, &written, paths)\n            .stdin(Arc::new(Mutex::new(io::Cursor::new(request.stdin.as_bytes().to_vec()))))\n            .main_class(&request.class_name)\n            .class_path(ClassPath::new(vec![ClassPathEntry::Memory(memory)]))';
      // The split branch has a unique preceding class-byte loading loop.
      replaceOnce(rust,'        for bytecode in &request.class_bytes { memory.add_class(bytecode).await?; }\n'+boundary,
        '        for bytecode in &request.class_bytes { memory.add_class(bytecode).await?; }\n'+boundary+'\n            .max_heap_size(64 * 1024 * 1024)\n            .max_metaspace_size(32 * 1024 * 1024)');
    }
    // Trusted phase markers for Java performance analysis. These are emitted by
    // the Rust runner, never by student code, and are surfaced in the existing
    // worker-stage telemetry path.
    replaceOnce(rust,"use std::sync::Arc;","use std::sync::Arc;");
    replaceOnce(rust,
      "    let previous = COMPILER.with(|cell| cell.borrow_mut().take());",
      "    emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"compiler-session\"}))?;\n    let previous = COMPILER.with(|cell| cell.borrow_mut().take());");
    replaceOnce(rust,
      "    let session = match previous {\n        Some(session) if session.version == request.java_version => session,\n        _ => new_compiler(request, paths).await?,\n    };",
      "    let session = match previous {\n        Some(session) if session.version == request.java_version => {\n            emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"compiler-reused\"}))?;\n            session\n        }\n        _ => {\n            emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"compiler-created\"}))?;\n            new_compiler(request, paths).await?\n        }\n    };\n    emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"compiler-ready\"}))?;");
    replaceOnce(rust,
      "    emit(&json!({\"id\": id, \"type\": \"compiled\", \"classes\": classes.len()}))?;",
      "    emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"javac-complete\"}))?;\n    emit(&json!({\"id\": id, \"type\": \"compiled\", \"classes\": classes.len()}))?;");
    replaceOnce(rust,
      "        let vm = VM::new(config).await?;\n        emit(&json!({\"id\": id, \"type\": \"phase\", \"phase\": \"running\"}))?;",
      "        emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"execution-vm-init\"}))?;\n        let vm = VM::new(config).await?;\n        emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"execution-vm-ready\"}))?;\n        emit(&json!({\"id\": id, \"type\": \"phase\", \"phase\": \"running\"}))?;");
    replaceOnce(rust,
      "        emit(&json!({\"id\": id, \"type\": \"done\", \"exitCode\": 0}))?;",
      "        emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"execution-complete\"}))?;\n        emit(&json!({\"id\": id, \"type\": \"done\", \"exitCode\": 0}))?;");
    if (preparePristineVm) {
      prepareVm(rust);
      replaceOnce(join(web,"shared/runner.worker.ts"),"const prepareJvm = false;","const prepareJvm = true;");
    }
    const entry=join(web,"bountyforge");mkdirSync(entry);
    cpSync(join(root,"java/index.html"),join(entry,"index.html"));
      writeFileSync(join(entry,"main.ts"),readFileSync(join(root,splitJava?"java/split-main.ts":"java/main.ts"),"utf8").replace("__BOUNTYFORGE_PARENTS__",JSON.stringify(parents)).replace("__BOUNTYFORGE_PARENT_SUFFIXES__",JSON.stringify(parentSuffixes)).replace("__BOUNTYFORGE_FRESH_REACTOR__",JSON.stringify(freshJava)).replace("__BOUNTYFORGE_SHARE_MODULES__",JSON.stringify(shareJavaModules)).replace("__BOUNTYFORGE_PERSISTENT_ASSETS__",JSON.stringify(persistentJavaAssets)).replace("__BOUNTYFORGE_RESOURCE_LIMITS__",JSON.stringify(limitJava)).replace("__BOUNTYFORGE_STATIC_COMPILER__",JSON.stringify(staticCompilerPath)));
    if (prepareJavaExecutor) replaceOnce(join(entry,"main.ts"),"const prepareSingleUse = false;","const prepareSingleUse = true;");
    replaceOnce(join(web,"vite.config.ts"),"['playground/index.html', 'jshell/index.html']","['playground/index.html', 'jshell/index.html', 'bountyforge/index.html']");
    replaceOnce(join(web,"tsconfig.json"),'"include": ["shared", "playground", "jshell", "vite.config.ts", "playwright.config.ts"]','"include": ["shared", "playground", "jshell", "bountyforge", "vite.config.ts", "playwright.config.ts"]');
    if(!existsSync(join(web,"node_modules")) || !existsSync(join(web,process.platform==="win32"?"node_modules/.bin/tsc.cmd":"node_modules/.bin/tsc"))) run(npmCommand,[...npmPrefix,"ci"],web);
    const jdksPath=join(web,"jdks.json"), languagesPath=join(web,"languages.json");
    const fullJdks=readFileSync(jdksPath,"utf8"), fullLanguages=readFileSync(languagesPath,"utf8");
    // Preserve the exact pinned archive checksum even for an offline/local download.
    const installer=join(web,"scripts/install-jdks.mjs");
    replaceOnce(installer,"      ['--proto', '=https', '--tlsv1.2', '-fLsS', '--retry', '3', url, '-o', archive],","      ['--proto', '=https', '--tlsv1.2', '-fLsS', '--connect-timeout', '15', '--max-time', '600', '--speed-limit', '1024', '--speed-time', '45', '--retry', '2', '--retry-max-time', '900', url, '-o', archive],");
    replaceOnce(installer,"    execFileSync(\n      'curl',","    if (process.env.BOUNTYFORGE_JDK_ARCHIVE) {\n      const local = readFileSync(process.env.BOUNTYFORGE_JDK_ARCHIVE);\n      if (createHash('sha256').update(local).digest('hex') !== sha256) throw new Error('Local Corretto archive checksum mismatch');\n      const { copyFileSync } = await import('node:fs');\n      copyFileSync(process.env.BOUNTYFORGE_JDK_ARCHIVE, archive);\n    } else execFileSync(\n      'curl',");
    if(reuseJdkImage){
      // Reuse ONLY the previously generated, exact-version JDK image; regenerate
      // all WASM and generated bindings from the current Rust source.
      const runtimeBuilder=join(web,"scripts/build-runtime.mjs");
      replaceOnce(runtimeBuilder,"import { zipSync } from 'fflate';","import { zipSync, unzipSync } from 'fflate';");
      replaceOnce(runtimeBuilder,"if (!process.argv.includes('--skip-rust')) {",[
        "const previousManifest = JSON.parse(readFileSync(join(generated, 'runtime-manifest.json'), 'utf8'));",
        "const pinned = jdks.find(jdk => jdk.major === 21);",
        "const entry = previousManifest.jdks?.[21];",
        "if (jdks.length !== 1 || !pinned || !entry || entry.version !== pinned.version || !/^[a-f0-9]{16}-jdk-21\\.zip$/.test(entry.file)) throw new Error('No matching cached Java 21 image; supply exact Corretto archive instead.');",
        "const previousJdk = readFileSync(join(assets, entry.file));",
        "if (previousJdk.length !== entry.size || createHash('sha256').update(previousJdk).digest('hex') !== entry.sha256 || !entry.file.startsWith(entry.sha256.slice(0,16)+'-')) throw new Error('Cached Java 21 image failed integrity verification');",
        "const cachedJdkFiles = unzipSync(previousJdk);",
        // BrowserJShell is used only by the removed JShell entrypoint, never javac or Main.
        "const release = cachedJdkFiles.release ? Buffer.from(cachedJdkFiles.release).toString('utf8') : '';",
        "const exactCorrettoRelease = release.includes(pinned.version) || (pinned.version === '21.0.12.12.1' && release.includes('JAVA_VERSION=\\\"21.0.12.1\\\"'));",
        "if (!exactCorrettoRelease || !cachedJdkFiles['lib/modules'] || cachedJdkFiles['lib/modules'].length < 4 || !Object.keys(cachedJdkFiles).some(name=>name.startsWith('legal/') && cachedJdkFiles[name].length > 0)) throw new Error('Cached Java 21 image failed version or required-file verification');",
        "if (!cachedJdkFiles['browser-jshell.jar']) console.log('Cached JDK has no JShell bridge; compile/run only.');",
        "console.log('Reusing verified exact-version JDK image; rebuilding the WASM engine.');",
        "if (!process.argv.includes('--skip-rust')) {"
      ].join("\n"));
      replaceOnce(runtimeBuilder,"for (const { major, version } of jdks) {",[
        "for (const { major, version } of jdks) {",
        "  if (major === 21) {",
        "    manifest.jdks[major] = { version, ...asset('jdk-21.zip', previousJdk) };",
        "    notices.push('\\n=== Amazon Corretto '+version+' ===\\nSource: https://github.com/corretto/corretto-21/tree/'+version);",
        "    for (const [path, bytes] of Object.entries(cachedJdkFiles)) {",
        "      if (path.startsWith('legal/') || /^(LICENSE|ASSEMBLY_EXCEPTION|THIRD_PARTY_README)$/.test(path)) notices.push('\\n--- '+path+' ---\\n'+Buffer.from(bytes).toString('utf8'));",
        "    }",
        "    continue;",
        "  }"
      ].join("\n"));
    }
    const runtimeStamp=join(web,"generated/bountyforge-runtime-build.sha256");
    const runtimeHashParts=[];
    if(reuseJavaFileManager){
      runtimeHashParts.push("java-file-manager-reuse-v1");
      runtimeHashParts.push(readFileSync(bridgeSource));
      const classes=join(bridge,"classes/org/ristretto/compiler");
      for(const name of readdirSync(classes).sort()) if(name.endsWith(".class")) runtimeHashParts.push(name,readFileSync(join(classes,name)));
    }
    if(profileJava){
      runtimeHashParts.push("java-method-profile-v1");
      runtimeHashParts.push(readFileSync(join(upstream,profileSource)));
      runtimeHashParts.push(readFileSync(join(upstream,runnerCargo)));
    }
    const hashRunner=bytes=>{const h=createHash("sha256").update(RISTRETTO_REF).update(bytes);for(const part of runtimeHashParts)h.update(part);return h.digest("hex");};
    let runtimeKey=hashRunner(readFileSync(rust));
    if(reuseRistrettoRuntime && existsSync(runtimeStamp)) {
      const cached=readFileSync(runtimeStamp,"utf8").trim();
      if(cached!==runtimeKey) {
        const match=matchCachedRunner(readFileSync(rust),cached,hashRunner,{allowGuard:!noJshellGuard});
        if(match) {
          writeFileSync(rust,match.bytes);
          runtimeKey=hashRunner(readFileSync(rust));
          console.log("Matched existing runtime stamp exactly using "+match.variant+"; no Rust rebuild or stamp modification.");
        }
      }
    }
    if(reuseRistrettoRuntime && (splitJava || existsSync(runtimeStamp)) && (!existsSync(runtimeStamp)||readFileSync(runtimeStamp,"utf8").trim()!==runtimeKey)) {
      const cached=existsSync(runtimeStamp)?readFileSync(runtimeStamp,"utf8").trim():"missing";
      const runnerBytes=readFileSync(rust);
      const runnerLf=runnerBytes.toString("utf8").replace(/\r\n/g,"\n");
      const simpleStamp=!reuseJavaFileManager&&!profileJava;
      console.error(JSON.stringify({reason:"Java runtime build mismatch",cached,expected:runtimeKey,
        upstream:RISTRETTO_REF,root:RISTRETTO_ROOT,splitJava,limitJava,reuseJdkImage,reuseJavaFileManager,profileJava,
        runnerSha256:createHash("sha256").update(runnerBytes).digest("hex"),
        ...(simpleStamp?{lfCandidate:createHash("sha256").update(RISTRETTO_REF).update(runnerLf).digest("hex"),
          crlfCandidate:createHash("sha256").update(RISTRETTO_REF).update(runnerLf.replace(/\n/g,"\r\n")).digest("hex")}:{})
      },null,2));
      throw Error("Java runtime build mismatch: select the exact matching certified cache/configuration or rebuild; never overwrite the stamp to force reuse");
    }
    try {
      if(!reuseRistrettoRuntime){
        const jdks=JSON.parse(fullJdks);
        const java21=jdks["21"]||jdks.find?.(entry=>String(entry.major)==="21");
        if(!java21) throw new Error("Java 21 entry missing from Ristretto jdks.json");
        // Ristretto's installer consumes the manifest as an array; keep only the
        // Java 21 entry without changing the upstream schema.
        writeFileSync(jdksPath,JSON.stringify([java21],null,2)+"\n");
        writeFileSync(languagesPath,"{}\n");
        if(!reuseJdkImage) run(npmCommand,[...npmPrefix,"run","install:jdks"],web);
        run(npmCommand,[...npmPrefix,"run","build:runtime"],web);
        writeFileSync(runtimeStamp,runtimeKey+"\n");
      } else {
        const cachedRuntime=join(web,"public/runtime");
        const cachedManifest=join(web,"generated/runtime-manifest.json");
        if(!existsSync(cachedRuntime) || !existsSync(cachedManifest)) throw new Error("Validated Ristretto runtime cache is incomplete");
        console.log("Reusing validated Ristretto runtime and Java 21 assets; rebuilding bridge only.");
      }
      run(npmCommand,[...npmPrefix,"run","build"],web);
    } finally {
      writeFileSync(jdksPath,fullJdks);
      writeFileSync(languagesPath,fullLanguages);
    }
    cpSync(join(web,"dist"),join(out,"ristretto"),{recursive:true});
    // The Java bridge is served below an immutable runtime prefix. Vite emits
    // root-absolute asset URLs by default, which makes r2.dev/Pages versioned
    // prefixes request /ristretto/assets/* from the bucket root. Keep the
    // entrypoint prefix-relative so the same package works from any approved
    // HTTPS base URL without weakening origin checks.
    const javaEntrypoint=join(out,"ristretto/bountyforge/index.html");
    if(existsSync(javaEntrypoint)){
      const html=readFileSync(javaEntrypoint,"utf8");
      writeFileSync(javaEntrypoint,html.replaceAll('src="/ristretto/assets/','src="../assets/').replaceAll('href="/ristretto/assets/','href="../assets/'));
    }
    const javaAssets=join(out,"ristretto/assets");
    if(existsSync(javaAssets)){
      for(const name of readdirSync(javaAssets)){
        if(!name.endsWith(".js")) continue;
        const file=join(javaAssets,name);
        const source=readFileSync(file,"utf8");
        const relative=source
          .replaceAll('`/ristretto/assets/','`../assets/')
          .replaceAll('"/ristretto/assets/','"../assets/')
          .replaceAll('`/ristretto/runtime/','`../runtime/')
          .replaceAll('"/ristretto/runtime/','"../runtime/');
        const fixed=relative.replaceAll('new URL(`../runtime/`,location.origin)','new URL("../runtime/",import.meta.url)');
        if(fixed!==source) writeFileSync(file,fixed);
      }
    }
    if(staticCandidate)installCertifiedCompiler(staticCandidate,join(out,"ristretto/bountyforge"),join(root,"alternatives/teavm-compile-worker.mjs"));
    cpSync(rust,join(out,"ristretto","BOUNTYFORGE-modified-runner.rs"));
    required.push("ristretto/bountyforge/index.html");
  }
  const chunkManifest=[];
  function filesUnder(dir){
    const files=[];
    for(const name of readdirSync(dir).sort()){
      const file=join(dir,name);
      if(statSync(file).isDirectory()) files.push(...filesUnder(file));
      else files.push(file);
    }
    return files;
  }
  for(const file of filesUnder(host)){
    const size=statSync(file).size;
    if(size<=MAX_CHUNK_BYTES) continue;
    const relative=file.slice(host.length+1).replaceAll("\\", "/");
    const bytes=readFileSync(file);
    const assetSha256=createHash("sha256").update(bytes).digest("hex");
    const chunkDir=join(dirname(file),"chunks");
    mkdirSync(chunkDir,{recursive:true});
    const chunks=[];
    for(let offset=0,index=0;offset<bytes.length;offset+=MAX_CHUNK_BYTES,index++){
      const part=bytes.subarray(offset,Math.min(offset+MAX_CHUNK_BYTES,bytes.length));
      const name=relative.split("/").pop()+`.`+assetSha256.slice(0,16)+`.part-${String(index).padStart(3,"0")}`;
      const chunkPath=join(chunkDir,name);
      writeFileSync(chunkPath,part);
      chunks.push({path:chunkPath.slice(host.length+1).replaceAll("\\", "/"),size:part.length,sha256:createHash("sha256").update(part).digest("hex")});
    }
    rmSync(file);
    chunkManifest.push({asset:relative,size,sha256:assetSha256,chunks});
  }
  writeFileSync(join(host,"runtime-chunks.json"),JSON.stringify({version:1,max_chunk_bytes:MAX_CHUNK_BYTES,assets:chunkManifest},null,2)+"\n");
  for(const file of required) if(!existsSync(join(out,file))) throw new Error("Missing runtime asset: "+file);
  // Remove upstream playground entry pages; keep only our allowlisted bridge.
  if(!skipJava){
    rmSync(join(out,"ristretto/playground"),{recursive:true,force:true});
    rmSync(join(out,"ristretto/jshell"),{recursive:true,force:true});
  }
  cpSync(join(root,"serve-host.mjs"),join(out,"serve-host.mjs"));
  const cspParents=[...parents,...parentSuffixes.map(suffix=>"https://*"+suffix)].join(" ");
  const csp="default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self' blob:; connect-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-src 'self'; frame-ancestors "+cspParents+"; base-uri 'none'; form-action 'none'; object-src 'none'";
  writeFileSync(join(out,"host-policy.json"),JSON.stringify({parents,parentSuffixes,csp},null,2));
  // Pages reads _headers from the deployment root. Keep the runner's policy
  // explicit and reproducible when this output is deployed as its own Pages
  // project; the portable Node host applies the same values from host-policy.
  writeFileSync(join(out,"_headers"),[
    "/*",
    "  Content-Security-Policy: "+csp,
    "  X-Content-Type-Options: nosniff",
    "  Referrer-Policy: no-referrer",
    "  Cross-Origin-Resource-Policy: same-origin",
    "  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()",
    "  X-Robots-Tag: noindex",
    "",
    "/vendor/*",
    "  Cache-Control: public, max-age=31536000, immutable",
    "",
    "/runtime/*",
    "  Cache-Control: public, max-age=31536000, immutable",
    "",
    "/bountyforge/",
    "  Cache-Control: no-store",
    "",
    "/ristretto/bountyforge/",
    "  Cache-Control: no-store",
    "",
    "/bountyforge/*.html",
    "  Cache-Control: no-store",
    "",
    "/bountyforge/*.mjs",
    "  Cache-Control: no-store",
    "",
    "/ristretto/*.html",
    "  Cache-Control: no-store",
    "",
    "/ristretto/*.js",
    "  Cache-Control: no-store",
    ""
  ].join("\n"));
  const inventory=[];
  function scan(dir){
    for(const name of readdirSync(dir).sort()){
      const file=join(dir,name);
      if(statSync(file).isDirectory()) scan(file);
      else {const bytes=readFileSync(file);inventory.push({path:file.slice(out.length+1).replaceAll("\\", "/"),size:bytes.length,sha256:createHash("sha256").update(bytes).digest("hex")});}
    }
  }
  scan(out);
  writeFileSync(join(out,"runtime-inventory.json"),JSON.stringify(inventory,null,2));
  const oversized=inventory.filter(f=>f.size>25*1024*1024);
  if(oversized.length) throw new Error("Pages-incompatible assets remain: "+oversized.map(f=>f.path).join(", "));
  console.log("Built "+inventory.length+" runtime assets in "+out+"; chunked "+chunkManifest.length+" oversized assets; all deployment files are below Pages' per-file limit.");
  console.log("Do not deploy until redistribution notices/source obligations are reviewed and smoke tests pass.");
} finally {rmSync(tmp,{recursive:true,force:true});}
