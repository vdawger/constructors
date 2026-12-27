import {
  type Box3,
  Color,
  EdgesGeometry,
  LineBasicMaterial,
  LineSegments,
  Mesh,
  type Object3D,
  type PerspectiveCamera,
  Vector3,
} from "three";
import type { Vec3 } from "../format.ts";

export type Fly = { readonly pos: Vector3; readonly target: Vector3 };

const INK = new LineBasicMaterial({ color: "#2a2116" });
const CREASE = 30;
const UP = new Vector3(0, 1, 0);

function toWorld(v: Vec3): Vector3 {
  return new Vector3(v[0], v[2], -v[1]);
}

export function cornersOf(b: Box3): Vector3[] {
  return [b.min.x, b.max.x].flatMap((x) =>
    [b.min.y, b.max.y].flatMap((y) => [b.min.z, b.max.z].map((z) => new Vector3(x, y, z))),
  );
}

export function meshesOf(root: Object3D): Mesh[] {
  const out: Mesh[] = [];
  root.traverse((o) => {
    if (o instanceof Mesh) out.push(o);
  });
  return out;
}

export function pointsOf(root: Object3D): Vector3[] {
  return meshesOf(root).flatMap((m) => {
    const at = m.geometry.getAttribute("position");
    return Array.from({ length: at.count }, (_, i) =>
      new Vector3().fromBufferAttribute(at, i).applyMatrix4(m.matrixWorld),
    );
  });
}

export function outline(root: Object3D): LineSegments[] {
  return meshesOf(root).map((m) => {
    const lines = new LineSegments(new EdgesGeometry(m.geometry, CREASE), INK);
    lines.raycast = () => undefined;
    m.add(lines);
    return lines;
  });
}

export function fitPoints(points: readonly Vector3[], from: Vec3, camera: PerspectiveCamera, margin = 1.12): Fly {
  const back = toWorld(from).normalize();
  const right = new Vector3().crossVectors(UP, back).normalize();
  const up = new Vector3().crossVectors(back, right);
  const span = (axis: Vector3): [number, number] => {
    let lo = Number.POSITIVE_INFINITY;
    let hi = Number.NEGATIVE_INFINITY;
    for (const p of points) {
      const v = p.dot(axis);
      lo = Math.min(lo, v);
      hi = Math.max(hi, v);
    }
    return points.length ? [lo, hi] : [0, 0.05];
  };
  const [r0, r1] = span(right);
  const [u0, u1] = span(up);
  const [b0, b1] = span(back);
  const tall = Math.tan((camera.fov * Math.PI) / 360);
  const target = new Vector3()
    .addScaledVector(right, (r0 + r1) / 2)
    .addScaledVector(up, (u0 + u1) / 2)
    .addScaledVector(back, (b0 + b1) / 2);
  const wide = tall * camera.aspect;
  const centre = { r: target.dot(right), u: target.dot(up), b: target.dot(back) };
  const reach = points.reduce((far, p) => {
    const need = Math.max(Math.abs(p.dot(up) - centre.u) / tall, Math.abs(p.dot(right) - centre.r) / wide);
    return Math.max(far, p.dot(back) - centre.b + need * margin);
  }, camera.near * 4);
  return { pos: target.clone().addScaledVector(back, reach), target };
}

const DARK = 0.05;
const STUDIO_GREY = new Color("#5d626c");

export function studioColor(c: Color): Color {
  return 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b < DARK ? STUDIO_GREY : c;
}
