/* EMC service worker — สร้างโดย build.py อย่าแก้ไฟล์นี้ด้วยมือ
   แคชทุกหน้าไว้ล่วงหน้า เปิดออฟไลน์ได้ และอัปเดตเมื่อผู้ใช้แตะ "อัปเดต" เท่านั้น */
const VERSION = 'emc-0b9f2cfe';
const PRECACHE = [
  "./",
  "./p/emi-explainer/",
  "./p/emi-emc-study-guide/",
  "./p/cm-noise-field-guide/",
  "./p/si-sic-gan/",
  "./p/thesis-topic/",
  "./assets/app.css",
  "./assets/app.js",
  "./assets/common.css",
  "./assets/common.js",
  "./assets/fonts.css",
  "./assets/reader.css",
  "./assets/reader.js",
  "./assets/search.json",
  "./manifest.webmanifest",
  "./fonts/ibm-plex-mono-latin-400.woff2",
  "./fonts/ibm-plex-mono-latin-500.woff2",
  "./fonts/ibm-plex-mono-latin-600.woff2",
  "./fonts/ibm-plex-sans-thai-latin-400.woff2",
  "./fonts/ibm-plex-sans-thai-latin-500.woff2",
  "./fonts/ibm-plex-sans-thai-latin-600.woff2",
  "./fonts/ibm-plex-sans-thai-latin-700.woff2",
  "./fonts/ibm-plex-sans-thai-looped-latin-400.woff2",
  "./fonts/ibm-plex-sans-thai-looped-latin-500.woff2",
  "./fonts/ibm-plex-sans-thai-looped-latin-600.woff2",
  "./fonts/ibm-plex-sans-thai-looped-latin-700.woff2",
  "./fonts/ibm-plex-sans-thai-looped-thai-400.woff2",
  "./fonts/ibm-plex-sans-thai-looped-thai-500.woff2",
  "./fonts/ibm-plex-sans-thai-looped-thai-600.woff2",
  "./fonts/ibm-plex-sans-thai-looped-thai-700.woff2",
  "./fonts/ibm-plex-sans-thai-thai-400.woff2",
  "./fonts/ibm-plex-sans-thai-thai-500.woff2",
  "./fonts/ibm-plex-sans-thai-thai-600.woff2",
  "./fonts/ibm-plex-sans-thai-thai-700.woff2",
  "./icons/apple-touch-icon.png",
  "./icons/favicon-32.png",
  "./icons/icon-192.png",
  "./icons/icon-512.png"
];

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
