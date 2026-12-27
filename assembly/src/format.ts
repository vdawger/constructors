export const FORMAT = "rocking-rigs.guide/4";

export type Vec3 = readonly [number, number, number];
type Pair = readonly [number, number];
export type Category = "electronics" | "hardware" | "printed" | "wood" | "tpu";
export type Kind = "chassis" | "addon";

export type Move = { readonly step: number; readonly offset: Vec3 };
export type Demo = Move & { readonly out: boolean };

export type Body = {
  readonly name: string;
  readonly color: string;
  readonly moves: readonly Move[];
  readonly demos: readonly Demo[];
};

export type Part = {
  readonly n: number;
  readonly label: string;
  readonly category: Category;
  readonly color: string;
  readonly size: readonly number[];
  readonly round: boolean;
  readonly face: Vec3;
  readonly pair: boolean;
  readonly pieces: readonly (readonly string[])[];
};

export type View = {
  readonly at: Vec3;
  readonly r: number;
  readonly look: Vec3;
  readonly solid: readonly string[];
  readonly ghost: readonly string[];
  readonly glow: readonly string[];
};
export type Note = { readonly text: string; readonly at: Vec3 };

export type GlueKind = "wood" | "epoxy";
export type Film = { readonly axis: 0 | 1 | 2; readonly at: number; readonly from: Pair; readonly to: Pair };
export type Glue = {
  readonly on: string;
  readonly to: string;
  readonly kind: GlueKind;
  readonly films: readonly Film[];
};

export type Step = {
  readonly caption: string;
  readonly parts: readonly string[];
  readonly carry: readonly string[];
  readonly onCar: boolean;
  readonly demo: readonly string[];
  readonly view: View | null;
  readonly notes: readonly Note[];
  readonly glue: readonly Glue[];
  readonly extra: readonly string[];
};

export type Guide = {
  readonly id: string;
  readonly title: string;
  readonly kind: Kind;
  readonly model: string;
  readonly base: readonly string[];
  readonly parts: readonly Part[];
  readonly partOf: ReadonlyMap<string, Part>;
  readonly bodies: ReadonlyMap<string, Body>;
  readonly steps: readonly Step[];
};

export type GuideEntry = { readonly id: string; readonly title: string; readonly kind: Kind; readonly steps: number };

export type Index = { readonly source: string; readonly generated: string; readonly guides: readonly GuideEntry[] };

const CATEGORIES: readonly Category[] = ["electronics", "hardware", "printed", "wood", "tpu"];
const KINDS: readonly Kind[] = ["chassis", "addon"];
export const GLUES: readonly GlueKind[] = ["wood", "epoxy"];

const LIFT = 0.04;

export class FormatError extends Error {}

type Obj = Readonly<Record<string, unknown>>;

function obj(v: unknown, at: string): Obj {
  if (typeof v !== "object" || v === null || Array.isArray(v)) throw new FormatError(`${at}: expected an object`);
  return v as Obj;
}

function str(v: unknown, at: string): string {
  if (typeof v !== "string") throw new FormatError(`${at}: expected a string`);
  return v;
}

function num(v: unknown, at: string): number {
  if (typeof v !== "number" || !Number.isFinite(v)) throw new FormatError(`${at}: expected a number`);
  return v;
}

function bool(v: unknown, at: string): boolean {
  if (typeof v !== "boolean") throw new FormatError(`${at}: expected true or false`);
  return v;
}

function arr(v: unknown, at: string): readonly unknown[] {
  if (!Array.isArray(v)) throw new FormatError(`${at}: expected an array`);
  return v;
}

function oneOf<T extends string>(v: unknown, options: readonly T[], at: string): T {
  const s = str(v, at);
  const hit = options.find((o) => o === s);
  if (hit === undefined) throw new FormatError(`${at}: '${s}' is not one of ${options.join(", ")}`);
  return hit;
}

function vec3(v: unknown, at: string): Vec3 {
  const a = arr(v, at);
  if (a.length !== 3) throw new FormatError(`${at}: expected 3 numbers`);
  return [num(a[0], at), num(a[1], at), num(a[2], at)];
}

function strings(v: unknown, at: string): readonly string[] {
  return arr(v, at).map((x, i) => str(x, `${at}[${i}]`));
}

function checkFormat(o: Obj, at: string): void {
  const f = str(o["format"], `${at}.format`);
  if (f !== FORMAT) throw new FormatError(`${at}: format '${f}', this app reads '${FORMAT}'. Rebuild the content.`);
}

export function parseIndex(raw: unknown): Index {
  const o = obj(raw, "guides.json");
  checkFormat(o, "guides.json");
  const guides = arr(o["guides"], "guides").map((g, i) => {
    const e = obj(g, `guides[${i}]`);
    return {
      id: str(e["id"], `guides[${i}].id`),
      title: str(e["title"], `guides[${i}].title`),
      kind: oneOf(e["kind"], KINDS, `guides[${i}].kind`),
      steps: num(e["steps"], `guides[${i}].steps`),
    };
  });
  return { source: str(o["source"], "source"), generated: str(o["generated"], "generated"), guides };
}

function parseView(v: unknown, at: string): View | null {
  if (v === null) return null;
  const o = obj(v, at);
  return {
    at: vec3(o["at"], `${at}.at`),
    r: num(o["r"], `${at}.r`),
    look: vec3(o["look"], `${at}.look`),
    solid: strings(o["solid"], `${at}.solid`),
    ghost: strings(o["ghost"], `${at}.ghost`),
    glow: strings(o["glow"], `${at}.glow`),
  };
}

function parseFilm(v: unknown, at: string): Film {
  const a = arr(v, at).map((x) => num(x, at));
  const [axis, sign, level, u0, w0, u1, w1] = a;
  if (a.length !== 7 || (axis !== 0 && axis !== 1 && axis !== 2)) throw new FormatError(`${at}: not a glue patch`);
  return { axis, at: (level ?? 0) + (sign ?? 0) * LIFT, from: [u0 ?? 0, w0 ?? 0], to: [u1 ?? 0, w1 ?? 0] };
}

function parseGlue(v: unknown, at: string): Glue {
  const e = obj(v, at);
  const films = arr(e["films"], `${at}.films`).map((f, i) => parseFilm(f, `${at}.films[${i}]`));
  if (!films.length) throw new FormatError(`${at}: a glued joint needs at least one patch`);
  return {
    on: str(e["on"], `${at}.on`),
    to: str(e["to"], `${at}.to`),
    kind: oneOf(e["kind"], GLUES, `${at}.kind`),
    films,
  };
}

function parseStep(v: unknown, at: string): Step {
  const e = obj(v, at);
  return {
    caption: str(e["caption"], `${at}.caption`),
    parts: strings(e["parts"], `${at}.parts`),
    carry: strings(e["carry"], `${at}.carry`),
    onCar: bool(e["onCar"], `${at}.onCar`),
    demo: strings(e["demo"], `${at}.demo`),
    view: parseView(e["view"], `${at}.view`),
    notes: arr(e["notes"], `${at}.notes`).map((n, i) => {
      const o = obj(n, `${at}.notes[${i}]`);
      return { text: str(o["text"], `${at}.notes[${i}].text`), at: vec3(o["at"], `${at}.notes[${i}].at`) };
    }),
    glue: arr(e["glue"], `${at}.glue`).map((g, i) => parseGlue(g, `${at}.glue[${i}]`)),
    extra: strings(e["extra"], `${at}.extra`),
  };
}

function parsePart(v: unknown, at: string): Part {
  const e = obj(v, at);
  const pieces = arr(e["pieces"], `${at}.pieces`).map((p, i) => strings(p, `${at}.pieces[${i}]`));
  if (!pieces.length || pieces.some((p) => !p.length)) throw new FormatError(`${at}: a part needs at least one body`);
  return {
    n: num(e["n"], `${at}.n`),
    label: str(e["label"], `${at}.label`),
    category: oneOf(e["category"], CATEGORIES, `${at}.category`),
    color: str(e["color"], `${at}.color`),
    size: arr(e["size"], `${at}.size`).map((x) => num(x, `${at}.size`)),
    round: bool(e["round"], `${at}.round`),
    face: vec3(e["face"], `${at}.face`),
    pair: bool(e["pair"], `${at}.pair`),
    pieces,
  };
}

function parseMove(v: unknown, steps: number, at: string): Move {
  const a = arr(v, at);
  const step = num(a[0], at);
  if (!Number.isInteger(step) || step < 0 || step >= steps)
    throw new FormatError(`${at}: step ${step} is out of range`);
  return { step, offset: vec3(a.slice(1, 4), at) };
}

export function parseGuide(raw: unknown): Guide {
  const o = obj(raw, "guide");
  checkFormat(o, "guide");
  const id = str(o["id"], "id");
  const steps = arr(o["steps"], "steps").map((s, i) => parseStep(s, `${id}.steps[${i}]`));
  const bodies = new Map<string, Body>();
  for (const [name, b] of Object.entries(obj(o["bodies"], "bodies"))) {
    const at = `${id}.bodies.${name}`;
    const e = obj(b, at);
    bodies.set(name, {
      name,
      color: str(e["color"], `${at}.color`),
      moves: arr(e["moves"], `${at}.moves`).map((m, j) => parseMove(m, steps.length, `${at}.moves[${j}]`)),
      demos: arr(e["demos"], `${at}.demos`).map((m, j) => {
        const where = `${at}.demos[${j}]`;
        return { ...parseMove(m, steps.length, where), out: bool(arr(m, where)[4], where) };
      }),
    });
  }
  const base = strings(o["base"], "base");
  const parts = arr(o["parts"], "parts").map((p, i) => parsePart(p, `${id}.parts[${i}]`));
  const partOf = new Map(parts.flatMap((p) => p.pieces.flat().map((b) => [b, p] as const)));
  const used = steps.flatMap((s) => [
    ...s.parts,
    ...s.carry,
    ...s.demo,
    ...s.glue.flatMap((g) => [g.on, g.to]),
    ...(s.view ? [...s.view.solid, ...s.view.ghost, ...s.view.glow] : []),
  ]);
  for (const n of [...base, ...used, ...partOf.keys()]) {
    if (!bodies.has(n)) throw new FormatError(`${id}: '${n}' is used but not listed in bodies`);
  }
  for (const n of steps.flatMap((s) => s.parts)) {
    if (!partOf.has(n)) throw new FormatError(`${id}: '${n}' is placed but belongs to no part`);
  }
  return {
    id,
    title: str(o["title"], "title"),
    kind: oneOf(o["kind"], KINDS, "kind"),
    model: str(o["model"], "model"),
    base,
    parts,
    partOf,
    bodies,
    steps,
  };
}
