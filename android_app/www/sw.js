const CACHE_NAME = "stellar-frontier-v1";
const ASSETS = ["./", "./index.html", "./style.css", "./i18n.js", "./updater.js", "./galaxy_engine.js", "./app.js"];
self.addEventListener("install", (e) => { e.waitUntil(caches.open(CACHE_NAME).then((c) => c.addAll(ASSETS))); self.skipWaiting(); });
self.addEventListener("activate", (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))))); self.clients.claim(); });
self.addEventListener("fetch", (e) => { e.respondWith(caches.match(e.request).then((c) => fetch(e.request).then((r) => { if (r && r.status === 200) { const cl = r.clone(); caches.open(CACHE_NAME).then((ca) => ca.put(e.request, cl)); } return r; }).catch(() => c) || c)); });
