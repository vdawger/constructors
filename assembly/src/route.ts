export type Route =
  | { readonly page: "home" }
  | {
      readonly page: "guide";
      readonly id: string;
      readonly step: number;
      readonly at: number | null;
      readonly exploded: boolean;
      readonly part: number | null;
    };

export const SITE = "/";

const RE = /^#\/([a-z0-9_-]+)(?:\/(\d+|x))?(?:\/p(\d+))?(?:@(0(?:\.\d+)?|1(?:\.0+)?))?\/?$/i;
const RENAMED: ReadonlyMap<string, string> = new Map([
  ["pcb", "base"],
  ["skateboard", "base"],
]);

export function parseRoute(hash: string): Route {
  const m = RE.exec(hash);
  if (!m?.[1]) return { page: "home" };
  const exploded = m[2]?.toLowerCase() === "x";
  const step = m[2] && !exploded ? Math.max(1, Number.parseInt(m[2], 10)) : 1;
  return {
    page: "guide",
    id: RENAMED.get(m[1]) ?? m[1],
    step,
    at: m[4] ? Number.parseFloat(m[4]) : null,
    exploded,
    part: m[3] ? Number.parseInt(m[3], 10) : null,
  };
}

function href(id: string, spot: string, part: number | null, at: number | null): string {
  return `#/${id}/${spot}${part === null ? "" : `/p${part}`}${at === null ? "" : `@${at}`}`;
}

export function explodedHref(id: string, at: number | null = null, part: number | null = null): string {
  return href(id, "x", part, at);
}

export function guideHref(id: string, step = 1, at: number | null = null): string {
  return href(id, String(step), null, at);
}

export function partHref(id: string, step: number, part: number): string {
  return href(id, String(step), part, null);
}
