// Read-only staging preflight: no compiler download or student code execution.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {chromium,firefox,webkit} from "playwright";
import {allowedParent,frameAncestorSources,expectedPolicySources} from "./staging-policy.mjs";
const [appArg,hostArg]=process.argv.slice(2);
if(!appArg||!hostArg)throw Error("Usage: node staging-handshake.mjs APP_URL RUNTIME_ORIGIN");
const app=new URL(appArg),hostUrl=new URL(hostArg);
assert.equal(app.protocol,"https:");
assert.ok(!app.username&&!app.password&&!app.search&&!app.hash&&!hostUrl.username&&!hostUrl.password&&!hostUrl.search&&!hostUrl.hash);
assert.equal(hostUrl.protocol,"https:");
const host=hostUrl.origin+(hostUrl.pathname==="/"?"":hostUrl.pathname.replace(/\/+$/,""));
const hostOrigin=hostUrl.origin;
assert.notEqual(app.origin,hostUrl.origin);
const browserName=process.env.BOUNTYFORGE_BROWSER||"chromium";
const engine={chromium,firefox,webkit}[browserName];
if(!engine)throw Error("Unknown browser "+browserName);
const launchOptions={headless:true};
if(process.env.BOUNTYFORGE_EXECUTABLE_PATH)launchOptions.executablePath=process.env.BOUNTYFORGE_EXECUTABLE_PATH;
const browser=await engine.launch(launchOptions);
const diagnostics=[];
try{
 const context=await browser.newContext({serviceWorkers:"block"});
 const page=await context.newPage();
 page.on("console",m=>{if(m.type()==="error"||m.type()==="warning"){diagnostics.push(m.text().slice(0,800));console.log("CONSOLE",m.text().slice(0,800));}});
 page.on("requestfailed",r=>{console.log("REQUEST_FAILED",r.url(),r.failure()?.errorText);});
 page.on("pageerror",e=>console.log("PAGE_ERROR",String(e)));
 page.on("response",r=>{if(r.url().startsWith(host+"/"))console.log("FRAME_HTTP",r.status(),r.url(),r.headers()["content-type"]||"");});
 page.on("framenavigated",f=>{if(f.parentFrame())console.log("FRAME_NAVIGATED",f.url());});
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
 const inventoryBytes=await inventory.body();
 console.log("INVENTORY_SHA256",createHash("sha256").update(inventoryBytes).digest("hex"));
 const entries=new Map(JSON.parse(inventoryBytes.toString("utf8")).map(e=>[e.path,e]));
 async function verifyAsset(path,route="/"+path){
  const entry=entries.get(path);assert.ok(entry,"Missing inventory entry: "+path);
  const res=await context.request.get(host+route,{timeout:15000,maxRedirects:0});
  assert.equal(res.status(),200,route+" unavailable");
  const body=await res.body();assert.equal(body.length,entry.size,path+" length mismatch");
  assert.equal(createHash("sha256").update(body).digest("hex"),entry.sha256,path+" deployed bytes differ from inventory");
  if(/\.m?js$/.test(path))assert.match(res.headers()["content-type"]||"",/(?:java|ecma)script/i,path+" wrong JavaScript MIME type");
  if(path.endsWith(".html"))assert.match(res.headers()["content-type"]||"",/text\/html/i,path+" wrong HTML MIME type");
  console.log("ASSET_VERIFIED",route,body.length);return body.toString("utf8");
 }
 assert.ok(allowedParent(policy,actual),"Runtime allowlist rejects "+actual+"; exact staging origin must be configured");
 const expected=expectedPolicySources(policy);
 const config=await verifyAsset("bountyforge/config.mjs");
 const array=name=>{const m=config.match(new RegExp("export const "+name+" = ([^;]+);"));assert.ok(m,"Missing config export "+name);return JSON.parse(m[1].replaceAll("'",'"'));};
 assert.deepEqual(array("allowedParents"),policy.parents,"Native bridge allowlist differs from host-policy.json");
 assert.deepEqual(array("allowedParentSuffixes"),policy.parentSuffixes,"Native bridge suffix allowlist differs from host-policy.json");
 await verifyAsset("bountyforge/frame.mjs");await verifyAsset("bountyforge/cc-program-cache.mjs");
 const results=[];
 for(const path of ["/bountyforge/index.html","/ristretto/bountyforge/index.html"]){
  const html=await verifyAsset(path.slice(1),path);
  for(const match of html.matchAll(/<script\b[^>]*\bsrc=["\x27]([^"\x27]+)["\x27]/gi)){
    const url=new URL(match[1],host+path);assert.equal(url.origin,hostOrigin,"Unexpected cross-origin module");
    const assetPath=url.pathname.startsWith(hostUrl.pathname)
      ? url.pathname.slice(hostUrl.pathname.length).replace(/^\/+/,"")
      : url.pathname.slice(1);
    await verifyAsset(assetPath,"/"+assetPath);
  }
  const response=await context.request.get(host+path,{timeout:15000,maxRedirects:0});
  assert.equal(response.status(),200,path+" unavailable");
  const headers=response.headers(),csp=headers["content-security-policy"];
  console.log("FRAME_HEADERS",JSON.stringify({path,csp,xFrameOptions:headers["x-frame-options"]||null,contentType:headers["content-type"]}));
  const sources=frameAncestorSources(csp);
  assert.deepEqual(sources&&[...sources].sort(),expected,path+" live frame-ancestors differs from host policy");
  assert.ok(!headers["x-frame-options"],path+" unexpected X-Frame-Options");
  const handshake=page=>page.evaluate(({host,hostOrigin,path})=>new Promise(resolve=>{
   const frame=document.createElement("iframe"),protocol="bountyforge-v1";
   frame.hidden=true;frame.sandbox.add("allow-scripts","allow-same-origin");
   frame.src=host+path;
   let retry,deadline,loads=0;
   const finish=result=>{clearTimeout(deadline);clearInterval(retry);removeEventListener("message",receive);frame.remove();resolve({...result,loads});};
   const receive=e=>{if(e.source===frame.contentWindow&&e.origin===hostOrigin&&e.data?.protocol===protocol&&e.data.type==="ready")finish({ok:true,ready:e.data});};
   const hello=()=>frame.contentWindow?.postMessage({protocol,type:"hello"},hostOrigin);
   addEventListener("message",receive);frame.addEventListener("load",()=>{loads++;hello();});
   deadline=setTimeout(()=>finish({ok:false}),15000);retry=setInterval(hello,500);document.body.append(frame);
  }),{host,hostOrigin,path});
  const actualResult=await handshake(page);
  console.log("ACTUAL_APP_HANDSHAKE",JSON.stringify({path,...actualResult}));
  const control=await context.newPage();
  control.on("console",m=>{if(m.type()==="error")console.log("CONTROL_CONSOLE",m.text().slice(0,1000));});
  control.on("pageerror",e=>console.log("CONTROL_PAGE_ERROR",String(e)));
  const url=actual+"/__bountyforge_handshake_control__";
  await control.route(url,r=>r.fulfill({status:200,contentType:"text/html",body:"<!doctype html><title>Handshake control</title><body></body>"}));
  await control.goto(url,{waitUntil:"domcontentloaded",timeout:15000});
  const controlResult=await handshake(control);await control.close();
  console.log("SYNTHETIC_SAME_ORIGIN_HANDSHAKE",JSON.stringify({path,...controlResult}));
  const modeOk=r=>r.ok&&(path.startsWith("/bountyforge/")?r.ready.ccSplitWorkers===true:r.ready.javaSplitWorkers===true&&r.ready.javaStaticCompiler===true);
  results.push({path,actual:modeOk(actualResult),control:modeOk(controlResult)});
 }
 console.log("HANDSHAKE_SUMMARY",JSON.stringify(results));
 assert.ok(results.every(r=>r.actual&&r.control),"Handshake failed: control-only success isolates real frontend behavior; both failing points to runtime/browser delivery or policy. See HTTP, MIME, hash and console evidence above.");
 console.log("PASS staging handshakes (C/C++ and Java); no compilation executed");
}finally{await browser.close();}
