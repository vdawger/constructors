export const FORMAT = "rocking-rigs.guide/1";

export type Vec3 = readonly [number, number, number];
export type Category = "electronics" | "hardware" | "printed" | "wood" | "tpu";
export type Kind = "board" | "chassis" | "addon";

export type Move = { readonly step: number; readonly offset: Vec3 };

export type Body = {
  readonly name: string;
  readonly group: string;
  readonly color: string;
  readonly label: string;
  readonly category: Category;
  readonly moves: readonly Move[];
};

export type Step = {
  readonly caption: string;
  readonly parts: readonly string[];
  readonly carry: readonly string[];
  readonly onCar: boolean;
};

export type Guide = {
  readonly id: string;
  readonly title: string;
  readonly kind: Kind;
  readonly model: string;
  readonly base: readonly string[];
  readonly bodies: ReadonlyMap<string, Body>;
  readonly steps: readonly Step[];
};

export type GuideEntry = { readonly id: string; readonly title: string; readonly kind: Kind; readonly steps: number };

export type Index = { readonly source: string; readonly generated: string; readonly guides: readonly GuideEntry[] };

const CATEGORIES: readonly Category[] = ["electronics", "hardware", "printed", "wood", "tpu"];
const KINDS: readonly Kind[] = ["board", "chassis", "addon"];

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

export function parseGuide(raw: unknown): Guide {
  const o = obj(raw, "guide");
  checkFormat(o, "guide");
  const id = str(o["id"], "id");
  const steps: Step[] = arr(o["steps"], "steps").map((s, i) => {
    const at = `${id}.steps[${i}]`;
    const e = obj(s, at);
    return {
      caption: str(e["caption"], `${at}.caption`),
      parts: strings(e["parts"], `${at}.parts`),
      carry: strings(e["carry"], `${at}.carry`),
      onCar: bool(e["onCar"], `${at}.onCar`),
    };
  });
  const bodies = new Map<string, Body>();
  for (const [name, b] of Object.entries(obj(o["bodies"], "bodies"))) {
    const at = `${id}.bodies.${name}`;
    const e = obj(b, at);
    const moves = arr(e["moves"], `${at}.moves`).map((m, j) => {
      const a = arr(m, `${at}.moves[${j}]`);
      const step = num(a[0], `${at}.moves[${j}]`);
      if (!Number.isInteger(step) || step < 0 || step >= steps.length) {
        throw new FormatError(`${at}.moves[${j}]: step ${step} is out of range`);
      }
      return { step, offset: vec3(a.slice(1), `${at}.moves[${j}]`) };
    });
    bodies.set(name, {
      name,
      group: str(e["group"], `${at}.group`),
      color: str(e["color"], `${at}.color`),
      label: str(e["label"], `${at}.label`),
      category: oneOf(e["category"], CATEGORIES, `${at}.category`),
      moves,
    });
  }
  const base = strings(o["base"], "base");
  for (const n of [...base, ...steps.flatMap((s) => [...s.parts, ...s.carry])]) {
    if (!bodies.has(n)) throw new FormatError(`${id}: '${n}' is used but not listed in bodies`);
  }
  return {
    id,
    title: str(o["title"], "title"),
    kind: oneOf(o["kind"], KINDS, "kind"),
    model: str(o["model"], "model"),
    base,
    bodies,
    steps,
  };
}
