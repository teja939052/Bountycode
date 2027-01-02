// Actual built public compiler UI, no learner-state or backend success mocks.
// Test-only isolated HTTPS parent serves the existing frontend dist; student
// code executes exclusively in the separately verified BountyForge package.
import assert from "node:assert/strict";
import {createServer} from "node:https";
import {readFileSync,realpathSync,statSync,createReadStream,writeFileSync} from "node:fs";
import {resolve,sep,extname} from "node:path";
import {fileURLToPath} from "node:url";
import {once} from "node:events";
import {chromium} from "playwright";

const [app,host,report,screenshot]=process.argv.slice(2);
const origins=[app,host].map(value=>new URL(value));
assert.ok(origins.every(u=>u.protocol==="https:"&&u.hostname==="127.0.0.1"&&u.port&&u.href===u.origin+"/"));
assert.notEqual(app,host);
assert.ok(report&&screenshot);
const root=realpathSync(fileURLToPath(new URL("../frontend/dist/",import.meta.url)));
const mime={".html":"text/html; charset=utf-8",".js":"text/javascript; charset=utf-8",".mjs":"text/javascript; charset=utf-8",".css":"text/css; charset=utf-8",".json":"application/json",".svg":"image/svg+xml",".woff2":"font/woff2",".woff":"font/woff",".png":"image/png",".webp":"image/webp",".ico":"image/x-icon",".wasm":"application/wasm"};
const server=createServer({key:readFileSync(process.env.BOUNTYFORGE_HARNESS_TLS_KEY),cert:readFileSync(process.env.BOUNTYFORGE_HARNESS_TLS_CERT)},(req,res)=>{
 res.setHeader("X-Content-Type-Options","nosniff");res.setHeader("Cache-Control","no-store");res.setHeader("Referrer-Policy","no-referrer");
 try{
  const path=decodeURIComponent(new URL(req.url,app).pathname);
  // No API success, authentication, grading, or external service is mocked.
  if(path.startsWith("/api/")){res.writeHead(401,{"Content-Type":"application/json"});res.end('{"detail":"No account in isolated public compiler test"}');return;}
  if(!["GET","HEAD"].includes(req.method)||path.includes("\\")||path.split("/").some(x=>x==="."||x===".."))throw Error("invalid request");
  let file=realpathSync(resolve(root,"."+path));
  if(statSync(file).isDirectory())file=realpathSync(resolve(file,"index.html"));
  if(!file.startsWith(root+sep)||!statSync(file).isFile())throw Error("outside dist");
  res.writeHead(200,{"Content-Type":mime[extname(file)]||"application/octet-stream","Content-Length":statSync(file).size});
  if(req.method==="HEAD")res.end();else createReadStream(file).pipe(res);
 }catch{res.writeHead(404);res.end();}
});
const ready=once(server,"listening");server.listen(Number(origins[0].port),"127.0.0.1");await ready;
const checks=[],failures=[];
const complete=(name,detail)=>{checks.push({name,detail});console.log("PUBLIC_COMPILER_BROWSER",JSON.stringify({name,detail}));};
let browser,page;
try{
 browser=await chromium.launch();
 const context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1280,height:900},reducedMotion:"reduce"});
 await context.route("**/*",route=>{
  const url=new URL(route.request().url());
  if(url.origin===app||url.origin===host)return route.continue();
  return route.abort("blockedbyclient");
 });
 page=await context.newPage();
 page.on("pageerror",err=>failures.push(String(err).slice(0,500)));
 const source="n = int(input())\nprint(n+1)";
 // Seed only a test draft through the real guest namespace. The editor,
 // actual Run, input changes, persistence, Stop and recovery are real UI.
 await page.addInitScript(({source,origin})=>{
  if(location.origin===origin&&!sessionStorage.getItem("test-seeded")){
   localStorage.setItem("bountycode:public-compiler:v2:guest:python",JSON.stringify({code:source,stdin:"41\n"}));
   sessionStorage.setItem("test-seeded","yes");
  }
 },{source,origin:app});
 await page.goto(app+"/compiler/python/",{waitUntil:"domcontentloaded"});
 const run=page.getByRole("button",{name:"Run code",exact:true});
 const input=page.getByRole("textbox",{name:"Standard input"});
 await run.waitFor({state:"visible",timeout:60000});
 if(process.env.GITHUB_SHA)assert.equal(await page.locator('meta[name="bountycode-build"]').getAttribute("content"),process.env.GITHUB_SHA);
 assert.equal(await input.inputValue(),"41\n");
 assert.equal(await page.getByRole("button",{name:"Run with trace"}).count(),0,"Guest compiler must not appear as authenticated studio");
 complete("guest_draft_restored_and_run_accessible","actual built route, no auth or grading");
 const waitOutput=async(expected)=>{
  await page.waitForFunction(text=>document.querySelector(".bf-output-result")?.textContent===text,expected,{timeout:120000});
  await run.waitFor({state:"visible",timeout:15000});
  assert.equal(await page.locator(".bf-output-error").count(),0);
 };
 await run.click();
 await waitOutput("42\n");
 complete("actual_python_stdin_execution","42\\n");
 await input.fill("7\n");await run.click();await waitOutput("8\n");
 complete("actual_changed_input_execution","8\\n");
 await page.reload({waitUntil:"domcontentloaded"});
 await run.waitFor({state:"visible",timeout:60000});
 assert.equal(await input.inputValue(),"7\n");
 complete("actual_input_recovered_after_reload","7\\n");
 const edit=async(code)=>{
  // Wait for the production editor handoff, not a transient fallback DOM
  // that can disappear between focus and typing during lazy import.
  const editor=page.locator(".monaco-editor");
  await editor.waitFor({state:"visible",timeout:30000});
  await editor.locator(".view-lines").click({position:{x:30,y:10}});
  await page.keyboard.press("ControlOrMeta+A");
  await page.keyboard.press("Backspace");
  await page.keyboard.insertText(code);
  await input.focus();
  try{
   await page.waitForFunction(expected=>{
    try{return JSON.parse(localStorage.getItem("bountycode:public-compiler:v2:guest:python")).code===expected;}catch{return false;}
   },code,{timeout:10000});
  }catch(error){
   // This isolated browser has only our public test draft.
   const observed=await page.evaluate(()=>localStorage.getItem("bountycode:public-compiler:v2:guest:python"));
   console.error("PUBLIC_COMPILER_EDIT_FIXTURE",JSON.stringify({expected:code,observed,failures}));
   throw error;
  }
 };
 await edit("while True: pass");
 await run.click();
 await page.waitForFunction(()=>document.querySelector(".bf-studio .sr-only")?.textContent?.includes("Runtime phase: executing"),null,{timeout:120000});
 await page.getByRole("button",{name:"Stop execution"}).click();
 await page.getByText("Execution stopped.",{exact:true}).waitFor({state:"visible",timeout:15000});
 complete("actual_running_python_cancelled","observed running phase, UI stopped; no synthetic success");
 await edit("print('recovered')");
 await run.click();await waitOutput("recovered\n");
 complete("actual_run_after_cancellation","recovered\\n");
 await page.setViewportSize({width:390,height:844});
 await page.screenshot({path:screenshot,fullPage:true});
 assert.ok(await run.isVisible()&&await input.isVisible());
 complete("mobile_viewport_controls_visible","390x844 Chromium viewport; not physical device");
 assert.deepEqual(failures,[],"Uncaught page errors");
 writeFileSync(report,JSON.stringify({complete:true,app,host,checks,failures},null,2));
}catch(error){
 writeFileSync(report,JSON.stringify({complete:false,app,host,checks,failures,error:String(error)},null,2));
 if(page)await page.screenshot({path:screenshot,fullPage:true}).catch(()=>{});
 throw error;
}finally{
 if(browser)await browser.close();
 const closed=once(server,"close");server.close();server.closeAllConnections();await closed;
}
