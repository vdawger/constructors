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
const LAYER = 0.25;
const COAXIAL = 1;
const STACK_GAP = 0.03;

export type Extent = { readonly min: Vec3; readonly max: Vec3 };
type Axis = 0 | 1 | 2;
type Placed = {
  readonly name: string;
  readonly box: Extent;
  readonly at: Vec3;
  readonly shift: [number, number, number];
};

const AXES = [0, 1, 2] as const;

function centre(b: Extent): Vec3 {
  return [(b.min[0] + b.max[0]) / 2, (b.min[1] + b.max[1]) / 2, (b.min[2] + b.max[2]) / 2];
}

function middle(centres: readonly Vec3[]): Vec3 {
  const at = (i: Axis): number => {
    const v = centres.map((c) => c[i]);
    return v.length ? (Math.min(...v) + Math.max(...v)) / 2 : 0;
  };
  return [at(0), at(1), at(2)];
}

function coaxialGroups(parts: readonly Placed[], axis: Axis): Placed[][] {
  const across = AXES.filter((i) => i !== axis);
  const groups: Placed[][] = [];
  for (const p of parts) {
    const home = groups.find((g) => {
      const first = g[0];
      return first !== undefined && across.every((i) => Math.abs(first.at[i] - p.at[i]) < COAXIAL);
    });
    if (home) home.push(p);
    else groups.push([p]);
  }
  return groups.filter((g) => g.length > 1);
}

function stackOrder(group: readonly Placed[], axis: Axis, approach: number): Placed[] {
  const length = (p: Placed): number => p.box.max[axis] - p.box.min[axis];
  const byCentre = [...group].sort((a, b) => a.at[axis] - b.at[axis]);
  const longest = byCentre.reduce((a, b) => (length(b) > length(a) ? b : a));
  const rest = byCentre.filter((p) => p !== longest);
  const lo = Math.min(...rest.map((p) => p.box.min[axis]));
  const hi = Math.max(...rest.map((p) => p.box.max[axis]));
  if (longest.box.min[axis] > lo || longest.box.max[axis] < hi) return byCentre;
  if (approach) return approach > 0 ? [...rest, longest] : [longest, ...rest];
  return lo - longest.box.min[axis] <= longest.box.max[axis] - hi ? [longest, ...rest] : [...rest, longest];
}

function unstack(parts: readonly Placed[], approach: Vec3, gap: number): void {
  for (const axis of AXES) {
    for (const group of coaxialGroups(parts, axis)) {
      const order = stackOrder(group, axis, approach[axis]);
      const before = order.map((p) => p.shift[axis]);
      let edge = Number.NEGATIVE_INFINITY;
      for (const p of order) {
        p.shift[axis] = Math.max(p.shift[axis], edge + gap - p.box.min[axis]);
        edge = p.box.max[axis] + p.shift[axis];
      }
      const drift = order.reduce((sum, p, i) => sum + p.shift[axis] - (before[i] ?? 0), 0) / order.length;
      for (const p of order) p.shift[axis] -= drift;
    }
  }
}

export function explodedOffsets(g: Guide, boxes: ReadonlyMap<string, Extent>): ReadonlyMap<string, Vec3> {
  const steps = g.steps.map((s) => ({
    step: s,
    parts: s.parts.flatMap((name) => {
      const box = boxes.get(name);
      return box ? [{ name, box, at: centre(box) }] : [];
    }),
  }));
  const all = steps.flatMap((s) => s.parts.map((p) => p.at));
  const mid = middle(all);
  const size = Math.max(...AXES.map((i) => Math.max(...all.map((c) => Math.abs(c[i] - mid[i])))), 0) * 2;
  const seen = new Map<string, number>();
  const out = new Map<string, Vec3>();
  let floor = 0;
  for (const { step, parts } of steps) {
    if (!parts.length) continue;
    const own = middle(parts.map((p) => p.at));
    const key = step.approach.join();
    const n = (seen.get(key) ?? -1) + 1;
    seen.set(key, n);
    const up = step.approach[2] > 0.5;
    if (up) floor = n;
    const away = (up ? n : n + 1) * LAYER * size;
    const lift = up ? 0 : floor * LAYER * size;
    const placed = parts.map((p): Placed => {
      const shift = (i: Axis): number =>
        (p.at[i] - own[i]) * PART_SPREAD[i] + (own[i] - mid[i]) * STEP_SPREAD[i] + step.approach[i] * away;
      return { ...p, shift: [shift(0), shift(1), shift(2) + lift] };
    });
    unstack(placed, step.approach, STACK_GAP * size);
    for (const p of placed) out.set(p.name, p.shift);
  }
  return out;
}
