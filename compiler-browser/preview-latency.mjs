import {chromium} from "playwright";
import assert from "node:assert/strict";

const executor = process.env.BOUNTYFORGE_EXECUTOR_PREVIEW === "true";
const preview = executor ? "https://codex-runtime-worker-product.bountycode.pages.dev" : "https://codex-runtime-worker-guest-r.bountycode.pages.dev";
const runtime = executor ? "https://3629b407-bountycode-compiler-runtime.sridevi72901.workers.dev" : "https://bountycode-compiler-runtime.sridevi72901.workers.dev";
const version = executor ? "ab02e46268aaee21de1bdbd160d5a156b5dbe077c860abccfd03d2ab7c3bfaa2" : "9c468ad17e1f7258facb5665b288cce3cf4e663ce020bfad382bf6f5a2122889";
const pause = Number(process.env.BOUNTYFORGE_EDIT_MS ?? 3800);
assert(Number.isSafeInteger(pause) && pause>=0 && pause<=30000);
console.log({preview,runtime,version,pause});
const rawInput = process.env.BOUNTYFORGE_RAW_STDIN === "true";
const isolation = process.env.BOUNTYFORGE_CHECK_FILES === "true";
console.log({rawInput,isolation});
const programs = {
  java: rawInput ? `public class Main {
  static int count;
  public static void main(String[] args) throws Exception {
    int n = 0;
    for (int b; (b = System.in.read()) >= '0' && b <= '9'; ) n = n*10 + b - '0';
    System.out.println((n + 1) + "/" + ++count);
  }
}` : `import java.util.Scanner;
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
if (isolation) {
  programs.java = programs.java.replace("public class Main", "import java.nio.file.*; public class Main")
    .replace(/main\(String\[\] args\)(?: throws Exception)? \{/, `main(String[] args) throws Exception {
      Path p = Path.of("/tmp/bountyforge-state");
      if (Files.exists(p)) throw new AssertionError("stale file");
      Files.writeString(p, "private");`);
  programs.python = `with open("/tmp/bountyforge-state", "x") as f:
    f.write("private")
` + programs.python;
}
const browser = await chromium.launch();
try {
  const requested = process.argv.slice(2);
  for (const language of requested.length ? requested : Object.keys(programs)) {
    assert.ok(Object.hasOwn(programs,language));
    const samples = [];
    const page = await browser.newPage();
    const remoteRuns = [];
    page.on("request", r => {
      if (/\/api\/(v1\/)?compiler\/execute/.test(r.url())) remoteRuns.push(r.method());
    });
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
    const count = Number(process.env.BOUNTYFORGE_WARM_RUNS ?? 3);
    assert(Number.isInteger(count) && count>=1 && count<=100);
    for (const input of Array.from({length:count+1},(_,i)=>[41,98,23,73][i] ?? 100+i)) {
      if (samples.length) await page.waitForTimeout(pause);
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
      assert.deepEqual(remoteRuns,[]);
      assert.ok(measurement.ms>0);
      if (executor && language === "java" && measurement.profile?.executorPrepared) {
        assert.ok(Number.isFinite(measurement.profile["executionStage_pristine-vm-claimed"]),
          "Executor prepared but no pristine JVM was claimed");
      }
      samples.push(measurement.ms);
    }
    console.log(language, {firstMs:samples[0],warmMs:samples.slice(1)});
    await page.close();
  }
} finally { await browser.close(); }
