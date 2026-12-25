/**
 * Cache-busting version for the static files under /media/ and /models/.
 * Change this one date to make every browser and CDN fetch those files again.
 * vite.config.ts appends it to the HTML pages; TypeScript code uses withAssetVersion().
 */
export const ASSET_VERSION = "2026-12-25b";

const VERSIONED_PATH = /^(?:https?:\/\/[^/]+)?\/(?:media|models)\//;

export function withAssetVersion(url: string): string {
  if (!VERSIONED_PATH.test(url) || /[?&]v=/.test(url)) return url;
  const hashIndex = url.indexOf("#");
  const base = hashIndex === -1 ? url : url.slice(0, hashIndex);
  const hash = hashIndex === -1 ? "" : url.slice(hashIndex);
  return `${base}${base.includes("?") ? "&" : "?"}v=${ASSET_VERSION}${hash}`;
}

export function withAssetVersionOrNull(url: string | null): string | null {
  return url === null ? null : withAssetVersion(url);
}
