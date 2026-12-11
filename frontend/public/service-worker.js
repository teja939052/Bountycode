const CACHE_VERSION = "bountycode-cache-v4";
const CORE_CACHE = `${CACHE_VERSION}-core`;
const RUNTIME_CACHE = `${CACHE_VERSION}-runtime`;
const CRASH_URL = "/crash/";
const PRECACHE_URLS = ["/", CRASH_URL];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CORE_CACHE)
      .then((cache) => cache.addAll(PRECACHE_URLS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key.startsWith("bountycode-cache-") && !key.startsWith(CACHE_VERSION))
            .map((key) => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api")) return;

  if (request.mode === "navigate") {
    const recovery = url.pathname === "/crash" || url.pathname === "/crash/" || url.pathname === "/crash/index.html";
    event.respondWith(
      (async () => {
        const cache = await caches.open(CORE_CACHE);
        try {
          const response = await fetch(request);
          if (response.ok) {
            if (recovery) await cache.put(CRASH_URL, response.clone());
            else if (url.pathname === "/") await cache.put("/", response.clone());
            return response;
          }
          if (response.status < 500) return response;
        } catch {}
        const fallback = await cache.match(CRASH_URL);
        if (recovery && fallback) return fallback;
        if (fallback) return Response.redirect(new URL(CRASH_URL, self.location.origin).href, 302);
        return new Response("BountyCode is unavailable. Please retry when connected.", {
          status: 503, headers: { "Content-Type": "text/plain; charset=utf-8" },
        });
      })()
    );
    return;
  }

  // Immutable hashed build assets (/assets/*.hash.js|css|...) are safe to serve
  // cache-first. Everything else (Vite dev modules, unhashed files) must go to
  // the network first so code changes are never masked by a stale cache.
  const isHashedAsset = /\.[a-f0-9]{8,}\.(js|css|png|jpe?g|gif|svg|woff2?|webp)$/.test(url.pathname);

  event.respondWith(
    (isHashedAsset ? caches.match(request) : Promise.resolve(null)).then((cached) => {
      if (cached) return cached;
      return fetch(request)
        .then((response) => {
          if (response.ok) {
            const clone = response.clone();
            caches.open(RUNTIME_CACHE).then((cache) => cache.put(request, clone));
          }
          return response;
        })
        .catch(() => caches.match(request).then((cached) => cached || Response.error()));
    })
  );
});

self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch (err) {
    data = { body: event.data ? event.data.text() : "New update available" };
  }
  const title = data.title || "BountyCode";
  const options = {
    body: data.body || "",
    icon: data.icon || "/icon.svg",
    badge: data.badge || "/icon.svg",
  };
  event.waitUntil(self.registration.showNotification(title, options));
});
