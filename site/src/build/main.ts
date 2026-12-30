import "../telemetry.ts";
import { reportEndpointError, reportEndpointRecovered } from "../connectivity.ts";
import "../style.css";
import {
  cartToCheckoutItems,
  initHeaderCartBadgeSync,
  readStoredCart,
  writeStoredCart,
} from "../store/cart.ts";
import { $ } from "../ui.ts";
import {
  BATTERIES_NOTE,
  CATALOG_BY_ID,
  CATALOG_GROUPS,
  type CartItemId,
  COMPONENTS,
  type ComponentDef,
  formatUsdCents,
  GITHUB_URL,
  KITS,
  type KitDef,
  MISSING_TARGET_META,
  type MissingTargetId,
  PRICE_LABEL,
  SUPPORT_EMAIL,
} from "./catalog.ts";
import { type Cart, planScene, type ScenePlan, sanitizeCart } from "./plan.ts";
import { BuildRoomScene, type HighlightQuery, type HitTarget } from "./scene.ts";

const MACHINES_STORAGE_KEY = "rockingrigs-machines-v1";

type MachineId = "laser" | "print";

type Machines = Record<MachineId, boolean>;

const MACHINE_OPTIONS: readonly { id: MachineId; label: string; icon: string }[] = [
  { id: "laser", label: "Laser cutter", icon: "i-laser" },
  { id: "print", label: "3D printer", icon: "i-printer" },
];

function readStoredMachines(): Machines {
  const machines: Machines = { laser: false, print: false };
  try {
    const raw = window.localStorage.getItem(MACHINES_STORAGE_KEY);
    if (raw === null) return machines;
    const parsed: unknown = JSON.parse(raw);
    if (typeof parsed !== "object" || parsed === null) return machines;
    for (const option of MACHINE_OPTIONS) {
      machines[option.id] = (parsed as Record<string, unknown>)[option.id] === true;
    }
  } catch {
    return machines;
  }
  return machines;
}

function writeStoredMachines(machines: Machines): void {
  try {
    window.localStorage.setItem(MACHINES_STORAGE_KEY, JSON.stringify(machines));
  } catch {
    return;
  }
}

const PRESETS: Record<string, Cart> = {
  starter: { "kit-starter": 1 },
  boards: { "base-board": 3 },
  fleet: { "kit-base-wheels": 3, "kit-remote": 1, loader: 2, dump: 1, combo: 1, forklift: 1 },
  clear: {},
};

function initialCart(): Cart {
  const params = new URLSearchParams(window.location.search);
  const preset = params.get("preset");
  if (preset && preset in PRESETS) {
    const picked = PRESETS[preset];
    if (picked) {
      writeStoredCart(picked);
      return { ...picked };
    }
  }
  return readStoredCart();
}

function svgIcon(id: string): SVGSVGElement {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `#${id}`);
  svg.append(use);
  return svg;
}

function itemThumb(id: CartItemId): string | undefined {
  const kit = KITS.find((k) => k.id === id);
  if (kit) return kit.thumb;
  return COMPONENTS.find((c) => c.id === id)?.thumb;
}

function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  className?: string,
  text?: string,
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function makeableLabel(makeable: ComponentDef["makeable"]): string | null {
  if (makeable === "laser") return "Laser-cut at home";
  if (makeable === "print") return "3D print at home";
  return null;
}

function parseCheckoutError(body: unknown): string | null {
  if (typeof body !== "object" || body === null) return null;
  const err = (body as Record<string, unknown>)["error"];
  return typeof err === "string" && err.trim().length > 0 ? err.trim() : null;
}

function parseCheckoutUrl(body: unknown): string | null {
  if (typeof body !== "object" || body === null) return null;
  const url = (body as Record<string, unknown>)["url"];
  if (typeof url !== "string") return null;
  try {
    const parsed = new URL(url, window.location.origin);
    if (parsed.protocol === "https:" || parsed.origin === window.location.origin) {
      return parsed.href;
    }
    return null;
  } catch {
    return null;
  }
}

class BuildPage {
  private cart: Cart = initialCart();
  private machines: Machines = readStoredMachines();
  private plan: ScenePlan = planScene(this.cart);
  private room: BuildRoomScene | null = null;
  private hoverHighlight: HighlightQuery = { kind: "none" };
  private pinnedHighlight: HighlightQuery = { kind: "none" };
  private sceneHoverTarget: HitTarget | null = null;
  private isCheckingOut = false;
  private checkoutError: string | null = null;
  private checkoutAttemptKey: string | null = null;

  private readonly pickerHost = $("[data-picker]");
  private readonly cartHost = $("[data-cart-list]");
  private readonly cartTotalEl = $("[data-cart-total]");
  private readonly cartCountEl = $("[data-cart-count]");
  private readonly batteryNoteEl = $("[data-battery-note]");
  private readonly statusEl = $("[data-status]");
  private readonly statusTextEl = $("[data-status-text]");
  private readonly missingHost = $("[data-missing-list]");
  private readonly missingCountEl = $("[data-missing-count]");
  private readonly makeNoteHost = $("[data-make-note]");
  private readonly stageHost = $("[data-room-stage]");
  private readonly playersEl = $("[data-players]");
  private readonly playersIconsEl = $("[data-players-icons]");
  private readonly playersLabelEl = $("[data-players-label]");
  private readonly playersNudgeEl = $("[data-players-nudge]");
  private readonly tooltipEl = $("[data-scene-tooltip]");
  private readonly resetViewBtn = $("[data-reset-view]");
  private readonly checkoutBtn = $("[data-checkout-btn]") as HTMLButtonElement;
  private readonly checkoutErrorEl = $("[data-checkout-error]");

  constructor() {
    initHeaderCartBadgeSync();
    this.mountScene();
    this.bindPresets();
    this.resetViewBtn.addEventListener("click", () => {
      this.room?.resetView();
    });
    this.checkoutBtn.addEventListener("click", () => {
      void this.startCheckout();
    });
    window.addEventListener("pageshow", () => {
      if (this.isCheckingOut) {
        this.isCheckingOut = false;
        this.renderCheckoutState();
      }
    });
    this.render();
  }

  private mountScene(): void {
    try {
      this.room = new BuildRoomScene(this.stageHost, {
        onHover: (target) => {
          this.sceneHoverTarget = target;
          this.updateTooltip();
          this.applyDomHighlights();
        },
        onSelect: (target) => {
          if (!target) {
            this.pinnedHighlight = { kind: "none" };
          } else if (target.state === "bought" && target.cartLineId) {
            const same =
              this.pinnedHighlight.kind === "cartLine" &&
              this.pinnedHighlight.cartLineId === target.cartLineId;
            this.pinnedHighlight = same
              ? { kind: "none" }
              : { kind: "cartLine", cartLineId: target.cartLineId };
          } else if (target.state === "ghost" && !target.optionalGhost && target.missingTargetId) {
            const same =
              this.pinnedHighlight.kind === "missing" &&
              this.pinnedHighlight.missingTargetId === target.missingTargetId;
            this.pinnedHighlight = same
              ? { kind: "none" }
              : { kind: "missing", missingTargetId: target.missingTargetId };
          } else {
            this.pinnedHighlight = { kind: "object", objectId: target.objectId };
          }
          this.syncHighlight();
          this.scrollToPinned();
        },
      });
    } catch {
      this.room = null;
      this.stageHost.classList.add("ready", "webgl-unavailable");
      const fallback = el("div", "build-webgl-fallback");
      fallback.append(
        el("strong", undefined, "3D living room preview unavailable"),
        el(
          "p",
          undefined,
          "WebGL is not available in this browser, but your picker, status summary, missing-parts helper, and cart all work below.",
        ),
      );
      this.stageHost.prepend(fallback);
    }
  }

  private bindPresets(): void {
    for (const btn of document.querySelectorAll("[data-preset]")) {
      if (!(btn instanceof HTMLButtonElement)) continue;
      btn.addEventListener("click", () => {
        const key = btn.dataset["preset"] ?? "clear";
        const preset = PRESETS[key];
        if (!preset) return;
        this.cart = { ...preset };
        this.pinnedHighlight = { kind: "none" };
        this.hoverHighlight = { kind: "none" };
        this.commit();
      });
    }
  }

  private qtyOf(id: CartItemId): number {
    return this.cart[id] ?? 0;
  }

  private adjust(id: CartItemId, delta: number): void {
    const maxQty = CATALOG_BY_ID[id].maxQtyPerOrder;
    const next = Math.max(0, Math.min(maxQty, this.qtyOf(id) + delta));
    if (next === 0) delete this.cart[id];
    else this.cart[id] = next;
    this.checkoutError = null;
    this.commit();
  }

  private commit(): void {
    this.cart = sanitizeCart(this.cart);
    this.checkoutAttemptKey = null;
    writeStoredCart(this.cart);
    this.plan = planScene(this.cart);
    this.render();
  }

  private nextCheckoutAttemptKey(): string {
    if (!this.checkoutAttemptKey) {
      this.checkoutAttemptKey =
        typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
          ? crypto.randomUUID()
          : `rr-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
    }
    return this.checkoutAttemptKey;
  }

  private async startCheckout(): Promise<void> {
    if (this.isCheckingOut) return;
    const items = cartToCheckoutItems(this.cart);
    if (items.length === 0) return;

    this.isCheckingOut = true;
    this.checkoutError = null;
    this.renderCheckoutState();

    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), 15_000);

    try {
      const response = await fetch("/api/checkout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ items, idempotency_key: this.nextCheckoutAttemptKey() }),
        signal: controller.signal,
      });

      let payload: unknown = null;
      try {
        payload = await response.json();
      } catch {
        payload = null;
      }

      if (!response.ok) {
        if (response.status >= 500 || response.status === 408 || response.status === 429) {
          reportEndpointError("/api/checkout", `http_${response.status}`, response.status, false);
        }
        const apiError = parseCheckoutError(payload);
        this.checkoutError =
          apiError ??
          `Pre-order checkout is temporarily unavailable (${response.status}). Your cart is saved — please try again shortly or email ${SUPPORT_EMAIL}.`;
        this.isCheckingOut = false;
        this.renderCheckoutState();
        return;
      }

      const checkoutUrl = parseCheckoutUrl(payload);
      if (!checkoutUrl) {
        reportEndpointError("/api/checkout", "invalid_response", response.status, false);
        this.checkoutError = `Checkout could not be started. Your cart is saved — please try again or email ${SUPPORT_EMAIL}.`;
        this.isCheckingOut = false;
        this.renderCheckoutState();
        return;
      }

      reportEndpointRecovered("/api/checkout");
      this.checkoutAttemptKey = null;
      window.location.assign(checkoutUrl);
    } catch (err) {
      const isAbort =
        controller.signal.aborted ||
        (err instanceof Error && (err.name === "AbortError" || err.name === "TimeoutError"));
      reportEndpointError("/api/checkout", isAbort ? "timeout" : "network", undefined, false);
      this.checkoutError = isAbort
        ? `Checkout timed out. Your cart is saved — please try again or email ${SUPPORT_EMAIL}.`
        : `Pre-order checkout is currently unavailable. Your cart is saved — check your connection and try again, or email ${SUPPORT_EMAIL}.`;
      this.isCheckingOut = false;
      this.renderCheckoutState();
    } finally {
      clearTimeout(timeoutId);
    }
  }

  private renderCheckoutState(): void {
    const empty = this.plan.totals.itemCount === 0;
    const disabled = empty || this.isCheckingOut;
    this.checkoutBtn.disabled = disabled;
    this.checkoutBtn.setAttribute("aria-disabled", disabled ? "true" : "false");
    this.checkoutBtn.textContent = this.isCheckingOut ? "Redirecting to checkout…" : "Pre-order now";

    if (this.checkoutError) {
      this.checkoutErrorEl.textContent = this.checkoutError;
      this.checkoutErrorEl.hidden = false;
    } else {
      this.checkoutErrorEl.textContent = "";
      this.checkoutErrorEl.hidden = true;
    }
  }

  private activeHighlight(): HighlightQuery {
    if (this.hoverHighlight.kind !== "none") return this.hoverHighlight;
    return this.pinnedHighlight;
  }

  private syncHighlight(): void {
    this.room?.setHighlight(this.activeHighlight());
    this.applyDomHighlights();
  }

  private updateTooltip(): void {
    const t = this.sceneHoverTarget;
    if (!t) {
      this.tooltipEl.hidden = true;
      this.tooltipEl.textContent = "";
      return;
    }
    const statusText =
      t.state === "bought" ? "In cart" : t.optionalGhost ? "Optional extra base" : "Missing · click to view";
    this.tooltipEl.textContent = `${t.label} · ${statusText}`;
    this.tooltipEl.hidden = false;
  }

  private applyDomHighlights(): void {
    const sceneTarget = this.sceneHoverTarget;
    const active = this.activeHighlight();

    const litCartLine: CartItemId | null =
      sceneTarget?.state === "bought"
        ? sceneTarget.cartLineId
        : active.kind === "cartLine"
          ? active.cartLineId
          : null;

    const litMissing: MissingTargetId | null =
      sceneTarget?.state === "ghost" && !sceneTarget.optionalGhost
        ? sceneTarget.missingTargetId
        : active.kind === "missing"
          ? active.missingTargetId
          : null;

    for (const row of this.cartHost.querySelectorAll("[data-cart-line]")) {
      if (!(row instanceof HTMLElement)) continue;
      row.classList.toggle("is-lit", litCartLine !== null && row.dataset["cartLine"] === litCartLine);
    }

    for (const row of this.missingHost.querySelectorAll("[data-missing-comp]")) {
      if (!(row instanceof HTMLElement)) continue;
      row.classList.toggle("is-lit", litMissing !== null && row.dataset["missingComp"] === litMissing);
    }
  }

  private scrollToPinned(): void {
    const active = this.pinnedHighlight;
    if (active.kind === "cartLine") {
      const target = this.cartHost.querySelector(`[data-cart-line="${active.cartLineId}"]`);
      if (target instanceof HTMLElement) {
        target.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    } else if (active.kind === "missing") {
      const target = this.missingHost.querySelector(`[data-missing-comp="${active.missingTargetId}"]`);
      if (target instanceof HTMLElement) {
        target.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    }
  }

  private render(): void {
    this.renderStatus();
    this.renderPlayers();
    this.renderPicker();
    this.renderCart();
    this.renderMissing();
    this.applyDomHighlights();
    if (this.room) {
      this.syncRoomPreview();
    }
  }

  private renderStatus(): void {
    this.statusEl.dataset["tone"] = this.plan.statusTone;
    this.statusTextEl.textContent = this.plan.status;
  }

  private renderPlayers(): void {
    const { simultaneousPlayers, nudge } = this.plan.players;
    if (simultaneousPlayers === 0 && nudge === null) {
      this.playersEl.hidden = true;
      return;
    }

    this.playersEl.hidden = false;
    this.playersEl.dataset["active"] = simultaneousPlayers > 0 ? "true" : "false";

    const iconsFrag = document.createDocumentFragment();
    if (simultaneousPlayers > 0) {
      const shown = Math.min(simultaneousPlayers, 4);
      for (let i = 0; i < shown; i++) {
        const chip = el("span", "byo-player-icon");
        chip.append(svgIcon("i-player"));
        iconsFrag.append(chip);
      }
      if (simultaneousPlayers > 4) {
        iconsFrag.append(el("span", "byo-player-more", `+${simultaneousPlayers - 4}`));
      }
      if (nudge !== null && simultaneousPlayers < 4) {
        const nextChip = el("span", "byo-player-icon is-next");
        nextChip.append(svgIcon("i-player"));
        iconsFrag.append(nextChip);
      }
    } else {
      const emptyChip = el("span", "byo-player-icon is-empty");
      emptyChip.append(svgIcon("i-player"));
      iconsFrag.append(emptyChip);
    }
    this.playersIconsEl.replaceChildren(iconsFrag);

    this.playersLabelEl.textContent =
      simultaneousPlayers === 1 ? "1 player at once" : `${simultaneousPlayers} players at once`;

    if (nudge) {
      this.playersNudgeEl.textContent = nudge.message;
      this.playersNudgeEl.hidden = false;
    } else {
      this.playersNudgeEl.textContent = "";
      this.playersNudgeEl.hidden = true;
    }
  }

  private makeStepper(id: CartItemId, label: string): HTMLElement {
    const qty = this.qtyOf(id);
    const maxQty = CATALOG_BY_ID[id].maxQtyPerOrder;
    const wrap = el("div", "byo-stepper");

    const minus = el("button", "byo-step-btn", "−");
    minus.type = "button";
    minus.disabled = qty === 0;
    minus.setAttribute("aria-label", `Remove one ${label}`);
    minus.addEventListener("click", () => this.adjust(id, -1));

    const count = el("span", "byo-step-qty", String(qty));
    count.setAttribute("aria-live", "polite");

    const plus = el("button", "byo-step-btn byo-step-plus", "+");
    plus.type = "button";
    plus.disabled = qty >= maxQty;
    plus.setAttribute("aria-label", `Add one ${label}`);
    plus.addEventListener("click", () => this.adjust(id, 1));

    wrap.append(minus, count, plus);
    return wrap;
  }

  private diyItemIds(): CartItemId[] {
    return COMPONENTS.filter((c) => c.group === "diy").map((c) => c.id);
  }

  private diyVisible(): boolean {
    if (this.machines.laser || this.machines.print) return true;
    return this.diyItemIds().some((id) => this.qtyOf(id) > 0);
  }

  private makeEquipmentBar(): HTMLElement {
    const bar = el("section", "byo-machines");
    bar.setAttribute("aria-label", "Your machines");
    const text = el("div", "byo-machines-text");
    text.append(
      el("strong", undefined, "Have your own machines?"),
      el("span", undefined, "Pick what you have to see cheaper DIY bare-bones options."),
    );
    const toggles = el("div", "byo-machine-toggles");
    toggles.setAttribute("role", "group");
    toggles.setAttribute("aria-label", "Machines you have");
    for (const option of MACHINE_OPTIONS) {
      const on = this.machines[option.id];
      const btn = el("button", "byo-machine-btn");
      btn.type = "button";
      btn.dataset["machine"] = option.id;
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      btn.classList.toggle("is-on", on);
      btn.append(svgIcon(option.icon), el("span", undefined, option.label));
      btn.addEventListener("click", () => {
        this.machines = { ...this.machines, [option.id]: !this.machines[option.id] };
        writeStoredMachines(this.machines);
        this.renderPicker();
        const again = this.pickerHost.querySelector(`[data-machine="${option.id}"]`);
        if (again instanceof HTMLElement) again.focus();
      });
      toggles.append(btn);
    }
    bar.append(text, toggles);
    return bar;
  }

  private renderPicker(): void {
    const frag = document.createDocumentFragment();
    frag.append(this.makeEquipmentBar());
    const showDiy = this.diyVisible();

    for (const group of CATALOG_GROUPS) {
      if (group.id === "diy" && !showDiy) continue;
      const section = el("section", "byo-group");
      section.id = `group-${group.id}`;

      const head = el("header", "byo-group-head");
      head.append(el("h2", undefined, group.title), el("p", undefined, group.subtitle));
      section.append(head);

      const grid = el("div", group.id === "kits" ? "byo-cards byo-cards-kits" : "byo-cards");

      if (group.id === "kits") {
        for (const kit of KITS) {
          grid.append(this.makeKitCard(kit));
        }
      } else {
        const items = COMPONENTS.filter((c) => c.group === group.id);
        for (const item of items) {
          grid.append(this.makeComponentCard(item));
        }
      }

      section.append(grid);
      frag.append(section);
    }

    this.pickerHost.replaceChildren(frag);
  }

  private makeKitCard(kit: KitDef): HTMLElement {
    const card = el("article", "byo-card byo-card-kit");
    if (this.qtyOf(kit.id) > 0) card.classList.add("in-cart");

    const top = el("div", "byo-card-top");
    const media = el("div", "byo-card-thumb");
    const img = document.createElement("img");
    img.src = kit.thumb;
    img.alt = kit.name;
    img.loading = "lazy";
    media.append(img);

    const info = el("div", "byo-card-info");
    if (kit.badge) info.append(el("span", "byo-pill byo-pill-yellow", kit.badge));
    info.append(el("h3", undefined, kit.name), el("p", "byo-card-desc", kit.description));
    top.append(media, info);

    const foot = el("div", "byo-card-foot");
    const priceWrap = el("div", "byo-price-wrap");
    priceWrap.append(
      el("span", "byo-price", formatUsdCents(kit.priceCents)),
      el("span", "byo-price-est", PRICE_LABEL),
    );
    foot.append(priceWrap, this.makeStepper(kit.id, kit.name));

    card.append(top, foot);
    return card;
  }

  private makeComponentCard(comp: ComponentDef): HTMLElement {
    const card = el("article", "byo-card");
    if (this.qtyOf(comp.id) > 0) card.classList.add("in-cart");

    const top = el("div", "byo-card-top");
    if (comp.thumb) {
      const media = el("div", "byo-card-thumb");
      const img = document.createElement("img");
      img.src = comp.thumb;
      img.alt = comp.name;
      img.loading = "lazy";
      media.append(img);
      top.append(media);
    } else {
      const iconBox = el("div", "byo-card-icon");
      iconBox.append(svgIcon(comp.icon));
      top.append(iconBox);
    }

    const info = el("div", "byo-card-info");
    const badges = el("div", "byo-card-badges");
    const makeBadge = makeableLabel(comp.makeable);
    if (makeBadge) {
      badges.append(
        el("span", comp.makeable === "laser" ? "byo-pill byo-pill-ply" : "byo-pill byo-pill-blue", makeBadge),
      );
    }
    if (comp.note) {
      badges.append(el("span", "byo-pill byo-pill-ink", comp.note));
    }
    if (badges.childElementCount > 0) info.append(badges);
    info.append(el("h3", undefined, comp.name), el("p", "byo-card-desc", comp.description));
    top.append(info);

    const foot = el("div", "byo-card-foot");
    const priceWrap = el("div", "byo-price-wrap");
    priceWrap.append(
      el("span", "byo-price", formatUsdCents(comp.priceCents)),
      el("span", "byo-price-est", PRICE_LABEL),
    );
    foot.append(priceWrap, this.makeStepper(comp.id, comp.name));

    card.append(top, foot);
    return card;
  }

  private renderCart(): void {
    const lines = this.plan.cartLines;
    this.cartCountEl.textContent = String(this.plan.totals.itemCount);
    this.cartTotalEl.textContent = formatUsdCents(this.plan.totals.subtotalCents);
    this.renderCheckoutState();

    const { aaaBatteries } = this.plan.totals;
    if (aaaBatteries > 0) {
      this.batteryNoteEl.textContent = `${BATTERIES_NOTE} (for this cart: ${aaaBatteries}×AAA).`;
    } else {
      this.batteryNoteEl.textContent = BATTERIES_NOTE;
    }

    if (lines.length === 0) {
      this.cartHost.replaceChildren(
        el("p", "byo-empty", "Nothing in your cart yet. Add a kit or add-on to see it assemble in the room."),
      );
      return;
    }

    const list = el("ul", "byo-cart-lines");
    for (const line of lines) {
      const li = el("li", "byo-cart-line");
      li.dataset["cartLine"] = line.lineId;

      const mainBtn = el("button", "byo-cart-line-main");
      mainBtn.type = "button";
      mainBtn.setAttribute("aria-label", `Highlight ${line.name} in 3D room`);
      const thumbSrc = itemThumb(line.itemId);
      if (thumbSrc) {
        const thumb = el("span", "byo-cart-line-thumb");
        const img = document.createElement("img");
        img.src = thumbSrc;
        img.alt = "";
        img.loading = "lazy";
        thumb.append(img);
        mainBtn.append(thumb);
      }
      const text = el("span", "byo-cart-line-text");
      text.append(
        el("span", "byo-cart-line-name", line.name),
        el("span", "byo-cart-line-sub", `${line.qty} × ${formatUsdCents(line.unitPriceCents)} · ${line.sku}`),
      );
      mainBtn.append(text);
      mainBtn.addEventListener("click", () => {
        const same =
          this.pinnedHighlight.kind === "cartLine" && this.pinnedHighlight.cartLineId === line.lineId;
        this.pinnedHighlight = same ? { kind: "none" } : { kind: "cartLine", cartLineId: line.lineId };
        this.syncHighlight();
      });

      const right = el("div", "byo-cart-line-right");
      right.append(
        el("span", "byo-cart-line-total", formatUsdCents(line.lineTotalCents)),
        this.makeStepper(line.itemId, line.name),
      );

      li.addEventListener("pointerenter", () => {
        this.hoverHighlight = { kind: "cartLine", cartLineId: line.lineId };
        this.syncHighlight();
      });
      li.addEventListener("pointerleave", () => {
        if (this.hoverHighlight.kind === "cartLine" && this.hoverHighlight.cartLineId === line.lineId) {
          this.hoverHighlight = { kind: "none" };
          this.syncHighlight();
        }
      });

      li.append(mainBtn, right);
      list.append(li);
    }

    this.cartHost.replaceChildren(list);
  }

  private syncRoomPreview(): void {
    if (!this.room) return;
    const room = this.room;
    void room
      .sync(this.plan)
      .then(() => {
        for (const el of this.stageHost.querySelectorAll(".viewer-error")) el.remove();
      })
      .catch((err) => {
        console.error(err);
        reportEndpointError("/models/build-room", "scene_sync", undefined, false);
        for (const el of this.stageHost.querySelectorAll(".viewer-error")) el.remove();
        const box = el("div", "viewer-error");
        box.setAttribute("role", "status");
        const msg = el("span", undefined, "3D preview couldn't load — your picker and cart still work.");
        const btn = el("button", "viewer-retry", "Retry") as HTMLButtonElement;
        btn.type = "button";
        btn.addEventListener("click", () => {
          box.remove();
          this.syncRoomPreview();
        });
        box.append(msg, btn);
        this.stageHost.append(box);
      });
  }

  private renderMissing(): void {
    const missing = this.plan.missing;
    const totalMissingUnits = missing.reduce((sum, item) => sum + item.qty, 0);
    this.missingCountEl.textContent = String(totalMissingUnits);

    if (missing.length === 0) {
      const message =
        this.plan.totals.itemCount === 0
          ? "Pick any kit or add-on to see what else is needed to drive."
          : "Nothing missing for the bases and remotes in your room.";
      this.missingHost.replaceChildren(el("p", "byo-empty", message));
    } else {
      const list = el("ul", "byo-missing-list");
      for (const item of missing) {
        const meta = MISSING_TARGET_META[item.id];
        const li = el("li", "byo-missing-row");
        li.dataset["missingComp"] = item.id;

        const infoBtn = el("button", "byo-missing-info");
        infoBtn.type = "button";
        infoBtn.setAttribute("aria-label", `Highlight ghost ${meta.name} in 3D room`);

        const titleRow = el("span", "byo-missing-title");
        titleRow.append(el("strong", undefined, `${item.qty}× ${meta.name}`));
        const badge = makeableLabel(item.makeable);
        if (badge) {
          titleRow.append(
            el("span", item.makeable === "laser" ? "byo-pill byo-pill-ply" : "byo-pill byo-pill-blue", badge),
          );
        } else if (item.buyableId === null) {
          titleRow.append(el("span", "byo-pill byo-pill-ink", "DIY"));
        }

        const subText =
          item.buyableId !== null
            ? `${meta.description} · ${formatUsdCents(CATALOG_BY_ID[item.buyableId].priceCents * item.qty)} (${PRICE_LABEL})`
            : meta.description;

        infoBtn.append(titleRow, el("span", "byo-missing-sub", subText));
        infoBtn.addEventListener("click", () => {
          const same =
            this.pinnedHighlight.kind === "missing" && this.pinnedHighlight.missingTargetId === item.id;
          this.pinnedHighlight = same ? { kind: "none" } : { kind: "missing", missingTargetId: item.id };
          this.syncHighlight();
        });

        let actionEl: HTMLElement;
        if (item.buyableId !== null) {
          const buyableId = item.buyableId;
          const addBtn = el("button", "btn byo-add-missing", `Add to cart (${item.qty})`);
          addBtn.type = "button";
          addBtn.addEventListener("click", () => {
            this.adjust(buyableId, item.qty);
          });
          actionEl = addBtn;
        } else {
          const diyLink = el("a", "btn byo-add-missing", "Free files");
          diyLink.href = GITHUB_URL;
          diyLink.rel = "noopener";
          actionEl = diyLink;
        }

        li.addEventListener("pointerenter", () => {
          this.hoverHighlight = { kind: "missing", missingTargetId: item.id };
          this.syncHighlight();
        });
        li.addEventListener("pointerleave", () => {
          if (this.hoverHighlight.kind === "missing" && this.hoverHighlight.missingTargetId === item.id) {
            this.hoverHighlight = { kind: "none" };
            this.syncHighlight();
          }
        });

        li.append(infoBtn, actionEl);
        list.append(li);
      }
      this.missingHost.replaceChildren(list);
    }

    const note = el("div", "byo-diy-note");
    const hasMakeable = missing.some((m) => m.makeable !== null);
    note.classList.toggle("is-highlighted", hasMakeable);
    const p = el("p");
    p.append(
      "Make it yourself: Wood parts can be laser-cut and plastic parts 3D-printed at home from the free, open-source files on ",
    );
    const ghLink = el("a", undefined, "GitHub");
    ghLink.href = GITHUB_URL;
    ghLink.rel = "noopener";
    p.append(ghLink, ", or compare complete kits on the ");
    const kitsLink = el("a", undefined, "kits page");
    kitsLink.href = "/#kits";
    p.append(kitsLink, ".");
    note.append(svgIcon("i-code"), p);
    this.makeNoteHost.replaceChildren(note);
  }
}

new BuildPage();
