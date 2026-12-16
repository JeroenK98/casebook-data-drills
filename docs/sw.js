/* Offline support: site files are refreshed in the background; data, Python and libraries are cached once. */
const VERSION = "casebook-5adcb1c104";
const SHELL = ["./", "index.html", "css/style.css", "js/app.js", "js/worker.js", "py/casebook.py", "course.json",
  "data/catalog.json", "reference.json", "cases.json"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

const immutable = (url) =>
  url.hostname.endsWith("jsdelivr.net") || url.hostname.endsWith("cdnjs.cloudflare.com") ||
  url.hostname.endsWith("gstatic.com") || url.hostname.endsWith("googleapis.com") ||
  url.hostname.endsWith("pythonhosted.org") || url.hostname === "pypi.org" ||
  (url.origin === location.origin && url.pathname.includes("/data/") && !url.pathname.endsWith("catalog.json"));

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  if (immutable(url)) {
    e.respondWith(caches.open(VERSION).then(async (c) => {
      const hit = await c.match(e.request);
      if (hit) return hit;
      const res = await fetch(e.request);
      if (res.ok || res.type === "opaque") c.put(e.request, res.clone());
      return res;
    }));
    return;
  }
  if (url.origin !== location.origin) return;
  // stale-while-revalidate for the site itself
  e.respondWith(caches.open(VERSION).then(async (c) => {
    const hit = await c.match(e.request);
    const net = fetch(e.request).then((res) => { if (res.ok) c.put(e.request, res.clone()); return res; }).catch(() => hit);
    return hit || net;
  }));
});
