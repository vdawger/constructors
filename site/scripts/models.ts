import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { type Document, type Node as GltfNode, Logger, NodeIO } from "@gltf-transform/core";
import { EXTMeshoptCompression, KHRMeshQuantization } from "@gltf-transform/extensions";
import { dedup, meshopt, prune, weld } from "@gltf-transform/functions";
import { MeshoptEncoder } from "meshoptimizer";

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = resolve(SITE, "..");
const CAD = join(ROOT, "cad", "solidcraft");
const DESIGNS = join(CAD, "designs");
const SHEETS = join(CAD, "laser", "sheets");
const OUT_MODELS = join(SITE, "public", "models");
const CLI = process.env["SOLIDCRAFT_CLI"] ?? "/Users/willviana/code/solidcraft/target/release/solidcraft-cli";
const CHORD_MM = 0.3;
const SELF = fileURLToPath(import.meta.url);

type Clip = { clip: string; seconds: number; study: string };

type Camera = { target: [number, number, number]; yaw: number; pitch: number; distance: number };

type ModelSpec = {
  out: string;
  design: string;
  keep: "all" | "addon" | readonly string[];
  clips: readonly Clip[];
};

type PosterSpec = { out: string; design: string; camera: Camera };

type Pose = { origin: number[]; x: number[]; y: number[]; z: number[] };
type Sample = { positions: { occurrence: string; pose: Pose }[] };
type StudyInfo = { name: string; steps: number };

const ADDONS = [
  { id: "loader", seconds: 2.6 },
  { id: "dump", seconds: 2.4 },
  { id: "combo", seconds: 4.5 },
  { id: "forklift", seconds: 2.6 },
  { id: "grabber", seconds: 3.2 },
] as const;

const MODELS: readonly ModelSpec[] = [
  {
    out: "skateboard",
    design: "skateboard.sc",
    keep: "all",
    clips: [{ clip: "build", study: "Build skateboard", seconds: 14 }],
  },
  {
    out: "tracks",
    design: "skateboard_tracked.sc",
    keep: ["track_left:1", "track_right:1", "wheels_left:1", "wheels_right:1"],
    clips: [],
  },
  ...ADDONS.map(
    (a): ModelSpec => ({
      out: a.id,
      design: `vehicle_${a.id}.sc`,
      keep: "addon",
      clips: [{ clip: "action", study: "Travel", seconds: a.seconds }],
    }),
  ),
  { out: "remote", design: "remote.sc", keep: "all", clips: [] },
];

const deg = Math.PI / 180;
const POSTERS: readonly PosterSpec[] = [
  ...ADDONS.map(
    (a): PosterSpec => ({
      out: a.id,
      design: `vehicle_${a.id}.sc`,
      camera: { target: [25, 0, 44], yaw: 215 * deg, pitch: 22 * deg, distance: 310 },
    }),
  ),
  {
    out: "skateboard",
    design: "skateboard.sc",
    camera: { target: [0, 0, 22], yaw: 140 * deg, pitch: 26 * deg, distance: 250 },
  },
  {
    out: "remote",
    design: "remote.sc",
    camera: { target: [0, 0, 10], yaw: 0, pitch: 55 * deg, distance: 190 },
  },
];

const PCB =
  /^(pcb|pcb_.*|pogo_.*|led_\d+|ch_button|power_switch|cell_clip_.*|remote_(pcb|silk_.*|module|switch_.*|led_.*|slide))$/;
const BOUGHT = /(^n20_|^cell_\d|_screw$|_screw_|_bolt_|^remote_(cell_.*|battery_holder|bolt_.*))/;
const PLY_COLORS = new Set(["#e3c99a", "#cfae78"]);

function fail(message: string): never {
  console.error(`models: ${message}`);
  process.exit(1);
}

function cli(args: string[]): string {
  try {
    return execFileSync(CLI, args, { encoding: "utf8", maxBuffer: 256 * 1024 * 1024 });
  } catch (e) {
    const err = e as { stderr?: string };
    return fail(
      `solidcraft-cli ${args.slice(0, 4).join(" ")} failed: ${(err.stderr ?? String(e)).slice(-1500)}`,
    );
  }
}

function isRecord(v: unknown): v is Record<string, unknown> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

function numbers(v: unknown, n: number, where: string): number[] {
  if (!Array.isArray(v) || v.length !== n || !v.every((x) => typeof x === "number")) {
    return fail(`${where}: expected ${n} numbers`);
  }
  return v as number[];
}

function parseSamples(raw: unknown, where: string): Sample[] {
  if (!isRecord(raw) || !Array.isArray(raw["samples"])) return fail(`${where}: no samples`);
  return raw["samples"].map((s, i): Sample => {
    if (!isRecord(s) || !Array.isArray(s["positions"])) return fail(`${where}: sample ${i} has no positions`);
    return {
      positions: s["positions"].map((p) => {
        if (!isRecord(p) || typeof p["occurrence"] !== "string" || !isRecord(p["pose"])) {
          return fail(`${where}: bad position in sample ${i}`);
        }
        const pose = p["pose"];
        return {
          occurrence: p["occurrence"],
          pose: {
            origin: numbers(pose["origin"], 3, where),
            x: numbers(pose["x"], 3, where),
            y: numbers(pose["y"], 3, where),
            z: numbers(pose["z"], 3, where),
          },
        };
      }),
    };
  });
}

function parseStudies(raw: unknown, where: string): StudyInfo[] {
  if (!isRecord(raw) || !Array.isArray(raw["studies"])) return fail(`${where}: no studies`);
  return raw["studies"].map((s) => {
    if (!isRecord(s) || typeof s["name"] !== "string" || typeof s["steps"] !== "number") {
      return fail(`${where}: bad study`);
    }
    return { name: s["name"], steps: s["steps"] };
  });
}

function parseOccurrences(raw: unknown, where: string): string[] {
  if (!isRecord(raw) || !Array.isArray(raw["components"])) return fail(`${where}: no components`);
  const out: string[] = [];
  for (const c of raw["components"]) {
    if (!isRecord(c) || !Array.isArray(c["occurrences"])) continue;
    for (const o of c["occurrences"]) {
      if (isRecord(o) && typeof o["name"] === "string") out.push(o["name"]);
    }
  }
  return out;
}

function quatFromBasis(x: number[], y: number[], z: number[]): [number, number, number, number] {
  const [m00 = 0, m10 = 0, m20 = 0] = x;
  const [m01 = 0, m11 = 0, m21 = 0] = y;
  const [m02 = 0, m12 = 0, m22 = 0] = z;
  const trace = m00 + m11 + m22;
  let q: [number, number, number, number];
  if (trace > 0) {
    const s = 0.5 / Math.sqrt(trace + 1);
    q = [(m21 - m12) * s, (m02 - m20) * s, (m10 - m01) * s, 0.25 / s];
  } else if (m00 > m11 && m00 > m22) {
    const s = 2 * Math.sqrt(1 + m00 - m11 - m22);
    q = [0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s];
  } else if (m11 > m22) {
    const s = 2 * Math.sqrt(1 + m11 - m00 - m22);
    q = [(m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s];
  } else {
    const s = 2 * Math.sqrt(1 + m22 - m00 - m11);
    q = [(m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s];
  }
  const len = Math.hypot(...q);
  return [q[0] / len, q[1] / len, q[2] / len, q[3] / len];
}

function samplesFor(design: string, clip: Clip, work: string): Sample[] {
  const info = parseStudies(JSON.parse(cli(["exec", "--in", design, "motion.list", "{}"])), design).find(
    (s) => s.name === clip.study,
  );
  if (!info) return fail(`${basename(design)} has no motion study "${clip.study}"`);
  const path = join(work, `${basename(design, ".sc")}_${clip.clip}.json`);
  const samples = Math.min(info.steps * 2 + 1, 181);
  cli(["exec", "--in", design, "motion.export", JSON.stringify({ study: clip.study, samples, path })]);
  return parseSamples(JSON.parse(readFileSync(path, "utf8")), path);
}

function addClip(
  doc: Document,
  name: string,
  seconds: number,
  samples: Sample[],
  nodes: Map<string, GltfNode>,
) {
  const buffer = doc.getRoot().listBuffers()[0] ?? doc.createBuffer();
  const n = samples.length;
  const times = new Float32Array(n).map((_, i) => (seconds * i) / Math.max(1, n - 1));
  const input = doc.createAccessor(`${name}_t`).setType("SCALAR").setArray(times).setBuffer(buffer);
  const anim = doc.createAnimation(name);
  const tracks = new Map<string, { t: Float32Array; r: Float32Array; moves: boolean }>();
  samples.forEach((s, i) => {
    for (const p of s.positions) {
      if (!nodes.has(p.occurrence)) continue;
      let track = tracks.get(p.occurrence);
      if (!track) {
        track = { t: new Float32Array(n * 3), r: new Float32Array(n * 4), moves: false };
        tracks.set(p.occurrence, track);
      }
      const q = quatFromBasis(p.pose.x, p.pose.y, p.pose.z);
      track.t.set(p.pose.origin, i * 3);
      track.r.set(q, i * 4);
      if (Math.hypot(...p.pose.origin) > 1e-4 || Math.abs(q[3]) < 1 - 1e-9) track.moves = true;
    }
  });
  for (const [occ, track] of tracks) {
    const node = nodes.get(occ);
    if (!node || !track.moves) continue;
    for (const [path, type, array] of [
      ["translation", "VEC3", track.t],
      ["rotation", "VEC4", track.r],
    ] as const) {
      const output = doc
        .createAccessor(`${name}_${occ}_${path}`)
        .setType(type)
        .setArray(array)
        .setBuffer(buffer);
      const sampler = doc
        .createAnimationSampler()
        .setInput(input)
        .setOutput(output)
        .setInterpolation("LINEAR");
      const channel = doc
        .createAnimationChannel()
        .setTargetNode(node)
        .setTargetPath(path)
        .setSampler(sampler);
      anim.addSampler(sampler).addChannel(channel);
    }
  }
}

function srgbHex(c: number[]): string {
  return `#${c
    .slice(0, 3)
    .map((v) => {
      const s = v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055;
      return Math.round(Math.min(1, Math.max(0, s)) * 255)
        .toString(16)
        .padStart(2, "0");
    })
    .join("")}`;
}

function kindOf(name: string, color: string): string {
  if (PCB.test(name)) return "pcb";
  if (BOUGHT.test(name)) return "bought";
  if (PLY_COLORS.has(color)) return "ply";
  return "print";
}

function stale(out: string, inputs: string[]): boolean {
  if (!existsSync(out)) return true;
  const t = statSync(out).mtimeMs;
  return inputs.some((i) => statSync(i).mtimeMs > t);
}

async function buildModel(io: NodeIO, spec: ModelSpec, skateOccurrences: Set<string>, work: string) {
  const design = join(DESIGNS, spec.design);
  const out = join(OUT_MODELS, `${spec.out}.glb`);
  if (!stale(out, [design, SELF])) return;
  const raw = join(work, `${spec.out}_raw.glb`);
  cli(["exec", "--in", design, "file.export", JSON.stringify({ path: raw, chord: CHORD_MM })]);
  const doc = await io.read(raw);
  doc.setLogger(new Logger(Logger.Verbosity.WARN));
  const scene = doc.getRoot().listScenes()[0];
  const top = scene?.listChildren()[0];
  if (!scene || !top) return fail(`${spec.design}: empty glb`);
  top.setName(spec.out);
  const occurrences = new Map<string, GltfNode>();
  for (const child of top.listChildren()) {
    const name = child.getName();
    const keep =
      spec.keep === "all" ||
      (spec.keep === "addon" ? !skateOccurrences.has(name) : spec.keep.includes(name)) ||
      !name.includes(":");
    if (!keep) {
      for (const n of child.listChildren()) n.dispose();
      child.dispose();
      continue;
    }
    if (name.includes(":")) occurrences.set(name, child);
  }
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    const material = mesh.listPrimitives()[0]?.getMaterial();
    const color = srgbHex(material?.getBaseColorFactor() ?? [1, 1, 1, 1]);
    node.setExtras({ kind: kindOf(node.getName() || mesh.getName(), color) });
    if (!node.getName()) node.setName(mesh.getName());
  }
  for (const material of doc.getRoot().listMaterials()) {
    material.setName(srgbHex(material.getBaseColorFactor()));
  }
  for (const clip of spec.clips) {
    addClip(doc, clip.clip, clip.seconds, samplesFor(design, clip, work), occurrences);
  }
  await MeshoptEncoder.ready;
  await doc.transform(
    prune(),
    dedup(),
    weld(),
    meshopt({ encoder: MeshoptEncoder, level: "medium", quantizePosition: 14, quantizeNormal: 8 }),
  );
  await io.write(out, doc);
  console.log(`models: ${spec.out}.glb ${(statSync(out).size / 1024).toFixed(0)} KB`);
}

function buildPoster(spec: PosterSpec, work: string) {
  const design = join(DESIGNS, spec.design);
  const out = join(OUT_MODELS, `${spec.out}.webp`);
  if (!stale(out, [design, SELF])) return;
  const png = join(work, `${spec.out}.png`);
  cli([
    "snapshot",
    design,
    "--out",
    png,
    "--width",
    "1200",
    "--height",
    "800",
    "--camera",
    JSON.stringify(spec.camera),
    "--transparent",
    "--no-grid",
    "--no-axes",
  ]);
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", png, "-c:v", "libwebp", "-quality", "82", out]);
  console.log(`models: ${spec.out}.webp ${(statSync(out).size / 1024).toFixed(0)} KB`);
}

const BUILD = join(CAD, "build");

// Product posters for the SKUs that are only part of a design (or a composed scene):
// same 1200x800 transparent SolidCraft snapshot and webp quality as POSTERS.
type ProductPosterSpec = {
  out: string;
  design: string;
  camera: Camera;
  // Designs inserted before snapshotting, e.g. the crate with its blocks beside the bridge.
  insert?: readonly { path: string; translate: [number, number, number] }[];
  // Keep only bodies whose name starts with one of these prefixes; everything else is hidden.
  keepPrefixes?: readonly string[];
  // Keep only these bodies (by name).
  keepNames?: readonly string[];
};

const PRODUCT_POSTERS: readonly ProductPosterSpec[] = [
  {
    out: "playground",
    design: join(DESIGNS, "playground_bridge.sc"),
    camera: { target: [25, 45, -18], yaw: -42 * deg, pitch: 30 * deg, distance: 700 },
    insert: [{ path: join(BUILD, "forklift_crate.sc"), translate: [-92, 140, -43] }],
    keepPrefixes: ["pg_", "cargo_"],
  },
  {
    out: "playground-plateau",
    design: join(BUILD, "playground_plateau.sc"),
    camera: { target: [-120, 0, 10], yaw: 140 * deg, pitch: 30 * deg, distance: 780 },
  },
  {
    out: "base-board",
    design: join(DESIGNS, "skateboard.sc"),
    camera: { target: [0, 0, 10], yaw: 140 * deg, pitch: 40 * deg, distance: 200 },
    keepNames: [
      "pcb",
      "n20_left",
      "n20_right",
      "motor_bridge_rear",
      "n20_aux",
      "aux_motor_cradle",
      "pogo_left_a",
      "pogo_left_b",
      "pogo_right_a",
      "pogo_right_b",
      "pogo_aux_a",
      "pogo_aux_b",
      "cell_clip_0_left",
      "cell_clip_0_right",
      "cell_clip_1_left",
      "cell_clip_1_right",
      "cell_clip_2_left",
      "cell_clip_2_right",
      "led_0",
      "led_1",
      "led_2",
      "led_3",
      "ch_button",
      "power_switch",
      "pcb_ic_0",
      "pcb_ic_1",
      "pcb_ic_2",
      "pcb_ic_3",
      "pcb_ic_4",
      "pcb_radio",
    ],
  },
  {
    out: "tracks",
    design: join(DESIGNS, "skateboard_tracked.sc"),
    camera: { target: [0, 0, 22], yaw: 140 * deg, pitch: 26 * deg, distance: 250 },
    keepPrefixes: ["track_link_", "sprocket_"],
  },
];

function bodyNames(design: string): string[] {
  const raw: unknown = JSON.parse(
    cli(["exec", "--in", design, "browser.find", JSON.stringify({ kinds: ["body"], limit: 1000 })]),
  );
  if (!isRecord(raw) || !Array.isArray(raw["found"])) return fail(`${basename(design)}: no body list`);
  return raw["found"].flatMap((f) => (isRecord(f) && typeof f["name"] === "string" ? [f["name"]] : []));
}

function buildProductPoster(spec: ProductPosterSpec, work: string) {
  const out = join(OUT_MODELS, `${spec.out}.webp`);
  const inputs = [spec.design, SELF, ...(spec.insert ?? []).map((i) => i.path)];
  for (const i of inputs)
    if (!existsSync(i)) fail(`missing ${i}: run python3 cad/solidcraft/build.py designs`);
  if (!stale(out, inputs)) return;
  const steps: unknown[] = (spec.insert ?? []).map((i) => ({
    command: "component.insert_design",
    params: { path: i.path, translate: i.translate },
  }));
  let design = spec.design;
  if (steps.length > 0) {
    design = join(work, `${spec.out}_scene.sc`);
    const script = join(work, `${spec.out}_insert.json`);
    writeFileSync(script, JSON.stringify(steps));
    cli(["run", script, "--in", spec.design, "--save", design]);
    steps.length = 0;
  }
  if (spec.keepPrefixes || spec.keepNames) {
    const hide = bodyNames(design).filter(
      (n) => !(spec.keepPrefixes ?? []).some((p) => n.startsWith(p)) && !(spec.keepNames ?? []).includes(n),
    );
    if (hide.length > 0)
      steps.push({ command: "browser.visibility", params: { items: hide, visible: false } });
  }
  const png = join(work, `${spec.out}.png`);
  const args = ["snapshot"];
  if (steps.length > 0) {
    const script = join(work, `${spec.out}_hide.json`);
    writeFileSync(script, JSON.stringify(steps));
    args.push(script, "--in", design);
  } else {
    args.push(design);
  }
  cli([
    ...args,
    "--out",
    png,
    "--width",
    "1200",
    "--height",
    "800",
    "--camera",
    JSON.stringify(spec.camera),
    "--transparent",
    "--no-grid",
    "--no-axes",
  ]);
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", png, "-c:v", "libwebp", "-quality", "82", out]);
  console.log(`models: ${spec.out}.webp ${(statSync(out).size / 1024).toFixed(0)} KB`);
}

function buildSheet() {
  const src = join(SHEETS, "skateboard_sheet1.svg");
  if (!existsSync(src)) fail(`missing ${src}: run python3 cad/solidcraft/build.py laser`);
  const out = join(OUT_MODELS, "skateboard_sheet.svg");
  if (!stale(out, [src, SELF])) return;
  const raw = readFileSync(src, "utf8");
  const xs: number[] = [];
  const ys: number[] = [];
  for (const m of raw.matchAll(/\b(x1|x2|cx)="([-\d.]+)"/g)) xs.push(Number(m[2]));
  for (const m of raw.matchAll(/\b(y1|y2|cy)="([-\d.]+)"/g)) ys.push(Number(m[2]));
  if (xs.length === 0 || ys.length === 0) fail(`${src} has no drawing`);
  const pad = 6;
  const x0 = Math.min(...xs) - pad;
  const y0 = Math.min(...ys) - pad;
  const w = Math.max(...xs) - Math.min(...xs) + 2 * pad;
  const h = Math.max(...ys) - Math.min(...ys) + 2 * pad;
  const svg = raw
    .replace(/<svg [^>]*>/, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${x0} ${y0} ${w} ${h}">`)
    .replace(/<rect [^>]*\/>/, "")
    .replace(
      /stroke="#ff0000" stroke-width="0\.1"/g,
      'stroke="#6b4320" stroke-width="0.9" stroke-linejoin="round"',
    )
    .replace(/stroke="#0000ff"/g, 'stroke="#a0703a"')
    .replace(/fill="#0000ff"/g, 'fill="#a0703a"');
  writeFileSync(out, svg);
}

async function main() {
  if (!existsSync(CLI))
    fail(`no solidcraft-cli at ${CLI}: build it (cad/solidcraft/README.md) or set SOLIDCRAFT_CLI`);
  for (const m of MODELS) {
    const d = join(DESIGNS, m.design);
    if (!existsSync(d)) fail(`missing ${d}: run python3 cad/solidcraft/build.py designs`);
  }
  mkdirSync(OUT_MODELS, { recursive: true });
  const work = mkdtempSync(join(tmpdir(), "rigmote-site-"));
  try {
    const skate = new Set(
      parseOccurrences(
        JSON.parse(
          cli(["exec", "--in", join(DESIGNS, "skateboard.sc"), "component.list", '{"compact":true}']),
        ),
        "skateboard.sc",
      ),
    );
    const io = new NodeIO()
      .registerExtensions([EXTMeshoptCompression, KHRMeshQuantization])
      .registerDependencies({ "meshopt.encoder": MeshoptEncoder });
    for (const spec of MODELS) await buildModel(io, spec, skate, work);
    for (const spec of POSTERS) buildPoster(spec, work);
    for (const spec of PRODUCT_POSTERS) buildProductPoster(spec, work);
    buildSheet();
  } finally {
    rmSync(work, { recursive: true, force: true });
  }
}

await main();
