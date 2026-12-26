import test from "node:test";
import assert from "node:assert/strict";
import worker, {BASE_RUNTIME_PREFIX, BASE_RUNTIME_VERSION, PREVIOUS_RUNTIME_PREFIX, PREVIOUS_RUNTIME_VERSION, PARENTS, RUNTIME_PREFIX, RUNTIME_VERSION, resolveAsset} from "./index.mjs";

const app = PARENTS[0];
test("startup and Python bootstrap experiments are separate immutable pins", async () => {
  const parent="/versions/a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e/";
  const start="/versions/172a5e337bd6128b958f714ac211157fcbdf8322692306ad45743580f1dbc69e/";
  const python="/versions/5acd30ccfe7ca9e580245d84cebb9b20890b28801ade10c14f2add25f769d01c/";
  const native="bountyforge/vendor/browsercc/dist/index.js";
  const java="ristretto/bountyforge/teavm-2837d19af47b34277bc9999d42e90b9bc8b3b8e732dbb3ed7df07d75434f4ea6/worker.mjs";
  const image="bountyforge/python-bootstrap.9021b9b4da29fb7f.gzip-bin";
  for(const [prefix,paths] of [[start,[native,java,"runtime-inventory.json"]],
    [python,[image,"bountyforge/worker.mjs","bountyforge/python-bootstrap-image.mjs","runtime-inventory.json"]]]){
    for(const path of paths){
      assert.equal(resolveAsset(prefix+path).key,prefix.slice(1)+path);
      assert.equal((await worker.fetch(request(prefix+path),envFor({[RUNTIME_PREFIX+path]:"stale"}))).status,404);
    }
  }
  assert.deepEqual(resolveAsset(python+native),resolveAsset(parent+native));
  assert.deepEqual(resolveAsset(python+java),resolveAsset(parent+java));
  assert.deepEqual(resolveAsset(start+"bountyforge/worker.mjs"),resolveAsset(parent+"bountyforge/worker.mjs"));
  assert.equal(resolveAsset("/"+native).key,RUNTIME_PREFIX+native);
});
test("native PCH preview pins the compiler bridge without changing the default", async () => {
  const path="bountyforge/vendor/browsercc/dist/index.js";
  const prefix="/versions/93c6b978ba932b09f0e4466141be9896b5eb17c0b9c15790764ca0a94743ecb6/";
  const parent="/versions/a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e/";
  for (const changed of [path,"runtime-inventory.json"]) {
    assert.equal(resolveAsset(prefix+changed).key,prefix.slice(1)+changed);
    assert.equal((await worker.fetch(request(prefix+changed),envFor({[RUNTIME_PREFIX+changed]:"stale"}))).status,404);
  }
  assert.deepEqual(resolveAsset(prefix+"ristretto/assets/index-output-recovery.js"),resolveAsset(parent+"ristretto/assets/index-output-recovery.js"));
  assert.equal(resolveAsset("/"+path).key,RUNTIME_PREFIX+path);
});
test("draft preview pins changed assets and inherits verified parent assets", async () => {
  const prefix = "/versions/a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e/";
  const parent = "/versions/7726fdb3a929e0135a82f957851153f50e9f5a8f3a6e7db33a18d931d259d702/";
  for (const path of ["runtime-inventory.json", "ristretto/assets/index-output-recovery.js"]) {
    assert.equal(resolveAsset(prefix+path).key, prefix.slice(1)+path);
    assert.equal((await worker.fetch(request(prefix+path),envFor({[parent.slice(1)+path]:"stale"}))).status,404);
  }
  for (const path of ["bountyforge/frame.mjs","ristretto/runtime/991ca995e3b3cc96-runner.core.wasm"]) {
    assert.deepEqual(resolveAsset(prefix+path), resolveAsset(parent+path));
  }
  assert.equal(resolveAsset(prefix+"ristretto/runtime/a58ab04bbbc7b0da-runner.core.wasm"),null);
});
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

test("starter artifact preview pins complete changed inventory and inherits only verified parent", async () => {
  const prefix="/versions/d0bc5db462d82922cb236719bd86dba4a7294ffc77b61c8e205a1459cd2f8316/";
  const paths=[
  "runtime-inventory.json",
  "bountyforge/frame.mjs",
  "ristretto/assets/index-output-recovery.js",
  "bountyforge/starter-artifact-loader.mjs",
  "bountyforge/starter-artifacts/4817dc40e0a8352b67add4ea0a00dd9c4fb51ca37d6ca9a9009d5bb66bcafdf9.wasm",
  "bountyforge/starter-artifacts/268e7082b3491f48c9b1b9220872b999d7a72520d045b2995e60eca2d8908ab4.wasm",
  "bountyforge/starter-artifacts/1ab8494f15be6b3ff87de44499742122ec969e9e69f4c70e2b187b1e7fddd3be.wasm",
  "bountyforge/starter-artifacts/59da4066053352078054f56c7875a5cb1214213dcb6e29ad8b97283cce3371e9.wasm",
  "bountyforge/starter-artifacts/412194f3912d6f0eb72a42fcc34eb43e6960ccc77caa8a2651c37098aa98ed43.json",
  "bountyforge/starter-artifacts/4fe1d149f71fc800c26bd4ec2875eb4c6c0e32c8c9fc8f17528bdf4bd3581e6d.json"
];
  for(const path of paths){
    assert.equal(resolveAsset(prefix+path).key,prefix.slice(1)+path);
    assert.equal((await worker.fetch(request(prefix+path),envFor({[RUNTIME_PREFIX+path]:"stale"}))).status,404);
  }
  const inherited="bountyforge/worker.mjs";
  assert.deepEqual(resolveAsset(prefix+inherited),resolveAsset("/versions/a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e/"+inherited));
  assert.equal(resolveAsset("/bountyforge/frame.mjs").key,RUNTIME_PREFIX+"bountyforge/frame.mjs");
});

test("combined preview pins Python and merged frame, inherits starter artifacts", async () => {
  const combined="/versions/1ed587377da465cc0230b8ccbe5c0d91f1758f8d7d01cb7b1de925860b6c30f3/";
  const standalone="/versions/a16da637984b750df3534cba418afaa85120fb5cc2bcc035740f660da31b049d/";
  const starter="/versions/d0bc5db462d82922cb236719bd86dba4a7294ffc77b61c8e205a1459cd2f8316/";
  for(const [prefix,paths] of [[combined,["bountyforge/frame.mjs", "bountyforge/worker.mjs", "bountyforge/python-bootstrap-image.mjs", "bountyforge/python-bootstrap.9021b9b4da29fb7f.gzip-bin", "bountyforge/python-wasm-module.mjs", "bountyforge/vendor/pyodide/pyodide.mjs", "runtime-inventory.json"]],[standalone,["bountyforge/frame.mjs", "bountyforge/worker.mjs", "bountyforge/python-bootstrap-image.mjs", "bountyforge/python-wasm-module.mjs", "bountyforge/vendor/pyodide/pyodide.mjs", "runtime-inventory.json"]]])for(const path of paths){
    assert.equal(resolveAsset(prefix+path).key,prefix.slice(1)+path);
    assert.equal((await worker.fetch(request(prefix+path),envFor({[RUNTIME_PREFIX+path]:"stale"}))).status,404);
  }
  const artifact="bountyforge/starter-artifacts/4817dc40e0a8352b67add4ea0a00dd9c4fb51ca37d6ca9a9009d5bb66bcafdf9.wasm";
  assert.deepEqual(resolveAsset(combined+artifact),resolveAsset(starter+artifact));
  assert.equal(resolveAsset("/bountyforge/frame.mjs").key,RUNTIME_PREFIX+"bountyforge/frame.mjs");
});

test("Java SDK preview fails closed on missing changed assets and inherits combined runtime", async () => {
  const prefix="/versions/3e578b894f0f083f9f0f13bf4ca490047ea198c8a7673fb7f41f74f46cb468ee/";
  const parent="/versions/1ed587377da465cc0230b8ccbe5c0d91f1758f8d7d01cb7b1de925860b6c30f3/";
  for (const path of [
  "ristretto/bountyforge/teavm-2837d19af47b34277bc9999d42e90b9bc8b3b8e732dbb3ed7df07d75434f4ea6/vendor/compiler.js",
  "ristretto/bountyforge/teavm-2837d19af47b34277bc9999d42e90b9bc8b3b8e732dbb3ed7df07d75434f4ea6/worker.mjs",
  "ristretto/bountyforge/teavm-2837d19af47b34277bc9999d42e90b9bc8b3b8e732dbb3ed7df07d75434f4ea6/verified-sdk-stream.mjs",
  "runtime-inventory.json"
]) {
    assert.equal(resolveAsset(prefix+path).key,prefix.slice(1)+path);
    assert.equal((await worker.fetch(request(prefix+path),envFor({[RUNTIME_PREFIX+path]:"stale"}))).status,404);
    assert.equal(await (await worker.fetch(request(prefix+path),envFor({[prefix.slice(1)+path]:"new"}))).text(),"new");
  }
  for (const path of ["bountyforge/frame.mjs","bountyforge/worker.mjs","ristretto/runtime/991ca995e3b3cc96-runner.core.wasm"]) {
    assert.deepEqual(resolveAsset(prefix+path),resolveAsset(parent+path));
  }
  assert.equal(resolveAsset("/bountyforge/frame.mjs").key,RUNTIME_PREFIX+"bountyforge/frame.mjs");
});

test("Python overlapping instantiation preview pins loader and worker without falling back to stale assets", async () => {
  const prefix="/versions/53136c1d5f9a83be544e61c09a7e2d829af5933a3d1da8ecbd08763316132ba3/";
  const parent="/versions/3e578b894f0f083f9f0f13bf4ca490047ea198c8a7673fb7f41f74f46cb468ee/";
  for (const path of ["runtime-inventory.json","bountyforge/worker.mjs","bountyforge/vendor/pyodide/pyodide.mjs"]) {
    assert.equal(resolveAsset(prefix+path).key,prefix.slice(1)+path);
    assert.equal((await worker.fetch(request(prefix+path),envFor({[RUNTIME_PREFIX+path]:"stale"}))).status,404);
    assert.equal(await (await worker.fetch(request(prefix+path),envFor({[prefix.slice(1)+path]:"new"}))).text(),"new");
  }
  for (const path of ["bountyforge/frame.mjs","bountyforge/python-wasm-module.mjs","ristretto/runtime/991ca995e3b3cc96-runner.core.wasm"]) {
    assert.deepEqual(resolveAsset(prefix+path),resolveAsset(parent+path));
  }
  assert.equal(resolveAsset("/bountyforge/frame.mjs").key,RUNTIME_PREFIX+"bountyforge/frame.mjs");
});


test("C++ PCH preview fails closed for changed assets and inherits Python and Java previews", async () => {
  const preview="/versions/1314d93e39f7a86449007baf22cc2712f8c8ca6df0ea8e4de152b00bad7e6c0b/";
  const parent="/versions/53136c1d5f9a83be544e61c09a7e2d829af5933a3d1da8ecbd08763316132ba3/";
  for(const path of ["runtime-inventory.json","bountyforge/vendor/browsercc/dist/index.js"]) {
    assert.equal(resolveAsset(preview+path).key,preview.slice(1)+path);
    assert.equal((await worker.fetch(request(preview+path),envFor({[RUNTIME_PREFIX+path]:"stale"}))).status,404);
    assert.equal(await (await worker.fetch(request(preview+path),envFor({[preview.slice(1)+path]:"new"}))).text(),"new");
  }
  for(const path of ["bountyforge/frame.mjs","bountyforge/worker.mjs","bountyforge/vendor/pyodide/pyodide.mjs","ristretto/assets/index-output-recovery.js"]) {
    assert.deepEqual(resolveAsset(preview+path),resolveAsset(parent+path));
  }
  assert.equal(resolveAsset("/bountyforge/frame.mjs").key,RUNTIME_PREFIX+"bountyforge/frame.mjs");
});
