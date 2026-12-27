// Browser-only correctness and latency harness for a complete verified runtime
// package. No requests leave the test browser: the approved HTTPS origins are
// fulfilled from local files. This measures local browser CPU/preparation,
// not CDN, physical-device or deployed-UI latency.
import {chromium} from "playwright";
import {build} from "../frontend/node_modules/esbuild/lib/main.js";
import {readFileSync,statSync} from "node:fs";
import {createHash} from "node:crypto";
import {resolve,extname,dirname} from "node:path";
import {execFileSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import assert from "node:assert/strict";
import {PARENTS} from "./runtime-worker/src/index.mjs";
const root=resolve(process.argv[2]??"");
const inventory=readFileSync(resolve(root,"runtime-inventory.json"));
const version=createHash("sha256").update(inventory).digest("hex");
const entries=new Map(JSON.parse(inventory).map(e=>[e.path,e]));
assert(entries.size===JSON.parse(inventory).length,"duplicate inventory path");
for(const [path,e] of entries){
  assert(typeof path==="string" && !path.includes("\\") && !path.split("/").some(x=>!x||x==="."||x===".."));
  const bytes=readFileSync(resolve(root,path));
  assert.equal(bytes.length,e.size,path);
  assert.equal(createHash("sha256").update(bytes).digest("hex"),e.sha256,path);
}
const app="https://codex-runtime-worker-product.bountycode.pages.dev";
const host="https://bountyforge-benchmark.invalid";
const base=host+"/versions/"+version+"/";
const warmCount=Number(process.env.BOUNTYFORGE_WARM_RUNS??3);
const pause=Number(process.env.BOUNTYFORGE_EDIT_MS??3800);
const draft=process.env.BOUNTYFORGE_PREPARE_DRAFT==="true";
const edited=process.env.BOUNTYFORGE_EDIT_EACH_RUN==="true";
const semanticEdits=process.env.BOUNTYFORGE_SEMANTIC_EDITS==="true";
const gate=Number(process.env.BOUNTYFORGE_WARM_P95_MS??0);
const firstLead=Number(process.env.BOUNTYFORGE_FIRST_LEAD_MS??pause);
const firstEdit=Number(process.env.BOUNTYFORGE_FIRST_EDIT_MS??0);
const firstGate=Number(process.env.BOUNTYFORGE_FIRST_CLICK_MS??0);
const revision=process.env.BOUNTYFORGE_COMPILER_REVISION;
assert(Number.isFinite(firstLead)&&firstLead>=0&&firstLead<=30000);
assert(Number.isFinite(firstEdit)&&firstEdit>=0&&firstEdit<=firstLead);
assert(Number.isFinite(firstGate)&&firstGate>=0);
assert(!firstEdit||draft,"first edit requires draft preparation");

assert(Number.isInteger(warmCount)&&warmCount>=1&&warmCount<=100);
assert(Number.isFinite(pause)&&pause>=0&&pause<=30000);
assert(Number.isFinite(gate)&&gate>=0);
const programs={
  c:'#include <stdio.h>\nint main(void){static int count;int n;if(scanf("%d",&n)!=1)return 1;printf("%d/%d\\n",n+1,++count);return 0;}',
  cpp:'#include <iostream>\nint main(){static int count;int n;if(!(std::cin>>n))return 1;std::cout<<n+1<<"/"<<++count<<std::endl;}',
  python:'import builtins\nbuiltins.count=getattr(builtins,"count",0)+1\nprint(str(int(input())+1)+"/"+str(builtins.count))',
  java:'import java.util.Scanner; public class Main {static int count; public static void main(String[] args){System.out.println((new Scanner(System.in).nextInt()+1)+"/"+ ++count);}}',
};
const starterMode=process.env.BOUNTYFORGE_PUBLIC_STARTERS==="true";
const starterId=process.env.BOUNTYFORGE_STARTER_ID??"starter";
const tamperPythonWasm=process.env.BOUNTYFORGE_TAMPER_PYTHON_WASM==="true";
const tamperPythonSnapshot=process.env.BOUNTYFORGE_TAMPER_PYTHON_SNAPSHOT==="true";
assert(!(tamperPythonSnapshot&&tamperPythonWasm));
const requirePythonModuleHit=process.env.BOUNTYFORGE_REQUIRE_PYTHON_MODULE_HIT==="true";
const requireStarterHit=process.env.BOUNTYFORGE_REQUIRE_STARTER_HIT==="true";
if(starterMode){
  const {publicCompilerStarters}=await import("./public-compiler-starters.mjs");
  for(const s of publicCompilerStarters())if(s.id===starterId)programs[s.language]=s.source;
}
const entry=fileURLToPath(new URL("../frontend/src/services/browserCompiler.ts",import.meta.url));
const sourceEntry=revision?{stdin:{contents:execFileSync("git",["show",revision+":frontend/src/services/browserCompiler.ts"],{cwd:dirname(entry),encoding:"utf8"}),resolveDir:dirname(entry),sourcefile:entry,loader:"ts"}}:{entryPoints:[entry]};
const {outputFiles}=await build({...sourceEntry,bundle:true,format:"esm",write:false,platform:"browser",
  define:{"import.meta.env.VITE_BROWSER_COMPILER_ORIGIN":JSON.stringify(base),
  "import.meta.env.VITE_BROWSER_COMPILER_ENABLED":'"true"',
  "import.meta.env.VITE_BROWSER_JAVA_SPLIT_WORKERS":'"true"',
  "import.meta.env.VITE_BROWSER_JAVA_PREWARM":'"true"',
  "import.meta.env.VITE_BROWSER_PYTHON_PREWARM":'"true"'}});
const csp=["default-src 'none'","script-src 'self' 'wasm-unsafe-eval'","worker-src 'self' blob:",
  "connect-src 'self'","style-src 'self' 'unsafe-inline'","img-src 'self' data:","frame-src 'self'",
  "frame-ancestors "+PARENTS.join(" "),"base-uri 'none'","form-action 'none'","object-src 'none'"].join("; ");
const mime={".html":"text/html; charset=utf-8",".js":"text/javascript; charset=utf-8",".mjs":"text/javascript; charset=utf-8",
  ".json":"application/json",".map":"application/json",".wasm":"application/wasm",".css":"text/css",".svg":"image/svg+xml",".zip":"application/zip"};
const executablePath=process.env.BOUNTYFORGE_CHROMIUM_PATH;
const browser=await chromium.launch({...(executablePath?{executablePath}:{}),args:["--no-sandbox","--disable-dev-shm-usage"]});
const results=[];
try{
  console.log(JSON.stringify({version,browser:browser.version(),draft,edited,semanticEdits,pause,warmCount,firstLead,firstEdit,revision:revision??"working-tree"}));
  for(const language of process.argv.slice(3).length?process.argv.slice(3):Object.keys(programs)){
    assert(Object.hasOwn(programs,language));
    const context=await browser.newContext({serviceWorkers:"block"});
    const blocked=[],requested=[];
    try{
      await context.route("**/*",async route=>{
        const url=new URL(route.request().url());
        if(url.origin===app&&url.pathname==="/benchmark")return route.fulfill({contentType:"text/html",
          body:'<!doctype html><meta charset="utf-8"><title>Local runtime benchmark</title><script type="module" src="/benchmark.mjs"></script><pre id="output"></pre>'});
        if(url.origin===app&&url.pathname==="/benchmark.mjs")return route.fulfill({contentType:"text/javascript",body:Buffer.from(outputFiles[0].contents)+'\nwindow.bountyforge={runBrowserCode,prepareBrowserRuntime,precompileBrowserCode};'});
        if(url.href.startsWith(base)){
          let path=url.href.slice(base.length);
          if(path.endsWith("/"))path+="index.html";
          if(path==="runtime-inventory.json"||entries.has(path)){
            requested.push(path);
            const file=resolve(root,path);
            assert(file.startsWith(root+"/")&&statSync(file).isFile());
            if(tamperPythonWasm&&path==="bountyforge/vendor/pyodide/pyodide.asm.wasm"){
              const damaged=readFileSync(file);damaged[0]^=1;
              return route.fulfill({body:damaged,contentType:"application/wasm"});
            }
            if(tamperPythonSnapshot&&/^bountyforge\/python-bootstrap\.[a-f0-9]+\.gzip-bin$/.test(path)){
              const damaged=readFileSync(file);damaged[damaged.length-1]^=1;
              return route.fulfill({body:damaged,contentType:"application/octet-stream"});
            }
            return route.fulfill({path:file,headers:{"content-type":mime[extname(file)]??"application/octet-stream",
              "x-content-type-options":"nosniff","cross-origin-resource-policy":"cross-origin",
              "cache-control":"no-store",...(path.endsWith("index.html")?{"content-security-policy":csp}:{} )}});
          }
        }
        blocked.push(url.origin+url.pathname);return route.abort();
      });
      const page=await context.newPage();
      page.on("pageerror",e=>console.error("pageerror",e.message));
      await page.goto(app+"/benchmark");
      await page.waitForFunction(()=>Boolean(window.bountyforge));
      if(tamperPythonWasm){
        assert.equal(language,"python");
        const observation=await page.evaluate(async()=>{
          try{return {result:await window.bountyforge.runBrowserCode("python","print(42)")};}
          catch(error){return {error:String(error)};}
        });
        assert(observation.error&&!observation.result,"tampered runtime executed code");
        assert(requested.includes("bountyforge/vendor/pyodide/pyodide.asm.wasm"));
        assert.deepEqual(blocked,[]);
        const report={language,tamperedWasmRejected:true,observation};
        results.push(report);console.log(JSON.stringify(report));continue;
      }
      const samples=[];
      for(let i=0;i<=warmCount;i++){
        const superseded=!i&&firstEdit>0&&language!=="python";
        const increment=semanticEdits&&(superseded||(edited&&i))?i+2:1;
        let program=programs[language].replace(/(n|input\(\)\)|nextInt\(\))\+1/,(_match,operand)=>operand+"+"+increment);
        if(starterMode&&language!=="python"&&increment!==1){
          program=language==="cpp"?program.replace(/4,\s*1,\s*3,\s*2/,"5, 1, 3, 2"):program.replace(/(number|n|nextInt\(\))\s*\+\s*1/,(_match,operand)=>operand+" + "+increment);
          assert.notEqual(program,programs[language],"semantic edit did not match");
        }
        const source=program+(superseded?"\n// final first draft\n":"")+(edited&&i? (language==="python"?"\n# ":"\n// ")+i+"\n":"");
        if(i||draft){
          await page.evaluate(async({language,source,draft})=>{
            const start=performance.now();
            if(!draft)return {completed:false,ms:0};
            window.editController=new AbortController();
            const p=language==="python"?window.bountyforge.prepareBrowserRuntime(language):window.bountyforge.precompileBrowserCode(language,source,window.editController.signal);
            // Start preparation without blocking the edit interval.
            window.prep=p.then(()=>({completed:true,ms:performance.now()-start}),e=>({completed:false,error:String(e),ms:performance.now()-start}));
            return {started:true};
          },{language,source:superseded?programs[language]:source,draft});
          if(superseded){
            await page.waitForTimeout(firstEdit);
            await page.evaluate(({language,source})=>{
              window.editController.abort("draft-edited");
              window.oldPrep=window.prep;
              const started=performance.now();
              window.prep=window.bountyforge.precompileBrowserCode(language,source).then(
                ()=>({completed:true,ms:performance.now()-started}),
                e=>({completed:false,error:String(e),ms:performance.now()-started}));
            },{language,source});
          }
          const remaining=i?pause:firstLead-(superseded?firstEdit:0);
          if(remaining)await page.waitForTimeout(remaining);
        }
        const n=41+i;
        const result=await page.evaluate(async({language,source,n})=>{
          let profile;
          const t=performance.now();
          const result=await window.bountyforge.runBrowserCode(language,source,n+"\n",undefined,undefined,undefined,undefined,p=>profile=p.phases);
          document.getElementById("output").textContent=result.stdout;
          const ms=performance.now()-t;
          return {ms,result,profile,preparation:window.prep?await window.prep:null,oldPreparation:window.oldPrep?await window.oldPrep:null};
        },{language,source,n});
        console.log(JSON.stringify({language,index:i,...result}));
        const expected=starterMode&&language!=="python"?(language==="cpp"?(increment===1?"1 2 3 4":"1 2 3 5"):String(n+increment)):(n+increment)+"/1";
        assert.equal(result.result.stdout.trim(),expected);
        if(requireStarterHit&&language!=="python"&&!i){
          assert.equal(result.profile?.starterArtifactHit,1,"verified artifact hit not reported");
          assert(requested.some(p=>p.startsWith("bountyforge/starter-artifacts/")),"artifact not requested");
          assert(!requested.some(p=>p==="bountyforge/worker.mjs"||/teavm-.*\/worker\.mjs$/.test(p)),"compiler requested on exact starter path");
        }
        if(requireStarterHit&&language!=="python"&&edited&&i)assert(requested.some(p=>p==="bountyforge/worker.mjs"||/teavm-.*\/worker\.mjs$/.test(p)),"edited source did not use real compiler");
        if(tamperPythonSnapshot&&language==="python"&&!i){
          assert(requested.some(p=>/^bountyforge\/python-bootstrap\.[a-f0-9]+\.gzip-bin$/.test(p)));
          assert.equal(result.profile?.pythonSnapshotRestored,0,"tampered snapshot was restored");
          console.log(JSON.stringify({tamperedSnapshotRejected:true,cleanInterpreterOutput:result.result.stdout}));
        }
        if(requirePythonModuleHit&&language==="python")assert.equal(result.profile?.pythonModuleReused,i?1:0,"unexpected Python module reuse profile");
        assert.equal(result.result.exit_code,0);
        assert.equal(result.result.verified,false);
        if(draft)assert.equal(result.preparation?.completed,true,"draft preparation failed");
        samples.push(result.ms);
      }
      const sorted=samples.slice(1).sort((a,b)=>a-b);
      const p95Ms=sorted[Math.ceil(sorted.length*.95)-1];
      const report={language,firstMs:samples[0],warmMs:samples.slice(1),p95Ms,blocked};
      console.log(JSON.stringify(report));results.push(report);
      assert.deepEqual(blocked,[]);
      if(firstGate)assert(samples[0]<=firstGate,language+" first click exceeds target");
      if(gate){assert(warmCount>=10,"need >=10 warm runs for latency gate");assert(p95Ms<=gate,language+" warm p95 exceeds target");}
    }finally{await context.close();}
  }
}finally{await browser.close();}
console.log(JSON.stringify({version,results}));
