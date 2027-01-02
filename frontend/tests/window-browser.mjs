import assert from "node:assert/strict";
import {pathToFileURL} from "node:url";
const {chromium}=await import(pathToFileURL(process.env.RUNNER_TEMP+"/window-browser-tools/node_modules/playwright/index.mjs").href);

const cases=[
 {id:"kinetic.dsa.pattern.sliding-window.01.v3",label:"Predict the number of valid nonempty windows",prediction:"3"},
 {id:"kinetic.dsa.pattern.sliding-window.02.v3",label:"Predict the maximum sum for the chosen window length",prediction:"13"},
 {id:"kinetic.dsa.pattern.sliding-window.07.v3",label:"Predict the longest valid window length",prediction:"3"},
 {id:"kinetic.dsa.pattern.sliding-window.08.v3",label:"Predict the shortest valid window length",prediction:"2"},
 {id:"kinetic.dsa.pattern.sliding-window.09.v3",label:"Predict the longest no-repeat range length",prediction:"3"},
 {id:"kinetic.dsa.pattern.sliding-window.10.v3",label:"Predict the longest range within the replacement budget",prediction:"3"},
 {id:"kinetic.dsa.pattern.sliding-window.13.v5",label:"Predict how many window averages meet the threshold",prediction:"2"},
 {id:"kinetic.dsa.pattern.sliding-window.03.v3",label:"Predict the maximum of each complete window (comma-separated)",prediction:"2,4,4"},
 {id:"kinetic.dsa.pattern.sliding-window.04.v3",label:"Predict distinct counts for each complete window (comma-separated)",prediction:"2,3"},
 {id:"kinetic.dsa.pattern.sliding-window.05.v3",label:"Predict the number of subarrays with at most k distinct values",prediction:"8"},
 {id:"kinetic.dsa.pattern.sliding-window.06.v3",label:"Predict the number of subarrays with exactly k distinct values",prediction:"7"},
 {id:"kinetic.dsa.pattern.sliding-window.12.v3",label:"Predict the two best lengths: nonnegative-only rule, exhaustive search",prediction:"1,2"},
];
const browser=await chromium.launch({headless:true});
try{
 for(const viewport of [{name:"desktop",width:1280,height:900},{name:"mobile",width:390,height:844}]){
  const page=await browser.newPage({viewport:{width:viewport.width,height:viewport.height},reducedMotion:"reduce"});
  for(const item of cases){
   await page.goto("http://127.0.0.1:5173/tests/window-preview.html?lesson="+encodeURIComponent(item.id));
   await page.getByLabel(item.label,{exact:true}).fill(item.prediction);
   await page.getByRole("button",{name:"Build and compare trace"}).click();
   await page.getByText("Prediction matched.",{exact:false}).waitFor();
   assert.ok(await page.getByLabel("Window strategy").count());
   assert.ok(await page.getByRole("button",{name:"Next",exact:true}).isEnabled());
   if(item.id.endsWith(".12.v3")){
    // The first recorded frame visibly marks the inspected cell before transfer.
    assert.equal(await page.locator(".vr-cell[data-active=true]").count(),1);
    await page.getByRole("button",{name:"Next",exact:true}).click();
    await page.locator(".vr-cell[data-active=true]").first().waitFor();
   }else{
    await page.locator(".vr-cell[data-active=true]").first().waitFor();
    await page.getByRole("button",{name:"Next",exact:true}).click();
   }
   await page.getByRole("button",{name:"Previous",exact:true}).click();
   const widths=await page.evaluate(()=>({body:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth}));
   assert.ok(widths.body<=widths.viewport+1,`horizontal overflow for ${item.id} at ${viewport.name}: ${JSON.stringify(widths)}`);
   if(item.id===cases[2].id)await page.screenshot({path:"window-browser-"+viewport.name+".png",fullPage:true});
   console.log(viewport.name,item.id,"passed");
  }
  await page.close();
 }
}finally{await browser.close()}
