import type { Group } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { ASSET_VERSION } from "../../../site/src/assetVersion.ts";
import { reportEndpointError, reportEndpointRecovered } from "../../../site/src/connectivity.ts";
import { type Guide, type Index, parseGuide, parseIndex } from "../format.ts";
import { drawThumbs, type Thumbs } from "./thumbs.ts";

export const CONTENT = "guides/";

const JSON_TIMEOUT_MS = 12_000;
const MODEL_TIMEOUT_MS = 20_000;
const cache = new Map<string, Promise<unknown>>();

function once<T>(key: string, make: () => Promise<T>): Promise<T> {
  const hit = cache.get(key);
  if (hit) return hit as Promise<T>;
  const p = make();
  cache.set(key, p);
  p.catch(() => {
    if (cache.get(key) === p) cache.delete(key);
  });
  return p;
}

async function fetchWithTimeout(url: string, timeoutMs: number, init?: RequestInit): Promise<Response> {
  const controller = new AbortController();
  const id = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, { ...init, signal: controller.signal });
    if (!res.ok) {
      if (res.status >= 500 || res.status === 408 || res.status === 429) {
        reportEndpointError(url, `http_${res.status}`, res.status, false);
      }
      throw new Error(`${url}: HTTP ${res.status}`);
    }
    reportEndpointRecovered(url);
    return res;
  } catch (err) {
    const isAbort =
      controller.signal.aborted || (err instanceof Error && (err.name === "AbortError" || err.name === "TimeoutError"));
    if (isAbort || !(err instanceof Error && err.message.includes(": HTTP "))) {
      reportEndpointError(url, isAbort ? "timeout" : "network", undefined, false);
    }
    throw err;
  } finally {
    window.clearTimeout(id);
  }
}

async function json(url: string): Promise<unknown> {
  const r = await fetchWithTimeout(url, JSON_TIMEOUT_MS, { cache: "no-cache" });
  return r.json();
}

export function loadIndex(): Promise<Index> {
  return once("index", async () => parseIndex(await json(`${CONTENT}guides.json`)));
}

export function loadGuide(id: string): Promise<Guide> {
  return once(`guide:${id}`, async () => parseGuide(await json(`${CONTENT}${encodeURIComponent(id)}.json`)));
}

export function loadModel(file: string): Promise<Group> {
  return once(`model:${file}`, async () => {
    const url = `${CONTENT}${file}?v=${ASSET_VERSION}`;
    const res = await fetchWithTimeout(url, MODEL_TIMEOUT_MS);
    const buf = await res.arrayBuffer();
    const gltf = await new GLTFLoader().parseAsync(buf, "");
    return gltf.scene;
  });
}

export function loadThumbs(id: string): Promise<Thumbs> {
  return once(`thumbs:${id}`, async () => {
    const guide = await loadGuide(id);
    return drawThumbs(guide, await loadModel(guide.model));
  });
}

const EMPTY_THUMBS: Thumbs = new Map();

/** Never-rejecting cached thumbnail loader so written steps & parts render even if 3D/WebGL fails. */
export function loadThumbsSafe(id: string): Promise<Thumbs> {
  return once(`thumbs-safe:${id}`, () => loadThumbs(id).catch(() => EMPTY_THUMBS));
}

export function clearThumbsSafe(id: string): void {
  cache.delete(`thumbs-safe:${id}`);
}
