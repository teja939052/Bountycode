import assert from "node:assert/strict";
import {chromium} from "../../compiler-browser/node_modules/playwright/index.mjs";
const slug="kinetic.dsa.pattern.sliding-window.02.v3";
const lesson={id:slug,title:"Rolling sums",skill_id:"dsa.sliding_window",content_version:"3",steps:[
 {title:"Concept",content:"Trace the moving sum.",step_type:"explain"},
 {title:"Worked example",content:"Compare consecutive ranges.",step_type:"explain"},
]};
const browser=await chromium.launch({headless:true});
try{
 for(const viewport of [{name:"desktop",width:1280,height:900},{name:"mobile",width:390,height:844}]){
  let cursor=0,revision=0,received=null,interactionCount=0;
  const page=await browser.newPage({viewport:{width:viewport.width,height:viewport.height},reducedMotion:"reduce"});
  await page.route("**/api/v1/lesson-runtime/**",async route=>{
   const url=new URL(route.request().url()),method=route.request().method();
   let payload;
   if(method==="GET"&&url.pathname.startsWith("/api/v1/lesson-runtime/content/"))payload=lesson;
   else if(method==="POST"&&url.pathname==="/api/v1/lesson-runtime/session")payload={session_id:"fixture-session",student_id:"fixture-user",lesson_id:slug,version:"3",current_step_index:cursor,revision,state:"presenting",completed:false};
   else if(method==="POST"&&url.pathname==="/api/v1/lesson-runtime/fixture-session/interact"){
    received=route.request().postDataJSON();interactionCount++;
    cursor=1;revision=1;
    payload={correct:null,score:0,max_score:0,feedback:"Saved",next_state:"transitioning",misconception_id:null,hint:null,current_step_index:1,revision:1,completed:false};
   }else return route.fulfill({status:404,contentType:"application/json",body:JSON.stringify({detail:"Fixture endpoint not found"})});
   await route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(payload)});
  });
  await page.goto("http://127.0.0.1:5173/tests/window-lab-preview.html");
  await page.getByRole("heading",{name:"Concept",exact:true}).waitFor();
  const prediction=page.getByLabel("Predict the selected result: sum, or earliest start and sum");
  const continueButton=page.getByRole("button",{name:"Continue",exact:true});
  assert.ok(await continueButton.isDisabled());
  await prediction.fill("invalid");
  await page.getByRole("button",{name:"Build and compare trace"}).click();
  await page.getByRole("alert").filter({hasText:"Predict one whole-number sum"}).waitFor();
  assert.ok(await continueButton.isDisabled());
  await prediction.fill("13");
  await page.getByRole("button",{name:"Build and compare trace"}).click();
  await page.getByText(/Prediction matched.*Rolling window result: 13/).waitFor();
  await page.getByLabel("Values in order").fill("-5,-2,-5");
  await page.getByLabel("Window length").fill("2");
  await page.getByLabel("Output contract").fill("start-and-sum");
  assert.equal(await page.getByText(/Rolling window result:/).count(),0);
  assert.ok(await continueButton.isDisabled());
  await prediction.fill("0,-7");
  await page.getByRole("button",{name:"Build and compare trace"}).click();
  await page.getByText(/Prediction matched.*Rolling window result: \[0,-7\]/).waitFor();
  await page.getByRole("region",{name:"Compare experiments"}).waitFor();
  const replay=page.getByRole("group",{name:"Replay keyboard controls"});
  await replay.press("End");
  await page.getByText(/Both methods compare 1 complete candidates/).waitFor();
  await replay.press("Home");
  await replay.press("ArrowRight");
  const jump=page.getByLabel("Jump to illustration step");
  assert.equal(await jump.inputValue(),"1");
  await page.getByText(/Index 0: left active state.*Partial sum: added -2/).waitFor();
  const strip=page.getByRole("group",{name:"Ordered values"});
  const rowTops=await strip.locator(".vr-cell").evaluateAll(cells=>cells.map(c=>c.getBoundingClientRect().top));
  assert.equal(new Set(rowTops).size,1,"Window indices must remain one ordered row");
  await page.getByLabel("Speed",{exact:true}).selectOption("2");
  if(viewport.name==="mobile"){
    await page.getByRole("tab",{name:"Source"}).click();
    await page.locator(".vr-source [data-active=true]").waitFor();
    await page.getByRole("tab",{name:"State"}).click();
  }
  // Recompute from a tab-scoped input draft; no result or frame is stored.
  const raw=await page.evaluate(()=>Object.keys(sessionStorage).filter(k=>k.startsWith("bountycode.formative-draft.v1:")).map(k=>JSON.parse(sessionStorage.getItem(k))));
  assert.equal(raw.length,1);
  assert.deepEqual(Object.keys(raw[0]).sort(),["comparisonInputs","cursor","inputs","lastInputs","prediction","profile","revealed","schema","signature"].sort());
  assert.equal(interactionCount,0);
  await page.reload();
  await page.getByText(/Exploration draft restored in this browser tab/).waitFor();
  assert.equal(await page.getByLabel("Values in order").inputValue(),"-5,-2,-5");
  assert.equal(await page.getByLabel("Output contract").inputValue(),"start-and-sum");
  assert.equal(await prediction.inputValue(),"0,-7");
  await page.getByText(/Prediction matched.*Rolling window result: \[0,-7\]/).waitFor();
  await page.getByRole("region",{name:"Compare experiments"}).waitFor();
  assert.equal(await jump.inputValue(),"1");
  await page.getByText(/Index 0: left active state.*Partial sum: added -2/).waitFor();
  assert.equal(await page.getByLabel("Speed",{exact:true}).inputValue(),"2");
  assert.ok(await page.getByRole("button",{name:"Play",exact:true}).isEnabled());
  assert.ok(await continueButton.isEnabled());
  const traceWidths=await page.evaluate(()=>({body:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth}));
  assert.ok(traceWidths.body<=traceWidths.viewport+1,`restored notebook overflow at ${viewport.name}: ${JSON.stringify(traceWidths)}`);
  await page.screenshot({path:"window-browser-draft-"+viewport.name+".png",fullPage:true});
  assert.equal(interactionCount,0);
  await page.getByLabel("Values in order").fill("9,1,2");
  await prediction.fill("0,10");
  await page.reload();
  await page.getByText(/Exploration draft restored in this browser tab/).waitFor();
  assert.equal(await prediction.inputValue(),"0,10");
  assert.equal(await page.getByText(/Rolling window result:/).count(),0);
  assert.ok(await continueButton.isDisabled());
  assert.equal(await jump.count(),0);
  await page.getByRole("button",{name:"Build and compare trace"}).click();
  await page.getByText(/Prediction matched.*Rolling window result: \[0,10\]/).waitFor();
  await continueButton.click();
  await page.getByRole("heading",{name:"Worked example",exact:true}).waitFor();
  assert.equal(received?.expected_step_index,0);
  assert.equal(received?.expected_revision,0);
  assert.equal(received?.action,"continue");
  assert.equal(interactionCount,1);
  await page.reload();
  await page.getByRole("heading",{name:"Worked example",exact:true}).waitFor();
  assert.equal(await page.getByText("1 / 2 teaching steps",{exact:true}).count(),1);
  const widths=await page.evaluate(()=>({body:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth}));
  assert.ok(widths.body<=widths.viewport+1,`guided lab overflow at ${viewport.name}: ${JSON.stringify(widths)}`);
  await page.screenshot({path:"window-browser-lab-"+viewport.name+".png",fullPage:true});
  console.log(viewport.name,"mock-server guided cursor, exact signed transfer and tab draft resume passed");
  await page.close();
 }
}finally{await browser.close()}
