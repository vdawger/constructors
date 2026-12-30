import { withAssetVersion } from "../assetVersion.ts";
import { reportEndpointError, reportEndpointRecovered } from "../connectivity.ts";
import { type AnimationClip, Mesh, MeshStandardMaterial, type Object3D } from "three";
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

async function loadWithRetry(url: string): Promise<GLTF> {
  try {
    const gltf = await loader.loadAsync(url);
    reportEndpointRecovered(url);
    return prepare(gltf);
  } catch {
    await new Promise((resolve) => window.setTimeout(resolve, 400));
    try {
      const gltf = await loader.loadAsync(url);
      reportEndpointRecovered(url);
      return prepare(gltf);
    } catch (err) {
      reportEndpointError(url, "model_load", undefined, false);
      throw err;
    }
  }
}

function fetchModel(name: ModelName): Promise<GLTF> {
  let p = cache.get(name);
  if (!p) {
    const url = withAssetVersion(`${import.meta.env.BASE_URL}models/${name}.glb`);
    p = loadWithRetry(url);
    cache.set(name, p);
    p.catch(() => {
      if (cache.get(name) === p) cache.delete(name);
    });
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
