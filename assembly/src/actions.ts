import { waysAt } from "./anim.ts";
import { type Category, GLUES, type GlueKind, type Guide } from "./format.ts";
import type { IconName } from "./ui/icons.tsx";

export type Action = { readonly icon: IconName; readonly label: string };

const RULES: readonly [RegExp, Action][] = [
  [/\bsnaps?\b|\bclicks?\b/i, { icon: "snap", label: "Snaps in" }],
  [/\bpeg/i, { icon: "peg", label: "Pegs locate it" }],
  [/\bscrew|\bbolt|lock nut/i, { icon: "screw", label: "Screw and lock nut" }],
  [/\bslide(?! the switch)|\bthread/i, { icon: "slide", label: "Slide on" }],
];

export const GLUE: Readonly<Record<GlueKind, { color: string; label: string; hint: string }>> = {
  wood: { color: "#e5127d", label: "Wood glue", hint: "Wood glue on wood. Super glue if you printed these parts" },
  epoxy: { color: "#b14bff", label: "Epoxy", hint: "Epoxy: one side is printed or metal, so wood glue will not hold" },
};

export function stepGlue(g: Guide, step: number): GlueKind[] {
  return GLUES.filter((k) => g.steps[step]?.glue.some((j) => j.kind === k));
}

export function stepActions(g: Guide, step: number): Action[] {
  const s = g.steps[step];
  if (!s || !waysAt(g, step).length) return [];
  const out = RULES.filter(([re]) => re.test(s.caption)).map(([, a]) => a);
  const hasScrew = s.parts.some((n) => g.partOf.get(n)?.label.startsWith("M3 screw"));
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
