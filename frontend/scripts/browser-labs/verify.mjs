// Local-only test harness. Run Vite on loopback and use an operator-installed
// Playwright module. Optional CHROMIUM_EXECUTABLE points to an existing binary.
import assert from "node:assert/strict";
const {chromium}=await import(process.env.PLAYWRIGHT_MODULE || "playwright");
const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_EXECUTABLE
 ? {executablePath:process.env.CHROMIUM_EXECUTABLE,args:["--no-sandbox","--disable-dev-shm-usage"]}: {})});
let total=0;
try {
 for(const size of [{width:1280,height:900},{width:390,height:844}]){
  const page=await browser.newPage({viewport:size,reducedMotion:size.width<600?"reduce":"no-preference"});
  const errors=[];
  page.on("pageerror",error=>errors.push(error.message));
  await page.goto("http://127.0.0.1:5173/scripts/browser-labs/");
  const root=page.locator("[data-lab-id]");
  await root.waitFor();
  const count=Number(await root.getAttribute("data-count"));
  assert.equal(count,128);
  const picker=page.getByRole("combobox",{name:"Lab fixture"});
  for(let i=0;i<count;i++){
   await picker.selectOption(String(i));
   const id=await root.getAttribute("data-lab-id");
   const nav=page.getByRole("navigation",{name:"Trace playback"});
   const next=nav.getByRole("button",{name:"Next",exact:true});
   const back=nav.getByRole("button",{name:"Back",exact:true});
   assert(await back.isDisabled(),id);
   await next.click();assert(await back.isEnabled(),id);
   await back.click();assert(await back.isDisabled(),id);
   const seek=nav.getByRole("slider",{name:"Seek trace frame"});
   await seek.focus();await seek.press("End");assert(await next.isDisabled(),id);
   await page.getByRole("button",{name:"Experiment",exact:true}).click();
   const control=page.getByRole("slider").nth(1);
   await control.focus();await control.press((await root.getAttribute("data-max"))==="true"?"End":"Home");
   await page.getByLabel("Predict the final output").fill(await root.getAttribute("data-expected"));
   await page.getByRole("button",{name:"Compare",exact:true}).click();
   assert(await page.getByText("Matches the illustrative trace.",{exact:true}).isVisible(),id);
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1), "page horizontal overflow: "+id);
   assert.deepEqual(errors,[]);total++;
   if((i+1)%16===0)console.log(size.width+"px:",i+1,"/",count);
  }
  await page.close();
 }
 console.log(JSON.stringify({browser:browser.version(),passes:total,viewports:[1280,390],status:"PASS"}));
}finally{await browser.close()}
