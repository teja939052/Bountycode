// Requires a local Vite dev server and playwright installed as a test-only tool.
import {test} from "node:test";
import assert from "node:assert/strict";
import {chromium} from "playwright";
const url=process.env.SIMULATION_TEST_URL??"http://localhost:5177/tests/fixtures/simulation.html";
const memory=["quiz-state-01","quiz-state-02","quiz-state-03","quiz-state-04","quiz-state-05","quiz-state-06"];
test("15 memory lesson navigations with actual WebGL and reduced-motion snapshots",{timeout:120000},async()=>{
 const browser=await chromium.launch({headless:true,args:["--enable-webgl","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 try{
  const page=await browser.newPage({viewport:{width:390,height:844},reducedMotion:"reduce"});
  const warnings=[],errors=[];
  page.on("console",m=>{if(/CONTEXT_LOST_WEBGL|too many active WebGL contexts|THREE\.WebGLRenderer: Context Lost/i.test(m.text()))warnings.push(m.text())});
  page.on("pageerror",e=>errors.push(e.message));
  await page.addInitScript(()=>{window.__unexpectedContextLoss=0;document.addEventListener("webglcontextlost",e=>{if(e.target?.isConnected)window.__unexpectedContextLoss++},true)});
  await page.goto(url);await page.getByRole("combobox",{name:"Fixture lesson"}).waitFor();
  for(let i=0;i<15;i++){
   await page.getByRole("combobox",{name:"Fixture lesson"}).selectOption(memory[i%memory.length]);
   await page.getByRole("button",{name:"Show 3D memory model"}).click();
   const canvas=page.locator(".bc-aq-spatial canvas");await canvas.waitFor({timeout:10000});
   assert.equal(await canvas.count(),1);
   assert.ok(await canvas.evaluate(c=>!!(c.getContext("webgl2")||c.getContext("webgl"))),"real WebGL context required");
   const before=await page.getByRole("region",{name:"Simulation stage"}).getByLabel("Variable watchers").innerText();
   assert.ok(before.length>0);
   await page.getByRole("radio").first().check();await page.getByRole("button",{name:"Run this instruction"}).click();
   await page.getByRole("button",{name:"State 2",exact:true}).waitFor();
   await page.waitForFunction(()=>document.querySelector(".bc-aq-step-jumps [aria-current=step]")?.textContent==="2");
   assert.equal(await canvas.count(),1,"same viewer remains mounted after a snapshot change");
   await page.getByRole("button",{name:"Previous state"}).click();
   assert.equal(await page.getByLabel("Variable watchers").innerText(),before);
   await page.getByRole("button",{name:"Next revealed state"}).click();
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),"portrait layout must not overflow");
   await page.getByRole("button",{name:"Hide 3D memory model"}).click();
   await canvas.waitFor({state:"detached"});
  }
  assert.equal(await page.evaluate(()=>window.__unexpectedContextLoss),0);
  assert.deepEqual(warnings,[]);assert.deepEqual(errors,[]);
  await page.getByRole("combobox",{name:"Fixture lesson"}).selectOption("quiz-state-03");
  await page.getByRole("button",{name:"Select slot b"}).click();await page.getByRole("button",{name:"Run this instruction"}).click();
  await page.getByText("Your prediction",{exact:true}).waitFor();
  assert.match(await page.locator(".bc-aq-ghost").innerText(),/Actual answer/);
  const stage=page.getByRole("region",{name:"Simulation stage"});await stage.focus();await page.keyboard.press("ArrowLeft");
  assert.match(await page.getByLabel("Variable watchers").innerText(),/2/);
  await page.keyboard.press("ArrowRight");await page.keyboard.press("r");
  assert.equal(await page.getByRole("button",{name:"State 2",exact:true}).isDisabled(),true);
 }finally{await browser.close()}
});

test("normal-motion playback can pause and seek without revealing the next prediction",{timeout:45000},async()=>{
 const browser=await chromium.launch({headless:true});
 try{
  const page=await browser.newPage({viewport:{width:390,height:844},reducedMotion:"no-preference"});
  await page.goto(url);
  await page.getByRole("combobox",{name:"Motion speed"}).selectOption("1");
  await page.getByRole("radio").first().check();await page.getByRole("button",{name:"Run this instruction"}).click();
  await page.getByRole("button",{name:"Pause",exact:true}).click();
  const timeline=page.getByRole("slider",{name:"Execution timeline"});
  const paused=await timeline.inputValue();await page.waitForTimeout(180);assert.equal(await timeline.inputValue(),paused);
  await timeline.fill("0");
  assert.match(await page.getByLabel("Variable watchers").innerText(),/4/);
  await page.getByRole("button",{name:"Next revealed state"}).click();
  assert.match(await page.getByLabel("Variable watchers").innerText(),/6/);
  assert.equal(await page.getByRole("button",{name:"State 3",exact:true}).isDisabled(),true);
 }finally{await browser.close()}
});

test("running-sum primitive showcase composes the three primitives and seeks across actual values",{timeout:45000},async()=>{
 const browser=await chromium.launch({headless:true});
 try{
  const page=await browser.newPage({viewport:{width:390,height:844},reducedMotion:"no-preference"});
  await page.goto(url);
  await page.getByRole("button",{name:"Primitive showcase: running sum"}).click();
  await page.getByRole("combobox",{name:"Motion speed"}).selectOption("1");
  await page.getByRole("radio").first().check();await page.getByRole("button",{name:"Run this instruction"}).click();
  await page.getByRole("button",{name:"Pause",exact:true}).click();
  const timeline=page.getByRole("slider",{name:"Execution timeline"});
  await timeline.fill("0.3");
  assert.ok(await page.locator('[data-primitive="pointer-cursor"]').count());
  assert.ok(await page.locator('[data-primitive="flying-token"]').count());
  assert.equal(await page.locator('[data-cell="Total"] title').textContent(),"Total: 0");
  await page.getByRole("button",{name:"State 2",exact:true}).click();
  assert.equal(await page.locator('[data-cell="Total"] title').textContent(),"Total: 3");
  await page.getByRole("button",{name:"State 1",exact:true}).click();
  assert.equal(await page.locator('[data-cell="Total"] title').textContent(),"Total: 0");
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 }finally{await browser.close()}
});

test("binary search showcase dims the discarded half and keeps source and watchers reversible",{timeout:45000},async()=>{
 const browser=await chromium.launch({headless:true});
 try{
  const page=await browser.newPage({viewport:{width:390,height:844},reducedMotion:"reduce"});
  await page.goto(url);await page.getByRole("button",{name:"Primitive showcase: binary search"}).click();
  await page.getByRole("button",{name:"Select index 3",exact:true}).click();
  await page.getByRole("button",{name:"Run this instruction"}).click();
  await page.getByRole("button",{name:"Next prediction"}).click();
  await page.getByRole("radio",{name:"right",exact:true}).check();
  await page.getByRole("button",{name:"Run this instruction"}).click();
  await page.getByRole("button",{name:"State 3",exact:true}).click();
  const left=page.locator('[data-focus-id="[0]"]'),code=page.getByLabel("Synchronized source code");
  assert.ok(Math.abs(Number(await left.getAttribute("opacity"))-.28)<.001);
  assert.match(await code.locator('[aria-current="step"]').innerText(),/low = mid \+ 1/);
  await page.getByRole("button",{name:"State 1",exact:true}).click();
  assert.equal(await left.getAttribute("opacity"),"1");
  assert.match(await code.locator('[aria-current="step"]').innerText(),/low, high = 0/);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 }finally{await browser.close()}
});

test("mission walkthrough and changed-input packet experiment",{timeout:45000},async()=>{
 const browser=await chromium.launch({headless:true});
 try{
  const page=await browser.newPage({viewport:{width:390,height:844},reducedMotion:"reduce"});
  await page.goto(url);
  await page.getByRole("combobox",{name:"Fixture lesson"}).selectOption("kinetic.cn.extension.036.v3");
  await page.getByLabel("Current step explanation").waitFor();
  const next=page.getByRole("button",{name:"Next mission step"});
  for(let i=0;i<12&&await next.isVisible();i++)await next.click();
  await page.getByRole("button",{name:"Your turn: manipulate the picture"}).click();
  await page.getByRole("spinbutton",{name:"Initial TTL numeric value"}).fill("2");
  await page.getByRole("spinbutton",{name:"Requested router hops numeric value"}).fill("5");
  await page.getByPlaceholder("Your prediction").fill("discarded");
  await page.getByRole("button",{name:"Run experiment"}).click();
  for(let i=0;i<12&&await next.isVisible();i++)await next.click();
  await page.getByText("Your prediction matches",{exact:true}).waitFor();
  assert.equal(await page.locator('[data-primitive="packet-drop"]').count(),1);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 }finally{await browser.close()}
});
