// Saves the app on the phone so it opens without internet
const CACHE = "ai-robot-v1";
const LEAFLET = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.";

self.addEventListener("install", event => event.waitUntil((async () => {
  const cache = await caches.open(CACHE);
  const pages = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
  await Promise.allSettled([...pages.map(p => p.url), "manifest.json", "icon-192.png", "icon-512.png",
    LEAFLET + "css", LEAFLET + "js"].map(url => cache.add(url)));
  await self.skipWaiting();
})()));

self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));

// Internet first, so updates arrive. Without internet, use the saved copy
self.addEventListener("fetch", event => {
  const request = event.request, url = new URL(request.url);
  if (request.method !== "GET" || (url.origin !== location.origin && !request.url.startsWith(LEAFLET))) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    try {
      const reply = await fetch(request);
      if (reply.ok || reply.type === "opaque") cache.put(request, reply.clone());
      return reply;
    } catch (e) {
      return (await cache.match(request, { ignoreSearch: true })) ?? Response.error();
    }
  })());
});
