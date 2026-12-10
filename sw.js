const SHELL_CACHE = 'rootlog-shell-v0.5';
const SHELL_FILES = ['./','./index.html','./manifest.json','./icon.png'];
const scoped = file => new URL(file, self.registration.scope).href;

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(SHELL_CACHE);
    await cache.addAll(SHELL_FILES.map(file => new Request(scoped(file),{cache:'reload'})));
    await self.skipWaiting();
  })());
});
self.addEventListener('activate', event => {
  event.waitUntil(self.clients.claim());
});
self.addEventListener('fetch', event => {
  const req = event.request, requested = new URL(req.url);
  if (req.method !== 'GET' || !req.url.startsWith(self.registration.scope)) return;
  const clean = requested.origin + requested.pathname;
  const nav = req.mode === 'navigate' && (clean === scoped('./') || clean === scoped('./index.html'));
  const asset = ['./manifest.json','./icon.png'].some(file => clean === scoped(file));
  if (!nav && !asset) return;
  event.respondWith((async () => {
    const cache = await caches.open(SHELL_CACHE);
    if (!nav) return (await cache.match(clean)) || fetch(req);
    try {
      const response = await fetch(new Request(req,{cache:'no-store'}));
      if (response.ok) {
        try { await cache.put(clean,response.clone()); } catch {}
        return response;
      }
      return (await cache.match(clean)) || response;
    } catch (error) {
      const offline = (await cache.match(clean)) || (await cache.match(scoped('./index.html')));
      if (offline) return offline;
      throw error;
    }
  })());
});
