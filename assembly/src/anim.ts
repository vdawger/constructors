import type { Body, Guide, Vec3 } from "./format.ts";

export const STEP_SECONDS = 1.4;

export function ease(u: number): number {
  const t = Math.min(1, Math.max(0, u));
  return t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2;
}

export function firstStep(b: Body): number {
  return b.moves.length ? Math.min(...b.moves.map((m) => m.step)) : -1;
}

export function visibleAt(b: Body, step: number): boolean {
  return firstStep(b) <= step;
}

export function offsetAt(b: Body, step: number, u: number): Vec3 {
  const k = 1 - ease(u);
  let x = 0;
  let y = 0;
  let z = 0;
  for (const m of b.moves) {
    const w = m.step > step ? 1 : m.step === step ? k : 0;
    x += m.offset[0] * w;
    y += m.offset[1] * w;
    z += m.offset[2] * w;
  }
  return [x, y, z];
}

export function activeAt(g: Guide, step: number): ReadonlySet<string> {
  const s = g.steps[step];
  return new Set(s ? [...s.parts, ...s.carry] : []);
}

const PART_SPREAD: Vec3 = [1.1, 1.0, 1.1];
const STEP_SPREAD: Vec3 = [0.7, 0, 0];
const LAYER = 0.13;

function middle(centres: readonly Vec3[]): Vec3 {
  const at = (i: 0 | 1 | 2): number => {
    const v = centres.map((c) => c[i]);
    return v.length ? (Math.min(...v) + Math.max(...v)) / 2 : 0;
  };
  return [at(0), at(1), at(2)];
}

export function explodedOffsets(g: Guide, centres: ReadonlyMap<string, Vec3>): ReadonlyMap<string, Vec3> {
  const steps = g.steps.map((s) => ({
    step: s,
    parts: s.parts.flatMap((name) => {
      const at = centres.get(name);
      return at ? [{ name, at }] : [];
    }),
  }));
  const all = steps.flatMap((s) => s.parts.map((p) => p.at));
  const mid = middle(all);
  const size =
    Math.max(...([0, 1, 2] as const).map((i) => Math.max(...all.map((c) => Math.abs(c[i] - mid[i])))), 0) * 2;
  const seen = new Map<string, number>();
  const out = new Map<string, Vec3>();
  for (const { step, parts } of steps) {
    if (!parts.length) continue;
    const own = middle(parts.map((p) => p.at));
    const key = step.approach.join();
    const n = (seen.get(key) ?? -1) + 1;
    seen.set(key, n);
    const away = (step.approach[2] > 0.5 ? n : n + 1) * LAYER * size;
    for (const { name, at } of parts) {
      const shift = (i: 0 | 1 | 2): number =>
        (at[i] - own[i]) * PART_SPREAD[i] + (own[i] - mid[i]) * STEP_SPREAD[i] + step.approach[i] * away;
      out.set(name, [shift(0), shift(1), shift(2)]);
    }
  }
  return out;
}
