const BASE_RUNTIME_VERSION = "e7e4755bc3f673d38d46496c87f70d6a2fd65560720a61621bb9bdcf967c7eeb";
const BASE_RUNTIME_PREFIX = `versions/${BASE_RUNTIME_VERSION}/`;
const PREVIOUS_RUNTIME_VERSION = "005e3f255740af28fcc4c1aed321a9bfc5d14dd2a51f1e129132b8e54b520225";
const PREVIOUS_RUNTIME_PREFIX = `versions/${PREVIOUS_RUNTIME_VERSION}/`;
const RUNTIME_VERSION = "cd5bfbb68b5483630611856c76a601ce775a25ae45f9d9ce1ccc900748c70af9";
const RUNTIME_PREFIX = `versions/${RUNTIME_VERSION}/`;
const PARENTS = [
  "https://release-bountyforge-integrat.bountycode.pages.dev",
  "https://release-bountyforge-integrat-bcjs.bountycode.pages.dev",
  "https://release-bountyforge-integrat-z4lu.bountycode.pages.dev",
  "https://codex-runtime-worker-production-readiness.bountycode.pages.dev",
  "https://codex-runtime-worker-product.bountycode.pages.dev",
];
const CORS_HEADERS = "Origin, Range, If-None-Match, If-Modified-Since";
const CORS_EXPOSE = "Content-Length, Content-Range, ETag, Content-Type, Cache-Control";

function contentType(path, object) {
  if (object?.httpMetadata?.contentType) return object.httpMetadata.contentType;
  if (path.endsWith(".html")) return "text/html; charset=utf-8";
  if (path.endsWith(".js") || path.endsWith(".mjs")) return "text/javascript; charset=utf-8";
  if (path.endsWith(".json") || path.endsWith(".map")) return "application/json; charset=utf-8";
  if (path.endsWith(".css")) return "text/css; charset=utf-8";
  if (path.endsWith(".wasm")) return "application/wasm";
  if (path.endsWith(".svg")) return "image/svg+xml";
  if (path.endsWith(".zip")) return "application/zip";
  return "application/octet-stream";
}

function headersFor(request, path, object) {
  const headers = new Headers();
  headers.set("Content-Type", contentType(path, object));
  headers.set("X-Content-Type-Options", "nosniff");
  headers.set("Referrer-Policy", "no-referrer");
  headers.set("Cross-Origin-Resource-Policy", "cross-origin");
  const versioned = [RUNTIME_VERSION, PREVIOUS_RUNTIME_VERSION, BASE_RUNTIME_VERSION]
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
  const origin = request.headers.get("Origin");
  if (origin && PARENTS.includes(origin)) {
    headers.set("Access-Control-Allow-Origin", origin);
    headers.set("Access-Control-Allow-Methods", "GET, HEAD");
    headers.set("Access-Control-Allow-Headers", CORS_HEADERS);
    headers.set("Access-Control-Expose-Headers", CORS_EXPOSE);
    headers.set("Access-Control-Max-Age", "86400");
    headers.append("Vary", "Origin");
  }
  if (object?.httpEtag) headers.set("ETag", object.httpEtag);
  return headers;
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
    if (parts.length < 3 || ![RUNTIME_VERSION, PREVIOUS_RUNTIME_VERSION, BASE_RUNTIME_VERSION].includes(parts[1])) return null;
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
  return {path, key: `${prefix}${path}`, version};
}

function jsonError(status, message) {
  return new Response(JSON.stringify({error: message}), {
    status,
    headers: {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"},
  });
}

export default {
  async fetch(request, env) {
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
    let object = await env.RUNTIME.get(asset.key);
    if (!object && asset.version === RUNTIME_VERSION) {
      object = await env.RUNTIME.get(`${PREVIOUS_RUNTIME_PREFIX}${asset.path}`);
    }
    if (!object && asset.version !== BASE_RUNTIME_VERSION) {
      object = await env.RUNTIME.get(`${BASE_RUNTIME_PREFIX}${asset.path}`);
    }
    if (!object) return jsonError(404, "Runtime asset not found");
    const headers = headersFor(request, asset.path, object);
    if (request.method === "HEAD") return new Response(null, {status: 200, headers});
    return new Response(object.body, {status: 200, headers});
  },
};

export {BASE_RUNTIME_PREFIX, BASE_RUNTIME_VERSION, PREVIOUS_RUNTIME_PREFIX, PREVIOUS_RUNTIME_VERSION, PARENTS, RUNTIME_PREFIX, RUNTIME_VERSION, resolveAsset};
