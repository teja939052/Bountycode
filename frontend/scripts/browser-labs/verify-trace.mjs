// Local-only browser verification, synthetic fixtures (no private question archive).
import assert from "node:assert/strict";
const {chromium}=await import(process.env.PLAYWRIGHT_MODULE||"playwright");
const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_EXECUTABLE?{executablePath:process.env.CHROMIUM_EXECUTABLE,args:["--no-sandbox","--disable-dev-shm-usage"]}:{})});
try{
 for(const size of [{width:1280,height:900},{width:390,height:844}]){
  const page=await browser.newPage({viewport:size,reducedMotion:"reduce"});
  const errors=[];page.on("pageerror",err=>errors.push(err.message));
  await page.goto("http://127.0.0.1:5173/scripts/browser-labs/trace.html");
  const code=page.getByLabel("Synchronized authored code");
  await code.waitFor();
  const current=code.locator('[aria-current="step"]');
  assert.match(await current.innerText(),/x = 1/);
  await page.getByRole("button",{name:"Next",exact:true}).click();
  assert.match(await current.innerText(),/print\(x \+ 1\)/);
  assert(await code.evaluate(el=>{const a=el.querySelector('[aria-current="step"]').getBoundingClientRect(),b=el.getBoundingClientRect();return a.top>=b.top-1&&a.bottom<=b.bottom+1}),"active source line is visible");
  await page.getByRole("button",{name:"Show dry-run table"}).click();
  const table=page.getByRole("region",{name:"Scrollable dry-run table"});
  await table.getByRole("button",{name:"1",exact:true}).click();
  assert.match(await current.innerText(),/x = 1/);
  await page.getByRole("button",{name:"Line 3",exact:true}).click();
  assert.match(await page.getByLabel("Source near reported location").locator('[aria-current="step"]').innerText(),/f\(\)/);
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),"page overflow");
  assert.deepEqual(errors,[]);
  console.log(size.width+"px PASS");await page.close();
 }
 console.log(JSON.stringify({status:"PASS",browser:browser.version(),viewports:[1280,390]}));
}finally{await browser.close()}
