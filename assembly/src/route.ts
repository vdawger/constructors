export type Route =
  | { readonly page: "home" }
  | {
      readonly page: "guide";
      readonly id: string;
      readonly step: number;
      readonly at: number | null;
      readonly exploded: boolean;
    };

const RE = /^#\/([a-z0-9_-]+)(?:\/(\d+|x))?(?:@(0(?:\.\d+)?|1(?:\.0+)?))?\/?$/i;

export function parseRoute(hash: string): Route {
  const m = RE.exec(hash);
  if (!m?.[1]) return { page: "home" };
  const exploded = m[2]?.toLowerCase() === "x";
  const step = m[2] && !exploded ? Math.max(1, Number.parseInt(m[2], 10)) : 1;
  return { page: "guide", id: m[1], step, at: m[3] ? Number.parseFloat(m[3]) : null, exploded };
}

export function explodedHref(id: string, amount: number | null = null): string {
  return `#/${id}/x${amount === null ? "" : `@${amount}`}`;
}

export function guideHref(id: string, step = 1, at: number | null = null): string {
  return `#/${id}/${step}${at === null ? "" : `@${at}`}`;
}
