import { type AnimationClip, Mesh, MeshStandardMaterial, type Object3D, PropertyBinding } from "three";
import { type GLTF, GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

export const ADDONS = ["loader", "dump", "combo", "forklift", "grabber"] as const;
export type AddonId = (typeof ADDONS)[number];
export type ModelName = AddonId | "skateboard" | "tracks" | "remote";
export type Kind = "ply" | "print" | "pcb" | "bought";

export type Model = {
  root: Object3D;
  clips: AnimationClip[];
};

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const cache = new Map<ModelName, Promise<GLTF>>();

export function isAddon(v: string | undefined): v is AddonId {
  return (ADDONS as readonly string[]).includes(v ?? "");
}

export function kindOf(o: Object3D): Kind | undefined {
  const k: unknown = o.userData["kind"];
  return k === "ply" || k === "print" || k === "pcb" || k === "bought" ? k : undefined;
}

export function occurrence(root: Object3D, name: string): Object3D | undefined {
  return root.getObjectByName(PropertyBinding.sanitizeNodeName(`${name}:1`));
}

function prepare(gltf: GLTF): GLTF {
  const seen = new Set<MeshStandardMaterial>();
  gltf.scene.traverse((o) => {
    if (!(o instanceof Mesh)) return;
    o.castShadow = true;
    o.receiveShadow = true;
    const m = o.material;
    if (!(m instanceof MeshStandardMaterial) || seen.has(m)) return;
    seen.add(m);
    const kind = kindOf(o);
    if (kind === "ply") {
      m.roughness = 0.82;
    } else if (kind === "bought" && /^#9aa1ab$/i.test(m.name)) {
      m.metalness = 0.75;
      m.roughness = 0.35;
    } else {
      m.roughness = 0.45;
    }
  });
  return gltf;
}

function fetchModel(name: ModelName): Promise<GLTF> {
  let p = cache.get(name);
  if (!p) {
    p = loader.loadAsync(`${import.meta.env.BASE_URL}models/${name}.glb`).then(prepare);
    cache.set(name, p);
  }
  return p;
}

export async function loadModel(name: ModelName): Promise<Model> {
  const gltf = await fetchModel(name);
  return { root: gltf.scene.clone(true), clips: gltf.animations };
}

export function clip(model: Model, name: string): AnimationClip | undefined {
  return model.clips.find((c) => c.name === name);
}
