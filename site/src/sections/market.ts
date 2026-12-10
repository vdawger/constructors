import { $ } from "../ui";

export function mountMarket(): void {
  const form = $("[data-notify]");
  if (!(form instanceof HTMLFormElement)) return;
  const input = form.elements.namedItem("email");
  const done = $(".notify-done", form);
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    if (!(input instanceof HTMLInputElement) || !input.checkValidity() || input.value.trim() === "") {
      form.classList.add("invalid");
      if (input instanceof HTMLInputElement) input.focus();
      return;
    }
    form.classList.remove("invalid");
    form.classList.add("done");
    done.hidden = false;
  });
  form.addEventListener("input", () => form.classList.remove("invalid"));
}
