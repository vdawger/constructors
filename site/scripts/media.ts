import { copyFileSync, existsSync, mkdirSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const VIDEO = resolve(SITE, "..", "video");
const OUT_MEDIA = join(SITE, "public", "media");

const CLIPS: readonly { src: string; dst: string }[] = [
  { src: join(VIDEO, "blender", "out", "constructors_loop.mp4"), dst: "rigmote_loop.mp4" },
  { src: join(VIDEO, "blender", "out", "constructors_poster.jpg"), dst: "rigmote_poster.jpg" },
  { src: join(VIDEO, "constructors_v05_1_skateboard_assembly.mp4"), dst: "rigmote_build.mp4" },
];

function stale(out: string, src: string): boolean {
  if (!existsSync(out)) return true;
  return statSync(src).mtimeMs > statSync(out).mtimeMs;
}

mkdirSync(OUT_MEDIA, { recursive: true });
for (const clip of CLIPS) {
  if (!existsSync(clip.src)) {
    console.warn(`media: missing ${clip.src}`);
    continue;
  }
  const out = join(OUT_MEDIA, clip.dst);
  if (stale(out, clip.src)) {
    copyFileSync(clip.src, out);
    console.log(`media: ${clip.dst} ${(statSync(out).size / 1024).toFixed(0)} KB`);
  }
}
