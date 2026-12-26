import { Canvas, type ThreeEvent, useFrame, useThree } from "@react-three/fiber";
import { type ReactElement, useMemo, useRef } from "react";
import {
  ArrowHelper,
  Box3,
  Color,
  GridHelper,
  type Group,
  Mesh,
  MeshStandardMaterial,
  type Object3D,
  type PerspectiveCamera,
  Sphere,
  Vector3,
} from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { activeAt, ease, explodedOffsets, meanWay, offsetAt, STEP_SECONDS, visibleAt, waysAt } from "../anim.ts";
import type { Body, Guide, Vec3 } from "../format.ts";
import { useDisposable } from "../lib/events.ts";

export type Mode = "show" | "ghost" | "hide";

type Part = {
  readonly body: Body;
  readonly obj: Object3D;
  readonly mats: MeshStandardMaterial[];
  readonly home: Vector3;
  readonly box: Box3;
  ghost: boolean;
};

type Rig = {
  readonly root: Group;
  readonly cad: Object3D;
  readonly parts: ReadonlyMap<string, Part>;
  readonly arrows: readonly ArrowHelper[];
  readonly exploded: ReadonlyMap<string, Vec3>;
};

const ACCENT = new Color("#f2b705");
const HOT = new Color("#2f7cf6");
const VIEW: Vec3 = [0.9, -1.0, 0.8];
const FOV = 35;

export class ModelError extends Error {}

function buildRig(guide: Guide, model: Group): Rig {
  const root = model.clone(true);
  const cad = root.children[0] ?? root;
  const parts = new Map<string, Part>();
  root.traverse((o) => {
    const body = guide.bodies.get(o.name);
    if (!body || parts.has(o.name)) return;
    const mats: MeshStandardMaterial[] = [];
    const box = new Box3();
    o.traverse((m) => {
      if (!(m instanceof Mesh)) return;
      const src = m.material;
      const mat = src instanceof MeshStandardMaterial ? src.clone() : new MeshStandardMaterial({ color: body.color });
      mat.emissive = ACCENT.clone();
      mat.emissiveIntensity = 0;
      m.material = mat;
      m.userData["body"] = body.name;
      mats.push(mat);
      m.geometry.computeBoundingBox();
      if (m.geometry.boundingBox) box.union(m.geometry.boundingBox);
    });
    parts.set(o.name, { body, obj: o, mats, home: o.position.clone(), box, ghost: false });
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
  const extents = new Map(
    [...parts].map(([name, p]) => {
      const b = p.box.clone().translate(p.home);
      return [name, { min: b.min.toArray(), max: b.max.toArray() }] as const;
    }),
  );
  return { root, cad, parts, arrows, exploded: explodedOffsets(guide, extents) };
}

function worldBox(p: Part, off: Vec3): Box3 {
  const b = p.box.clone().translate(new Vector3(p.home.x + off[0], p.home.y + off[1], p.home.z + off[2]));
  return p.obj.parent ? b.applyMatrix4(p.obj.parent.matrixWorld) : b;
}

function toWorld(v: Vec3): Vector3 {
  return new Vector3(v[0], v[2], -v[1]);
}

type Fly = { readonly pos: Vector3; readonly target: Vector3 };

function frameExploded(rig: Rig, camera: PerspectiveCamera): Fly {
  rig.root.updateMatrixWorld(true);
  const box = new Box3();
  for (const [name, off] of rig.exploded) {
    const p = rig.parts.get(name);
    if (p) box.union(worldBox(p, off));
  }
  return lookAt(box, VIEW, camera);
}

function lookAt(box: Box3, from: Vec3, camera: PerspectiveCamera): Fly {
  const sphere = box.getBoundingSphere(new Sphere());
  const fit = Math.min(camera.fov, (camera.fov * Math.max(camera.aspect, 0.6)) / 1) * (Math.PI / 360);
  const dist = (Math.max(sphere.radius, 0.01) / Math.sin(fit)) * 1.05;
  return {
    pos: sphere.center.clone().addScaledVector(toWorld(from).normalize(), dist),
    target: sphere.center.clone(),
  };
}

function frameStep(rig: Rig, guide: Guide, step: number, camera: PerspectiveCamera): Fly {
  rig.root.updateMatrixWorld(true);
  const active = activeAt(guide, step);
  const box = new Box3();
  for (const p of rig.parts.values()) {
    if (!visibleAt(guide, p.body, step)) continue;
    box.union(worldBox(p, offsetAt(p.body, step, 1)));
    if (active.has(p.body.name)) box.union(worldBox(p, offsetAt(p.body, step, 0)));
  }
  const a = meanWay(waysAt(guide, step));
  return lookAt(box, [VIEW[0] + 0.9 * a[0], VIEW[1] + 0.9 * a[1], VIEW[2] + 0.9 * a[2]], camera);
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
  readonly onPick: (name: string | null) => void;
  readonly onHover: (name: string | null) => void;
};

function Scene(props: ViewProps): ReactElement {
  const { guide, model, step, at, exploded, replay, modes, selected, hovered, onPick, onHover } = props;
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
    const key = `${guide.id}|${exploded ? "x" : step}|${replay}`;
    if (timing.current.key !== key) {
      const first = timing.current.key === "" || !timing.current.key.startsWith(`${guide.id}|`);
      timing.current = { key, t0: state.clock.elapsedTime };
      const goal = exploded ? frameExploded(rig, camera) : frameStep(rig, guide, step, camera);
      if (first && controls) {
        camera.position.copy(goal.pos);
        controls.target.copy(goal.target);
        fly.current = null;
      } else {
        fly.current = goal;
      }
    }
    const u = at ?? Math.min(1, (state.clock.elapsedTime - timing.current.t0) / STEP_SECONDS);
    const active = exploded ? new Set<string>() : activeAt(guide, step);
    const spread = ease(u);
    for (const p of rig.parts.values()) {
      const mode = modes.get(p.body.name) ?? "show";
      const far = rig.exploded.get(p.body.name);
      p.obj.visible = mode !== "hide" && (exploded ? far !== undefined : visibleAt(guide, p.body, step));
      const off: Vec3 = exploded
        ? [(far?.[0] ?? 0) * spread, (far?.[1] ?? 0) * spread, (far?.[2] ?? 0) * spread]
        : offsetAt(p.body, step, u);
      p.obj.position.set(p.home.x + off[0], p.home.y + off[1], p.home.z + off[2]);
      const hot = selected === p.body.name || hovered.has(p.body.name);
      const moving = active.has(p.body.name) && u < 1;
      const fresh = active.has(p.body.name) && !moving;
      const glow = hot ? 0.55 : moving ? 0.35 : fresh ? 0.3 : 0;
      const ghost = mode === "ghost";
      for (const m of p.mats) {
        m.emissive.copy(hot ? HOT : moving ? ACCENT : m.color);
        m.emissiveIntensity = glow;
        if (ghost !== p.ghost) {
          m.transparent = ghost;
          m.opacity = ghost ? 0.15 : 1;
          m.depthWrite = !ghost;
          m.needsUpdate = true;
        }
      }
      p.ghost = ghost;
    }
    grid.visible = !exploded && guide.base.every((n) => rig.parts.get(n)?.obj.visible);
    if (exploded) for (const arrow of rig.arrows) arrow.visible = false;
    else placeArrows(rig, guide, step, u);
    if (fly.current && controls) {
      const k = 1 - Math.exp(-dt * 5);
      camera.position.lerp(fly.current.pos, k);
      controls.target.lerp(fly.current.target, k);
      if (camera.position.distanceTo(fly.current.pos) < 1e-4) fly.current = null;
    }
    const damping = controls?.update() ?? false;
    if ((at === null && u < 1) || fly.current || damping) invalidate();
    const flag = u >= 1 ? `${guide.id}/${exploded ? "x" : step + 1}` : "";
    if (flag !== ready.current) {
      ready.current = flag;
      document.body.dataset["ready"] = flag;
    }
  });

  const bodyAt = (e: ThreeEvent<PointerEvent | MouseEvent>): string | null => {
    for (const hit of e.intersections) {
      const name = hit.object.userData["body"];
      if (typeof name !== "string") continue;
      const p = rig.parts.get(name);
      if (p?.obj.visible && (modes.get(name) ?? "show") === "show") return name;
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
          onPick(bodyAt(e));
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
  return (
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
      <Scene {...props} />
    </Canvas>
  );
}
