import "../telemetry.ts";
import "../style.css";
import { cartItemCount, initHeaderCartBadgeSync, readStoredCart } from "./cart.ts";

initHeaderCartBadgeSync();

const count = cartItemCount(readStoredCart());
const summary = document.querySelector("[data-saved-cart-note]");
if (summary instanceof HTMLElement) {
  if (count > 0) {
    summary.textContent = `Your ${count === 1 ? "item is" : `${count} items are`} still saved in your cart.`;
  } else {
    summary.textContent = "No items are currently in your cart. You can build a new setup anytime.";
  }
}
