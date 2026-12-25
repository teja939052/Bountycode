// Public release test. Each language gets a clean Chromium context and its
// own empty HTTP cache. Record navigation separately from trusted clicks.
import {chromium} from "playwright";
import assert from "node:assert/strict";
import {performance} from "node:perf_hooks";
import {quickOrigin} from "../frontend/scripts/quick-origin.mjs";

const app = new URL(process.argv[2]).origin;
assert(["https://bc-fast-0172.bountycode.pages.dev","https://bountycode.pages.dev"].includes(app));
const origin=quickOrigin({CF_PAGES:"1",CF_PAGES_BRANCH:"main"});
const constrained=process.argv.includes("--constrained");
const expectedBuildIndex=process.argv.indexOf("--expected-build");
const expectedBuild=expectedBuildIndex >= 0 ? process.argv[expectedBuildIndex+1] : "";
const cases={
  c:["-23",'#include <stdio.h>\nint main(void) { int k; scanf("%d",&k); printf("%d\\n", k*3-2); return 0; }',"-7","-5",'#include <stdio.h>\nint main(void) { int k; scanf("%d",&k); printf("%d\\n", k+2); return 0; }'],
  cpp:["-14",'#include <iostream>\nint main(){ int k; std::cin >> k; std::cout << k*2 << std::endl; }',"-7","0",'#include <iostream>\nint main(){ int k; std::cin >> k; std::cout << k+7 << std::endl; }'],
  python:["[-21, -1, 2, 7]","x=int(input())\nprint(sorted([x*3,7,2,-1]))","-7","-14","x=int(input())\nprint(x*2)"],
  java:["-17","import java.util.Scanner;\npublic class Main { public static void main(String[] args){ Scanner sc=new Scanner(System.in); int x=sc.nextInt();System.out.println(x*3+4); } }","-7","-5","import java.util.Scanner;\npublic class Main { public static void main(String[] args){ Scanner sc=new Scanner(System.in); int x=sc.nextInt();System.out.println(x+2); } }"]
};
const browser=await chromium.launch();
try {
  for (const [lang,[expected,code,input,changed,changedCode]] of Object.entries(cases)) {
    const page=await browser.newPage(constrained ? {isMobile:true,hasTouch:true,viewport:{width:390,height:844}} : {});
    const assets=new Set(),errors=[];
    page.on("pageerror",e=>errors.push(e.name));
    page.on("request",r=>{
      const url=new URL(r.url());
      if(url.origin===origin) assets.add(url.pathname);
      if(/\/api\/.*(?:execute|submission)/.test(url.pathname)) errors.push(url.pathname);
    });
    if(constrained) {
      const session=await page.context().newCDPSession(page);
      await session.send("Emulation.setCPUThrottlingRate",{rate:4});
      await session.send("Emulation.setHardwareConcurrencyOverride",{hardwareConcurrency:2});
      await page.addInitScript(()=>Object.defineProperty(navigator,"deviceMemory",{value:2}));
    }
    const start=performance.now();
    await page.goto(app+"/compiler/"+lang+"/",{waitUntil:"domcontentloaded",timeout:60000});
    if (expectedBuild) assert.equal(await page.locator('meta[name="bountycode-build"]').getAttribute("content"), expectedBuild, `preview build mismatch for ${lang}`);
    const button=page.getByRole("button",{name:"Run code",exact:true});
    const output=page.locator('pre[aria-live="polite"]');
    await button.waitFor({timeout:30000});
    await page.getByLabel("Source code",{exact:true}).fill(code);
    await page.locator("#compiler-stdin").fill(input);
    const navMs=Math.round(performance.now()-start);
    const run=async wanted=>{
      const t=performance.now();
      await button.click({timeout:10000});
      await output.filter({hasText:wanted}).first().waitFor({timeout:12000});
      const ms=Math.round(performance.now()-t);
      assert.equal((await output.innerText()).trim(),wanted);
      assert.equal(await page.getByText("Last run · Quick mode",{exact:true}).count(),1);
      return ms;
    };
    const firstMs=await run(expected);
    let editedMs;
    if(constrained){
      await page.getByLabel("Source code",{exact:true}).fill(changedCode);
      await page.locator("#compiler-stdin").fill("-7");
      editedMs=await run(changed);
    }
    assert(assets.has("/bountyforge/quick/compiler.mjs") || assets.has("/bountyforge/quick/"));
    assert([...assets].some(p=>p.startsWith("/bountyforge/quick/")));
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({lang,constrained,navMs,firstMs,editedMs,expected,assets:[...assets]}));
    if (constrained && lang==="python" && process.argv.includes("--fallback")) {
      // Deliberately exercise sandbox rejection, not the editor's early hints.
      await page.getByLabel("Source code",{exact:true}).fill("print((sum(range(6))))");
      const startFull=performance.now();
      await button.click();
      await page.getByText("Last run · Full compiler",{exact:true}).waitFor({timeout:120000});
      assert.equal((await output.innerText()).trim(),"15");
      assert.deepEqual(errors,[]);
      console.log(JSON.stringify({lang,fullFallbackMs:Math.round(performance.now()-startFull),expected:"15"}));
    }
    await page.close();
  }
} finally {await browser.close();}
