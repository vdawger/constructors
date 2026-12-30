// Shared offline / cached-data notice and service-worker registration.
// Initialized before telemetry opt-out so every visitor gets offline resilience and clear status notices.

export type ConnectivityEventType =
  | "network_offline"
  | "network_online"
  | "endpoint_error"
  | "cache_fallback"
  | "endpoint_recovered";

export type ConnectivityEvent = {
  readonly type: ConnectivityEventType;
  readonly resource?: string;
  readonly kind?: string;
  readonly status?: number;
  readonly fallback?: boolean;
  readonly occurredAt: string;
};

type Listener = (ev: ConnectivityEvent) => void;
type BannerMode = "hidden" | "offline" | "cached";

const listeners = new Set<Listener>();
const degradedResources = new Set<string>();

let initialized = false;
let bannerEl: HTMLElement | null = null;
let bannerTextEl: HTMLElement | null = null;
let bannerMode: BannerMode = "hidden";
let dismissedMode: BannerMode | null = null;

export function sanitizeResource(raw: string): string {
  try {
    const u = new URL(raw, location.origin);
    return u.pathname.slice(0, 200);
  } catch {
    return raw.split(/[?#]/)[0]?.slice(0, 200) ?? "/";
  }
}

function emit(ev: ConnectivityEvent): void {
  for (const fn of listeners) {
    try {
      fn(ev);
    } catch {
      /* ignore listener errors */
    }
  }
}

export function onConnectivityEvent(fn: Listener): () => void {
  listeners.add(fn);
  return () => {
    listeners.delete(fn);
  };
}

function ensureBanner(): void {
  if (bannerEl || typeof document === "undefined") return;

  if (!document.getElementById("rr-connectivity-style")) {
    const style = document.createElement("style");
    style.id = "rr-connectivity-style";
    style.textContent = `
.rr-conn-banner {
  position: fixed;
  left: 50%;
  bottom: 16px;
  transform: translateX(-50%);
  z-index: 9999;
  display: flex;
  align-items: center;
  gap: 10px;
  max-width: min(560px, calc(100vw - 24px));
  padding: 10px 14px;
  border-radius: 12px;
  background: #23262b;
  color: #f8f6f1;
  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.24);
  font: 500 13.5px/1.4 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
.rr-conn-banner[hidden] {
  display: none;
}
.rr-conn-dot {
  flex: 0 0 auto;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #f5b800;
}
.rr-conn-text {
  flex: 1 1 auto;
}
.rr-conn-btn {
  flex: 0 0 auto;
  border: 0;
  border-radius: 8px;
  padding: 5px 10px;
  background: rgba(255, 255, 255, 0.14);
  color: #fff;
  font: 600 12.5px/1.2 inherit;
  cursor: pointer;
}
.rr-conn-btn:hover {
  background: rgba(255, 255, 255, 0.24);
}
`;
    (document.head ?? document.documentElement).append(style);
  }

  const el = document.createElement("div");
  el.className = "rr-conn-banner";
  el.setAttribute("role", "status");
  el.setAttribute("aria-live", "polite");
  el.hidden = true;

  const dot = document.createElement("span");
  dot.className = "rr-conn-dot";
  dot.setAttribute("aria-hidden", "true");

  const text = document.createElement("span");
  text.className = "rr-conn-text";

  const retryBtn = document.createElement("button");
  retryBtn.type = "button";
  retryBtn.className = "rr-conn-btn";
  retryBtn.textContent = "Retry";
  retryBtn.addEventListener("click", () => {
    window.location.reload();
  });

  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "rr-conn-btn";
  closeBtn.setAttribute("aria-label", "Dismiss connection notice");
  closeBtn.textContent = "Dismiss";
  closeBtn.addEventListener("click", () => {
    dismissedMode = bannerMode;
    el.hidden = true;
  });

  el.append(dot, text, retryBtn, closeBtn);
  const attach = (): void => {
    if (document.body && !el.isConnected) {
      document.body.append(el);
    }
  };
  if (document.body) attach();
  else document.addEventListener("DOMContentLoaded", attach, { once: true });

  bannerEl = el;
  bannerTextEl = text;
}

function setBanner(mode: BannerMode): void {
  bannerMode = mode;
  if (mode === "hidden") {
    dismissedMode = null;
    if (bannerEl) bannerEl.hidden = true;
    return;
  }
  if (dismissedMode === mode) return;
  ensureBanner();
  if (!bannerEl || !bannerTextEl) return;
  bannerTextEl.textContent =
    mode === "cached"
      ? "You're viewing a saved copy. We can't connect to the server right now."
      : "You're offline. We can't connect to the server right now.";
  bannerEl.hidden = false;
}

export function reportEndpointError(resource: string, kind: string, status?: number, fallback = false): void {
  const clean = sanitizeResource(resource);
  // Keep analytics-only failures silent to visitors and avoid recursive loops.
  if (clean.startsWith("/m/")) return;
  degradedResources.add(clean);
  emit({
    type: "endpoint_error",
    resource: clean,
    kind,
    ...(status !== undefined ? { status } : {}),
    fallback,
    occurredAt: new Date().toISOString(),
  });
}

export function reportCacheFallback(resource: string, kind: string, status?: number): void {
  const clean = sanitizeResource(resource);
  if (clean.startsWith("/m/")) return;
  degradedResources.add(clean);
  setBanner("cached");
  emit({
    type: "cache_fallback",
    resource: clean,
    kind,
    ...(status !== undefined ? { status } : {}),
    fallback: true,
    occurredAt: new Date().toISOString(),
  });
}

export function reportEndpointRecovered(resource: string): void {
  const clean = sanitizeResource(resource);
  if (clean.startsWith("/m/")) return;
  const wasDegraded = degradedResources.delete(clean);
  if (degradedResources.size === 0 && navigator.onLine !== false && bannerMode !== "hidden") {
    setBanner("hidden");
  }
  if (wasDegraded) {
    emit({
      type: "endpoint_recovered",
      resource: clean,
      occurredAt: new Date().toISOString(),
    });
  }
}

function handleSwMessage(event: MessageEvent): void {
  const data: unknown = event.data;
  if (typeof data !== "object" || data === null) return;
  const msg = data as { type?: unknown; resource?: unknown; kind?: unknown; status?: unknown };
  const resource = typeof msg.resource === "string" ? msg.resource : location.pathname;
  const kind = typeof msg.kind === "string" ? msg.kind : "network";
  const status = typeof msg.status === "number" ? msg.status : undefined;

  if (msg.type === "rr:cache-fallback") {
    reportCacheFallback(resource, kind, status);
  } else if (msg.type === "rr:endpoint-error") {
    reportEndpointError(resource, kind, status, false);
  } else if (msg.type === "rr:network-ok") {
    reportEndpointRecovered(resource);
  }
}

export function initConnectivity(): void {
  if (initialized || typeof window === "undefined") return;
  initialized = true;

  if (navigator.onLine === false) {
    setBanner("offline");
  }

  window.addEventListener("offline", () => {
    setBanner(bannerMode === "cached" ? "cached" : "offline");
    emit({
      type: "network_offline",
      occurredAt: new Date().toISOString(),
    });
  });

  window.addEventListener("online", () => {
    if (degradedResources.size === 0) {
      setBanner("hidden");
    }
    emit({
      type: "network_online",
      occurredAt: new Date().toISOString(),
    });
  });

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.addEventListener("message", handleSwMessage);
    if (import.meta.env.PROD && location.protocol !== "file:") {
      const register = (): void => {
        navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => undefined);
      };
      if (document.readyState === "complete") register();
      else window.addEventListener("load", register, { once: true });
    }
  }
}
