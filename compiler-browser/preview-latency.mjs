import {chromium} from "playwright";
import assert from "node:assert/strict";

const executor = process.env.BOUNTYFORGE_EXECUTOR_PREVIEW === "true";
const preview = process.env.BOUNTYFORGE_PREVIEW_ORIGIN ?? (executor ? "https://codex-runtime-worker-product.bountycode.pages.dev" : "https://codex-runtime-worker-guest-r.bountycode.pages.dev");
const runtime = process.env.BOUNTYFORGE_RUNTIME_ORIGIN ?? (executor ? "https://fbe9dee0-bountycode-compiler-runtime.sridevi72901.workers.dev" : "https://bountycode-compiler-runtime.sridevi72901.workers.dev");
const version = process.env.BOUNTYFORGE_RUNTIME_VERSION ?? (executor ? "7726fdb3a929e0135a82f957851153f50e9f5a8f3a6e7db33a18d931d259d702" : "9c468ad17e1f7258facb5665b288cce3cf4e663ce020bfad382bf6f5a2122889");
const pause = Number(process.env.BOUNTYFORGE_EDIT_MS ?? 3800);
assert(Number.isSafeInteger(pause) && pause>=0 && pause<=30000);
assert(/^[a-f0-9]{64}$/.test(version));
const warmLimit = Number(process.env.BOUNTYFORGE_WARM_P95_MS ?? 0);
assert(Number.isFinite(warmLimit) && warmLimit>=0);
console.log({preview,runtime,version,pause,warmLimit});
const editEachRun=process.env.BOUNTYFORGE_EDIT_EACH_RUN==="true";
const rawInput = process.env.BOUNTYFORGE_RAW_STDIN === "true";
const isolation = process.env.BOUNTYFORGE_CHECK_FILES === "true";
const edges = process.env.BOUNTYFORGE_JAVA_EDGES === "true";
assert(!edges || (!rawInput && !isolation), "Select one Java workload");
console.log({rawInput,isolation,edges});
const programs = {
  c: `#include <stdio.h>\nint main(void){int n; if(scanf("%d",&n)!=1)return 1; printf("%d/1\\n",n+1); return 0;}`,
  cpp: `#include <iostream>\nint main(){int n; if(!(std::cin>>n))return 1; std::cout<<n+1<<"/1"<<std::endl;}`,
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
// Native OpenJDK 21 reference cases cover signed boundaries, dynamic String
// identity, non-ASCII recipes, object side effects, lambdas, EOF and file isolation.
const edgeInputs = [
  ["-2147483648 9223372036854775807",0,-1],
  ["2147483647 -9223372036854775808",-1,0],
  [" 0\t17",0,17],
  ["-21 345",-21,345],
].map(([stdin,b,s])=>{
  const [x,y] = stdin.trim().split(/\s+/);
  return {stdin,expected:`[${x}][${y}]\n表:${x}界\n😀${x}\u0001x\nval=${b}/${s}/A/${+x<0}\n${x}:ok:1\n[${x}]\nfalse`};
});
if (edges) programs.java = String.raw`import java.util.*;
import java.nio.file.*;
public class Main {
 static int calls;
 static class Label { public String toString(){calls++;return "ok";} }
 public static void main(String[] args) throws Exception {
   Scanner s=new Scanner(System.in);
   int x=s.nextInt(); long y=s.nextLong();
   String a="[" + x + "][" + y + "]";
   String b="[" + x + "][" + y + "]";
   if(a==b || !a.equals(b))throw new AssertionError("identity");
   System.out.println(a);
   System.out.println("表:"+x+"界");
   System.out.println("😀"+x+"\u0001x");
   System.out.println("val="+(byte)x+"/"+(short)y+"/"+(char)65+"/"+(x<0));
   System.out.println(x+":"+new Label()+":"+calls);
   System.out.println(Optional.of(x).map(n->"["+n+"]").orElse("?"));
   System.out.println(s.hasNext());
   Files.createFile(Path.of("/tmp/java-warm-state"));
 }
}`;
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
    const cases = edges && language==="java" ? edgeInputs : Array.from({length:count+1},(_,i)=>{
      const input = [41,98,23,73][i] ?? 100+i;
      return {stdin:String(input),expected:(input+1)+"/1"};
    });
    for (const {stdin,expected} of cases) {
      if (samples.length) {
        if(editEachRun) await page.getByLabel("Source code").fill(programs[language]+(language==="python"?"\n# ":"\n// ")+samples.length+"\n");
        await page.waitForTimeout(pause);
      }
      await page.locator("#compiler-stdin").fill(stdin+"\n");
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
    const warmMs = samples.slice(1);
    const sorted = [...warmMs].sort((a,b)=>a-b);
    const n = warmMs.length;
    const p95Ms=sorted[Math.ceil(n*0.95)-1];
    console.log(language, {firstMs:samples[0],warmMs,
      medianMs:(sorted[Math.floor((n-1)/2)]+sorted[Math.floor(n/2)])/2,
      p95Ms,underOneSecond:warmMs.filter(ms=>ms<1000).length});
    if(warmLimit) {
      assert(n>=10,"Latency gate requires at least 10 warm samples");
      assert(p95Ms<=warmLimit,`${language} warm Run-to-output p95 ${p95Ms}ms exceeds ${warmLimit}ms`);
    }
    await page.close();
  }
} finally { await browser.close(); }
