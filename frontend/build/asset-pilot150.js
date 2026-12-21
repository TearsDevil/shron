/* Private opt-in. Ordinary clients, audio, atlases and API never enter this handler. */
const edge = "https://shron149-cdn-production.up.railway.app";
const paths = new Set(__SHRON_PILOT_PATHS150__);
const cacheName = "shron-asset-pilot150-v1";
const capacity = 256 * 1024; // Eight specific images only, under 2 MiB in total.
const sessions = new Map(), pending = new Map();

self.addEventListener("install", e => e.waitUntil(self.skipWaiting()));
self.addEventListener("activate", e => e.waitUntil((async () => {
  try {
    const cache = await caches.open(cacheName);
    for (const key of await cache.keys()) {
      if (!paths.has(new URL(key.url).pathname)) await cache.delete(key);
    }
  } catch { /* WKWebView can deny persistent storage. */ }
  await self.clients.claim();
})()));

self.addEventListener("message", e => {
  if (e.data?.type !== "shron-pilot150" || !e.source?.id) return;
  for (const [id, session] of sessions) if (session.until <= Date.now()) sessions.delete(id);
  const mode = e.data.mode;
  if (mode === "cdn" || mode === "render") {
    sessions.set(e.source.id, {mode, until: Date.now() + 45000});
    e.ports[0]?.postMessage(true);
  }
  if (mode === "off") {
    sessions.delete(e.source.id);
    e.ports[0]?.postMessage(true);
  }
});

self.addEventListener("fetch", e => {
  const request = e.request, clientId = e.clientId, session = sessions.get(clientId);
  if (!session || session.until <= Date.now() || request.method !== "GET" || request.headers.has("Range")) return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || url.search || !paths.has(url.pathname)) return;
  e.respondWith(serve(request, session.mode, clientId, url));
});

const signalHeader = { "Content-Type": "image/webp", "Cache-Control": "public, max-age=31536000, immutable" };
const imageResponse = bytes => new Response(bytes, {headers: signalHeader});

async function serve(request, mode, clientId, url) {
  const start = performance.now();
  // One canonical key across modes and simultaneous image consumers.
  let operation = pending.get(url.href);
  const shared = !!operation;
  if (!operation) {
    operation = load(request, mode, url).finally(() => pending.delete(url.href));
    pending.set(url.href, operation);
  }
  try {
    const result = await operation;
    void self.clients.get(clientId).then(client => client?.postMessage({
      type: "shron-pilot150-sample", mode, source: result.source,
      name: url.pathname.split("/").pop(), reason: result.reason,
      ms: Math.round(performance.now() - start), size: result.bytes.byteLength, shared,
    })).catch(() => {});
    return imageResponse(result.bytes);
  } catch {
    return Response.error();
  }
}

async function load(request, mode, url) {
  const cache = await caches.open(cacheName).catch(() => null);
  const cached = await cache?.match(url.href).catch(() => null);
  if (cached) {
    try { return {bytes: await cached.arrayBuffer(), source: "cache"}; }
    catch { await cache.delete(url.href).catch(() => {}); }
  }
  let bytes, source = "Render", reason;
  if (mode === "cdn") {
    const controller = new AbortController();
    // Allow a normal mobile connection time to deliver headers, without racing a second origin.
    let timedOut = false;
    const abortSlow = () => {timedOut = true;controller.abort();};
    let deadline = setTimeout(abortSlow, 5000);
    try {
      const response = await fetch(edge + url.pathname, {
        mode: "cors", credentials: "omit", redirect: "error", referrerPolicy: "no-referrer", signal: controller.signal,
      });
      clearTimeout(deadline);
      deadline = setTimeout(abortSlow, 10000);
      bytes = await readImage(response, url, capacity);
      source = "Railway";
    } catch (error) {
      controller.abort();
      reason = timedOut ? "таймаут" :
        (error?.message === "edge asset" ? "неподходящий ответ CDN" : "CDN недоступен");
    } finally { clearTimeout(deadline); }
  }
  if (!bytes) bytes = await readImage(await fetch(request), url, capacity);
  if (cache) await cache.put(url.href, imageResponse(bytes)).catch(() => {});
  return {bytes, source, reason};
}

async function readImage(response, url, limit) {
  if (response.status !== 200 || response.headers.get("content-type")?.split(";")[0] !== "image/webp" ||
      !response.body || Number(response.headers.get("content-length")) > limit) {
    void response.body?.cancel().catch(() => {});
    throw new Error("edge asset");
  }
  const reader = response.body.getReader(), chunks = [];
  let size = 0;
  try {
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > limit) throw new Error("edge asset");
      chunks.push(value);
    }
  } catch (error) {
    void reader.cancel().catch(() => {});
    throw error;
  }
  const bytes = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  const prefix = [...hash.slice(0, 12)].map(n => n.toString(16).padStart(2, "0")).join("");
  if (url.pathname.split("/")[3] !== prefix) throw new Error("edge asset");
  return bytes;
}
