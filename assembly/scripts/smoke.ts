import { existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { dirname, extname, join, normalize, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium, type Page } from "playwright-core";

const APP = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const DIST = join(APP, "dist");
const REAL = join(APP, "public", "guides");
const FIXTURE = join(APP, "fixture", "guides");
const SHOTS = process.env["SHOTS"] ? resolve(process.env["SHOTS"]) : null;
const TIMEOUT = 240_000;
const DESKTOP = { width: 1280, height: 800 };
const PHONE = { width: 375, height: 812 };
const TYPES: Readonly<Record<string, string>> = {
  ".html": "text/html",
  ".js": "text/javascript",
  ".css": "text/css",
  ".json": "application/json",
  ".glb": "model/gltf-binary",
  ".svg": "image/svg+xml",
};

type Entry = { id: string; title: string; steps: number };

const errors: string[] = [];

function fail(msg: string): never {
  console.error(`smoke: ${msg}`);
  process.exit(1);
}

function contentDirs(): string[] {
  const out = [FIXTURE];
  if (existsSync(join(REAL, "guides.json"))) out.push(REAL);
  else console.log("smoke: no generated content in public/guides (run npm run data on the Mac); fixture only");
  return out;
}

function serve(content: string): Promise<Server> {
  const server = createServer((req, res) => {
    const path = decodeURIComponent(new URL(req.url ?? "/", "http://x").pathname);
    const [root, rel] = path.startsWith("/guides/")
      ? [content, path.slice(8)]
      : [DIST, path === "/" ? "index.html" : path.slice(1)];
    const file = normalize(join(root, rel));
    if (!file.startsWith(root + sep) || !existsSync(file) || !statSync(file).isFile()) {
      res.writeHead(404).end();
      return;
    }
    res.writeHead(200, { "content-type": TYPES[extname(file)] ?? "application/octet-stream" }).end(readFileSync(file));
  });
  return new Promise((ok) => server.listen(0, "127.0.0.1", () => ok(server)));
}

async function waitReady(page: Page, flag: string): Promise<void> {
  await page
    .waitForFunction((f) => document.body.dataset["ready"] === f || Boolean(document.body.dataset["error"]), flag, {
      timeout: TIMEOUT,
    })
    .catch(async () => {
      const state = await page.evaluate(() => ({
        ...document.body.dataset,
        text: (document.body.textContent ?? "").slice(0, 300),
        canvases: document.querySelectorAll("canvas").length,
        hidden: document.hidden,
      }));
      fail(`timed out waiting for ${flag}: ${JSON.stringify(state)}\n${errors.join("\n")}`);
    });
  const err = await page.evaluate(() => document.body.dataset["error"] ?? "");
  if (err) fail(`${flag}: ${err}`);
}

async function drawnFraction(page: Page): Promise<number> {
  return page.evaluate(() => {
    const c = document.querySelector("canvas");
    if (!c) return 0;
    const w = 96;
    const h = Math.max(1, Math.round((w * c.height) / c.width));
    const t = document.createElement("canvas");
    t.width = w;
    t.height = h;
    const g = t.getContext("2d");
    if (!g) return 0;
    g.drawImage(c, 0, 0, w, h);
    const px = g.getImageData(0, 0, w, h).data;
    let hit = 0;
    for (let i = 0; i < px.length; i += 4) {
      const r = px[i] ?? 0;
      const gg = px[i + 1] ?? 0;
      const b = px[i + 2] ?? 0;
      if (Math.max(r, gg, b) - Math.min(r, gg, b) > 40 || Math.max(r, gg, b) < 140) hit++;
    }
    return hit / (w * h);
  });
}

async function checkPhoneWidth(page: Page, id: string): Promise<void> {
  await page.setViewportSize(PHONE);
  const cut = await page.evaluate(() =>
    [...document.querySelectorAll(".guide button, .guide a")]
      .filter((e) => e.getBoundingClientRect().right > window.innerWidth + 0.5)
      .map((e) => e.getAttribute("title") ?? e.tagName.toLowerCase()),
  );
  if (cut.length) fail(`${id}: past the right edge of a ${PHONE.width} px screen: ${cut.slice(0, 5).join(", ")}`);
  await page.setViewportSize(DESKTOP);
}

async function run(content: string): Promise<void> {
  const index = JSON.parse(readFileSync(join(content, "guides.json"), "utf8")) as { guides: Entry[] };
  const server = await serve(content);
  const base = `http://127.0.0.1:${(server.address() as AddressInfo).port}/`;
  const chrome = process.env["CHROME_PATH"];
  const browser = await chromium.launch({
    ...(chrome ? { executablePath: chrome } : { channel: "chrome" }),
    headless: true,
    args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
  });
  const page = await browser.newPage({ viewport: DESKTOP });
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  await page.goto(base);
  await waitReady(page, "home");
  const cards = await page.locator("a.card").count();
  if (cards !== index.guides.length) fail(`home shows ${cards} guides, expected ${index.guides.length}`);
  if (SHOTS) {
    mkdirSync(SHOTS, { recursive: true });
    await page.screenshot({ timeout: TIMEOUT, path: join(SHOTS, "home.png") });
  }
  for (const g of index.guides) {
    const t0 = Date.now();
    await page.goto(`${base}#/${g.id}/1`);
    await waitReady(page, `${g.id}/1`);
    await checkPhoneWidth(page, g.id);
    await page.keyboard.press("ArrowRight");
    if (g.steps > 1) await waitReady(page, `${g.id}/2`);
    for (let k = 1; k <= g.steps; k++) {
      await page.evaluate((h) => window.location.replace(h), `#/${g.id}/${k}@1`);
      await waitReady(page, `${g.id}/${k}`);
      const caption = (await page.locator(".caption").textContent()) ?? "";
      if (!caption.trim()) fail(`${g.id} step ${k} has no caption`);
      const drawn = await drawnFraction(page);
      if (drawn < 0.005) fail(`${g.id} step ${k}: the 3D view looks empty (${(drawn * 100).toFixed(2)} % drawn)`);
      if (SHOTS && (k === 1 || k === g.steps || k === Math.ceil(g.steps / 2))) {
        await page.evaluate((h) => window.location.replace(h), `#/${g.id}/${k}@0.45`);
        await page.waitForTimeout(400);
        await page.screenshot({ timeout: TIMEOUT, path: join(SHOTS, `${g.id}-${String(k).padStart(2, "0")}.png`) });
      }
    }
    await page.evaluate((h) => window.location.replace(h), `#/${g.id}/x@1`);
    await waitReady(page, `${g.id}/x`);
    const spread = await drawnFraction(page);
    if (spread < 0.005) fail(`${g.id} exploded: the 3D view looks empty (${(spread * 100).toFixed(2)} % drawn)`);
    if (SHOTS) {
      await page.waitForTimeout(1500);
      await page.screenshot({ timeout: TIMEOUT, path: join(SHOTS, `${g.id}-x.png`) });
    }
    await page.evaluate((h) => window.location.replace(h), `#/${g.id}/${g.steps}@1`);
    await waitReady(page, `${g.id}/${g.steps}`);
    await page.locator("button[title^='Parts']").click();
    await page.locator("button[title^='Parts']").click();
    const rows = await page.locator(".bom li").count();
    if (rows === 0 && g.steps > 0) {
      await page.getByRole("tab", { name: "All parts" }).click();
      if ((await page.locator(".bom li").count()) === 0) fail(`${g.id}: the parts list is empty`);
    }
    console.log(`smoke: ${g.id} ok, ${g.steps} steps in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  }
  await browser.close();
  server.close();
  if (errors.length) fail(`page errors:\n${errors.join("\n")}`);
}

if (!existsSync(join(DIST, "index.html"))) fail("no dist/index.html: run npm run build first");
if (!existsSync(join(FIXTURE, "guides.json"))) fail("no fixture: run npm run fixture first");
for (const dir of contentDirs()) {
  console.log(`smoke: ${dir}`);
  await run(dir);
}
console.log("smoke: all guides ok");
