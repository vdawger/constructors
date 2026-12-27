import type { Category, Guide, Part, Vec3 } from "./format.ts";

export type PartRow = { readonly part: Part; readonly count: number };

export const CATEGORIES: readonly Category[] = ["electronics", "printed", "wood", "tpu", "hardware"];
const DEFAULT_LOOK: Vec3 = [0.9, -1.0, 0.8];

export function stepParts(g: Guide, step: number): readonly PartRow[] {
  const s = g.steps[step];
  if (!s) return [];
  const here = new Set([...s.parts, ...s.demo]);
  return g.parts.flatMap((part) => {
    const count = part.pieces.filter((p) => p[0] !== undefined && here.has(p[0])).length;
    return count ? [{ part, count }] : [];
  });
}

export function allParts(g: Guide): readonly PartRow[] {
  return g.parts.map((part) => ({ part, count: part.pieces.length }));
}

export function allExtras(g: Guide): readonly string[] {
  return [...new Set(g.steps.flatMap((s) => s.extra))];
}

export function stepsUsing(g: Guide, part: Part): readonly number[] {
  const own = new Set(part.pieces.flat());
  return g.steps.flatMap((s, i) => ([...s.parts, ...s.demo].some((n) => own.has(n)) ? [i] : []));
}

export function sizeText(p: Part): string {
  if (!p.size.length) return "";
  const mm = p.size.map((v) => (v < 10 && v % 1 ? v.toFixed(1) : String(Math.round(v))));
  return `${p.round ? "Ø " : ""}${mm.join(" × ")} mm`;
}

export function lookAtPart(p: Part): Vec3 {
  const [x, y, z] = p.face;
  if (!x && !y && !z) return DEFAULT_LOOK;
  if (Math.abs(z) > 0.9) return [x, y - 0.45, z];
  return [x - 0.25 * y, y + 0.25 * x, z + 0.3];
}
