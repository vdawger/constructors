import "./style.css";
import { addToStoredCart, initHeaderCartBadgeSync } from "./store/cart.ts";
import { isCatalogItemId, type KitId } from "./store/catalog.ts";
import { $$ } from "./ui";

type Mount = (host: HTMLElement) => Promise<void>;

const views: Record<string, () => Promise<{ mount: Mount }>> = {
  modular: () => import("./sections/modular"),
  make: () => import("./sections/make"),
  remote: () => import("./sections/remote"),
  build: () => import("./sections/build"),
};

async function start(host: HTMLElement, load: () => Promise<{ mount: Mount }>): Promise<void> {
  try {
    const { mount } = await load();
    await mount(host);
  } catch (e) {
    host.classList.add("ready", "failed");
    console.error(e);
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

let selectedBaseKit: Extract<KitId, "kit-base-wheels" | "kit-base-tracks"> = "kit-base-wheels";
const homeDriveBtns = $$("[data-home-drive]");
for (const btn of homeDriveBtns) {
  btn.addEventListener("click", () => {
    const picked = btn.dataset["homeDrive"];
    if (picked !== "kit-base-wheels" && picked !== "kit-base-tracks") return;
    selectedBaseKit = picked;
    for (const other of homeDriveBtns) {
      other.setAttribute("aria-pressed", other.dataset["homeDrive"] === picked ? "true" : "false");
    }
  });
}

for (const btn of $$("[data-preorder-base-kit]")) {
  btn.addEventListener("click", () => {
    addToStoredCart(selectedBaseKit, 1);
    window.location.assign("/build/#cart-panel");
  });
}
