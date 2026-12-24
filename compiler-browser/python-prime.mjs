// Run against a staged BountyForge host on loopback with the parent below
// allowlisted. No accounts or learner programs are used.
import assert from "node:assert/strict";
import {createServer} from "node:http";
import {once} from "node:events";
import {chromium} from "playwright";

const app = "http://127.0.0.1:8124/";
const host = "http://127.0.0.1:8125";
const editMs = Number(process.env.BOUNTYFORGE_EDIT_MS ?? 3000);
assert.ok(Number.isSafeInteger(editMs) && editMs >= 0 && editMs < 60000);
const browser = await chromium.launch();
const fixture = createServer((_,response) => {
  response.writeHead(200,{"Content-Type":"text/html"});
  response.end("<!doctype html><title>Python timing fixture</title>");
});
try {
  fixture.listen(8124,"127.0.0.1");
  await once(fixture,"listening");
  const page = await browser.newPage();
  page.on("pageerror",error=>console.error(error.message));
  page.on("console",message=>{ if(message.type()==="error") console.error(message.text()); });
  page.on("requestfailed",request=>console.error(request.url(),request.failure()));
  page.on("response",response=>{if(response.status()>=400) console.error(response.url(),response.status());});
  await page.goto(app);
  const samples = [];
  for (const prime of [false,true,true,false,false,true,true,false,false,true]) {
    const sample = await page.evaluate(async ({host,prime,editMs}) => {
      const frame = document.createElement("iframe");
      frame.sandbox.add("allow-scripts","allow-same-origin");
      frame.hidden = true;
      frame.src = host + "/bountyforge/";
      const protocol = "bountyforge-v1", language = "python";
      const send = message => frame.contentWindow.postMessage({protocol,language,...message}, host);
      function waitFor(type,id) {
        return new Promise((resolve,reject) => {
          const timer = setTimeout(() => { cleanup(); reject(Error("Timed out waiting for " + type)); }, 30000);
          function cleanup() { clearTimeout(timer); removeEventListener("message",receive); }
          function receive({origin,source,data}) {
            if (origin !== host || source !== frame.contentWindow || data?.protocol !== protocol || data.id !== id) return;
            if (data.type === "unavailable") { cleanup(); reject(Error("Python unavailable")); }
            if (data.type === type) { cleanup(); resolve(data); }
          }
          addEventListener("message",receive);
        });
      }
      const ready = waitFor("ready");
      frame.onload = () => send({type:"hello"});
      document.body.appendChild(frame);
      const capabilities = await ready;
      if (!capabilities.pythonSingleUse || !capabilities.pythonPrime) throw Error("Stage the current frame first");
      if (prime) send({type:"prime-python",id:crypto.randomUUID()});
      // Identical simulated editing time for both paths. Time only Run to result.
      await new Promise(resolve => setTimeout(resolve,editMs));
      async function run(stdin,prepareNext) {
        const id = crypto.randomUUID();
        const metrics = waitFor("runtime-metrics",id), result = waitFor("result",id);
        const code = "import builtins\nassert not hasattr(builtins,'prior')\nbuiltins.prior=True\nprint(int(input())+1)";
        const start = performance.now();
        send({type:"run",id,code,stdin,prepareNext});
        const [m,r] = await Promise.all([metrics,result]);
        return {ms:Math.round((performance.now()-start)*10)/10,primed:m.primed,reused:m.reused,
          ok:r.result.success,stdout:r.result.stdout.trim()};
      }
      const first = await run("41\n",true);
      // Immediately consume a second worker even if it is still initializing.
      const next = await run("99\n",false);
      frame.remove();
      return {first,next};
    },{host,prime,editMs});
    for (const [run,expected,prepared] of [[sample.first,"42",prime],[sample.next,"100",true]]) {
      assert.equal(run.primed,prepared);
      assert.equal(run.reused,false);
      assert.equal(run.ok,true);
      assert.equal(run.stdout,expected);
    }
    samples.push(sample.first);
    console.log(sample);
  }
  for (const primed of [false,true]) {
    const times = samples.filter(s => s.primed === primed).map(s => s.ms).sort((a,b) => a-b);
    console.log({primed,editMs,times,medianMs:times[Math.floor(times.length/2)]});
  }
} finally {
  fixture.close();
  await browser.close();
}
