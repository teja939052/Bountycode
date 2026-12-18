// Chromium debugger diagnostic, not worker execution certification.
// Trusted compiler artifact + fixed lambda fixture only; no student data.
import {createServer} from "node:http";
import {readFileSync,realpathSync,statSync,writeFileSync} from "node:fs";
import {resolve,join,sep} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
import {chromium} from "playwright";
import {lambdaCases} from "./lambda-fixtures.mjs";
const [candidate,output]=process.argv.slice(2);
if(!candidate||!output)throw Error("Usage: node debug-teavm-lambda.mjs CANDIDATE REPORT.json");
const root=realpathSync(candidate);
const raw=readFileSync(join(root,"probe-inventory.json"));
const manifest=JSON.parse(raw);
const sha=b=>createHash("sha256").update(b).digest("hex");
assert.equal(manifest.ref,"87a3a42e47e593bf8f2e8dd5aea341df157a04df");
assert.equal(manifest.backend,"js");
const assets=new Map();
for(const e of manifest.assets){
 assert.ok(typeof e.path==="string"&&!e.path.includes("\\")&&!e.path.split("/").some(s=>!s||s==="."||s==="..")&&!assets.has(e.path));
 const f=realpathSync(resolve(root,e.path));assert.ok(f.startsWith(root+sep)&&statSync(f).isFile());
 const b=readFileSync(f);assert.equal(b.length,e.size);assert.equal(sha(b),e.sha256);
 assets.set(e.path,b);
}
assert.ok(assets.has("compiler.js")&&assets.has("compile-classlib-teavm.bin"));
const fixture=lambdaCases.find(c=>c.name==="lambda:primitive-lambda");
assert.ok(fixture);
const driver='import {createCompiler} from "/vendor/compiler.js";\nconst c=createCompiler();\nconst r=await fetch("/vendor/compile-classlib-teavm.bin");\nif(!r.ok)throw Error("SDK unavailable");\nc.setSdk(new Int8Array(await r.arrayBuffer()));\nc.onDiagnostic(d=>console.log("JAVAC",String(d.message)));\nc.addSourceFile("Main.java",'+JSON.stringify(fixture.source)+');\nwindow.__bfRun=()=>{try{return {ok:c.compile(),files:c.listOutputFiles()}}catch(e){return {ok:false,message:String(e),stack:String(e.stack??"")}}};';
const server=createServer((req,res)=>{
 res.setHeader("Content-Security-Policy","default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; connect-src 'self'; base-uri 'none'; object-src 'none'");
 res.setHeader("X-Content-Type-Options","nosniff");
 const p=new URL(req.url,"http://localhost").pathname;
 if(p==="/"){res.setHeader("Content-Type","text/html");res.end('<!doctype html><script type="module" src="/probe.mjs"></script>');return;}
 if(p==="/probe.mjs"){res.setHeader("Content-Type","text/javascript");res.end(driver);return;}
 const asset=p.startsWith("/vendor/")?assets.get(p.slice(8)):undefined;
 if(!asset){res.writeHead(404);res.end();return;}
 res.setHeader("Content-Type",/\.(js|mjs)$/.test(p)?"text/javascript":p.endsWith(".wasm")?"application/wasm":"application/octet-stream");res.end(asset);
});
const report={scope:"diagnostic-main-frame-only",qualification:false,inventorySha256:sha(raw),fixture:fixture.name,exceptions:[],complete:false};
const save=()=>writeFileSync(output,JSON.stringify(report,null,2)+"\n");
let browser,timer,deadline=false;
try{
 await new Promise(r=>server.listen(0,"127.0.0.1",r));
 const origin="http://127.0.0.1:"+server.address().port;
 const options={headless:true};
 if(process.env.BOUNTYFORGE_EXECUTABLE_PATH)options.executablePath=process.env.BOUNTYFORGE_EXECUTABLE_PATH;
 browser=await chromium.launch(options);
 const page=await browser.newPage();
 await page.route("**/*",r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
 await page.goto(origin,{timeout:60000});await page.waitForFunction(()=>typeof window.__bfRun === "function",null,{timeout:60000});
 const cdp=await page.context().newCDPSession(page);
 const sources=new Map();
 cdp.on("Debugger.scriptParsed",e=>sources.set(e.scriptId,e.url));
 await cdp.send("Debugger.enable");
 cdp.on("Debugger.paused",async e=>{
  try{
   const detail=String(e.data?.description??e.data?.value??"");
   if(!/is not a function|TypeError/.test(detail)||report.exceptions.length>=5)return;
   const top=e.callFrames[0];
   const frames=e.callFrames.slice(0,20).map(f=>({name:f.functionName,url:sources.get(f.location.scriptId),line:f.location.lineNumber+1,column:f.location.columnNumber+1}));
   const local=[];
   for(const scope of top.scopeChain.filter(s=>s.type==="local"||s.type==="closure").slice(0,2)){
    if(!scope.object.objectId)continue;
    const properties=await cdp.send("Runtime.getProperties",{objectId:scope.object.objectId,ownProperties:true});
    local.push(...properties.result.slice(0,40).map(p=>({name:p.name,type:p.value?.type,description:p.value?.description,value:typeof p.value?.value==="string"?p.value.value.slice(0,300):p.value?.value})));
   }
   // Inspect the actual missing virtual method receiver, not a guessed Java type.
   const match=detail.match(/(?:^|\s)([A-Za-z_$][\w$]*)\.([A-Za-z_$][\w$]*) is not a function/);
   let receiver=null;
   if(match){
    const [,name,slot]=match;
    const expression='(()=>{const r='+name+';if(r==null)return {value:String(r)};const c=r.constructor,m=c&&c.$meta;let p=r,chain=[];for(let i=0;p&&i<8;i++,p=Object.getPrototypeOf(p)){let d=Object.getOwnPropertyDescriptor(p,'+JSON.stringify(slot)+');chain.push({keys:Object.getOwnPropertyNames(p).slice(0,100),slot:d?typeof d.value:null});}return {jsType:typeof r,constructor:c&&c.name,javaName:m&&m.name,metadataKeys:m&&Object.keys(m),chain};})()';
    const result=await cdp.send("Debugger.evaluateOnCallFrame",{callFrameId:top.callFrameId,expression,returnByValue:true,silent:true});
    receiver={name,slot,result:result.result?.value,exception:result.exceptionDetails?.text};
   }
   report.exceptions.push({detail,frames,locals:local,receiver});save();
  }catch(error){report.debuggerError=String(error);save();}
  finally{await cdp.send("Debugger.resume").catch(()=>{});}
 });
 await cdp.send("Debugger.setPauseOnExceptions",{state:"all"});
 report.result=await Promise.race([page.evaluate(()=>window.__bfRun()),new Promise((_,reject)=>{timer=setTimeout(()=>{deadline=true;reject(Error("Independent debugger deadline"));},90000);})]);
 report.complete=true;
}catch(e){report.error=String(e);}
finally{
 clearTimeout(timer);save();
 if(browser){let closeTimer;await Promise.race([browser.close().catch(()=>{}),new Promise(r=>{closeTimer=setTimeout(r,5000);})]);clearTimeout(closeTimer);}
 server.close();
 if(deadline)process.exit(1);
}
console.log(JSON.stringify(report,null,2));
if(!report.complete)process.exitCode=1;
