import "../telemetry.ts";
import "../style.css";
import { clearStoredCart, initHeaderCartBadgeSync } from "./cart.ts";

clearStoredCart();
initHeaderCartBadgeSync();

const params = new URLSearchParams(window.location.search);
const rawSessionId = params.get("session_id")?.trim() ?? "";
const safeSessionId = rawSessionId.length > 0 && rawSessionId.length <= 200 ? rawSessionId : "";

const row = document.querySelector("[data-session-row]");
const idEl = document.querySelector("[data-session-id]");

if (safeSessionId && row instanceof HTMLElement && idEl instanceof HTMLElement) {
  idEl.textContent = safeSessionId;
  row.hidden = false;
}
