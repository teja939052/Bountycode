import assert from "node:assert/strict";
import {pathToFileURL} from "node:url";
const {chromium}=await import(pathToFileURL(process.env.RUNNER_TEMP+"/window-browser-tools/node_modules/playwright/index.mjs").href);
const slug="kinetic.dsa.pattern.sliding-window.02.v3";
const lesson={id:slug,title:"Rolling sums",skill_id:"dsa.sliding_window",content_version:"3",steps:[
 {title:"Concept",content:"Trace the moving sum.",step_type:"explain"},
 {title:"Worked example",content:"Compare consecutive ranges.",step_type:"explain"},
]};
const browser=await chromium.launch({headless:true});
try{
 for(const viewport of [{name:"desktop",width:1280,height:900},{name:"mobile",width:390,height:844}]){
  let cursor=0,revision=0,received=null;
  const page=await browser.newPage({viewport:{width:viewport.width,height:viewport.height},reducedMotion:"reduce"});
  await page.route("**/api/v1/lesson-runtime/**",async route=>{
   const url=new URL(route.request().url()),method=route.request().method();
   let payload;
   if(method==="GET"&&url.pathname.startsWith("/api/v1/lesson-runtime/content/"))payload=lesson;
   else if(method==="POST"&&url.pathname==="/api/v1/lesson-runtime/session")payload={session_id:"fixture-session",student_id:"fixture-user",lesson_id:slug,version:"3",current_step_index:cursor,revision,state:"presenting",completed:false};
   else if(method==="POST"&&url.pathname==="/api/v1/lesson-runtime/fixture-session/interact"){
    received=route.request().postDataJSON();
    cursor=1;revision=1;
    payload={correct:null,score:0,max_score:0,feedback:"Saved",next_state:"transitioning",misconception_id:null,hint:null,current_step_index:1,revision:1,completed:false};
   }else return route.fulfill({status:404,contentType:"application/json",body:JSON.stringify({detail:"Fixture endpoint not found"})});
   await route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(payload)});
  });
  await page.goto("http://127.0.0.1:5173/tests/window-lab-preview.html");
  await page.getByRole("heading",{name:"Concept",exact:true}).waitFor();
  await page.getByLabel("Predict the maximum sum for the chosen window length").waitFor();
  await page.getByRole("button",{name:"Continue",exact:true}).click();
  await page.getByRole("heading",{name:"Worked example",exact:true}).waitFor();
  assert.equal(received?.expected_step_index,0);
  assert.equal(received?.expected_revision,0);
  assert.equal(received?.action,"continue");
  await page.reload();
  await page.getByRole("heading",{name:"Worked example",exact:true}).waitFor();
  assert.equal(await page.getByText("1 / 2 teaching steps",{exact:true}).count(),1);
  const widths=await page.evaluate(()=>({body:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth}));
  assert.ok(widths.body<=widths.viewport+1,`guided lab overflow at ${viewport.name}: ${JSON.stringify(widths)}`);
  await page.screenshot({path:"window-browser-lab-"+viewport.name+".png",fullPage:true});
  console.log(viewport.name,"mock-server guided cursor resume passed");
  await page.close();
 }
}finally{await browser.close()}
