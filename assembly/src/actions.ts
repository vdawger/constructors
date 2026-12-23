import type { Category, Guide } from "./format.ts";
import type { IconName } from "./ui/icons.tsx";

export type Action = { readonly icon: IconName; readonly label: string };

const RULES: readonly [RegExp, Action][] = [
  [/\bsolder/i, { icon: "solder", label: "Solder" }],
  [/\bsnap|\bclip/i, { icon: "snap", label: "Snap or clip in" }],
  [/\bpeg/i, { icon: "peg", label: "Pegs locate it" }],
  [/\bglue/i, { icon: "glue", label: "Glue" }],
  [/\bscrew|\bbolt|lock nut/i, { icon: "screw", label: "Screw and lock nut" }],
  [/\bslide|\bslip|\bthread/i, { icon: "slide", label: "Slide on" }],
];

export function stepActions(g: Guide, step: number): Action[] {
  const s = g.steps[step];
  if (!s) return [];
  const out = RULES.filter(([re]) => re.test(s.caption)).map(([, a]) => a);
  const hasScrew = s.parts.some((n) => g.bodies.get(n)?.label.startsWith("M3 screw"));
  if (hasScrew && !out.some((a) => a.icon === "screw")) out.push({ icon: "screw", label: "Screw and lock nut" });
  return out;
}

export const CATEGORY: Readonly<Record<Category, { icon: IconName; label: string }>> = {
  electronics: { icon: "electronics", label: "Electronics" },
  printed: { icon: "printed", label: "3D printed" },
  wood: { icon: "wood", label: "Laser-cut wood or printed" },
  tpu: { icon: "tpu", label: "TPU print" },
  hardware: { icon: "hardware", label: "Hardware" },
};
