import test from "node:test";
import assert from "node:assert/strict";
import worker, {BASE_RUNTIME_PREFIX, BASE_RUNTIME_VERSION, PREVIOUS_RUNTIME_PREFIX, PREVIOUS_RUNTIME_VERSION, PARENTS, RUNTIME_PREFIX, RUNTIME_VERSION, resolveAsset} from "./index.mjs";

const app = PARENTS[0];
test("JDK warmup preview cannot serve an earlier VM core or fall back for changed assets", async () => {
  const prefix = "/versions/7726fdb3a929e0135a82f957851153f50e9f5a8f3a6e7db33a18d931d259d702/";
  assert.equal(resolveAsset(prefix+"ristretto/runtime/a58ab04bbbc7b0da-runner.core.wasm"),null);
  for (const path of [
    "ristretto/BOUNTYFORGE-modified-runner.rs",
    "ristretto/BOUNTYFORGE-integer-concat.patch",
    "ristretto/assets/index-output-recovery.js",
    "ristretto/assets/runtime-DA37AFVc.js",
    "ristretto/runtime/991ca995e3b3cc96-runner.core.wasm",
    "runtime-inventory.json"
  ]) {
    assert.equal(resolveAsset(prefix+path).key,prefix.slice(1)+path);
    assert.equal((await worker.fetch(request(prefix+path),envFor({[RUNTIME_PREFIX+path]:"stale"}))).status,404);
  }
});
test("image preview pins the two Java scripts and never falls back to stale ones", async () => {
  const prefix = "/versions/ab02e46268aaee21de1bdbd160d5a156b5dbe077c860abccfd03d2ab7c3bfaa2/";
  for (const path of ["runtime-inventory.json","ristretto/assets/index-output-recovery.js","ristretto/assets/runner.worker-obtgtqwn.js"]) {
    assert.equal(resolveAsset(prefix + path).key, prefix.slice(1) + path);
    assert.equal((await worker.fetch(request(prefix+path),envFor({[RUNTIME_PREFIX+path]:"stale"}))).status,404);
  }
  assert.equal(resolveAsset(prefix+"bountyforge/frame.mjs").version,
    "adeadb16b9183f3d14ef034a903a865d2f63c6d2e80858340743211026ee874c");
});
test("isolated worker preview pins all changed scripts and inherits only the pristine JVM core", async () => {
  const prefix = "/versions/adeadb16b9183f3d14ef034a903a865d2f63c6d2e80858340743211026ee874c/";
  const core = "ristretto/runtime/a58ab04bbbc7b0da-runner.core.wasm";
  assert.equal(resolveAsset(prefix + core).version, "9c857cc1340e48b50ae2f751f7abdc853a2201b101fa92819df8d8360247a0fb");
  for (const path of ["runtime-inventory.json","bountyforge/frame.mjs","bountyforge/worker.mjs",
    "ristretto/assets/index-output-recovery.js","ristretto/assets/runner.worker-obtgtqwn.js"]) {
    assert.equal(resolveAsset(prefix + path).key,prefix.slice(1) + path);
    const env = envFor({[RUNTIME_PREFIX+path]:"stale"});
    assert.equal((await worker.fetch(request(prefix+path),env)).status,404);
  }
});
test("pristine VM preview cannot mix a new bridge with the old core", async () => {
  const prefix = "/versions/9c857cc1340e48b50ae2f751f7abdc853a2201b101fa92819df8d8360247a0fb/";
  const loader = "ristretto/assets/runtime-DA37AFVc.js";
  assert.equal(resolveAsset(prefix+"ristretto/runtime/5f65038c03163469-runner.core.wasm"),null);
  assert.equal(resolveAsset(prefix+loader).key,prefix.slice(1)+loader);
  const env = envFor({[BASE_RUNTIME_PREFIX+loader]:"old loader"});
  assert.equal((await worker.fetch(request(prefix+loader),env)).status,404);
  const {EXECUTOR_PREVIEW} = await import("./index.mjs");
  assert.equal(resolveAsset(prefix+"bountyforge/frame.mjs").version,EXECUTOR_PREVIEW);
});
test("executor preview inherits only unchanged assets and fails closed for missing overrides", async () => {
  const {EXECUTOR_PREVIEW} = await import("./index.mjs");
  const prefix = "versions/" + EXECUTOR_PREVIEW + "/";
  const env = envFor({
    [RUNTIME_PREFIX + "bountyforge/index.html"]: "base HTML",
    [BASE_RUNTIME_PREFIX + "bountyforge/frame.mjs"]: "old frame",
    [prefix + "runtime-inventory.json"]: "new inventory",
  });
  assert.equal((await worker.fetch(request("/" + prefix + "bountyforge/frame.mjs"),env)).status,404);
  assert.equal(await (await worker.fetch(request("/" + prefix + "bountyforge/"),env)).text(),"base HTML");
  assert.equal(await (await worker.fetch(request("/" + prefix + "runtime-inventory.json"),env)).text(),"new inventory");
  assert.equal(resolveAsset("/runtime-inventory.json").version,RUNTIME_VERSION);
});
const html = "<!doctype html><title>runtime</title>";
function envFor(objects = {}) {
  return {RUNTIME: {get: async key => {
    const value = objects[key];
    return value === undefined ? null : new R2Object(value);
  }}};
}
class R2Object {
  constructor(value) {
    this.body = new Response(value).body;
    this.httpMetadata = {};
    this.httpEtag = '"test-etag"';
  }
}
function request(path, init = {}) {
  return new Request(`https://runtime.example${path}`, init);
}

function cacheApi() {
  const entries = new Map();
  return {
    default: {
      async match(request) { return entries.get(request.url) ?? undefined; },
      async put(request, response) { entries.set(request.url, response); },
    },
    entries,
  };
}

test("resolves root and immutable versioned directory entrypoints", () => {
  assert.equal(resolveAsset("/bountyforge/").key, `${RUNTIME_PREFIX}bountyforge/index.html`);
  assert.equal(resolveAsset(`/versions/${RUNTIME_PREFIX.split("/")[1]}/ristretto/bountyforge/`).path, "ristretto/bountyforge/index.html");
  assert.equal(resolveAsset("/runtime-inventory.json").key, `${RUNTIME_PREFIX}runtime-inventory.json`);
  assert.equal(resolveAsset("/_headers").key, `${RUNTIME_PREFIX}_headers`);
  assert.equal(resolveAsset("/serve-host.mjs").key, `${RUNTIME_PREFIX}serve-host.mjs`);
  assert.equal(resolveAsset("/versions/other/bountyforge/index.html"), null);
  assert.equal(resolveAsset("/bountyforge/../runtime-inventory.json"), null);
});

test("serves the inventory at the root and emits strict cache/CSP headers", async () => {
  const response = await worker.fetch(request("/runtime-inventory.json", {headers: {Origin: app}}), envFor({[`${RUNTIME_PREFIX}runtime-inventory.json`]: "[]"}));
  assert.equal(response.status, 200);
  assert.equal(await response.text(), "[]");
  assert.equal(response.headers.get("Access-Control-Allow-Origin"), app);
  assert.equal(response.headers.get("Cache-Control"), "no-store");

  const htmlResponse = await worker.fetch(request("/bountyforge/", {headers: {Origin: app}}), envFor({[`${RUNTIME_PREFIX}bountyforge/index.html`]: html}));
  assert.equal(htmlResponse.status, 200);
  const csp = htmlResponse.headers.get("Content-Security-Policy");
  assert.match(csp, /frame-ancestors/);
  assert.doesNotMatch(csp, /(?:^|[;\s])unsafe-eval(?:[;\s]|$)/);
  assert.equal(htmlResponse.headers.get("Cache-Control"), "no-store");
});

test("rejects unauthorized origins, writes and traversal", async () => {
  const env = envFor({[`${RUNTIME_PREFIX}bountyforge/index.html`]: html});
  assert.equal((await worker.fetch(request("/bountyforge/", {headers: {Origin: "https://evil.example"}}), env)).status, 403);
  assert.equal((await worker.fetch(request("/bountyforge/", {method: "POST"}), env)).status, 405);
  assert.equal((await worker.fetch(request("/bountyforge/../secret"), env)).status, 404);
  assert.equal((await worker.fetch(request("/bountyforge/", {method: "OPTIONS", headers: {Origin: "https://evil.example"}}), env)).status, 403);
});

test("allows same-origin module asset reads without widening parent CORS", async () => {
  const env = envFor({[`${RUNTIME_PREFIX}bountyforge/frame.mjs`]: "export {};"});
  const response = await worker.fetch(new Request("https://runtime.example/bountyforge/frame.mjs", {
    headers: {Origin: "https://runtime.example"},
  }), env);
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("Access-Control-Allow-Origin"), null);
});

test("uses safe runtime MIME types when R2 metadata is generic", async () => {
  const object = new R2Object("export {};" );
  object.httpMetadata.contentType = "application/octet-stream";
  const env = {RUNTIME: {get: async () => object}};
  const response = await worker.fetch(request("/bountyforge/config.mjs"), env);
  assert.equal(response.status, 200);
  assert.match(response.headers.get("Content-Type"), /javascript/i);
});

test("edge-caches only immutable versioned assets and reapplies request CORS", async () => {
  const previousCaches = globalThis.caches;
  const cache = cacheApi();
  globalThis.caches = cache;
  try {
    let reads = 0;
    const path = `/versions/${RUNTIME_VERSION}/bountyforge/frame.mjs`;
    const env = {RUNTIME: {get: async key => {
      reads++;
      return new R2Object(`export const read = ${reads};`);
    }}};
    const ctx = {waitUntil(promise) { this.pending = promise; }};
    const first = await worker.fetch(request(path, {headers: {Origin: app}}), env, ctx);
    await ctx.pending;
    const second = await worker.fetch(request(path, {headers: {Origin: PARENTS[1]}}), env, ctx);
    assert.equal(reads, 1);
    assert.equal(first.headers.get("X-BountyForge-Cache"), "MISS");
    assert.equal(second.headers.get("X-BountyForge-Cache"), "HIT");
    assert.equal(second.headers.get("Access-Control-Allow-Origin"), PARENTS[1]);
    assert.equal(await second.text(), "export const read = 1;");
  } finally {
    globalThis.caches = previousCaches;
  }
});

test("does not edge-cache mutable root aliases", async () => {
  const previousCaches = globalThis.caches;
  const cache = cacheApi();
  globalThis.caches = cache;
  try {
    const env = envFor({[`${RUNTIME_PREFIX}bountyforge/frame.mjs`]: "export {};"});
    const response = await worker.fetch(request("/bountyforge/frame.mjs", {headers: {Origin: app}}), env, {waitUntil() { throw Error("root alias must not cache"); }});
    assert.equal(response.status, 200);
    assert.equal(response.headers.get("X-BountyForge-Cache"), "BYPASS");
    assert.equal(cache.entries.size, 0);
  } finally {
    globalThis.caches = previousCaches;
  }
});

test("keeps the base package addressable while resolving the overlay version", () => {
  const oldAsset = resolveAsset("/versions/" + BASE_RUNTIME_VERSION + "/bountyforge/frame.mjs");
  const previousAsset = resolveAsset("/versions/" + PREVIOUS_RUNTIME_VERSION + "/bountyforge/frame.mjs");
  const newAsset = resolveAsset("/versions/" + RUNTIME_VERSION + "/bountyforge/frame.mjs");
  assert.equal(oldAsset.key, BASE_RUNTIME_PREFIX + "bountyforge/frame.mjs");
  assert.equal(previousAsset.key, PREVIOUS_RUNTIME_PREFIX + "bountyforge/frame.mjs");
  assert.equal(newAsset.key, RUNTIME_PREFIX + "bountyforge/frame.mjs");
  assert.equal(resolveAsset("/versions/unknown/bountyforge/frame.mjs"), null);
});

test("serves current overlay assets from the previous immutable layer", async () => {
  const path = "/versions/" + RUNTIME_VERSION + "/bountyforge/frame.mjs";
  const env = envFor({[PREVIOUS_RUNTIME_PREFIX + "bountyforge/frame.mjs"]: "export const layer = 1;"});
  const response = await worker.fetch(request(path), env);
  assert.equal(response.status, 200);
  assert.equal(await response.text(), "export const layer = 1;");
  assert.equal(response.headers.get("Cache-Control"), "public, max-age=31536000, immutable");
});

test("keeps the previous pinned package available through base fallback", async () => {
  const path = "/versions/" + PREVIOUS_RUNTIME_VERSION + "/bountyforge/frame.mjs";
  const env = envFor({[BASE_RUNTIME_PREFIX + "bountyforge/frame.mjs"]: "export const base = true;"});
  const response = await worker.fetch(request(path), env);
  assert.equal(response.status, 200);
  assert.equal(await response.text(), "export const base = true;");
  assert.equal(response.headers.get("Cache-Control"), "public, max-age=31536000, immutable");
});

test("serves unchanged overlay assets from the verified base with immutable headers", async () => {
  const path = "/versions/" + RUNTIME_VERSION + "/bountyforge/frame.mjs";
  const env = envFor({[BASE_RUNTIME_PREFIX + "bountyforge/frame.mjs"]: "export {};"}); 
  const response = await worker.fetch(request(path), env);
  assert.equal(response.status, 200);
  assert.equal(await response.text(), "export {};");
  assert.equal(response.headers.get("Cache-Control"), "public, max-age=31536000, immutable");
});

test("allows the focused Pages preview origin in CSP and CORS", async () => {
  const appOrigin = "https://codex-runtime-worker-product.bountycode.pages.dev";
  assert.ok(PARENTS.includes(appOrigin));
  assert.ok(!PARENTS.includes("https://codex-runtime-worker-production-readiness.bountycode.pages.dev"));
  const response = await worker.fetch(request("/bountyforge/", {headers: {Origin: appOrigin}}),
    envFor({[RUNTIME_PREFIX + "bountyforge/index.html"]: html}));
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("Access-Control-Allow-Origin"), appOrigin);
  assert.ok(response.headers.get("Content-Security-Policy").includes(appOrigin));
});

test("allows the documented production Pages origin without allowing lookalikes", async () => {
  const production = "https://bountycode.pages.dev";
  assert.ok(PARENTS.includes(production));
  assert.ok(!PARENTS.includes("https://bountycode.pages.dev.evil.example"));
  const response = await worker.fetch(request("/bountyforge/", {headers: {Origin: production}}),
    envFor({[RUNTIME_PREFIX + "bountyforge/index.html"]: html}));
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("Access-Control-Allow-Origin"), production);
  assert.ok(response.headers.get("Content-Security-Policy").includes(production));
});
