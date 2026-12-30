import "./telemetry.ts";
import "./style.css";
import { addToStoredCart, initHeaderCartBadgeSync } from "./store/cart.ts";
import { isCatalogItemId } from "./store/catalog.ts";
import { $$ } from "./ui";

type Mount = (host: HTMLElement) => Promise<void>;

const views: Record<string, () => Promise<{ mount: Mount }>> = {
  modular: () => import("./sections/modular"),
  make: () => import("./sections/make"),
  remote: () => import("./sections/remote"),
  build: () => import("./sections/build"),
};

function cleanupFailedViewer(host: HTMLElement): void {
  for (const canvas of host.querySelectorAll("canvas")) canvas.remove();
  for (const errEl of host.querySelectorAll(".viewer-error")) errEl.remove();
}

function showViewerError(
  host: HTMLElement,
  load: () => Promise<{ mount: Mount }>,
  chunkFailed: boolean,
): void {
  cleanupFailedViewer(host);
  host.classList.remove("ready");
  host.classList.add("failed");

  const box = document.createElement("div");
  box.className = "viewer-error";
  box.setAttribute("role", "status");

  const msg = document.createElement("span");
  msg.textContent = "3D preview couldn't load right now.";

  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "viewer-retry";
  btn.textContent = "Retry";
  btn.addEventListener("click", () => {
    if (chunkFailed) {
      window.location.reload();
      return;
    }
    cleanupFailedViewer(host);
    host.classList.remove("failed");
    void start(host, load);
  });

  box.append(msg, btn);
  host.append(box);
}

async function start(host: HTMLElement, load: () => Promise<{ mount: Mount }>): Promise<void> {
  let mod: { mount: Mount };
  try {
    mod = await load();
  } catch (e) {
    console.error(e);
    showViewerError(host, load, true);
    return;
  }
  try {
    await mod.mount(host);
  } catch (e) {
    console.error(e);
    showViewerError(host, load, false);
  }
}

const lazy = new IntersectionObserver(
  (entries) => {
    for (const e of entries) {
      if (!e.isIntersecting || !(e.target instanceof HTMLElement)) continue;
      lazy.unobserve(e.target);
      const load = views[e.target.dataset["view"] ?? ""];
      if (load) void start(e.target, load);
    }
  },
  { rootMargin: "600px 0px" },
);

for (const el of $$("[data-view]")) lazy.observe(el);
for (const el of $$("[data-hero]")) void start(el, () => import("./sections/hero"));

initHeaderCartBadgeSync();

for (const btn of $$("[data-preorder-item]")) {
  btn.addEventListener("click", () => {
    const itemId = btn.dataset["preorderItem"] ?? "";
    if (!isCatalogItemId(itemId)) return;
    addToStoredCart(itemId, 1);
    window.location.assign("/build/#cart-panel");
  });
}
