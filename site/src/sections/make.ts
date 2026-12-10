import { Box3, Mesh, MeshStandardMaterial, type Object3D, Vector3 } from "three";
import { ease } from "../frame";
import { type Kind, kindOf, loadModel } from "../three/models";
import { Stage } from "../three/stage";
import { $, $$ } from "../ui";

type Part = {
  mesh: Mesh;
  kind: Kind;
  base: Vector3;
  offset: Vector3;
  delay: number;
  material: MeshStandardMaterial;
};

const DELAY: Record<Kind, number> = { ply: 0, pcb: 0, print: 0.12, bought: 0.22 };

function explodeOffset(kind: Kind, box: Box3, center: Vector3): Vector3 {
  const c = box.getCenter(new Vector3());
  const size = box.getSize(new Vector3());
  const radial = new Vector3(c.x - center.x, 0, c.z - center.z);
  if (kind === "pcb") return new Vector3();
  if (kind === "ply") {
    if (size.y < Math.min(size.x, size.z)) return new Vector3(0, size.x * size.z > 0.004 ? 0.1 : 0.125, 0);
    if (size.x < size.z) return new Vector3(Math.sign(radial.x) * 0.075, 0.02, 0);
    return new Vector3(0, 0.02, Math.sign(radial.z) * 0.06);
  }
  const lift = kind === "bought" ? 0.05 : 0.035;
  return radial.multiplyScalar(0.9).setY(lift + Math.max(0, c.y - center.y) * 0.8);
}

function collectParts(root: Object3D): Part[] {
  root.updateMatrixWorld(true);
  const all = new Box3().setFromObject(root);
  const center = all.getCenter(new Vector3());
  const parts: Part[] = [];
  root.traverse((o) => {
    if (!(o instanceof Mesh) || !(o.material instanceof MeshStandardMaterial)) return;
    const kind = kindOf(o);
    if (!kind) return;
    const box = new Box3().setFromObject(o);
    const world = explodeOffset(kind, box, center);
    const parent = o.parent ?? root;
    const c = box.getCenter(new Vector3());
    const local = parent.worldToLocal(c.clone().add(world)).sub(parent.worldToLocal(c.clone()));
    const material = o.material.clone();
    o.material = material;
    parts.push({ mesh: o, kind, base: o.position.clone(), offset: local, delay: DELAY[kind], material });
  });
  return parts;
}

export async function mount(host: HTMLElement): Promise<void> {
  const section = host.closest("section") ?? document.body;
  const slider = $("[data-explode]", host);
  const stage = new Stage(host, { autoSpin: 0.16, shadowSize: 0.35, yaw: -0.6 });
  const model = await loadModel("skateboard");
  stage.turntable.add(model.root);
  const parts = collectParts(model.root);

  for (const el of $$("[data-count]", section)) {
    const k = el.dataset["count"];
    el.textContent = String(parts.filter((p) => p.kind === k).length);
  }

  let amount = 0;
  let touched = false;
  let focus: Kind | undefined;
  let hover: Kind | undefined;
  const fade = new Map<Part, number>(parts.map((p) => [p, 1]));

  if (slider instanceof HTMLInputElement) {
    slider.addEventListener("input", () => {
      touched = true;
    });
  }
  const kinds = $$("[data-kind]", section);
  for (const b of kinds) {
    const k = b.dataset["kind"];
    const kind = k === "ply" || k === "print" || k === "pcb" || k === "bought" ? k : undefined;
    b.addEventListener("click", () => {
      focus = focus === kind ? undefined : kind;
      for (const other of kinds) other.classList.toggle("on", focus !== undefined && other === b);
      if (focus && !touched && slider instanceof HTMLInputElement) {
        touched = true;
        slider.value = "1";
      }
    });
    b.addEventListener("pointerenter", () => {
      hover = kind;
    });
    b.addEventListener("pointerleave", () => {
      hover = undefined;
    });
  }

  const scrollTarget = (): number => {
    const r = section.getBoundingClientRect();
    const vh = window.innerHeight;
    return Math.min(1, Math.max(0, (vh * 0.85 - r.top) / (vh * 0.7)));
  };

  stage.onUpdate((dt) => {
    if (!(slider instanceof HTMLInputElement)) return;
    if (!touched) slider.value = String(scrollTarget());
    const target = Number(slider.value);
    amount += (target - amount) * Math.min(1, dt * 5);
    const shown = hover ?? focus;
    for (const p of parts) {
      const t = ease.inOut(Math.min(1, Math.max(0, (amount - p.delay * 0.6) / (1 - p.delay * 0.6))));
      p.mesh.position.copy(p.base).addScaledVector(p.offset, t);
      const want = shown === undefined || shown === p.kind ? 1 : 0.1;
      const f = (fade.get(p) ?? 1) + (want - (fade.get(p) ?? 1)) * Math.min(1, dt * 8);
      fade.set(p, f);
      p.material.opacity = f;
      const see = f < 0.999;
      if (p.material.transparent !== see) {
        p.material.transparent = see;
        p.material.needsUpdate = true;
      }
      p.material.depthWrite = f > 0.5;
      p.mesh.castShadow = f > 0.5;
    }
  });

  stage.frame(model.root, { elevation: 0.5, azimuth: 0.7, fill: 1.62 });
  stage.ready();
}
