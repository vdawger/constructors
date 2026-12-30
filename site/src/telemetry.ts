import { initConnectivity, onConnectivityEvent, sanitizeResource } from "./connectivity.ts";

// First-party, cookie-free usage beacon for rockingrigs.com and /assembly/.
// Sends small batched events to /m/e (same origin). No cookies, no fingerprinting.
// Honours Do Not Track / Global Privacy Control and skips bots and local dev.

type Props = Record<string, unknown>;
type Ev = {
  sid: string;
  seq: number;
  e: string;
  path: string;
  ref?: string;
  us?: string;
  um?: string;
  uc?: string;
  uo?: string;
  ut?: string;
  vw?: number;
  ms?: number;
  p?: Props;
};

const ENDPOINT = "/m/e";
const SID_KEY = "rr-sid";
const SEQ_KEY = "rr-seq";
const UTM_KEY = "rr-utm";
const REF_KEY = "rr-checkout-ref";
const QUEUE_KEY = "rr-telemetry-queue-v1";
const MAX_QUEUE_EVENTS = 200;
const MAX_QUEUE_AGE_MS = 7 * 24 * 60 * 60 * 1000;
const MAX_BATCH_EVENTS = 20;
const MAX_BATCH_BYTES = 48_000;
const FLUSH_TIMEOUT_MS = 10_000;
const ACTIVE_WINDOW = 5000;

type StoredEv = { ev: Ev; ts: number };

const nav = navigator as Navigator & { globalPrivacyControl?: boolean; webdriver?: boolean };
const host = location.hostname;
const optedOut =
  nav.doNotTrack === "1" ||
  (window as Window & { doNotTrack?: string }).doNotTrack === "1" ||
  nav.globalPrivacyControl === true ||
  nav.webdriver === true ||
  host === "localhost" ||
  host === "127.0.0.1" ||
  host === "[::1]" ||
  location.protocol === "file:";

function ssGet(key: string): string | null {
  try {
    return sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

function ssSet(key: string, value: string): void {
  try {
    sessionStorage.setItem(key, value);
  } catch {
    /* storage unavailable */
  }
}

function rid(): string {
  const a = new Uint8Array(12);
  crypto.getRandomValues(a);
  return Array.from(a, (b) => b.toString(36).padStart(2, "0"))
    .join("")
    .slice(0, 20);
}

let sid = "";
let seq = 0;
let queue: StoredEv[] = [];
let timer = 0;
let retryTimer = 0;
let retryAttempts = 0;
let flushing = false;
const started = performance.now();

function lsGet(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function lsSet(key: string, value: string): void {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    /* storage unavailable */
  }
}

function clearPersistedQueue(): void {
  try {
    window.localStorage.removeItem(QUEUE_KEY);
  } catch {
    /* storage unavailable */
  }
}

function pruneQueue(items: StoredEv[]): StoredEv[] {
  const cutoff = Date.now() - MAX_QUEUE_AGE_MS;
  const valid = items.filter(
    (item) =>
      item &&
      typeof item === "object" &&
      typeof item.ts === "number" &&
      item.ts >= cutoff &&
      item.ev &&
      typeof item.ev.sid === "string" &&
      typeof item.ev.seq === "number" &&
      typeof item.ev.e === "string",
  );
  return valid.length > MAX_QUEUE_EVENTS ? valid.slice(valid.length - MAX_QUEUE_EVENTS) : valid;
}

function loadPersistedQueue(): StoredEv[] {
  const raw = lsGet(QUEUE_KEY);
  if (!raw) return [];
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return pruneQueue(parsed as StoredEv[]);
  } catch {
    return [];
  }
}

function savePersistedQueue(): void {
  queue = pruneQueue(queue);
  if (!queue.length) {
    clearPersistedQueue();
    return;
  }
  lsSet(QUEUE_KEY, JSON.stringify(queue));
}

function pagePath(): string {
  let search = location.search;
  if (search.includes("session_id=")) {
    const q = new URLSearchParams(search);
    q.delete("session_id");
    const s = q.toString();
    search = s ? `?${s}` : "";
  }
  const hash = location.pathname.startsWith("/assembly") ? location.hash : "";
  return (location.pathname + search + hash).slice(0, 300);
}

function nextSeq(): number {
  seq += 1;
  ssSet(SEQ_KEY, String(seq));
  return seq;
}

function enqueue(ev: Ev): void {
  queue.push({ ev, ts: Date.now() });
  savePersistedQueue();
}

function track(e: string, p?: Props, ms?: number, path?: string): void {
  if (optedOut || !sid) return;
  const ev: Ev = { sid, seq: nextSeq(), e, path: path ?? pagePath() };
  if (p && Object.keys(p).length) ev.p = p;
  if (ms !== undefined) ev.ms = Math.round(ms);
  enqueue(ev);
  if (queue.length >= MAX_BATCH_EVENTS) void flush(false);
  else if (!timer) timer = window.setTimeout(() => void flush(false), 4000);
}

function selectBatch(): { items: StoredEv[]; body: string } | null {
  if (!queue.length) return null;
  const items: StoredEv[] = [];
  for (const entry of queue) {
    if (items.length >= MAX_BATCH_EVENTS) break;
    const candidate = [...items, entry];
    const body = JSON.stringify({ events: candidate.map((c) => c.ev) });
    if (items.length > 0 && body.length > MAX_BATCH_BYTES) break;
    items.push(entry);
  }
  return { items, body: JSON.stringify({ events: items.map((c) => c.ev) }) };
}

function removeBatch(sent: readonly StoredEv[]): void {
  const keys = new Set(sent.map((item) => `${item.ev.sid}:${item.ev.seq}`));
  queue = queue.filter((item) => !keys.has(`${item.ev.sid}:${item.ev.seq}`));
  savePersistedQueue();
}

function scheduleRetry(): void {
  if (retryTimer || !queue.length) return;
  retryAttempts += 1;
  const baseMs = Math.min(300_000, 5_000 * 2 ** Math.min(retryAttempts - 1, 6));
  const jitter = 0.8 + Math.random() * 0.4;
  retryTimer = window.setTimeout(
    () => {
      retryTimer = 0;
      void flush(false);
    },
    Math.round(baseMs * jitter),
  );
}

async function flush(final: boolean): Promise<void> {
  if (timer) {
    clearTimeout(timer);
    timer = 0;
  }
  if (!queue.length) return;

  const selected = selectBatch();
  if (!selected) return;

  if (final) {
    // Best-effort exit beacon; keep events persisted until confirmed by a later fetch (server dedupes by sid+seq).
    if (nav.sendBeacon) {
      try {
        nav.sendBeacon(ENDPOINT, new Blob([selected.body], { type: "text/plain" }));
      } catch {
        /* ignore */
      }
    }
    return;
  }

  if (flushing || navigator.onLine === false) return;
  flushing = true;

  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), FLUSH_TIMEOUT_MS);
  try {
    const res = await fetch(ENDPOINT, {
      method: "POST",
      body: selected.body,
      keepalive: true,
      headers: { "Content-Type": "text/plain" },
      signal: controller.signal,
    });
    if (res.ok) {
      removeBatch(selected.items);
      retryAttempts = 0;
      if (queue.length > 0) {
        timer = window.setTimeout(() => void flush(false), 150);
      }
    } else if (res.status >= 400 && res.status < 500 && res.status !== 408 && res.status !== 429) {
      // Permanent client error: drop this batch so it cannot wedge the queue.
      removeBatch(selected.items);
      retryAttempts = 0;
    } else {
      scheduleRetry();
    }
  } catch {
    scheduleRetry();
  } finally {
    clearTimeout(timeoutId);
    flushing = false;
  }
}

function closest(target: EventTarget | null, sel: string): Element | null {
  return target instanceof Element ? target.closest(sel) : null;
}

// ---------- attribution ----------
function attribution(): Partial<Ev> {
  const out: Partial<Ev> = {};
  const q = new URLSearchParams(location.search);
  const keys = [
    ["utm_source", "us"],
    ["utm_medium", "um"],
    ["utm_campaign", "uc"],
    ["utm_content", "uo"],
    ["utm_term", "ut"],
  ] as const;
  const found: Record<string, string> = {};
  for (const [k, short] of keys) {
    const v = q.get(k);
    if (v) found[short] = v.slice(0, 100);
  }
  let stored = found;
  if (Object.keys(found).length) ssSet(UTM_KEY, JSON.stringify(found));
  else {
    try {
      stored = JSON.parse(ssGet(UTM_KEY) ?? "{}") as Record<string, string>;
    } catch {
      stored = {};
    }
  }
  Object.assign(out, stored);
  const ref = document.referrer;
  if (ref && !ref.startsWith(location.origin)) out.ref = ref.slice(0, 300);
  return out;
}

// ---------- cart helpers ----------
function cartSummary(): Props {
  let cart: Record<string, number> = {};
  try {
    const raw = localStorage.getItem("rockingrigs-cart-v2") ?? localStorage.getItem("rigmote-cart-v1");
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (typeof parsed === "object" && parsed !== null) cart = parsed as Record<string, number>;
  } catch {
    cart = {};
  }
  let count = 0;
  for (const v of Object.values(cart)) if (typeof v === "number" && v > 0) count += v;
  const total = document.querySelector("[data-cart-total]")?.textContent?.trim().slice(0, 20);
  return total ? { cart, count, total } : { cart, count };
}

// ---------- sections + scroll depth ----------
function watchSections(): void {
  const ids = ["hero", "modular", "make", "remote", "capabilities", "build", "kits", "market"];
  const els = ids.map((id) => document.getElementById(id)).filter((el): el is HTMLElement => el !== null);
  if (els.length && "IntersectionObserver" in window) {
    const seen = new Set<string>();
    const io = new IntersectionObserver(
      (entries) => {
        for (const en of entries) {
          if (!en.isIntersecting) continue;
          const el = en.target as HTMLElement;
          if (seen.has(el.id)) continue;
          const tall = el.offsetHeight > innerHeight;
          if (!tall && en.intersectionRatio < 0.5) continue;
          if (tall && en.intersectionRect.height < innerHeight * 0.5) continue;
          seen.add(el.id);
          track("section_view", { section: el.id }, performance.now() - started);
          io.unobserve(el);
        }
      },
      { threshold: [0, 0.1, 0.25, 0.5, 0.75, 1] },
    );
    for (const el of els) io.observe(el);
    // The hero is on screen at load; record it directly in case the observer's first callback is delayed.
    const hero = document.getElementById("hero");
    if (hero && hero.getBoundingClientRect().top < innerHeight) {
      io.unobserve(hero);
      seen.add("hero");
      track("section_view", { section: "hero" }, performance.now() - started);
    }
  }

  const hit = new Set<number>();
  let ticking = false;
  const check = (): void => {
    ticking = false;
    const doc = document.documentElement;
    const max = doc.scrollHeight - innerHeight;
    const depth = max <= 0 ? 100 : Math.min(100, ((scrollY + innerHeight) / doc.scrollHeight) * 100);
    for (const m of [25, 50, 75, 100]) {
      if (depth + 0.5 >= m && !hit.has(m)) {
        hit.add(m);
        track("scroll_depth", { depth: m });
      }
    }
  };
  addEventListener(
    "scroll",
    () => {
      if (!ticking) {
        ticking = true;
        requestAnimationFrame(check);
      }
    },
    { passive: true },
  );
  window.setTimeout(check, 1500);
}

// ---------- 3D demo engagement ----------
type Demo = {
  name: string;
  active: number;
  visible: number;
  lastInput: number;
  counts: Record<string, number>;
  reported: string;
};

const demos = new Map<string, Demo>();
let lastTick = performance.now();

function demoFor(el: Element | null): Demo | null {
  if (!el) return null;
  let name = "";
  if (location.pathname.startsWith("/assembly")) name = "assembly_viewer";
  else if (el.closest("[data-room-stage]")) name = "build_room";
  else if (el.closest("[data-hero]")) name = "home_hero";
  else {
    const view = el.closest<HTMLElement>("[data-view]");
    if (view) name = `home_${view.dataset["view"] ?? "view"}`;
  }
  if (!name) return null;
  let d = demos.get(name);
  if (!d) {
    d = { name, active: 0, visible: 0, lastInput: 0, counts: {}, reported: "" };
    demos.set(name, d);
  }
  return d;
}

function bump(d: Demo | null, key: string): void {
  if (!d) return;
  d.counts[key] = (d.counts[key] ?? 0) + 1;
  d.lastInput = performance.now();
}

function tickDemos(): void {
  const now = performance.now();
  const dt = Math.min(2000, now - lastTick);
  lastTick = now;
  if (document.visibilityState !== "visible") return;
  for (const d of demos.values()) {
    d.visible += dt;
    if (d.lastInput && now - d.lastInput <= ACTIVE_WINDOW) d.active += dt;
  }
}

function reportDemos(): void {
  tickDemos();
  for (const d of demos.values()) {
    if (d.active === 0 && Object.keys(d.counts).length === 0) continue;
    const snap = JSON.stringify([Math.round(d.active / 1000), d.counts]);
    if (snap === d.reported) continue;
    d.reported = snap;
    track(
      "demo_engage",
      { demo: d.name, active_ms: Math.round(d.active), visible_ms: Math.round(d.visible), ...d.counts },
      d.active,
    );
  }
}

function watchDemos(): void {
  let down: { x: number; y: number; d: Demo | null; moved: boolean } | null = null;
  const opts = { capture: true, passive: true } as const;
  document.addEventListener(
    "pointerdown",
    (ev) => {
      const c = closest(ev.target, "canvas");
      down = c ? { x: ev.clientX, y: ev.clientY, d: demoFor(c), moved: false } : null;
      if (down?.d) down.d.lastInput = performance.now();
    },
    opts,
  );
  document.addEventListener(
    "pointermove",
    (ev) => {
      if (!down || down.moved || !down.d) return;
      if (Math.hypot(ev.clientX - down.x, ev.clientY - down.y) > 5) {
        down.moved = true;
        bump(down.d, "orbit");
      }
    },
    opts,
  );
  document.addEventListener(
    "pointerup",
    (ev) => {
      if (down?.d && !down.moved && Math.hypot(ev.clientX - down.x, ev.clientY - down.y) <= 5)
        bump(down.d, "tap");
      down = null;
    },
    opts,
  );
  document.addEventListener(
    "wheel",
    (ev) => {
      const c = closest(ev.target, "canvas");
      if (c) bump(demoFor(c), "zoom");
    },
    opts,
  );
  document.addEventListener(
    "input",
    (ev) => {
      const t = ev.target;
      if (!(t instanceof Element)) return;
      if (t.matches("[data-explode]"))
        bump(demoFor(document.querySelector("[data-view='make'] canvas")), "explode");
      else if (t.matches("[data-build-scrub]"))
        bump(demoFor(document.querySelector("[data-view='build'] canvas")), "scrub");
      else if (t.matches(".scrub")) bump(demoFor(document.querySelector("canvas")), "scrub");
    },
    opts,
  );
  window.setInterval(tickDemos, 1000);
  window.setInterval(reportDemos, 15000);
}

// ---------- clicks ----------
function watchClicks(): void {
  document.addEventListener(
    "click",
    (ev) => {
      const t = ev.target;
      if (!(t instanceof Element)) return;

      const pre = closest(t, "[data-preorder-item]") as HTMLElement | null;
      if (pre) track("cart_action", { action: "preorder_kit", item: pre.dataset["preorderItem"] });

      const preset = closest(t, "[data-preset]") as HTMLElement | null;
      if (preset) {
        track("cart_action", { action: "preset", preset: preset.dataset["preset"] });
        bump(demoFor(document.querySelector("[data-room-stage] canvas")), "preset");
      }

      const machine = closest(t, "[data-machine]") as HTMLElement | null;
      if (machine)
        track("cart_action", {
          action: "equipment_toggle",
          machine: machine.dataset["machine"],
          on: !machine.classList.contains("is-on"),
        });

      const stepBtn = closest(t, ".byo-step-btn, .byo-add-missing");
      if (stepBtn instanceof HTMLButtonElement) {
        const label = stepBtn.getAttribute("aria-label") ?? stepBtn.textContent ?? "";
        const action = stepBtn.classList.contains("byo-add-missing") || /^Add/.test(label) ? "add" : "remove";
        window.setTimeout(
          () => track("cart_action", { action, label: label.trim().slice(0, 60), ...cartSummary() }),
          0,
        );
      }

      const tab = closest(t, "[data-cat-tab]") as HTMLElement | null;
      if (tab) track("marketplace_tab", { category: tab.dataset["catTab"] });

      if (closest(t, "[data-build-play]"))
        bump(demoFor(document.querySelector("[data-view='build'] canvas")), "play");
      if (closest(t, "[data-reset-view]"))
        bump(demoFor(document.querySelector("[data-room-stage] canvas")), "reset");
      if (closest(t, "[data-kind]"))
        bump(demoFor(document.querySelector("[data-view='make'] canvas")), "select");
      const radio = closest(
        t,
        "input[type='radio'][name='addon'], input[type='radio'][name='drive'], input[type='radio'][name='channel']",
      );
      if (radio) bump(demoFor(radio.closest("section")?.querySelector("canvas") ?? null), "preset");

      const co = closest(t, "[data-checkout-btn]");
      if (co instanceof HTMLButtonElement && !co.disabled) {
        const ref = rid();
        ssSet(REF_KEY, ref);
        track("checkout_click", { checkout_ref: ref, ...cartSummary() });
        flush(true);
      }

      const a = closest(t, "a[href]");
      if (a instanceof HTMLAnchorElement) {
        const href = a.getAttribute("href") ?? "";
        let kind = "";
        if (href.startsWith("mailto:")) kind = "mailto";
        else if (/\.(zip|step|stp|stl|pdf|dxf)(\?|$)/i.test(a.pathname) || a.hasAttribute("download"))
          kind = "download";
        else if (a.host && a.host !== location.host)
          kind = a.host.includes("github.com") ? "github" : "external";
        else if (a.pathname.startsWith("/assembly")) kind = "assembly";
        if (kind)
          track("outbound_click", {
            kind,
            href: (kind === "mailto"
              ? href
              : a.pathname + (a.host !== location.host ? ` (${a.host})` : "")
            ).slice(0, 200),
          });
      }
    },
    { capture: true, passive: true },
  );
}

// ---------- checkout_ref hand-off to /api/checkout ----------
// store-api echoes checkout_ref into the Stripe session metadata and the cancel URL (?ref=).
function hookCheckoutFetch(): void {
  const orig = window.fetch;
  if (typeof orig !== "function") return;
  window.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    try {
      const url = typeof input === "string" ? input : input instanceof URL ? input.pathname : input.url;
      const method = (init?.method ?? (input instanceof Request ? input.method : "GET")).toUpperCase();
      if (method === "POST" && /\/api\/checkout(\?|$)/.test(url) && typeof init?.body === "string") {
        const ref = ssGet(REF_KEY);
        const body: unknown = JSON.parse(init.body);
        if (ref && typeof body === "object" && body !== null && !Array.isArray(body)) {
          (body as Record<string, unknown>)["checkout_ref"] = ref;
          init = { ...init, body: JSON.stringify(body) };
        }
      }
    } catch {
      /* leave the request unchanged */
    }
    return orig.call(window, input, init);
  };
}

// ---------- checkout result pages + errors ----------
function watchCheckoutResult(): void {
  const p = location.pathname;
  const ref = new URLSearchParams(location.search).get("ref") ?? ssGet(REF_KEY) ?? undefined;
  if (p.startsWith("/store/cancel")) track("checkout_cancel", ref ? { checkout_ref: ref } : undefined);
  else if (p.startsWith("/store/success")) {
    track("checkout_success", ref ? { checkout_ref: ref } : undefined);
    try {
      sessionStorage.removeItem(REF_KEY);
    } catch {
      /* ignore */
    }
  }
}

function watchErrors(): void {
  addEventListener("error", (ev) => {
    if (ev instanceof ErrorEvent)
      track("client_error", {
        kind: "js",
        message: String(ev.message).slice(0, 200),
        src: (ev.filename || "").slice(-80),
      });
  });
  addEventListener("unhandledrejection", (ev) => {
    const r: unknown = ev.reason;
    track("client_error", {
      kind: "promise",
      message: (r instanceof Error ? r.message : String(r)).slice(0, 200),
    });
  });
  document.addEventListener("webglcontextlost", () => track("client_error", { kind: "webgl_context_lost" }), {
    capture: true,
  });
  const seen = new Set<string>();
  const scan = (): void => {
    if (document.querySelector(".webgl-unavailable") && !seen.has("webgl")) {
      seen.add("webgl");
      track("client_error", { kind: "webgl_unavailable" });
    }
    const err = document.body?.dataset["error"];
    if (err && !seen.has(`asm:${err}`)) {
      seen.add(`asm:${err}`);
      track("client_error", { kind: "assembly", message: err.slice(0, 200) });
    }
    const ce = document.querySelector<HTMLElement>("[data-checkout-error]");
    if (ce && !ce.hidden && ce.textContent?.trim()) {
      const msg = ce.textContent.trim().slice(0, 200);
      if (!seen.has(`co:${msg}`)) {
        seen.add(`co:${msg}`);
        const ref = ssGet(REF_KEY) ?? undefined;
        track("checkout_error", ref ? { message: msg, checkout_ref: ref } : { message: msg });
      }
    } else if (ce?.hidden) {
      for (const k of [...seen]) if (k.startsWith("co:")) seen.delete(k);
    }
  };
  new MutationObserver(scan).observe(document.documentElement, {
    subtree: true,
    childList: true,
    attributes: true,
    attributeFilter: ["class", "hidden", "data-error"],
  });
  scan();
}

// ---------- assembly guides ----------
function watchGuides(): void {
  if (!location.pathname.startsWith("/assembly")) return;
  type Cur = {
    guide: string;
    step: string;
    path: string;
    visible: number;
    active: number;
    lastInput: number;
  };
  let cur: Cur | null = null;
  const furthest = new Map<string, number>();
  let last = performance.now();
  let readySent = false;

  const tick = (): void => {
    const now = performance.now();
    const dt = Math.min(2000, now - last);
    last = now;
    if (!cur || document.visibilityState !== "visible") return;
    cur.visible += dt;
    if (now - cur.lastInput <= ACTIVE_WINDOW) cur.active += dt;
  };

  const finish = (): void => {
    if (!cur) return;
    tick();
    const n = Number(cur.step);
    const p: Props = {
      guide: cur.guide,
      step: cur.step === "x" ? "exploded" : n,
      furthest: furthest.get(cur.guide) ?? 0,
      visible_ms: Math.round(cur.visible),
      active_ms: Math.round(cur.active),
    };
    const total = document.querySelector(".guide[data-guide] .ticks")?.querySelectorAll("a").length;
    if (total) p["total"] = total;
    if (!readySent) {
      p["ready_ms"] = Math.round(performance.now() - started);
      readySent = true;
    }
    track("guide_step", p, cur.active, cur.path);
    cur = null;
  };

  const sync = (): void => {
    const g = document.querySelector<HTMLElement>(".guide[data-guide]");
    const guide = g?.dataset["guide"] ?? "";
    const step = g?.dataset["step"] ?? "";
    if (cur && cur.guide === guide && cur.step === step) return;
    finish();
    if (g && guide) {
      const n = Number(step);
      if (Number.isFinite(n)) furthest.set(guide, Math.max(furthest.get(guide) ?? 0, n));
      cur = { guide, step, path: pagePath(), visible: 0, active: 0, lastInput: performance.now() };
    }
  };

  new MutationObserver(sync).observe(document.documentElement, {
    subtree: true,
    childList: true,
    attributes: true,
    attributeFilter: ["data-guide", "data-step"],
  });
  const mark = (): void => {
    if (cur) cur.lastInput = performance.now();
  };
  for (const type of ["pointerdown", "keydown", "wheel", "input"])
    document.addEventListener(type, mark, { capture: true, passive: true });
  window.setInterval(tick, 1000);
  addEventListener("hashchange", () => window.setTimeout(sync, 0));
  sync();
  addEventListener("pagehide", finish);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden" && cur) {
      const c: Cur = cur;
      finish();
      cur = { ...c, path: pagePath(), visible: 0, active: 0 };
    }
  });
}

// ---------- connectivity + outage telemetry ----------
function watchConnectivity(): void {
  const recent = new Map<string, number>();
  onConnectivityEvent((ev) => {
    const resource = ev.resource ? sanitizeResource(ev.resource) : undefined;
    const dedupeKey = `${ev.type}|${resource ?? ""}|${ev.kind ?? ""}|${ev.status ?? ""}`;
    const now = Date.now();
    const windowMs =
      ev.type === "network_offline" || ev.type === "network_online" || ev.type === "endpoint_recovered"
        ? 5_000
        : 30_000;
    const prev = recent.get(dedupeKey) ?? 0;
    if (now - prev >= windowMs) {
      recent.set(dedupeKey, now);
      const props: Props = { occurred_at: ev.occurredAt };
      if (resource) props["resource"] = resource;
      if (ev.kind) props["kind"] = ev.kind;
      if (ev.status !== undefined) props["status"] = ev.status;
      if (ev.fallback !== undefined) props["fallback"] = ev.fallback;
      track(ev.type, props);
    }
    if (ev.type === "network_online") {
      retryAttempts = 0;
      if (retryTimer) {
        clearTimeout(retryTimer);
        retryTimer = 0;
      }
      void flush(false);
    }
  });
}

// ---------- boot ----------
function initTelemetry(): void {
  // Always initialize offline notice & service worker before opt-out check.
  initConnectivity();

  if (optedOut) {
    clearPersistedQueue();
    return;
  }
  sid = ssGet(SID_KEY) ?? "";
  if (!sid) {
    sid = rid();
    ssSet(SID_KEY, sid);
  }
  seq = Number(ssGet(SEQ_KEY) ?? "0") || 0;

  queue = loadPersistedQueue();
  const pv: Ev = { sid, seq: nextSeq(), e: "page_view", path: pagePath(), vw: innerWidth, ...attribution() };
  enqueue(pv);
  if (queue.length > 0) {
    timer = window.setTimeout(() => void flush(false), 1500);
  }

  watchConnectivity();
  watchSections();
  watchDemos();
  watchClicks();
  hookCheckoutFetch();
  watchCheckoutResult();
  watchErrors();
  watchGuides();

  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") {
      reportDemos();
      void flush(true);
    } else {
      lastTick = performance.now();
      if (queue.length > 0) void flush(false);
    }
  });
  addEventListener("pagehide", () => {
    reportDemos();
    void flush(true);
  });
}

initTelemetry();
