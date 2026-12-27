import {
  DirectionalLight,
  type Group,
  HemisphereLight,
  MeshStandardMaterial,
  PerspectiveCamera,
  Scene,
  WebGLRenderer,
} from "three";
import type { Guide, Part } from "../format.ts";
import { lookAtPart } from "../parts.ts";
import { fitPoints, meshesOf, outline, pointsOf, studioColor } from "./frame.ts";

const PX = 192;

export type Thumbs = ReadonlyMap<number, string>;

let renderer: WebGLRenderer | null = null;

function studio(): Scene {
  const scene = new Scene();
  scene.add(new HemisphereLight("#ffffff", "#9aa0aa", 1.7));
  const key = new DirectionalLight("#ffffff", 1.8);
  key.position.set(0.5, 0.9, 0.6);
  const fill = new DirectionalLight("#ffffff", 0.7);
  fill.position.set(-0.6, 0.4, -0.5);
  scene.add(key, fill);
  return scene;
}

export function drawThumbs(guide: Guide, model: Group): Thumbs {
  renderer ??= new WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  const gl = renderer;
  gl.setSize(PX, PX, false);
  const scene = studio();
  const root = model.clone(true);
  scene.add(root);
  root.updateMatrixWorld(true);
  const spots = new Map(
    guide.parts.flatMap((p) => p.pieces[0] ?? []).map((n) => [n, root.getObjectByName(n)] as const),
  );
  for (const m of meshesOf(root)) {
    m.visible = false;
    if (!(m.material instanceof MeshStandardMaterial)) continue;
    const mat = m.material.clone();
    mat.color.copy(studioColor(mat.color));
    m.material = mat;
  }
  const camera = new PerspectiveCamera(24, 1, 0.002, 30);
  const draw = (part: Part): string => {
    const objs = (part.pieces[0] ?? []).flatMap((n) => spots.get(n) ?? []);
    const meshes = objs.flatMap(meshesOf);
    for (const m of meshes) m.visible = true;
    const fly = fitPoints(objs.flatMap(pointsOf), lookAtPart(part), camera, 1.08);
    camera.position.copy(fly.pos);
    camera.lookAt(fly.target);
    const lines = objs.flatMap(outline);
    gl.render(scene, camera);
    for (const l of lines) {
      l.removeFromParent();
      l.geometry.dispose();
    }
    for (const m of meshes) m.visible = false;
    return gl.domElement.toDataURL("image/png");
  };
  return new Map(guide.parts.map((p) => [p.n, draw(p)]));
}
