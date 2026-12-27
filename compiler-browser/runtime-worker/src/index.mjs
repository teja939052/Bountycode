const BASE_RUNTIME_VERSION = "e7e4755bc3f673d38d46496c87f70d6a2fd65560720a61621bb9bdcf967c7eeb";
const BASE_RUNTIME_PREFIX = `versions/${BASE_RUNTIME_VERSION}/`;
const PREVIOUS_RUNTIME_VERSION = "801a6e0afa935e421680150ac9b8460d0d6e61c94b9f66e2fa3eff531fa2d681";
const PREVIOUS_RUNTIME_PREFIX = `versions/${PREVIOUS_RUNTIME_VERSION}/`;
const RUNTIME_VERSION = "9c468ad17e1f7258facb5665b288cce3cf4e663ce020bfad382bf6f5a2122889";
const RUNTIME_PREFIX = `versions/${RUNTIME_VERSION}/`;
// Explicit preview only. Keep the unversioned runtime and all old pins intact.
const EXECUTOR_PREVIEW = "9ccf7bf5a41eae5e9ccc068e33c8f51ba93cbc3a7ff34e25445e396a20a26982";
const changed = new Set(["runtime-inventory.json", "bountyforge/frame.mjs", "bountyforge/worker.mjs",
  "ristretto/assets/index-output-recovery.js", "ristretto/assets/runner.worker-obtgtqwn.js"]);
const JVM_PREVIEW = "9c857cc1340e48b50ae2f751f7abdc853a2201b101fa92819df8d8360247a0fb";
const jvmChanges = new Set(["runtime-inventory.json", "ristretto/BOUNTYFORGE-modified-runner.rs",
  "ristretto/assets/runner.worker-obtgtqwn.js","ristretto/assets/runtime-DA37AFVc.js",
  "ristretto/runtime/a58ab04bbbc7b0da-runner.core.wasm"]);
const OVERLAP_PREVIEW = "adeadb16b9183f3d14ef034a903a865d2f63c6d2e80858340743211026ee874c";
const IMAGE_PREVIEW = "ab02e46268aaee21de1bdbd160d5a156b5dbe077c860abccfd03d2ab7c3bfaa2";
const STDLIB_PREVIEW = "7726fdb3a929e0135a82f957851153f50e9f5a8f3a6e7db33a18d931d259d702";
const stdlibChanges = new Set([
  "ristretto/BOUNTYFORGE-modified-runner.rs",
  "ristretto/BOUNTYFORGE-integer-concat.patch",
  "ristretto/assets/index-output-recovery.js",
  "ristretto/assets/runtime-DA37AFVc.js",
  "ristretto/runtime/991ca995e3b3cc96-runner.core.wasm",
  "runtime-inventory.json"
]);
const DRAFT_PREVIEW = "a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e";
const draftChanges = new Set(["runtime-inventory.json", "ristretto/assets/index-output-recovery.js"]);
const NATIVE_COLD_PREVIEW = "93c6b978ba932b09f0e4466141be9896b5eb17c0b9c15790764ca0a94743ecb6";
const nativeColdChanges = new Set(["runtime-inventory.json","bountyforge/vendor/browsercc/dist/index.js"]);
const STARTUP_PREVIEW = "172a5e337bd6128b958f714ac211157fcbdf8322692306ad45743580f1dbc69e";
const startupChanges = new Set(["runtime-inventory.json","bountyforge/vendor/browsercc/dist/index.js",
  "ristretto/bountyforge/teavm-2837d19af47b34277bc9999d42e90b9bc8b3b8e732dbb3ed7df07d75434f4ea6/worker.mjs"]);
const PYTHON_BOOTSTRAP_PREVIEW = "5acd30ccfe7ca9e580245d84cebb9b20890b28801ade10c14f2add25f769d01c";
const pythonBootstrapChanges = new Set(["runtime-inventory.json","bountyforge/worker.mjs",
  "bountyforge/python-bootstrap-image.mjs","bountyforge/python-bootstrap.9021b9b4da29fb7f.gzip-bin"]);
const STARTER_PREVIEW = "d0bc5db462d82922cb236719bd86dba4a7294ffc77b61c8e205a1459cd2f8316";
const starterChanges = new Set([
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
]);
const PYTHON_MODULE_PREVIEW = "a16da637984b750df3534cba418afaa85120fb5cc2bcc035740f660da31b049d";
const pythonModuleChanges = new Set([
  "bountyforge/frame.mjs",
  "bountyforge/worker.mjs",
  "bountyforge/python-bootstrap-image.mjs",
  "bountyforge/python-wasm-module.mjs",
  "bountyforge/vendor/pyodide/pyodide.mjs",
  "runtime-inventory.json"
]);
const COMBINED_MS_PREVIEW = "1ed587377da465cc0230b8ccbe5c0d91f1758f8d7d01cb7b1de925860b6c30f3";
const combinedMsChanges = new Set([
  "bountyforge/frame.mjs",
  "bountyforge/worker.mjs",
  "bountyforge/python-bootstrap-image.mjs",
  "bountyforge/python-bootstrap.9021b9b4da29fb7f.gzip-bin",
  "bountyforge/python-wasm-module.mjs",
  "bountyforge/vendor/pyodide/pyodide.mjs",
  "runtime-inventory.json"
]);
const JAVA_SDK_PREVIEW = "3e578b894f0f083f9f0f13bf4ca490047ea198c8a7673fb7f41f74f46cb468ee";
const javaSdkChanges = new Set([
  "ristretto/bountyforge/teavm-2837d19af47b34277bc9999d42e90b9bc8b3b8e732dbb3ed7df07d75434f4ea6/vendor/compiler.js",
  "ristretto/bountyforge/teavm-2837d19af47b34277bc9999d42e90b9bc8b3b8e732dbb3ed7df07d75434f4ea6/worker.mjs",
  "ristretto/bountyforge/teavm-2837d19af47b34277bc9999d42e90b9bc8b3b8e732dbb3ed7df07d75434f4ea6/verified-sdk-stream.mjs",
  "runtime-inventory.json"
]);
const PYTHON_OVERLAP_PREVIEW = "53136c1d5f9a83be544e61c09a7e2d829af5933a3d1da8ecbd08763316132ba3";
const pythonOverlapChanges = new Set(["runtime-inventory.json","bountyforge/worker.mjs","bountyforge/vendor/pyodide/pyodide.mjs"]);
const CPP_PCH_PREVIEW = "1314d93e39f7a86449007baf22cc2712f8c8ca6df0ea8e4de152b00bad7e6c0b";
const cppPchChanges = new Set(["runtime-inventory.json","bountyforge/vendor/browsercc/dist/index.js"]);
const versions = [CPP_PCH_PREVIEW, PYTHON_OVERLAP_PREVIEW, JAVA_SDK_PREVIEW, COMBINED_MS_PREVIEW, PYTHON_MODULE_PREVIEW, STARTER_PREVIEW, PYTHON_BOOTSTRAP_PREVIEW, STARTUP_PREVIEW, NATIVE_COLD_PREVIEW, DRAFT_PREVIEW, STDLIB_PREVIEW, IMAGE_PREVIEW, OVERLAP_PREVIEW, JVM_PREVIEW, EXECUTOR_PREVIEW, RUNTIME_VERSION, PREVIOUS_RUNTIME_VERSION, BASE_RUNTIME_VERSION];
const PARENTS = [
  "https://bountycode.pages.dev",
  "https://release-bountyforge-integrat.bountycode.pages.dev",
  "https://release-bountyforge-integrat-bcjs.bountycode.pages.dev",
  "https://release-bountyforge-integrat-z4lu.bountycode.pages.dev",
  "https://codex-runtime-worker-product.bountycode.pages.dev",
  "https://codex-runtime-worker-product-slx9.bountycode.pages.dev",
  "https://codex-runtime-worker-guest-r.bountycode.pages.dev",
];
const CORS_HEADERS = "Origin, Range, If-None-Match, If-Modified-Since";
const CORS_EXPOSE = "Content-Length, Content-Range, ETag, Content-Type, Cache-Control";

function contentType(path, object) {
  if (path.endsWith(".html")) return "text/html; charset=utf-8";
  if (path.endsWith(".js") || path.endsWith(".mjs")) return "text/javascript; charset=utf-8";
  if (path.endsWith(".json") || path.endsWith(".map")) return "application/json; charset=utf-8";
  if (path.endsWith(".css")) return "text/css; charset=utf-8";
  if (path.endsWith(".wasm")) return "application/wasm";
  if (path.endsWith(".svg")) return "image/svg+xml";
  if (path.endsWith(".zip")) return "application/zip";
  if (object?.httpMetadata?.contentType) return object.httpMetadata.contentType;
  return "application/octet-stream";
}

function headersFor(request, path, object) {
  const headers = new Headers();
  headers.set("Content-Type", contentType(path, object));
  headers.set("X-Content-Type-Options", "nosniff");
  headers.set("Referrer-Policy", "no-referrer");
  headers.set("Cross-Origin-Resource-Policy", "cross-origin");
  const versioned = versions
    .some(version => request.url.includes(`/versions/${version}/`));
  const cacheable = versioned && !path.endsWith("index.html") && path !== "runtime-inventory.json";
  headers.set("Cache-Control", cacheable ? "public, max-age=31536000, immutable" : "no-store");
  if (path.endsWith("index.html")) {
    headers.set("Content-Security-Policy", [
      "default-src 'none'",
      "script-src 'self' 'wasm-unsafe-eval'",
      "worker-src 'self' blob:",
      "connect-src 'self'",
      "style-src 'self' 'unsafe-inline'",
      "img-src 'self' data:",
      "frame-src 'self'",
      `frame-ancestors ${PARENTS.join(" ")}`,
      "base-uri 'none'",
      "form-action 'none'",
      "object-src 'none'",
    ].join("; "));
    headers.set("X-Robots-Tag", "noindex");
  }
  if (object?.httpEtag) headers.set("ETag", object.httpEtag);
  return headers;
}

function addCorsHeaders(headers, origin) {
  if (!origin || !PARENTS.includes(origin)) return headers;
  headers.set("Access-Control-Allow-Origin", origin);
  headers.set("Access-Control-Allow-Methods", "GET, HEAD");
  headers.set("Access-Control-Allow-Headers", CORS_HEADERS);
  headers.set("Access-Control-Expose-Headers", CORS_EXPOSE);
  headers.set("Access-Control-Max-Age", "86400");
  headers.append("Vary", "Origin");
  return headers;
}

function isImmutableRequest(request, asset) {
  const pathname = new URL(request.url).pathname;
  return pathname.startsWith("/versions/") &&
    asset.path !== "runtime-inventory.json" &&
    !asset.path.endsWith("index.html");
}

function resolveAsset(pathname) {
  let path;
  try { path = decodeURIComponent(pathname); } catch { return null; }
  if (!path || path.includes("\\") || path.includes("\0")) return null;
  path = path.replace(/^\/+/, "");
  let version = RUNTIME_VERSION;
  let prefix = RUNTIME_PREFIX;
  if (path.startsWith("versions/")) {
    const parts = path.split("/");
    if (parts.length < 3 || !versions.includes(parts[1])) return null;
    version = parts[1];
    prefix = version === RUNTIME_VERSION ? RUNTIME_PREFIX :
      version === PREVIOUS_RUNTIME_VERSION ? PREVIOUS_RUNTIME_PREFIX : BASE_RUNTIME_PREFIX;
    path = parts.slice(2).join("/");
  }
  if (path.endsWith("/")) path += "index.html";
  if (!path || path.split("/").some(part => !part || part === "." || part === "..")) return null;
  if (!(path === "_headers" || path === "serve-host.mjs" ||
      path === "runtime-inventory.json" || path === "host-policy.json" ||
      path.startsWith("bountyforge/") || path.startsWith("ristretto/"))) return null;
  if (version === CPP_PCH_PREVIEW) {
    if (cppPchChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    version = PYTHON_OVERLAP_PREVIEW;
  }
  if (version === PYTHON_OVERLAP_PREVIEW) {
    if (pythonOverlapChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    version = JAVA_SDK_PREVIEW;
  }
  if (version === JAVA_SDK_PREVIEW) {
    if (javaSdkChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    version = COMBINED_MS_PREVIEW;
  }
  if (version === COMBINED_MS_PREVIEW) {
    if (combinedMsChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    version = STARTER_PREVIEW;
  }
  if (version === PYTHON_MODULE_PREVIEW) {
    if (pythonModuleChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    version = PYTHON_BOOTSTRAP_PREVIEW;
  }
  if (version === STARTER_PREVIEW) {
    if (starterChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    version = DRAFT_PREVIEW;
  }
  if (version === PYTHON_BOOTSTRAP_PREVIEW) {
    if (pythonBootstrapChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    version = DRAFT_PREVIEW;
  }
  if (version === STARTUP_PREVIEW) {
    if (startupChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    version = DRAFT_PREVIEW;
  }
  if (version === NATIVE_COLD_PREVIEW) {
    if (nativeColdChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    version = DRAFT_PREVIEW;
  }
  if (version === DRAFT_PREVIEW) {
    if (draftChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    version = STDLIB_PREVIEW;
  }
  if (version === STDLIB_PREVIEW) {
    if (stdlibChanges.has(path)) return {path,key:`versions/${version}/${path}`,version};
    if (path === "ristretto/runtime/a58ab04bbbc7b0da-runner.core.wasm") return null;
    version = IMAGE_PREVIEW;
  }
  if (version === IMAGE_PREVIEW) {
    if (path === "runtime-inventory.json" || path === "ristretto/assets/index-output-recovery.js" ||
        path === "ristretto/assets/runner.worker-obtgtqwn.js") return {path, key: `versions/${version}/${path}`, version};
    version = OVERLAP_PREVIEW;
  }
  if (version === OVERLAP_PREVIEW) {
    if (changed.has(path)) return {path, key: `versions/${version}/${path}`, version};
    version = JVM_PREVIEW;
  }
  if (version === JVM_PREVIEW) {
    if (jvmChanges.has(path)) return {path, key: `versions/${version}/${path}`, version};
    if (path === "ristretto/runtime/5f65038c03163469-runner.core.wasm") return null;
    version = EXECUTOR_PREVIEW;
  }
  if (version === EXECUTOR_PREVIEW) {
    if (changed.has(path)) return {path, key: `versions/${version}/${path}`, version};
    prefix = RUNTIME_PREFIX;
    version = RUNTIME_VERSION;
  }
  return {path, key: `${prefix}${path}`, version};
}

function jsonError(status, message) {
  return new Response(JSON.stringify({error: message}), {
    status,
    headers: {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"},
  });
}

export default {
  async fetch(request, env, ctx) {
    const origin = request.headers.get("Origin");
    const selfOrigin = new URL(request.url).origin;
    const sameOriginAssetRequest = origin === selfOrigin && request.method !== "OPTIONS";
    if (origin && !PARENTS.includes(origin) && !sameOriginAssetRequest) return jsonError(403, "Origin is not authorized");
    if (request.method === "OPTIONS") {
      if (!origin || !PARENTS.includes(origin)) return jsonError(403, "Origin is not authorized");
      const headers = new Headers({
        "Access-Control-Allow-Origin": origin,
        "Access-Control-Allow-Methods": "GET, HEAD",
        "Access-Control-Allow-Headers": CORS_HEADERS,
        "Access-Control-Max-Age": "86400",
        "Vary": "Origin",
      });
      return new Response(null, {status: 204, headers});
    }
    if (request.method !== "GET" && request.method !== "HEAD") return jsonError(405, "Method not allowed");
    const asset = resolveAsset(new URL(request.url).pathname);
    if (!asset) return jsonError(404, "Runtime asset not found");

    const immutable = isImmutableRequest(request, asset);
    const cacheKey = immutable ? new Request(new URL(request.url).toString(), {method: "GET"}) : null;
    if (cacheKey && typeof caches !== "undefined" && caches.default) {
      const cached = await caches.default.match(cacheKey);
      if (cached) {
        const headers = addCorsHeaders(new Headers(cached.headers), origin);
        headers.set("X-BountyForge-Cache", "HIT");
        return new Response(cached.body, {status: cached.status, headers});
      }
    }
    let object = await env.RUNTIME.get(asset.key);
    if (!object && asset.version === RUNTIME_VERSION) {
      object = await env.RUNTIME.get(`${PREVIOUS_RUNTIME_PREFIX}${asset.path}`);
    }
    if (!object && (asset.version === RUNTIME_VERSION || asset.version === PREVIOUS_RUNTIME_VERSION)) {
      object = await env.RUNTIME.get(`${BASE_RUNTIME_PREFIX}${asset.path}`);
    }
    if (!object) return jsonError(404, "Runtime asset not found");
    const headers = headersFor(request, asset.path, object);
    headers.set("X-BountyForge-Cache", immutable ? "MISS" : "BYPASS");
    const response = new Response(request.method === "HEAD" ? null : object.body, {status: 200, headers});
    if (cacheKey && typeof caches !== "undefined" && caches.default && ctx?.waitUntil) {
      ctx.waitUntil(caches.default.put(cacheKey, response.clone()));
    }
    addCorsHeaders(response.headers, origin);
    return response;
  },
};

export {EXECUTOR_PREVIEW, BASE_RUNTIME_PREFIX, BASE_RUNTIME_VERSION, PREVIOUS_RUNTIME_PREFIX, PREVIOUS_RUNTIME_VERSION, PARENTS, RUNTIME_PREFIX, RUNTIME_VERSION, resolveAsset};
