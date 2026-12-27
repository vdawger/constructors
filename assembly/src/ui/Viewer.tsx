import { Canvas, type Size, type ThreeEvent, useFrame, useThree } from "@react-three/fiber";
import { type ReactElement, type RefObject, useMemo, useRef } from "react";
import {
  ArrowHelper,
  Box3,
  BufferGeometry,
  Color,
  DoubleSide,
  Float32BufferAttribute,
  GridHelper,
  type Group,
  type LineSegments,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  type Object3D,
  type PerspectiveCamera,
  Vector3,
} from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { activeAt, ease, explodedOffsets, meanWay, offsetAt, STEP_SECONDS, visibleAt, waysAt } from "../anim.ts";
import { GLUE } from "../actions.ts";
import type { Body, Glue, Guide, Part as KitPart, Step, Vec3 } from "../format.ts";
import { useDisposable } from "../lib/events.ts";
import { cornersOf, type Fly, fitPoints, outline, pointsOf, studioColor } from "../lib/frame.ts";
import { lookAtPart } from "../parts.ts";

export type Mode = "show" | "ghost" | "hide";

type Part = {
  readonly body: Body;
  readonly obj: Object3D;
  readonly mats: { readonly mat: MeshStandardMaterial; readonly color: Color }[];
  readonly home: Vector3;
  readonly box: Box3;
  readonly lines: LineSegments[];
  opacity: number;
};

type Spot = { readonly step: number; readonly on: string; readonly meshes: readonly Mesh[] };

type Rig = {
  readonly root: Group;
  readonly cad: Object3D;
  readonly parts: ReadonlyMap<string, Part>;
  readonly arrows: readonly ArrowHelper[];
  readonly spots: readonly Spot[];
  readonly exploded: ReadonlyMap<string, Vec3>;
};

const ACCENT = new Color("#f2b705");
const HOT = new Color("#2f7cf6");
const VIEW: Vec3 = [0.9, -1.0, 0.8];
const FOV = 35;
const GHOST = 0.15;
const FAINT = 0.05;

export class ModelError extends Error {}

function glueMaterials(color: string): readonly MeshBasicMaterial[] {
  const look = { color, side: DoubleSide, transparent: true, depthWrite: false };
  return [
    new MeshBasicMaterial({ ...look, opacity: 0.45, depthTest: false }),
    new MeshBasicMaterial({ ...look, opacity: 0.9 }),
  ];
}

const GLUE_LOOK = { wood: glueMaterials(GLUE.wood.color), epoxy: glueMaterials(GLUE.epoxy.color) } as const;

function glueMeshes(g: Glue): readonly Mesh[] {
  const points = g.films.flatMap((f) => {
    const spot = (u: number, w: number): Vec3 =>
      f.axis === 0 ? [f.at, u, w] : f.axis === 1 ? [u, f.at, w] : [u, w, f.at];
    const [a, b, c, d] = [
      spot(f.from[0], f.from[1]),
      spot(f.to[0], f.from[1]),
      spot(f.to[0], f.to[1]),
      spot(f.from[0], f.to[1]),
    ];
    return [a, b, c, a, c, d].flat();
  });
  const shape = new BufferGeometry().setAttribute("position", new Float32BufferAttribute(points, 3));
  return GLUE_LOOK[g.kind].map((mat, i) => {
    const mesh = new Mesh(shape, mat);
    mesh.renderOrder = 10 + i;
    mesh.visible = false;
    return mesh;
  });
}

function buildRig(guide: Guide, model: Group): Rig {
  const root = model.clone(true);
  const cad = root.children[0] ?? root;
  const parts = new Map<string, Part>();
  root.traverse((o) => {
    const body = guide.bodies.get(o.name);
    if (!body || parts.has(o.name)) return;
    const mats: Part["mats"] = [];
    const box = new Box3();
    o.traverse((m) => {
      if (!(m instanceof Mesh)) return;
      const src = m.material;
      const mat = src instanceof MeshStandardMaterial ? src.clone() : new MeshStandardMaterial({ color: body.color });
      mat.emissive = ACCENT.clone();
      mat.emissiveIntensity = 0;
      m.material = mat;
      m.userData["body"] = body.name;
      mats.push({ mat, color: mat.color.clone() });
      m.geometry.computeBoundingBox();
      if (m.geometry.boundingBox) box.union(m.geometry.boundingBox);
    });
    parts.set(o.name, { body, obj: o, mats, home: o.position.clone(), box, lines: [], opacity: 1 });
  });
  const missing = [...guide.bodies.keys()].filter((n) => !parts.has(n));
  if (missing.length) throw new ModelError(`${guide.model} has no ${missing.slice(0, 5).join(", ")}`);
  root.traverse((o) => {
    if (o instanceof Mesh && o.userData["body"] === undefined) o.visible = false;
  });
  const most = Math.max(0, ...guide.steps.map((_, i) => waysAt(guide, i).length));
  const arrows = Array.from({ length: most }, () => {
    const arrow = new ArrowHelper(new Vector3(0, 0, -1), new Vector3(), 10, ACCENT.getHex(), 6, 4);
    arrow.visible = false;
    cad.add(arrow);
    return arrow;
  });
  const spots = guide.steps.flatMap((s, step) => s.glue.map((g) => ({ step, on: g.on, meshes: glueMeshes(g) })));
  for (const s of spots) cad.add(...s.meshes);
  const extents = new Map(
    [...parts].map(([name, p]) => {
      const b = p.box.clone().translate(p.home);
      return [name, { min: b.min.toArray(), max: b.max.toArray() }] as const;
    }),
  );
  return { root, cad, parts, arrows, spots, exploded: explodedOffsets(guide, extents) };
}

function worldBox(p: Part, off: Vec3): Box3 {
  const b = p.box.clone().translate(new Vector3(p.home.x + off[0], p.home.y + off[1], p.home.z + off[2]));
  return p.obj.parent ? b.applyMatrix4(p.obj.parent.matrixWorld) : b;
}

const CLOSE = 1.7;
const CLOSEST = 0.02;
const RUN_UP = 0.6;
const CARD_BESIDE = 1.1;
const CARD_SHIFT = 0.18;

function frameExploded(rig: Rig, camera: PerspectiveCamera): Fly {
  rig.root.updateMatrixWorld(true);
  const boxes = [...rig.exploded].flatMap(([name, off]) => {
    const p = rig.parts.get(name);
    return p ? [worldBox(p, off)] : [];
  });
  return fitPoints(boxes.flatMap(cornersOf), VIEW, camera);
}

function showOutline(rig: Rig, part: KitPart): void {
  for (const name of part.pieces[0] ?? []) {
    const p = rig.parts.get(name);
    if (p && !p.lines.length) p.lines.push(...outline(p.obj));
  }
}

function framePart(rig: Rig, part: KitPart, camera: PerspectiveCamera): Fly {
  for (const name of part.pieces[0] ?? []) {
    const p = rig.parts.get(name);
    p?.obj.position.copy(p.home);
  }
  rig.root.updateMatrixWorld(true);
  const points = (part.pieces[0] ?? []).flatMap((name) => {
    const p = rig.parts.get(name);
    return p ? pointsOf(p.obj) : [];
  });
  const fly = fitPoints(points, lookAtPart(part), camera, 1.35);
  if (camera.aspect > CARD_BESIDE) return fly;
  const back = fly.pos.clone().sub(fly.target);
  const up = new Vector3(0, 1, 0).projectOnPlane(back.clone().normalize()).normalize();
  const lift = up.multiplyScalar(back.length() * 2 * Math.tan((camera.fov * Math.PI) / 360) * CARD_SHIFT);
  return { pos: fly.pos.add(lift), target: fly.target.add(lift) };
}

function frameStep(rig: Rig, guide: Guide, step: number, wide: boolean, camera: PerspectiveCamera): Fly {
  rig.root.updateMatrixWorld(true);
  const view = guide.steps[step]?.view;
  if (view && !wide) {
    const at = new Vector3(...view.at);
    const reach = new Vector3(view.r, view.r, view.r);
    const box = new Box3(at.clone().sub(reach), at.clone().add(reach)).applyMatrix4(rig.cad.matrixWorld);
    return fitPoints(cornersOf(box), view.look, camera, 0.8);
  }
  const active = activeAt(guide, step);
  const whole = new Box3();
  const moving = new Box3();
  for (const p of rig.parts.values()) {
    if (!visibleAt(guide, p.body, step)) continue;
    const spots = [worldBox(p, offsetAt(p.body, step, 1))];
    if (active.has(p.body.name)) {
      const from = offsetAt(p.body, step, 0);
      const to = offsetAt(p.body, step, 1);
      const part = (i: 0 | 1 | 2): number => to[i] + (from[i] - to[i]) * RUN_UP;
      spots.push(worldBox(p, [part(0), part(1), part(2)]));
    }
    for (const b of spots) {
      whole.union(b);
      if (active.has(p.body.name)) moving.union(b);
    }
  }
  const a = meanWay(waysAt(guide, step));
  const facing = (i: 0 | 1): number => VIEW[i] * (VIEW[i] * a[i] < 0 ? 1 - 2 * Math.abs(a[i]) : 1) + 0.9 * a[i];
  const look: Vec3 = [facing(0), facing(1), VIEW[2] + 0.9 * a[2]];
  if (!wide && !moving.isEmpty()) {
    const half = moving.getSize(new Vector3()).multiplyScalar(CLOSE / 2);
    const c = moving.getCenter(new Vector3());
    half.clampScalar(CLOSEST, Number.POSITIVE_INFINITY);
    whole.intersect(new Box3(c.clone().sub(half), c.clone().add(half)));
  }
  return fitPoints(cornersOf(whole), look, camera);
}

function placeArrows(rig: Rig, guide: Guide, step: number, u: number): void {
  const ways = u < 1 ? waysAt(guide, step) : [];
  rig.arrows.forEach((arrow, i) => {
    const way = ways[i];
    arrow.visible = way !== undefined;
    if (!way) return;
    const box = new Box3();
    for (const n of way.names) {
      const p = rig.parts.get(n);
      if (p)
        box.union(
          p.box
            .clone()
            .translate(p.home)
            .translate(new Vector3(...offsetAt(p.body, step, 1))),
        );
    }
    const c = box.getCenter(new Vector3());
    const size = box.getSize(new Vector3());
    const dir = new Vector3(...way.dir);
    const reach = Math.abs(dir.x) * size.x + Math.abs(dir.y) * size.y + Math.abs(dir.z) * size.z;
    arrow.position.copy(c).addScaledVector(dir, way.dist + reach / 2 + 6);
    arrow.setDirection(dir.clone().negate());
    const len = Math.max(8, way.dist * 0.6);
    arrow.setLength(len, Math.min(8, len * 0.35), Math.min(5, len * 0.22));
  });
}

export type ViewProps = {
  readonly guide: Guide;
  readonly model: Group;
  readonly step: number;
  readonly at: number | null;
  readonly exploded: boolean;
  readonly replay: number;
  readonly modes: ReadonlyMap<string, Mode>;
  readonly selected: string | null;
  readonly hovered: ReadonlySet<string>;
  readonly focus: KitPart | null;
  readonly wide: boolean;
  readonly onPick: (name: string | null) => void;
  readonly onHover: (name: string | null) => void;
  readonly onPart: (n: number) => void;
};

type Tag = { readonly key: string; readonly text: string; readonly part: number | null; readonly at: string | Vec3 };

function balloons(parts: readonly KitPart[], shown: (name: string) => boolean): Tag[] {
  return parts.flatMap((p) =>
    p.pieces.flatMap((names) => {
      const at = names[0];
      return at && shown(at) ? [{ key: at, text: String(p.n), part: p.n, at }] : [];
    }),
  );
}

function tagsFor(guide: Guide, cur: Step | undefined, exploded: boolean, focus: KitPart | null): readonly Tag[] {
  if (exploded) return balloons(focus ? [focus] : guide.parts, () => true);
  if (focus || !cur) return [];
  if (cur.notes.length)
    return cur.notes.map((n, i) => ({ key: `${i}${n.text}${n.at.join()}`, text: n.text, part: null, at: n.at }));
  const here = new Set([...cur.parts, ...cur.demo]);
  return balloons(guide.parts, (name) => here.has(name));
}

const TAG_DX = 11;
const TAG_LIFT = 14;
const TAG_H = 22;
const TAG_GAP = 3;
const TAG_TRIES = 6;

type Rect = { readonly x0: number; readonly x1: number; readonly top: number };

function liftClear(x0: number, x1: number, y: number, taken: readonly Rect[]): number {
  const step = TAG_H + TAG_GAP;
  for (let i = 0; i < TAG_TRIES; i++) {
    const top = y - TAG_LIFT - TAG_H - i * step;
    if (!taken.some((r) => x0 < r.x1 + TAG_GAP && r.x0 < x1 + TAG_GAP && Math.abs(r.top - top) < step))
      return TAG_LIFT + i * step;
  }
  return TAG_LIFT;
}

function placeTags(
  rig: Rig,
  tags: readonly Tag[],
  nodes: ReadonlyMap<string, HTMLElement>,
  camera: PerspectiveCamera,
  size: Size,
): void {
  const spots = tags.flatMap((tag) => {
    const node = nodes.get(tag.key);
    if (!node) return [];
    const spot = new Vector3();
    const p = typeof tag.at === "string" ? rig.parts.get(tag.at) : undefined;
    if (p) p.box.getCenter(spot).add(p.obj.position);
    else if (typeof tag.at !== "string") spot.set(...tag.at);
    rig.cad.localToWorld(spot).project(camera);
    const inside = Math.abs(spot.x) < 1 && Math.abs(spot.y) < 1 && spot.z < 1 && (p?.obj.visible ?? true);
    node.style.visibility = inside ? "visible" : "hidden";
    return inside ? [{ node, x: ((spot.x + 1) / 2) * size.width, y: ((1 - spot.y) / 2) * size.height }] : [];
  });
  const taken: Rect[] = [];
  for (const { node, x, y } of spots.sort((a, b) => b.y - a.y || a.x - b.x)) {
    const width = node.firstElementChild instanceof HTMLElement ? node.firstElementChild.offsetWidth : TAG_H;
    const lift = liftClear(x + TAG_DX, x + TAG_DX + width, y, taken);
    taken.push({ x0: x + TAG_DX, x1: x + TAG_DX + width, top: y - lift - TAG_H });
    node.style.transform = `translate(${x}px, ${y}px)`;
    node.style.setProperty("--lift", `${lift}px`);
    node.style.setProperty("--len", `${Math.hypot(TAG_DX, lift)}px`);
    node.style.setProperty("--tilt", `${Math.atan2(TAG_DX, lift)}rad`);
  }
}

type SceneProps = ViewProps & {
  readonly tags: readonly Tag[];
  readonly nodes: RefObject<Map<string, HTMLElement>>;
};

function Scene(props: SceneProps): ReactElement {
  const { guide, model, step, at, exploded, replay, modes, selected, hovered, focus, wide, onPick, onHover } = props;
  const alone = focus !== null && !exploded;
  const rig = useMemo(() => buildRig(guide, model), [guide, model]);
  const grid = useMemo(() => {
    rig.root.updateMatrixWorld(true);
    const box = new Box3();
    for (const p of rig.parts.values()) box.union(worldBox(p, [0, 0, 0]));
    const size = box.getSize(new Vector3());
    const g = new GridHelper(Math.max(size.x, size.z) * 3, 30, "#b8bec8", "#d5d9df");
    g.position.set(box.getCenter(new Vector3()).x, box.min.y - 0.0005, box.getCenter(new Vector3()).z);
    return g;
  }, [rig]);
  const camera = useThree((s) => s.camera) as PerspectiveCamera;
  const gl = useThree((s) => s.gl);
  const invalidate = useThree((s) => s.invalidate);
  const fly = useRef<Fly | null>(null);
  const timing = useRef({ key: "", t0: 0 });
  const ready = useRef("");
  const controls = useDisposable(() => {
    const c = new OrbitControls(camera, gl.domElement);
    c.enableDamping = true;
    c.dampingFactor = 0.12;
    c.addEventListener("start", () => {
      fly.current = null;
    });
    c.addEventListener("change", () => invalidate());
    return c;
  }, [camera, gl, invalidate]);
  invalidate();

  useFrame((state, dt) => {
    const place = `${exploded ? "x" : step}${focus ? `/p${focus.n}` : ""}`;
    const key = `${guide.id}|${place}|${wide}|${replay}`;
    if (timing.current.key !== key) {
      const first = timing.current.key === "" || !timing.current.key.startsWith(`${guide.id}|`);
      timing.current = { key, t0: state.clock.elapsedTime };
      if (alone) showOutline(rig, focus);
      const goal = exploded
        ? frameExploded(rig, camera)
        : alone
          ? framePart(rig, focus, camera)
          : frameStep(rig, guide, step, wide, camera);
      if (first && controls) {
        camera.position.copy(goal.pos);
        controls.target.copy(goal.target);
        fly.current = null;
      } else {
        fly.current = goal;
      }
    }
    const u = alone ? 1 : (at ?? Math.min(1, (state.clock.elapsedTime - timing.current.t0) / STEP_SECONDS));
    const active = exploded || alone ? new Set<string>() : activeAt(guide, step);
    const spread = ease(u);
    const own = new Set(focus?.pieces.flat());
    const single = new Set(alone ? focus.pieces[0] : []);
    const cur = guide.steps[step];
    const placed = new Set(cur?.parts);
    const view = exploded || alone || wide ? null : cur?.view;
    const solid = new Set(view?.solid);
    const seeThrough = new Set(view?.ghost);
    const tinted = new Set(view?.glow);
    for (const p of rig.parts.values()) {
      const mode = modes.get(p.body.name) ?? "show";
      const far = rig.exploded.get(p.body.name);
      p.obj.visible = alone
        ? single.has(p.body.name)
        : mode !== "hide" && (exploded ? far !== undefined : visibleAt(guide, p.body, step));
      for (const l of p.lines) l.visible = alone;
      const off: Vec3 = alone
        ? [0, 0, 0]
        : exploded
          ? [(far?.[0] ?? 0) * spread, (far?.[1] ?? 0) * spread, (far?.[2] ?? 0) * spread]
          : offsetAt(p.body, step, u);
      p.obj.position.set(p.home.x + off[0], p.home.y + off[1], p.home.z + off[2]);
      const hot =
        !alone &&
        (tinted.has(p.body.name) ||
          selected === p.body.name ||
          hovered.has(p.body.name) ||
          (exploded && own.has(p.body.name)));
      const travels =
        active.has(p.body.name) &&
        p.body[cur?.demo.includes(p.body.name) ? "demos" : "moves"].some(
          (m) => m.step === step && m.offset.some(Boolean),
        );
      const moving = travels && u < 1;
      const fresh = placed.has(p.body.name) && active.has(p.body.name) && !moving;
      const glow = hot ? 0.55 : moving ? 0.35 : fresh ? 0.3 : 0;
      const faded =
        (exploded && focus !== null && !own.has(p.body.name)) ||
        seeThrough.has(p.body.name) ||
        (solid.size > 0 && !solid.has(p.body.name));
      const opacity = alone || !(mode === "ghost" || faded) ? 1 : view ? FAINT : GHOST;
      for (const { mat: m, color } of p.mats) {
        m.color.copy(alone ? studioColor(color) : color);
        m.emissive.copy(hot ? HOT : moving ? ACCENT : m.color);
        m.emissiveIntensity = glow;
        if (opacity !== p.opacity) {
          m.transparent = opacity < 1;
          m.opacity = opacity;
          m.depthWrite = opacity === 1;
          m.needsUpdate = true;
        }
      }
      p.opacity = opacity;
    }
    for (const s of rig.spots) {
      const p = rig.parts.get(s.on);
      for (const m of s.meshes) {
        m.visible = !exploded && !alone && s.step === step && (p?.obj.visible ?? false);
        if (p) m.position.copy(p.obj.position).sub(p.home);
      }
    }
    grid.visible = !exploded && !alone && guide.base.every((n) => rig.parts.get(n)?.obj.visible);
    if (exploded || alone) for (const arrow of rig.arrows) arrow.visible = false;
    else placeArrows(rig, guide, step, u);
    if (fly.current && controls) {
      const k = 1 - Math.exp(-dt * 5);
      camera.position.lerp(fly.current.pos, k);
      controls.target.lerp(fly.current.target, k);
      if (camera.position.distanceTo(fly.current.pos) < 1e-4) fly.current = null;
    }
    const damping = controls?.update() ?? false;
    camera.updateMatrixWorld();
    rig.root.updateMatrixWorld(true);
    placeTags(rig, props.tags, props.nodes.current, camera, state.size);
    if ((at === null && u < 1) || fly.current || damping) invalidate();
    const flag = u >= 1 ? `${guide.id}/${exploded ? "x" : step + 1}${focus ? `/p${focus.n}` : ""}` : "";
    if (flag !== ready.current) {
      ready.current = flag;
      document.body.dataset["ready"] = flag;
    }
    const pace = fly.current ? "moving" : "still";
    if (document.body.dataset["camera"] !== pace) document.body.dataset["camera"] = pace;
  });

  const bodyAt = (e: ThreeEvent<PointerEvent | MouseEvent>): string | null => {
    for (const hit of e.intersections) {
      const name = hit.object.userData["body"];
      if (typeof name !== "string") continue;
      const p = rig.parts.get(name);
      if (p?.obj.visible && p.opacity === 1) return name;
    }
    return null;
  };

  return (
    <>
      <hemisphereLight args={["#ffffff", "#9aa0aa", 1.5]} />
      <directionalLight position={[0.5, 0.9, 0.6]} intensity={1.8} />
      <directionalLight position={[-0.6, 0.4, -0.5]} intensity={0.7} />
      <primitive object={grid} />
      {/* biome-ignore lint/a11y/noStaticElementInteractions: three.js scene object, not a DOM element */}
      <primitive
        object={rig.root}
        onClick={(e: ThreeEvent<MouseEvent>) => {
          if (e.delta > 4) return;
          e.stopPropagation();
          if (!alone) onPick(bodyAt(e));
        }}
        onPointerMove={(e: ThreeEvent<PointerEvent>) => {
          e.stopPropagation();
          onHover(bodyAt(e));
        }}
        onPointerOut={() => onHover(null)}
      />
    </>
  );
}

export function Viewer(props: ViewProps): ReactElement {
  const nodes = useRef(new Map<string, HTMLElement>());
  const { guide, step, exploded, focus } = props;
  const tags = useMemo(() => tagsFor(guide, guide.steps[step], exploded, focus), [guide, step, exploded, focus]);
  const keep = (key: string) => (el: HTMLElement | null) => {
    if (el) nodes.current.set(key, el);
    else nodes.current.delete(key);
  };
  return (
    <>
      <Canvas
        className="viewer"
        style={{ position: "absolute", inset: 0 }}
        camera={{ fov: FOV, near: 0.002, far: 30, position: [0.3, 0.25, 0.3] }}
        dpr={[1, 2]}
        frameloop="demand"
        gl={{ antialias: true, preserveDrawingBuffer: true }}
        onPointerMissed={() => props.onPick(null)}
        onCreated={(state) => {
          const canvas = state.gl.domElement;
          canvas.addEventListener("webglcontextlost", () => {
            if (canvas.isConnected) document.body.dataset["error"] = "WebGL context lost: reload the page";
          });
        }}
      >
        <Scene {...props} tags={tags} nodes={nodes} />
      </Canvas>
      <div className="tags">
        {tags.map((t) => {
          const n = t.part;
          return n === null ? (
            <span key={t.key} className="tag note-tag" ref={keep(t.key)}>
              <b>{t.text}</b>
            </span>
          ) : (
            <button
              key={t.key}
              type="button"
              className="tag"
              ref={keep(t.key)}
              aria-label={`Part ${n}`}
              onClick={() => props.onPart(n)}
            >
              <b>{n}</b>
            </button>
          );
        })}
      </div>
    </>
  );
}
