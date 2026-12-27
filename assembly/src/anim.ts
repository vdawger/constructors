import type { Body, Guide, Vec3 } from "./format.ts";

export const STEP_SECONDS = 1.4;

export function ease(u: number): number {
  const t = Math.min(1, Math.max(0, u));
  return t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2;
}

export function firstStep(b: Body): number {
  return b.moves.length ? Math.min(...b.moves.map((m) => m.step)) : -1;
}

function onBenchAt(g: Guide, b: Body, step: number): boolean {
  return b.moves.some((m) => m.step > step && !g.steps[m.step]?.onCar);
}

export function visibleAt(g: Guide, b: Body, step: number): boolean {
  if (b.demos.some((d) => d.step === step)) return true;
  if (firstStep(b) > step) return false;
  const built = builtAt(g, step);
  const bench =
    built.length > 0 &&
    built.every((n) => {
      const a = g.bodies.get(n);
      return a !== undefined && onBenchAt(g, a, step);
    });
  return onBenchAt(g, b, step) === bench;
}

export function offsetAt(b: Body, step: number, u: number): Vec3 {
  const k = 1 - ease(u);
  const demo = b.demos.find((d) => d.step === step);
  if (demo) {
    const w = demo.out ? 1 - k : k;
    return [demo.offset[0] * w, demo.offset[1] * w, demo.offset[2] * w];
  }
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

function builtAt(g: Guide, step: number): readonly string[] {
  const s = g.steps[step];
  return s ? [...s.parts, ...s.carry] : [];
}

export function activeAt(g: Guide, step: number): ReadonlySet<string> {
  return new Set([...builtAt(g, step), ...(g.steps[step]?.demo ?? [])]);
}

export type Way = { readonly dir: Vec3; readonly dist: number; readonly names: readonly string[] };

export function waysAt(g: Guide, step: number): readonly Way[] {
  const ways = new Map<string, { dir: Vec3; dist: number; names: string[] }>();
  for (const name of activeAt(g, step)) {
    const b = g.bodies.get(name);
    const m = b?.demos.find((v) => v.step === step && !v.out) ?? b?.moves.find((v) => v.step === step);
    if (!m) continue;
    const [x, y, z] = m.offset;
    const dist = Math.hypot(x, y, z);
    if (dist === 0) continue;
    const dir: Vec3 = [x / dist, y / dist, z / dist];
    const key = dir.map((v) => v.toFixed(3)).join();
    const way = ways.get(key);
    if (way) {
      way.names.push(name);
      way.dist = Math.max(way.dist, dist);
    } else ways.set(key, { dir, dist, names: [name] });
  }
  return [...ways.values()];
}

export function meanWay(ways: readonly Way[]): Vec3 {
  const at = (i: Axis): number => ways.reduce((sum, w) => sum + w.dir[i], 0) / Math.max(ways.length, 1);
  return [at(0), at(1), at(2)];
}

const PART_SPREAD: Vec3 = [1.1, 1.0, 1.1];
const STEP_SPREAD: Vec3 = [0.7, 0, 0];
const LAYER = 0.25;
const COAXIAL = 1;
const STACK_GAP = 0.03;
const BENCH_SPAN = 0.7;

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

function unstack(parts: readonly Placed[], ways: readonly Way[], gap: number): void {
  const approach = meanWay(ways);
  const held = (p: Placed): boolean => !ways.some((w) => w.names.includes(p.name));
  for (const axis of AXES) {
    for (const group of coaxialGroups(parts, axis)) {
      const order = stackOrder(group, axis, group.some(held) ? -approach[axis] : approach[axis]);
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

type Unit = {
  readonly names: ReadonlySet<string>;
  readonly dir: Vec3;
  readonly before: number;
  readonly box: Extent;
  readonly layer: number;
  readonly lift: number;
};

function union(boxes: readonly Extent[]): Extent {
  const lo = (i: Axis): number => Math.min(...boxes.map((b) => b.min[i]));
  const hi = (i: Axis): number => Math.max(...boxes.map((b) => b.max[i]));
  return { min: [lo(0), lo(1), lo(2)], max: [hi(0), hi(1), hi(2)] };
}

function overlap(a: Extent, b: Extent, axes: readonly Axis[]): boolean {
  return axes.every((i) => a.min[i] < b.max[i] && b.min[i] < a.max[i]);
}

function nextMove(b: Body | undefined, step: number): number {
  return Math.min(Number.POSITIVE_INFINITY, ...(b?.moves ?? []).flatMap((m) => (m.step > step ? [m.step] : [])));
}

function unitsOf(g: Guide, boxes: ReadonlyMap<string, Extent>): readonly Unit[] {
  const units: Unit[] = [];
  g.steps.forEach((_, step) => {
    const groups = new Map<string, { dir: Vec3; reach: number; before: number; names: string[] }>();
    for (const name of builtAt(g, step)) {
      const b = g.bodies.get(name);
      const o = b?.moves.find((m) => m.step === step)?.offset;
      if (!o || !boxes.has(name)) continue;
      const reach = Math.hypot(...o);
      const dir: Vec3 = reach ? [o[0] / reach, o[1] / reach, o[2] / reach] : [0, 0, 0];
      const key = o.join();
      const group = groups.get(key);
      if (group) group.names.push(name);
      else groups.set(key, { dir, reach, before: nextMove(b, step), names: [name] });
    }
    for (const { dir, before, names } of [...groups.values()].sort((p, q) => p.reach - q.reach)) {
      const box = union(names.flatMap((n) => boxes.get(n) ?? []));
      const across = AXES.filter((i) => Math.abs(dir[i]) < 0.5);
      const others = units.filter((u) => u.before === before && !names.some((n) => u.names.has(n)));
      const under = others.filter((u) => overlap(u.box, box, across));
      const up = dir[2] > 0.5;
      const inline = under.filter((u) => u.dir.every((v, i) => Math.abs(v - (dir[i] ?? 0)) < 0.01));
      const touching = others.filter((u) => overlap(u.box, box, AXES));
      units.push({
        names: new Set(names),
        dir,
        before,
        box,
        layer: up ? 0 : 1 + Math.max(0, ...inline.map((u) => u.layer)),
        lift: up ? 1 + Math.max(-1, ...under.map((u) => u.lift)) : Math.max(0, ...touching.map((u) => u.lift)),
      });
    }
  });
  return units;
}

export function explodedOffsets(g: Guide, bodies: ReadonlyMap<string, Extent>): ReadonlyMap<string, Vec3> {
  const pieces = g.parts.flatMap((p) => p.pieces);
  const boxes = new Map(
    pieces.flatMap((names) =>
      names[0] ? [[names[0], union(names.flatMap((n) => bodies.get(n) ?? []))] as const] : [],
    ),
  );
  const moved = pieceOffsets(g, boxes);
  return new Map(
    pieces.flatMap((names) => {
      const off = names[0] ? moved.get(names[0]) : undefined;
      return off ? names.map((n) => [n, off] as const) : [];
    }),
  );
}

function pieceOffsets(g: Guide, boxes: ReadonlyMap<string, Extent>): ReadonlyMap<string, Vec3> {
  const units = unitsOf(g, boxes);
  const spans = new Map<number, number>();
  for (const before of new Set(units.map((u) => u.before))) {
    const whole = union(units.filter((u) => u.before === before).map((u) => u.box));
    spans.set(before, Math.max(...AXES.map((i) => whole.max[i] - whole.min[i])));
  }
  const steps = g.steps.map((s) =>
    s.parts.flatMap((name) => {
      const box = boxes.get(name);
      return box ? [{ name, box, at: centre(box) }] : [];
    }),
  );
  const all = steps.flat().map((p) => p.at);
  const mid = middle(all);
  const size = Math.max(0, ...spans.values());
  const out = new Map<string, Vec3>();
  steps.forEach((parts, step) => {
    if (!parts.length) return;
    const own = middle(parts.map((p) => p.at));
    const placed = parts.map((p): Placed => {
      const shift = (i: Axis): number =>
        units
          .filter((u) => u.names.has(p.name))
          .reduce(
            (sum, u) =>
              sum +
              (u.dir[i] * u.layer + (i === 2 ? u.lift : 0)) *
                LAYER *
                Math.max(spans.get(u.before) ?? 0, BENCH_SPAN * size),
            (p.at[i] - own[i]) * PART_SPREAD[i] + (own[i] - mid[i]) * STEP_SPREAD[i],
          );
      return { ...p, shift: [shift(0), shift(1), shift(2)] };
    });
    unstack(placed, waysAt(g, step), STACK_GAP * size);
    for (const p of placed) out.set(p.name, p.shift);
  });
  return out;
}
