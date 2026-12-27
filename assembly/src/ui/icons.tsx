import type { ReactElement } from "react";

const PATHS = {
  house: "M3 11l9-8 9 8M6 9v11h12V9M10 20v-6h4v6",
  zoomIn: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM16 16l5 5M11 8v6M8 11h6",
  zoomOut: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM16 16l5 5M8 11h6",
  pin: "M12 21s7-6.5 7-11.5a7 7 0 0 0-14 0C5 14.5 12 21 12 21zM12 12a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",
  grid: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
  prev: "M15 5l-7 7 7 7",
  next: "M9 5l7 7-7 7",
  replay: "M4 12a8 8 0 1 0 2.3-5.7M4 4v4h4",
  link: "M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1",
  list: "M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01",
  help: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6M12 17h.01",
  close: "M6 6l12 12M18 6L6 18",
  eye: "M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  ghost: "M12 3a7 7 0 0 0-7 7v11l3-2 2 2 2-2 2 2 2-2 3 2V10a7 7 0 0 0-7-7zM9.5 10h.01M14.5 10h.01",
  hide: "M3 3l18 18M10.6 5.1A10 10 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-3 3.9M6.6 6.6A17 17 0 0 0 2 12s3.6 7 10 7a10 10 0 0 0 5.4-1.6M9.9 9.9a3 3 0 0 0 4.2 4.2",
  check: "M5 12l5 5L20 7",
  drop: "M12 3v12M7 10l5 5 5-5M4 20h16",
  snap: "M8 3v8a4 4 0 0 0 8 0V3M5 21h14M12 15v6",
  glue: "M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z",
  screw: "M8 3h8l-1 4H9zM10 7v12l2 2 2-2V7M10 10l4 2M10 14l4 2",
  peg: "M9 3h6v4H9zM10 7h4v10l-2 3-2-3z",
  slide: "M3 12h14M13 7l5 5-5 5M21 5v14",
  electronics: "M7 7h10v10H7zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4",
  printed: "M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9",
  wood: "M3 8h18v8H3zM7 8v8M3 12h4M11 11c2 0 3 .5 6 1",
  hardware: "M14.7 6.3a4 4 0 0 0-5.4 5.4L4 17l3 3 5.3-5.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z",
  tpu: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM12 3v3M12 18v3M3 12h3M18 12h3",
  band: "M7 7h10a5 5 0 0 1 0 10H7A5 5 0 0 1 7 7zM7 9.5h10a2.5 2.5 0 0 1 0 5H7a2.5 2.5 0 0 1 0-5z",
  chassis:
    "M3 13h18v3H3zM6.5 20a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM17.5 20a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM6 13V9h12v4",
  addon: "M4 13h10v4H4zM14 15h3l3-6h-4M7 13V8h5v5M6 20a2 2 0 1 0 0-4M12 20a2 2 0 1 0 0-4",
  play: "M7 4l13 8-13 8z",
  explode: "M9 9h6v6H9zM7 7L3 3M3 7V3h4M17 7l4-4M17 3h4v4M7 17l-4 4M3 17v4h4M17 17l4 4M21 17v4h-4",
  pause: "M7 4h4v16H7zM13 4h4v16h-4z",
} as const;

export type IconName = keyof typeof PATHS;

const SVG = {
  className: "icon",
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.8,
  strokeLinecap: "round",
  strokeLinejoin: "round",
} as const;

export function Icon({ name, size = 20, title }: { name: IconName; size?: number; title?: string }): ReactElement {
  if (title) {
    return (
      <svg {...SVG} width={size} height={size} role="img">
        <title>{title}</title>
        <path d={PATHS[name]} />
      </svg>
    );
  }
  return (
    <svg {...SVG} width={size} height={size} aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}

export function Arrow({ approach, size = 22 }: { approach: readonly [number, number, number]; size?: number }) {
  const [x, y, z] = approach;
  const from =
    z > 0.5
      ? "above"
      : z < -0.5
        ? "below"
        : x > 0.5
          ? "the front"
          : x < -0.5
            ? "the back"
            : y > 0.5
              ? "the left"
              : "the right";
  const deg = { above: 0, below: 180, "the front": -90, "the back": 90, "the left": 90, "the right": -90 }[from];
  return (
    <span className="arrow" title={`In from ${from}`} style={{ transform: `rotate(${deg}deg)` }}>
      <Icon name="drop" size={size} title={`In from ${from}`} />
    </span>
  );
}
