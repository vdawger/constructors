// Rocking Rigs offline & cache-fallback service worker (production only).
const PAGE_CACHE = "rr-pages-v1";
const ASSET_CACHE = "rr-assets-v1";
const MODEL_CACHE = "rr-models-v1";
const ACTIVE_CACHES = new Set([PAGE_CACHE, ASSET_CACHE, MODEL_CACHE]);
const MAX_MODEL_ENTRIES = 24;
const NETWORK_TIMEOUT_MS = 6000;

self.addEventListener("install", (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const names = await caches.keys();
      await Promise.all(names.filter((name) => !ACTIVE_CACHES.has(name)).map((name) => caches.delete(name)));
      await self.clients.claim();
    })(),
  );
});

async function notifyClients(message) {
  try {
    const clients = await self.clients.matchAll({ type: "window" });
    for (const client of clients) {
      client.postMessage(message);
    }
  } catch {
    // Ignore client messaging errors.
  }
}

async function fetchWithTimeout(request, timeoutMs) {
  const controller = new AbortController();
  const id = self.setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(request, { signal: controller.signal });
  } finally {
    self.clearTimeout(id);
  }
}

async function trimCache(cacheName, maxEntries) {
  try {
    const cache = await caches.open(cacheName);
    const keys = await cache.keys();
    if (keys.length <= maxEntries) return;
    const excess = keys.length - maxEntries;
    for (let i = 0; i < excess; i += 1) {
      await cache.delete(keys[i]);
    }
  } catch {
    // Ignore cache trimming errors.
  }
}

function offlineHtmlResponse() {
  const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Offline — Rocking Rigs</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; margin: 0; min-height: 100vh; display: grid; place-items: center; background: #f8f6f1; color: #23262b; padding: 24px; }
    main { max-width: 420px; background: #fff; border-radius: 16px; padding: 28px; box-shadow: 0 8px 30px rgba(0,0,0,0.08); text-align: center; }
    h1 { margin: 0 0 10px; font-size: 20px; }
    p { margin: 0 0 18px; color: #565d68; line-height: 1.5; font-size: 15px; }
    button { background: #f5b800; color: #1a1c20; border: 0; border-radius: 10px; padding: 10px 18px; font-weight: 700; font-size: 15px; cursor: pointer; }
  </style>
</head>
<body>
  <main>
    <h1>Can't connect to Rocking Rigs</h1>
    <p>We can't connect to the server right now and no saved copy of this page is available yet.</p>
    <button type="button" onclick="location.reload()">Try again</button>
  </main>
</body>
</html>`;
  return new Response(html, {
    status: 503,
    headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" },
  });
}

async function networkFirst(request, url, isNavigation) {
  // Strip query parameters (such as session_id or UTM params) from the cache key.
  const cacheKey = new Request(url.origin + url.pathname, { method: "GET" });
  const cache = await caches.open(PAGE_CACHE);

  try {
    const res = await fetchWithTimeout(request, NETWORK_TIMEOUT_MS);
    if (res.ok) {
      await cache.put(cacheKey, res.clone());
      void notifyClients({ type: "rr:network-ok", resource: url.pathname });
      return res;
    }
    if (res.status >= 500) {
      const cached = await cache.match(cacheKey);
      if (cached) {
        void notifyClients({
          type: "rr:cache-fallback",
          resource: url.pathname,
          status: res.status,
          kind: "http_5xx",
        });
        return cached;
      }
      void notifyClients({
        type: "rr:endpoint-error",
        resource: url.pathname,
        status: res.status,
        kind: "http_5xx",
      });
    }
    return res;
  } catch (err) {
    const kind = err && err.name === "AbortError" ? "timeout" : "network";
    const cached = await cache.match(cacheKey);
    if (cached) {
      void notifyClients({
        type: "rr:cache-fallback",
        resource: url.pathname,
        kind,
      });
      return cached;
    }
    void notifyClients({
      type: "rr:endpoint-error",
      resource: url.pathname,
      kind,
    });
    if (isNavigation) {
      return offlineHtmlResponse();
    }
    throw err;
  }
}

async function cacheFirst(request, cacheName, maxEntries) {
  const cache = await caches.open(cacheName);
  const cached = await cache.match(request);
  if (cached) return cached;
  const res = await fetch(request);
  if (res.ok) {
    await cache.put(request, res.clone());
    if (maxEntries) {
      void trimCache(cacheName, maxEntries);
    }
  }
  return res;
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  const p = url.pathname;
  // Never intercept API, telemetry, media videos, or post-checkout success pages.
  if (
    p.startsWith("/api/") ||
    p.startsWith("/m/") ||
    p.startsWith("/media/") ||
    p === "/store/success" ||
    p.startsWith("/store/success/")
  ) {
    return;
  }

  const isNavigation = request.mode === "navigate" || request.destination === "document";
  const isGuideJson = p.startsWith("/assembly/guides/") && p.endsWith(".json");
  if (isNavigation || isGuideJson) {
    event.respondWith(networkFirst(request, url, isNavigation));
    return;
  }

  if (p.startsWith("/assets/") || p.startsWith("/assembly/assets/")) {
    event.respondWith(cacheFirst(request, ASSET_CACHE, 0));
    return;
  }

  if ((p.startsWith("/models/") || p.startsWith("/assembly/guides/")) && p.endsWith(".glb")) {
    event.respondWith(cacheFirst(request, MODEL_CACHE, MAX_MODEL_ENTRIES));
  }
});
