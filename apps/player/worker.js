// REVISION and FILES are injected by the production build. Let a new worker
// wait for the last tab on the old revision to close before deleting its cache.
const prefix = "infinite-floppy-" + self.registration.scope + "-";
const name = prefix + REVISION;
self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(name).then((cache) => cache.addAll(FILES)));
});
self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(
        keys.filter((k) => k.startsWith(prefix) && k !== name).map((k) => caches.delete(k)),
      );
      await self.clients.claim();
    })(),
  );
});
self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET" || !request.url.startsWith(self.registration.scope)) return;
  event.respondWith(
    (async () => {
      const cache = await caches.open(name);
      const key = request.mode === "navigate" ? "index.html" : request;
      // These are static files from this exact build. Vite sets Vary: Origin
      // and the preload and module requests can have different Origin headers.
      return (await cache.match(key, { ignoreVary: true })) || fetch(request);
    })(),
  );
});
