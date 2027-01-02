// Browser verification for the opt-in Full Python runtime trace.
// The runner package is served through an intercepted HTTPS origin so the
// iframe keeps the same-origin/security shape used by the deployed host.
import { chromium } from "playwright";
import assert from "node:assert/strict";
import { existsSync, readFileSync, realpathSync } from "node:fs";
import { resolve, extname } from "node:path";

const appOrigin = new URL(process.argv[2] || "https://bountycode.pages.dev").origin;
const packageRoot = realpathSync(resolve(process.argv[3] || ".runtime-python-full-trace-preview"));
const runnerOrigin = new URL(process.env.BOUNTYFORGE_TRACE_RUNNER_ORIGIN || "https://runner.example").origin;
const types = {
  ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript",
  ".wasm": "application/wasm", ".json": "application/json", ".css": "text/css",
  ".bin": "application/octet-stream",
};

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ ignoreHTTPSErrors: true, bypassCSP: true });
const page = await context.newPage();
await page.route(`${runnerOrigin}/**`, async (route) => {
  const url = new URL(route.request().url());
  let relative = decodeURIComponent(url.pathname).replace(/^\/+/, "");
  if (relative === "bountyforge/") relative += "index.html";
  const file = resolve(packageRoot, relative);
  if (!file.startsWith(packageRoot) || !existsSync(file)) {
    await route.fulfill({ status: 404, body: "not found" });
    return;
  }
  await route.fulfill({ status: 200, body: readFileSync(file), contentType: types[extname(file)] || "application/octet-stream" });
});

try {
  await page.goto(appOrigin, { waitUntil: "domcontentloaded", timeout: 30_000 });
  const result = await page.evaluate((host) => new Promise((resolve) => {
    const frame = document.createElement("iframe");
    frame.src = `${host}/bountyforge/`;
    frame.hidden = true;
    frame.sandbox.add("allow-scripts", "allow-same-origin");
    document.body.append(frame);
    const id = crypto.randomUUID();
    const timer = window.setTimeout(() => resolve({ error: "trace timeout" }), 30_000);
    const hello = () => frame.contentWindow?.postMessage({ protocol: "bountyforge-v1", type: "hello" }, host);
    const receive = (event) => {
      if (event.source !== frame.contentWindow || event.origin !== host) return;
      if (event.data?.type === "ready") {
        frame.contentWindow.postMessage({
          protocol: "bountyforge-v1", type: "run", id, language: "python", stdin: "", trace: true,
          code: "total = 0\nfor value in [1, 2, 3]:\n    total += value\nprint(total)",
        }, host);
      }
      if (event.data?.type === "result" && event.data?.id === id) {
        window.clearTimeout(timer);
        window.removeEventListener("message", receive);
        frame.remove();
        resolve(event.data.result);
      }
    };
    window.addEventListener("message", receive);
    frame.addEventListener("load", hello, { once: true });
    hello();
  }), runnerOrigin);

  assert.equal(result?.success, true);
  assert.equal(result?.stdout?.trim(), "6");
  assert.equal(result?.trace?.evidence, "runtime-trace");
  assert.equal(result?.trace?.complete, true);
  assert.ok(Array.isArray(result?.trace?.events) && result.trace.events.length >= 10);
  assert.ok(result.trace.events.some((event) => event.kind === "operation" && event.line === 2 && event.payload?.phase === "local-observation" && event.payload?.name === "total"));
  assert.ok(result.trace.events.some((event) => event.kind === "output" && event.line === undefined));
  console.log("PASS", JSON.stringify({ stdout: result.stdout, events: result.trace.events.length, evidence: result.trace.evidence, complete: result.trace.complete }));
} finally {
  await browser.close();
}
