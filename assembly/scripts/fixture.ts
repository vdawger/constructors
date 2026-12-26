import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT = resolve(HERE, "..", "fixture", "guides");
const FORMAT = "rocking-rigs.guide/1";

type Box = { name: string; min: [number, number, number]; max: [number, number, number]; color: string };

const BOXES: readonly Box[] = [
  { name: "pcb", min: [-60, -35, 0], max: [60, 35, 1.6], color: "#1e7a3c" },
  { name: "n20_left", min: [-40, 10, 1.6], max: [-15, 22, 12], color: "#c0392b" },
  { name: "n20_right", min: [-40, -22, 1.6], max: [-15, -10, 12], color: "#c0392b" },
  { name: "side_wall_left", min: [-62, 35, 0], max: [62, 38, 30], color: "#e3c99a" },
  { name: "side_wall_right", min: [-62, -38, 0], max: [62, -35, 30], color: "#e3c99a" },
  { name: "deck", min: [-62, -38, 30], max: [62, 38, 33], color: "#f2b705" },
  { name: "loader_saddle", min: [-30, -30, 33], max: [30, 30, 38], color: "#1f1f22" },
  { name: "loader_p_left_screw", min: [20, 30, 40], max: [23, 46, 43], color: "#9aa1ab" },
];

function srgbToLinear(c: number): number {
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

function glb(boxes: readonly Box[]): Buffer {
  const chunks: Buffer[] = [];
  const views: object[] = [];
  const accessors: object[] = [];
  const meshes: object[] = [];
  const materials: object[] = [];
  const nodes: object[] = [
    {
      name: "fixture",
      rotation: [-Math.SQRT1_2, 0, 0, Math.SQRT1_2],
      scale: [0.001, 0.001, 0.001],
      children: [] as number[],
    },
  ];
  let offset = 0;
  const add = (buf: Buffer, target: number): number => {
    views.push({ buffer: 0, byteOffset: offset, byteLength: buf.length, target });
    chunks.push(buf);
    offset += buf.length;
    return views.length - 1;
  };
  for (const b of boxes) {
    const [x0, y0, z0] = b.min;
    const [x1, y1, z1] = b.max;
    const corners = [
      [x0, y0, z0],
      [x1, y0, z0],
      [x1, y1, z0],
      [x0, y1, z0],
      [x0, y0, z1],
      [x1, y0, z1],
      [x1, y1, z1],
      [x0, y1, z1],
    ];
    const pos = Buffer.alloc(corners.length * 12);
    for (const [i, c] of corners.entries()) {
      for (const [j, v] of c.entries()) pos.writeFloatLE(v ?? 0, i * 12 + j * 4);
    }
    const tris = [
      0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7,
    ];
    const idx = Buffer.alloc(tris.length * 2);
    for (const [i, t] of tris.entries()) idx.writeUInt16LE(t, i * 2);
    const pv = add(pos, 34962);
    const iv = add(idx, 34963);
    accessors.push({ bufferView: pv, componentType: 5126, count: 8, type: "VEC3", min: b.min, max: b.max });
    accessors.push({ bufferView: iv, componentType: 5123, count: tris.length, type: "SCALAR" });
    const rgb = [1, 3, 5].map((k) => srgbToLinear(Number.parseInt(b.color.slice(k, k + 2), 16) / 255));
    materials.push({ pbrMetallicRoughness: { baseColorFactor: [...rgb, 1], metallicFactor: 0, roughnessFactor: 0.5 } });
    meshes.push({
      primitives: [
        {
          attributes: { POSITION: accessors.length - 2 },
          indices: accessors.length - 1,
          material: materials.length - 1,
        },
      ],
    });
    nodes.push({ name: b.name, mesh: meshes.length - 1 });
    (nodes[0] as { children: number[] }).children.push(nodes.length - 1);
  }
  const bin = Buffer.concat(chunks);
  const json = {
    asset: { version: "2.0" },
    scene: 0,
    scenes: [{ nodes: [0] }],
    nodes,
    meshes,
    materials,
    accessors,
    bufferViews: views,
    buffers: [{ byteLength: bin.length }],
  };
  const pad = (b: Buffer, fill: number): Buffer => Buffer.concat([b, Buffer.alloc((4 - (b.length % 4)) % 4, fill)]);
  const j = pad(Buffer.from(JSON.stringify(json)), 0x20);
  const d = pad(bin, 0);
  const head = Buffer.alloc(12);
  head.writeUInt32LE(0x46546c67, 0);
  head.writeUInt32LE(2, 4);
  head.writeUInt32LE(12 + 8 + j.length + 8 + d.length, 8);
  const jh = Buffer.alloc(8);
  jh.writeUInt32LE(j.length, 0);
  jh.writeUInt32LE(0x4e4f534a, 4);
  const dh = Buffer.alloc(8);
  dh.writeUInt32LE(d.length, 0);
  dh.writeUInt32LE(0x004e4942, 4);
  return Buffer.concat([head, jh, j, dh, d]);
}

type StepSpec = {
  caption: string;
  approach: [number, number, number];
  dist: number;
  parts: string[];
  carry?: string[];
  onCar?: boolean;
};

function guide(id: string, title: string, kind: string, base: string[], steps: StepSpec[]): object {
  const color = new Map(BOXES.map((b) => [b.name, b.color]));
  const bodies: Record<string, object> = {};
  const moves = new Map<string, number[][]>();
  steps.forEach((s, i) => {
    for (const n of [...s.parts, ...(s.carry ?? [])]) {
      moves.set(n, [...(moves.get(n) ?? []), [i, ...s.approach.map((v) => v * s.dist)]]);
    }
  });
  for (const n of [...base, ...steps.flatMap((s) => s.parts)]) {
    const label = n.endsWith("_screw") ? "M3 screw × 16 mm" : n.replace(/_/g, " ");
    bodies[n] = {
      group: n,
      color: color.get(n) ?? "#888888",
      label,
      category: n.endsWith("_screw") ? "hardware" : "printed",
      moves: moves.get(n) ?? [],
    };
  }
  return {
    format: FORMAT,
    id,
    title,
    kind,
    model: "fixture.glb",
    base,
    bodies,
    steps: steps.map((s) => ({ caption: s.caption, parts: s.parts, carry: s.carry ?? [], onCar: s.onCar ?? false })),
  };
}

const UP: [number, number, number] = [0, 0, 1];
const GUIDES = [
  guide(
    "fx-board",
    "Fixture board",
    "board",
    [],
    [
      { caption: "Board", approach: UP, dist: 0, parts: ["pcb"] },
      { caption: "Left motor snaps in", approach: UP, dist: 40, parts: ["n20_left"] },
      { caption: "Right motor snaps in", approach: UP, dist: 40, parts: ["n20_right"] },
      {
        caption: "Both motors lift and drop again",
        approach: UP,
        dist: 20,
        parts: [],
        carry: ["n20_left", "n20_right"],
      },
    ],
  ),
  guide(
    "fx-chassis",
    "Fixture chassis",
    "chassis",
    ["pcb", "n20_left", "n20_right"],
    [
      { caption: "Left wall", approach: [0, 1, 0], dist: 50, parts: ["side_wall_left"] },
      { caption: "Right wall", approach: [0, -1, 0], dist: 50, parts: ["side_wall_right"] },
      { caption: "Deck", approach: UP, dist: 50, parts: ["deck"] },
    ],
  ),
  guide(
    "fx-addon",
    "Fixture add-on",
    "addon",
    ["pcb", "n20_left", "n20_right", "side_wall_left", "side_wall_right", "deck"],
    [
      { caption: "Saddle drops on, a little forward", approach: UP, dist: 60, parts: ["loader_saddle"] },
      { caption: "Saddle slides home", approach: [1, 0, 0], dist: 6, parts: [], carry: ["loader_saddle"], onCar: true },
      { caption: "Pivot screw and lock nut", approach: [0, 1, 0], dist: 30, parts: ["loader_p_left_screw"] },
    ],
  ),
] as const;

rmSync(OUT, { recursive: true, force: true });
mkdirSync(OUT, { recursive: true });
writeFileSync(join(OUT, "fixture.glb"), glb(BOXES));
for (const g of GUIDES) writeFileSync(join(OUT, `${(g as { id: string }).id}.json`), JSON.stringify(g));
const index = GUIDES.map((g) => {
  const x = g as { id: string; title: string; kind: string; steps: unknown[] };
  return { id: x.id, title: x.title, kind: x.kind, steps: x.steps.length };
});
writeFileSync(
  join(OUT, "guides.json"),
  JSON.stringify({ format: FORMAT, source: "fixture", generated: "fixture", guides: index }),
);
console.log(`fixture: ${GUIDES.length} guides in ${OUT}`);
