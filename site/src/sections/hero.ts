import { Box3, Group, Vector3 } from "three";
import { HERO_VIDEO } from "../config";
import { reportEndpointError } from "../connectivity.ts";
import { reducedMotion } from "../frame";
import { type AddonId, loadModel } from "../three/models";
import { Stage } from "../three/stage";
import { Vehicle } from "../three/vehicle";
import { plywoodDisc } from "../three/wood";

const CREW: readonly { id: AddonId; x: number; z: number; yaw: number; hold: number }[] = [
  { id: "loader", x: 0.02, z: 0.1, yaw: 0.25, hold: 0.8 },
  { id: "dump", x: -0.25, z: -0.1, yaw: -0.5, hold: 1.4 },
  { id: "forklift", x: 0.24, z: -0.14, yaw: 2.6, hold: 1.1 },
];

function mountVideo(host: HTMLElement, src: string, fallback: () => void): void {
  const video = document.createElement("video");
  video.src = src;
  video.muted = true;
  video.loop = true;
  video.autoplay = !reducedMotion();
  video.playsInline = true;
  video.preload = "auto";
  const poster = host.querySelector("img");
  if (poster) video.poster = poster.src;
  video.addEventListener("canplay", () => host.classList.add("ready"), { once: true });
  video.addEventListener(
    "error",
    () => {
      video.remove();
      fallback();
    },
    { once: true },
  );
  host.prepend(video);
}

export async function mount(host: HTMLElement): Promise<void> {
  if (HERO_VIDEO) {
    mountVideo(host, HERO_VIDEO, () => {
      void mountScene(host).catch((err) => {
        console.error(err);
        for (const canvas of host.querySelectorAll("canvas")) canvas.remove();
        host.classList.remove("ready");
        host.classList.add("failed");
        reportEndpointError("/models/hero", "scene_fallback", undefined, true);
      });
    });
  } else {
    await mountScene(host);
  }
}

async function mountScene(host: HTMLElement): Promise<void> {
  const stage = new Stage(host, {
    spin: false,
    autoSpin: 0.08,
    shadowSize: 0.6,
    yaw: 0.3,
    shiftX: 0.22,
    shiftY: 0.2,
  });
  const site = new Group();
  site.add(plywoodDisc(0.46, 0.012));
  const crew = await Promise.all(CREW.map((c) => Vehicle.create(c.id, !reducedMotion())));
  crew.forEach((v, i) => {
    const c = CREW[i];
    if (!c) return;
    v.group.position.set(c.x, 0, c.z);
    v.group.rotation.y = c.yaw;
    v.setCycling(!reducedMotion(), c.hold);
    site.add(v.group);
    stage.onUpdate((dt) => v.update(dt));
  });
  const remote = await loadModel("remote");
  const holder = new Group();
  holder.add(remote.root);
  holder.position.set(-0.05, 0.012, 0.3);
  holder.rotation.y = 0.4;
  site.add(holder);
  stage.turntable.add(site);
  stage.frame(new Box3(new Vector3(-0.34, 0, -0.26), new Vector3(0.34, 0.12, 0.34)), {
    elevation: 0.3,
    azimuth: 0.2,
    fill: 0.6,
  });
  stage.ready();
}
