export function $(selector: string, root: ParentNode = document): HTMLElement {
  const el = root.querySelector(selector);
  if (!(el instanceof HTMLElement)) throw new Error(`missing ${selector}`);
  return el;
}

export function $$(selector: string, root: ParentNode = document): HTMLElement[] {
  return [...root.querySelectorAll(selector)].filter((e): e is HTMLElement => e instanceof HTMLElement);
}

export type Radios = {
  value: () => string | undefined;
  set: (value: string) => void;
  onChange: (run: (value: string) => void) => void;
};

export function radios(group: HTMLElement): Radios {
  const inputs = [...group.querySelectorAll("input[type=radio]")].filter(
    (e): e is HTMLInputElement => e instanceof HTMLInputElement,
  );
  return {
    value: () => inputs.find((i) => i.checked)?.value,
    set: (value) => {
      for (const i of inputs) i.checked = i.value === value;
    },
    onChange: (run) => {
      for (const i of inputs) i.addEventListener("change", () => i.checked && run(i.value));
    },
  };
}
