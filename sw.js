// Digital Stimulus Kit service worker: the app works offline in clients' homes.
const VERSION = 'vbk-v16';
const BANK_CACHE = 'vbk-bank-v1'; // picture-bank photos never change name, so they keep their own long-lived cache
const CORE = ['./', './index.html', './cards.html', './cards-config.js', './sync-config.js', './manifest.webmanifest', './icon-180.png', './icon-192.png', './icon-512.png', './bank/bank.json', './vendor/pdfjs/pdf.min.js', './vendor/pdfjs/pdf.worker.min.js'];
const FONT_CSS = 'https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&display=swap';
// Emoji: Apple devices use the built-in set; other devices cache Noto subsets as they are used.

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});

// After activation, pull the fonts (including every emoji subset) into the cache in the background,
// so pictures look the same offline as online.
async function warmFonts() {
  try {
    const c = await caches.open(VERSION + '-fonts');
    const res = await fetch(FONT_CSS);
    if (!res.ok) return;
    await c.put(FONT_CSS, res.clone());
    const css = await res.text();
    const urls = [...new Set([...css.matchAll(/url\((https:[^)]+)\)/g)].map(m => m[1]))];
    for (const u of urls) {
      if (await c.match(u)) continue;
      try { const r = await fetch(u, { mode: 'cors' }); if (r.ok) await c.put(u, r); } catch (_) {}
    }
  } catch (_) {}
}

self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter(k => !k.startsWith(VERSION) && k !== BANK_CACHE).map(k => caches.delete(k)));
    await self.clients.claim();
    warmFonts();
  })());
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // Fonts: cache first, fill on miss.
  if (url.host === 'fonts.googleapis.com' || url.host === 'fonts.gstatic.com') {
    e.respondWith((async () => {
      const c = await caches.open(VERSION + '-fonts');
      const hit = await c.match(req, { ignoreVary: true }) || await c.match(req.url, { ignoreVary: true });
      if (hit) return hit;
      try { const r = await fetch(req); if (r.ok || r.type === 'opaque') c.put(req, r.clone()); return r; }
      catch (_) { return new Response('', { status: 504 }); }
    })());
    return;
  }
  if (url.origin !== location.origin) return;
  // Picture-bank photos: cache first (they are immutable), fill the cache as they are viewed.
  if (/\/bank\/[^/]+\/[^/]+\.jpg$/.test(url.pathname)) {
    e.respondWith((async () => {
      const c = await caches.open(BANK_CACHE);
      const hit = await c.match(req, { ignoreSearch: true });
      if (hit) return hit;
      try { const r = await fetch(req); if (r.ok) c.put(req, r.clone()); return r; }
      catch (_) { return new Response('', { status: 504 }); }
    })());
    return;
  }
  // App files: network first so updates arrive, cache when offline.
  e.respondWith((async () => {
    const c = await caches.open(VERSION);
    try {
      const r = await fetch(req, { cache: 'no-store' });
      if (r.ok) c.put(req, r.clone());
      return r;
    } catch (_) {
      return (await c.match(req, { ignoreSearch: true })) || (req.mode === 'navigate' ? await c.match('./index.html') : new Response('', { status: 504 }));
    }
  })());
});
