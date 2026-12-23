import type { Category, Guide } from "./format.ts";

export type BomRow = {
  readonly label: string;
  readonly category: Category;
  readonly color: string;
  readonly count: number;
  readonly names: readonly string[];
};

const ORDER: readonly Category[] = ["electronics", "printed", "wood", "tpu", "hardware"];

export function bom(g: Guide, names: readonly string[]): BomRow[] {
  const rows = new Map<string, { label: string; category: Category; color: string; names: string[] }>();
  for (const n of names) {
    const b = g.bodies.get(n);
    if (!b?.label) continue;
    const key = `${b.category}|${b.label}`;
    const r = rows.get(key);
    if (r) r.names.push(n);
    else rows.set(key, { label: b.label, category: b.category, color: b.color, names: [n] });
  }
  return [...rows.values()]
    .map((r) => ({ ...r, count: r.names.length }))
    .sort((a, b) => ORDER.indexOf(a.category) - ORDER.indexOf(b.category) || a.label.localeCompare(b.label));
}

export function guideParts(g: Guide): string[] {
  return g.steps.flatMap((s) => s.parts);
}
