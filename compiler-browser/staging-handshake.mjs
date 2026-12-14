// Read-only staging preflight: no compiler download or student code execution.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {chromium,firefox,webkit} from "playwright";
import {allowedParent,frameAncestorSources,expectedPolicySources} from "./staging-policy.mjs";
const [appArg,hostArg]=process.argv.slice(2);
if(!appArg||!hostArg)throw Error("Usage: node staging-handshake.mjs APP_URL RUNTIME_ORIGIN");
const app=new URL(appArg),host=new URL(hostArg).origin;
assert.equal(app.protocol,"https:");assert.ok(host.startsWith("https:")&&app.origin!==host);
const browserName=process.env.BOUNTYFORGE_BROWSER||"chromium";
const engine={chromium,firefox,webkit}[browserName];
if(!engine)throw Error("Unknown browser "+browserName);
const browser=await engine.launch({headless:true});
const diagnostics=[];
try{
 const context=await browser.newContext();
 const page=await context.newPage();
 page.on("console",m=>{if(m.type()==="error"||m.type()==="warning"){diagnostics.push(m.text().slice(0,800));console.log("CONSOLE",m.text().slice(0,800));}});
 page.on("requestfailed",r=>{console.log("REQUEST_FAILED",r.url(),r.failure()?.errorText);});
 page.on("pageerror",e=>console.log("PAGE_ERROR",String(e)));
 const response=await page.goto(app.href,{waitUntil:"domcontentloaded",timeout:30000});
 assert.ok(response&&response.ok(),"Frontend navigation failed");
 const actual=new URL(page.url()).origin;
 console.log("FRONTEND",JSON.stringify({requested:app.href,actual:page.url(),csp:response.headers()["content-security-policy"]||null}));
 assert.equal(actual,app.origin,"Frontend redirected to a different origin");
 const policyResponse=await context.request.get(host+"/host-policy.json",{timeout:15000,maxRedirects:0});
 assert.equal(policyResponse.status(),200,"Missing runtime host policy");
 const policy=await policyResponse.json();
 console.log("RUNTIME_POLICY",JSON.stringify(policy));
 const inventory=await context.request.get(host+"/runtime-inventory.json",{timeout:15000,maxRedirects:0});
 assert.equal(inventory.status(),200,"Runtime inventory unavailable");
 console.log("INVENTORY_SHA256",createHash("sha256").update(await inventory.body()).digest("hex"));
 assert.ok(allowedParent(policy,actual),"Runtime allowlist rejects "+actual+"; exact staging origin must be configured");
 const expected=expectedPolicySources(policy);
 for(const path of ["/bountyforge/index.html","/ristretto/bountyforge/index.html"]){
  const response=await context.request.get(host+path,{timeout:15000,maxRedirects:0});
  assert.equal(response.status(),200,path+" unavailable");
  const headers=response.headers(),csp=headers["content-security-policy"];
  console.log("FRAME_HEADERS",JSON.stringify({path,csp,xFrameOptions:headers["x-frame-options"]||null,contentType:headers["content-type"]}));
  const sources=frameAncestorSources(csp);
  assert.deepEqual(sources&&[...sources].sort(),expected,path+" live frame-ancestors differs from host policy");
  assert.ok(!headers["x-frame-options"],path+" unexpected X-Frame-Options");
  const result=await page.evaluate(({host,path})=>new Promise(resolve=>{
   const frame=document.createElement("iframe"),protocol="bountyforge-v1";
   frame.hidden=true;frame.sandbox.add("allow-scripts","allow-same-origin");
   frame.src=host+path;
   let retry,deadline,loads=0;
   const finish=result=>{clearTimeout(deadline);clearInterval(retry);removeEventListener("message",receive);frame.remove();resolve({...result,loads});};
   const receive=e=>{if(e.source===frame.contentWindow&&e.origin===host&&e.data?.protocol===protocol&&e.data.type==="ready")finish({ok:true,ready:e.data});};
   const hello=()=>frame.contentWindow?.postMessage({protocol,type:"hello"},host);
   addEventListener("message",receive);frame.addEventListener("load",()=>{loads++;hello();});
   deadline=setTimeout(()=>finish({ok:false}),15000);retry=setInterval(hello,500);document.body.append(frame);
  }),{host,path});
  console.log("HANDSHAKE",JSON.stringify({path,...result}));
  assert.ok(result.ok,path+" did not send ready despite matching policy; inspect browser console and deployed config/bundle");
  if(path.startsWith("/bountyforge/"))assert.equal(result.ready.ccSplitWorkers,true,"Wrong C/C++ runtime deployed");
  else{assert.equal(result.ready.javaSplitWorkers,true,"Wrong Java runtime deployed");assert.equal(result.ready.javaStaticCompiler,true,"Wrong Java compiler deployed");}
 }
 console.log("PASS staging handshakes (C/C++ and Java); no compilation executed");
}finally{await browser.close();}
