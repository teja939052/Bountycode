const CACHE_VERSION="bountycode-cache-v5";
const MAX_ASSETS=160;
const MAX_ASSET_BYTES=8*1024*1024;
const ASSET_CACHE=CACHE_VERSION+"-assets";
self.addEventListener("install",event=>event.waitUntil(self.skipWaiting()));
self.addEventListener("activate",event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(key=>(key.startsWith("bountycode-cache-")||key==="bountycode-v1")&&key!==ASSET_CACHE).map(key=>caches.delete(key)))).then(()=>self.clients.claim())));
self.addEventListener("fetch",event=>{
  const request=event.request;
  if(request.method!=="GET")return;
  const url=new URL(request.url);
  if(url.origin!==self.location.origin||request.headers.has("Authorization"))return;
  // Match actual Vite content-hashed names. Never cache HTML, API, auth,
  // non-versioned scripts, or return an HTML fallback to an asset request.
  if(request.mode==="navigate"||!/^\/assets\/.+-[A-Za-z0-9_-]{8,}\.(js|css|woff2?|svg|png|jpe?g|webp|gif)$/.test(url.pathname))return;
  if(request.cache==="reload"||request.cache==="no-store")return;
  event.respondWith((async()=>{
    let cache;
    try{cache=await caches.open(ASSET_CACHE);const hit=await cache.match(request);if(hit)return hit;}catch{/* storage failure must not block loading */}
    const response=await fetch(request);
    const type=response.headers.get("content-type")||"";
    const size=Number(response.headers.get("content-length"));
    const control=response.headers.get("cache-control")||"";
    if(cache&&response.ok&&response.status===200&&!response.redirected&&
       Number.isFinite(size)&&size>0&&size<=MAX_ASSET_BYTES&&
       !/private|no-store/i.test(control)&&/^(?:application\/(?:javascript|font-woff)|text\/(?:javascript|css)|font\/|image\/)/i.test(type)){
      try{await cache.put(request,response.clone());const keys=await cache.keys();await Promise.all(keys.slice(0,Math.max(0,keys.length-MAX_ASSETS)).map(k=>cache.delete(k)));}catch{/* quota or cache unavailable */}
    }
    return response;
  })());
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
