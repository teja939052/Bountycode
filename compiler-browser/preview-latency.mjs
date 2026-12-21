import {chromium} from "playwright";
import assert from "node:assert/strict";

const preview = "https://codex-runtime-worker-guest-r.bountycode.pages.dev";
const runtime = "https://bountycode-compiler-runtime.sridevi72901.workers.dev";
const version = "9c468ad17e1f7258facb5665b288cce3cf4e663ce020bfad382bf6f5a2122889";
const programs = {
  java: `import java.util.Scanner;
public class Main {
  static int count;
  public static void main(String[] args) {
    System.out.println((new Scanner(System.in).nextInt() + 1) + "/" + ++count);
  }
}`,
  python: `import builtins
builtins.counter = getattr(builtins, "counter", 0) + 1
print(str(int(input()) + 1) + "/" + str(builtins.counter))`
};
const browser = await chromium.launch();
try {
  const requested = process.argv.slice(2);
  for (const language of requested.length ? requested : Object.keys(programs)) {
    assert.ok(Object.hasOwn(programs,language));
    const samples = [];
    const page = await browser.newPage();
    page.on("requestfailed", r => console.error(r.url().split("?")[0], r.failure()));
    page.on("pageerror", e => console.error(e.message));
    // Python's disposable iframe can already be gone when output renders.
    const runtimeFrames = [];
    page.on("framenavigated", f => {
      if (f.url().startsWith(runtime+"/")) runtimeFrames.push(f.url());
    });
    await page.goto(preview + "/compiler/" + language + "/", {waitUntil:"domcontentloaded"});
    assert.equal(new URL(page.url()).origin, preview);
    await page.getByRole("button",{name:"Light editor"}).click({timeout:15000});
    await page.getByLabel("Source code").fill(programs[language]);
    await page.evaluate(runtime => {
      window.metrics = {};
      addEventListener("message", ({origin,data}) => {
        if (origin !== runtime || data?.protocol !== "bountyforge-v1") return;
        if (data.type === "runtime-profile") window.metrics.profile = data.phases;
        if (data.type === "result") window.metrics.exit = data.result.exit_code;
        if (data.type === "prefetch-ready") window.readyAt = performance.now();
      });
      const output = document.querySelector("pre[aria-live]");
      new MutationObserver(() => {
        if (window.metrics.start && output.textContent.trim() === window.metrics.expected)
          window.metrics.ms ??= performance.now() - window.metrics.start;
      }).observe(output,{childList:true,subtree:true,characterData:true});
    }, runtime);
    for (const input of [41,98,23,73]) {
      if (samples.length) await page.waitForTimeout(3800);
      const expected = (input+1)+"/1";
      await page.locator("#compiler-stdin").fill(input+"\n");
      await page.getByRole("button",{name:"Run code",exact:true}).evaluate((button,expected)=>{
        button.addEventListener("click",()=>{
          window.metrics = {expected,start:performance.now(),prepared:Boolean(window.readyAt)};
          window.readyAt = undefined;
        },{once:true,capture:true});
      },expected);
      await page.getByRole("button",{name:"Run code",exact:true}).click();
      await page.getByRole("button",{name:"Run code",exact:true}).waitFor({timeout:260000});
      const measurement = await page.evaluate(()=>({...window.metrics,output:document.querySelector("pre[aria-live]").textContent.slice(0,180)}));
      console.log(language,JSON.stringify(measurement));
      assert.ok(runtimeFrames.length && runtimeFrames.every(url => url.startsWith(runtime+"/versions/"+version+"/")),
        "Unexpected preview runtime version");
      assert.equal(measurement.output.trim(),expected);
      assert.equal(measurement.exit,0);
      assert.ok(measurement.ms>0);
      samples.push(measurement.ms);
    }
    console.log(language, {firstMs:samples[0],warmMs:samples.slice(1)});
    await page.close();
  }
} finally { await browser.close(); }
