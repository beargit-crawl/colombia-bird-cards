// Offline-first service worker.
// The app shell is precached on install and always served from cache first (instant start with no
// signal). It refreshes in the background when online; new versions land on the next launch.
// Photos are cached on first view, or all at once from the Trip tab.
const VERSION = "v3";
const SHELL = "abc-shell-" + VERSION;
const IMGS = "abc-img-v1"; // keep across versions so downloaded photos survive updates
const SHELL_FILES = ["./", "index.html", "style.css", "app.js", "data.js", "manifest.webmanifest",
  "icon.svg", "icon-192.png", "icon-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(SHELL)
    .then(c => c.addAll(SHELL_FILES.map(u => new Request(u, { cache: "reload" }))))
    .then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== SHELL && k !== IMGS).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

function refresh(cache, req) {
  return fetch(req, { cache: "no-cache" }).then(r => {
    if (r && r.ok) cache.put(req, r.clone());
    return r;
  });
}

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  if (url.pathname.includes("/img/")) {
    e.respondWith(caches.open(IMGS).then(async c => {
      const hit = await c.match(req, { ignoreSearch: true });
      if (hit) return hit;
      try {
        const r = await fetch(req);
        if (r.ok) c.put(req, r.clone());
        return r;
      } catch {
        return new Response("", { status: 504 });
      }
    }));
    return;
  }

  // App shell & pages: cache first, update in background
  e.respondWith(caches.open(SHELL).then(async c => {
    const key = req.mode === "navigate" ? "index.html" : req;
    const hit = await c.match(key, { ignoreSearch: true });
    const net = refresh(c, req.mode === "navigate" ? new Request("index.html") : req).catch(() => null);
    if (hit) { e.waitUntil(net); return hit; }
    const r = await net;
    return r || new Response("Offline and not cached yet", { status: 503, headers: { "Content-Type": "text/plain" } });
  }));
});
