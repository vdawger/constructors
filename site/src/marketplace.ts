import "./telemetry.ts";
import "./style.css";
import { initHeaderCartBadgeSync } from "./store/cart.ts";
import { $$ } from "./ui";

initHeaderCartBadgeSync();

const tabs = $$("[data-cat-tab]");
const listings = $$("[data-listing]");
const countEl = document.querySelector("[data-listing-count]");

function selectCategory(category: string, label: string): void {
  for (const tab of tabs) {
    const active = tab.dataset["catTab"] === category;
    tab.setAttribute("aria-pressed", active ? "true" : "false");
  }

  let visible = 0;
  for (const card of listings) {
    const match = category === "all" || card.dataset["category"] === category;
    card.hidden = !match;
    if (match) visible += 1;
  }

  if (countEl instanceof HTMLElement) {
    const noun = visible === 1 ? "example listing" : "example listings";
    countEl.textContent =
      category === "all" ? `Showing ${visible} ${noun}` : `Showing ${visible} ${noun} · ${label}`;
  }
}

for (const tab of tabs) {
  tab.addEventListener("click", () => {
    const category = tab.dataset["catTab"] ?? "all";
    const label = tab.dataset["catLabel"] ?? "All categories";
    selectCategory(category, label);
  });
}
