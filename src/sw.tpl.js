/* EMC service worker — สร้างโดย build.py อย่าแก้ไฟล์นี้ด้วยมือ
   แคชทุกหน้าไว้ล่วงหน้า เปิดออฟไลน์ได้ และอัปเดตเมื่อผู้ใช้แตะ "อัปเดต" เท่านั้น */
const VERSION = 'emc-{{BUILD}}';
const PRECACHE = {{PRECACHE}};

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(VERSION);
    // cache: 'reload' ข้ามแคช HTTP ของเบราว์เซอร์ เพื่อให้ได้ไฟล์ล่าสุดจริง
    await Promise.all(PRECACHE.map((u) => cache.add(new Request(u, { cache: 'reload' }))));
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const k of await caches.keys()) {
      if (k.startsWith('emc-') && k !== VERSION) await caches.delete(k);
    }
    await self.clients.claim();
  })());
});

self.addEventListener('message', (event) => {
  if (event.data === 'SKIP_WAITING') self.skipWaiting();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  event.respondWith((async () => {
    const cache = await caches.open(VERSION);
    const hit = await cache.match(req, { ignoreSearch: true });
    if (hit) return hit;
    try {
      return await fetch(req);
    } catch (err) {
      if (req.mode === 'navigate') {
        const home = await cache.match('./');
        if (home) return home;
      }
      throw err;
    }
  })());
});
