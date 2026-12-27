import type { Group } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { ASSET_VERSION } from "../../../site/src/assetVersion.ts";
import { type Guide, type Index, parseGuide, parseIndex } from "../format.ts";
import { drawThumbs, type Thumbs } from "./thumbs.ts";

export const CONTENT = "guides/";

const cache = new Map<string, Promise<unknown>>();

function once<T>(key: string, make: () => Promise<T>): Promise<T> {
  const hit = cache.get(key);
  if (hit) return hit as Promise<T>;
  const p = make();
  cache.set(key, p);
  p.catch(() => cache.delete(key));
  return p;
}

async function json(url: string): Promise<unknown> {
  const r = await fetch(url, { cache: "no-cache" });
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.json();
}

export function loadIndex(): Promise<Index> {
  return once("index", async () => parseIndex(await json(`${CONTENT}guides.json`)));
}

export function loadGuide(id: string): Promise<Guide> {
  return once(`guide:${id}`, async () => parseGuide(await json(`${CONTENT}${encodeURIComponent(id)}.json`)));
}

export function loadModel(file: string): Promise<Group> {
  return once(
    `model:${file}`,
    async () => (await new GLTFLoader().loadAsync(`${CONTENT}${file}?v=${ASSET_VERSION}`)).scene,
  );
}

export function loadThumbs(id: string): Promise<Thumbs> {
  return once(`thumbs:${id}`, async () => {
    const guide = await loadGuide(id);
    return drawThumbs(guide, await loadModel(guide.model));
  });
}
