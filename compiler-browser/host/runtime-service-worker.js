const CACHE_NAME = "bountyforge-runtime-assets-v1";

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
  if (request.method !== "GET" || request.mode === "navigate") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || !isRuntimeAsset(url)) return;

  event.respondWith(caches.open(CACHE_NAME).then(async cache => {
    const hit = await cache.match(request);
    if (hit) return hit;
    const response = await fetch(request);
    const type = response.headers.get("content-type") || "";
    const cacheable = response.ok && !response.redirected &&
      (type.includes("javascript") || type.includes("wasm") || type.includes("zip") ||
       /\.(?:mjs|js|wasm|zip)$/.test(url.pathname));
    if (cacheable) {
      try { await cache.put(request, response.clone()); } catch { /* quota is best effort */ }
    }
    return response;
  }).catch(() => fetch(request)));
});
