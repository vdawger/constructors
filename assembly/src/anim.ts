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
