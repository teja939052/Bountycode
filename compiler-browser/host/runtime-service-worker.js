const CACHE_NAME = "bountyforge-runtime-assets-v1";
const CACHE_LOOKUP_BUDGET_MS = 100;

// CacheStorage may be slow or unavailable on first visit. One bounded lookup
// covers both opening the storage and matching the asset; it never holds the
// foreground network request indefinitely.
async function lookupCache(request) {
  let timer;
  const lookup = (async () => {
    const cache = await caches.open(CACHE_NAME);
    // An integrity-recovery reload must bypass the stored body.
    const response = request.cache === "reload" || request.cache === "no-cache"
      ? undefined : await cache.match(request);
    return {cache, response};
  })().catch(() => ({}));
  try {
    return await Promise.race([lookup,new Promise(resolve => {
      timer = setTimeout(() => resolve({}),CACHE_LOOKUP_BUDGET_MS);
    })]);
  } finally { clearTimeout(timer); }
}

function isRuntimeAsset(url) {
  return url.pathname.startsWith("/bountyforge/") || url.pathname.startsWith("/ristretto/");
}

self.addEventListener("install", event => event.waitUntil(self.skipWaiting()));
self.addEventListener("activate", event => event.waitUntil(
  caches.keys().then(keys => Promise.all(
    keys.filter(key => key.startsWith("bountyforge-runtime-assets-") && key !== CACHE_NAME)
      .map(key => caches.delete(key))
  )).then(() => self.clients.claim())
));

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET" || request.mode === "navigate" || request.cache === "no-store") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || !isRuntimeAsset(url)) return;

  const lookup = (async () => {
    const {cache,response:hit} = await lookupCache(request);
    if (hit) return {response:hit};
    const response = await fetch(request);
    const type = response.headers.get("content-type") || "";
    const cacheable = response.ok && !response.redirected &&
      (type.includes("javascript") || type.includes("wasm") || type.includes("zip") ||
       /\.(?:mjs|js|wasm|zip)$/.test(url.pathname));
    let write;
    if (cache && cacheable) {
      try {
        // Start writing a clone, but never make the foreground response wait.
        write = Promise.resolve(cache.put(request, response.clone())).catch(() => {});
      } catch { /* synchronous cache failure is also best effort */ }
    }
    return {response, write};
  })();
  event.respondWith(lookup.then(({response}) => response));
  // Register synchronously so the browser can finish the cache write even
  // after the foreground fetch has completed.
  event.waitUntil(lookup.then(({write}) => write).catch(() => {}));
});
