// Inject a stalled download on a fresh page. Confirm visible failure, then
// release the block and require a successful explicit Run with the same input.
import assert from "node:assert/strict";
import {chromium} from "playwright";
const [app,runtime] = process.argv.slice(2).map(url=>new URL(url).origin);
const browser = await chromium.launch({executablePath:process.env.BOUNTYFORGE_EXECUTABLE_PATH});
try {
  const page=await browser.newPage();
  const failures=[];
  let count=0, unblock;
  const blocked = new Promise(resolve=>{unblock=resolve;});
  page.on("pageerror", e=>failures.push(e.name));
  page.on("request", req=>{
    if (/\/api\/.*(compiler|execute)/.test(req.url())) failures.push("remote execution");
  });
  const pattern=runtime+"/bountyforge/**/clang.wasm.*";
  await page.route(pattern,async route=>{
    if (++count === 1) { await blocked; await route.abort().catch(()=>{}); }
    else await route.continue();
  });
  await page.goto(app+"/compiler/c/",{waitUntil:"domcontentloaded"});
  await page.locator("#compiler-stdin").fill("41");
  const status=page.getByRole("status").first();
  const start=Date.now();
  try {
    await page.getByRole("status").filter({hasText:/preparation failed/i}).first().waitFor({timeout:65000});
    assert(count>0,"Expected a compiler download");
    console.log({failureMs:Date.now()-start,count,status:await status.innerText()});
  } finally { unblock(); await page.unroute(pattern); }
  const run = page.getByRole("button",{name:"Run code",exact:true});
  await run.click();
  await page.locator('pre[aria-live="polite"]').filter({hasText:/^42\s*$/}).waitFor({timeout:120000});
  assert.equal(await page.locator("#compiler-stdin").inputValue(),"41");
  assert.deepEqual(failures,[]);
  console.log("PASS: interrupted download, retained stdin, explicit Run returned 42");
} finally { await browser.close(); }
