import { type AnimationClip, AnimationMixer, Group } from "three";
import { BUILD_VIDEO } from "../config";
import { ease, reducedMotion } from "../frame";
import { clip, loadModel } from "../three/models";
import { Stage } from "../three/stage";
import { plywoodDisc } from "../three/wood";
import { $ } from "../ui";

const GROUPS: readonly { label: string; match: RegExp }[] = [
  { label: "Board", match: /^(pcb_parts|controls)/ },
  { label: "Motors", match: /^(drive_|aux_drive)/ },
  { label: "Gears", match: /^(axles_|pto)/ },
  { label: "Walls", match: /_wall_/ },
  { label: "Belts", match: /^belt_/ },
  { label: "Wheels", match: /^wheels_/ },
  { label: "Deck", match: /^(fixings|battery|deck|hatch)/ },
];

const DROP_AT = 0.4;
const DROP_FOR = 0.9;
const HOLD = 2.6;
const DROP_H = 0.16;

type Step = { label: string; start: number; end: number };

function stepsOf(c: AnimationClip): Step[] {
  const spans = new Map<string, { start: number; end: number }>();
  for (const track of c.tracks) {
    const node = track.name.slice(0, track.name.lastIndexOf("."));
    const group = GROUPS.find((g) => g.match.test(node));
    if (!group) continue;
    const size = track.getValueSize();
    const v = track.values;
    const n = track.times.length;
    const at = (i: number, k: number) => v[i * size + k] ?? 0;
    const same = (a: number, b: number) => {
      for (let k = 0; k < size; k++) if (Math.abs(at(a, k) - at(b, k)) > 1e-4) return false;
      return true;
    };
    let first = 0;
    while (first < n - 1 && same(first, first + 1)) first++;
    let last = n - 1;
    while (last > 0 && same(last, last - 1)) last--;
    if (last <= first) continue;
    const s = spans.get(group.label) ?? { start: Number.POSITIVE_INFINITY, end: 0 };
    s.start = Math.min(s.start, track.times[first] ?? 0);
    s.end = Math.max(s.end, track.times[last] ?? 0);
    spans.set(group.label, s);
  }
  return GROUPS.flatMap((g) => {
    const s = spans.get(g.label);
    return s ? [{ label: g.label, ...s }] : [];
  });
}

function mountVideo(): void {
  if (!BUILD_VIDEO) return;
  const slot = $("[data-build-video]");
  const video = document.createElement("video");
  video.src = BUILD_VIDEO;
  video.controls = true;
  video.playsInline = true;
  video.preload = "metadata";
  slot.replaceChildren(video);
}

export async function mount(host: HTMLElement): Promise<void> {
  mountVideo();
  const scrub = $("[data-build-scrub]", host);
  const play = $("[data-build-play]", host);
  const list = $("[data-steps]", host);
  const stage = new Stage(host, { autoSpin: 0.12, shadowSize: 0.35, yaw: -0.7 });
  stage.turntable.add(plywoodDisc(0.2));

  const [skate, loader] = await Promise.all([loadModel("skateboard"), loadModel("loader")]);
  const build = clip(skate, "build");
  if (!build) throw new Error("skateboard.glb has no build clip");
  const group = new Group();
  group.add(skate.root, loader.root);
  stage.turntable.add(group);
  const mixer = new AnimationMixer(group);
  const action = mixer.clipAction(build, skate.root);
  action.play();

  const steps: Step[] = [
    ...stepsOf(build),
    { label: "Add-on", start: build.duration + DROP_AT, end: build.duration + DROP_AT + DROP_FOR },
  ];
  const items = steps.map((s) => {
    const li = document.createElement("li");
    li.textContent = s.label;
    li.title = s.label;
    list.append(li);
    return li;
  });

  const total = build.duration + DROP_AT + DROP_FOR + HOLD;
  let time = reducedMotion() ? total - HOLD : 0;
  let playing = !reducedMotion();
  let dragging = false;

  const setPlaying = (on: boolean) => {
    playing = on;
    play.setAttribute("aria-label", on ? "Pause" : "Play");
    play.querySelector("use")?.setAttribute("href", on ? "#i-pause" : "#i-play");
  };
  setPlaying(playing);
  play.addEventListener("click", () => {
    if (!playing && time >= total - 0.01) time = 0;
    setPlaying(!playing);
  });
  if (scrub instanceof HTMLInputElement) {
    scrub.addEventListener("input", () => {
      dragging = true;
      setPlaying(false);
      time = Number(scrub.value) * total;
    });
    scrub.addEventListener("change", () => {
      dragging = false;
    });
  }

  const apply = () => {
    action.time = Math.min(time, build.duration - 1e-4);
    mixer.update(0);
    const d = (time - build.duration - DROP_AT) / DROP_FOR;
    loader.root.visible = d > 0;
    loader.root.position.y = DROP_H * (1 - ease.bounce(Math.min(1, Math.max(0, d))));
    items.forEach((li, i) => {
      const s = steps[i];
      if (!s) return;
      li.classList.toggle("done", time >= s.end);
      li.classList.toggle("now", time >= s.start && time < s.end);
    });
    if (!dragging && scrub instanceof HTMLInputElement) scrub.value = String(time / total);
  };

  stage.onUpdate((dt) => {
    if (playing) {
      time += dt;
      if (time > total) time = 0;
    }
    apply();
  });

  time = total - HOLD;
  apply();
  stage.frame(group, { elevation: 0.42, azimuth: 0.7, fill: 1.15 });
  time = reducedMotion() ? total - HOLD : 0;
  apply();
  stage.ready();
}
