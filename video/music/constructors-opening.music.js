import { chord, note, rand, saw, song, sound, stack } from "walzerjs";

const BARS = 42;
const SEC_PER_BAR = 2;
const STEPS = 32;

const CHORDS = [
  "C", "C",
  "C", "Bb", "F", "C", "G",
  "C", "Bb", "F", "C", "F", "G",
  "F", "G", "Am", "C", "F", "G", "Bb", "C",
  "Am", "F", "G",
  "C", "Bb", "F", "G",
  "C", "Bb", "F", "C", "G",
  "Am", "F", "C", "G",
  "C", "Bb", "F", "G",
  "C",
];

const perBar = (fill) => `<${Array.from({ length: BARS }, (_, bar) => fill(bar)).join(" ")}>`;
const inBars = (bar, from, to) => bar >= from && bar < to;

const timed = (events) => {
  const bars = Array.from({ length: BARS }, () => Array(STEPS).fill("~"));
  for (const [seconds, item] of events) {
    const step = Math.round((seconds / SEC_PER_BAR) * STEPS);
    bars[Math.floor(step / STEPS)][step % STEPS] = item;
  }
  return `<${bars.map((steps) => (steps.every((s) => s === "~") ? "~" : `[${steps.join(" ")}]`)).join(" ")}>`;
};

const PRESSES = [
  [2.2, "c6"], [13.0, "d6"], [25.6, "c6"], [47.2, "e6"], [55.5, "f6"], [65.3, "g6"],
];

const ROOT = { C: "c2", Bb: "bb1", F: "f2", G: "g2", Am: "a2" };
const OCTAVE = { C: "c3", Bb: "bb2", F: "f3", G: "g3", Am: "a3" };

const HOOK = {
  C: "[c5 ~ e5 g5 ~ g5 a5 g5]",
  Bb: "[f5 ~ d5 bb4 ~ d5 f5 d5]",
  F: "[c5 ~ a4 f4 ~ a4 c5 f5]",
  Cend: "[e5@3 d5 c5@2 ~@2]",
  G: "[b4 ~ d5 g5 ~ f5 d5 b4]",
};
const HOOK_BARS = [HOOK.C, HOOK.Bb, HOOK.F, HOOK.Cend];
const CLIMB = ["[f4 a4]", "[g4 b4]", "[a4 c5]", "[c5 e5]", "[c5 f5]", "[d5 g5]", "[f5 bb5]", "[g5 c6]"];
const CLAW = { Am: "[e5 ~ ~ c5 ~ ~ a4 ~]", F: "[f5 ~ ~ c5 ~ ~ a4 ~]", C: "[g5 ~ ~ e5 ~ ~ c5 ~]", G: "[g5 ~ ~ d5 ~ ~ b4 [d5 g5]]" };
const LADDER = [
  "[f4 a4 c5 f5]", "[g4 b4 d5 g5]", "[a4 c5 e5 a5]", "[c5 e5 g5 c6]",
  "[c5 f5 a5 c6]", "[d5 g5 b5 d6]", "[d5 f5 bb5 d6]", "[e5 g5 c6 e6]",
];

const leadBar = (bar) => {
  const c = CHORDS[bar];
  if (inBars(bar, 2, 6) || inBars(bar, 7, 11) || inBars(bar, 24, 27) || inBars(bar, 28, 32) || inBars(bar, 37, 40)) {
    const start = bar >= 37 ? 37 : bar >= 28 ? 28 : bar >= 24 ? 24 : bar >= 7 ? 7 : 2;
    return HOOK_BARS[bar - start];
  }
  if (bar === 11) return HOOK.F;
  if (bar === 40) return "[b4 d5 g5 b5 ~ g5 a5 b5]";
  if (c === "G" && (bar === 6 || bar === 12 || bar === 27 || bar === 32)) return HOOK.G;
  if (inBars(bar, 13, 21)) return `[${CLIMB[bar - 13].slice(1, -1).split(" ").map((n) => `${n}@2`).join(" ")}]`;
  if (inBars(bar, 33, 37)) return CLAW[c];
  if (bar === 41) return "[[c5, e5, g5, c6]@2 ~@2]";
  return "~";
};
const LEAD = perBar(leadBar);

const bassBar = (bar) => {
  const r = ROOT[CHORDS[bar]];
  const o = OCTAVE[CHORDS[bar]];
  if (bar < 2) return "~";
  if (bar === 41) return `[${r}@2 ~@2]`;
  if (inBars(bar, 21, 23)) return r;
  if (inBars(bar, 13, 21) || bar === 23) return `[${r}!8]`;
  return `[${r} ${r} ${o} ${r} ~ ${r} ${o} ${r}]`;
};

const PROGRESSION = `<${CHORDS.join(" ")}>`;

const CASCADE = [
  [42.0, "a6"], [42.19, "g6"], [42.31, "e6"], [42.5, "d6"], [42.75, "c6"], [42.88, "a5"],
  [43.12, "g5"], [43.25, "e5"], [43.5, "g5"], [43.69, "d5"], [43.81, "c5"], [44.06, "a4"],
  [44.5, "e6"], [44.62, "c6"], [44.88, "a5"], [45.0, "g5"], [45.25, "e5"], [45.5, "c5"],
];

const bass = note(perBar(bassBar))
  .sound("square").gate(0.8).adsr(0.004, 0.14, 0.45, 0.05)
  .hpf(38).lpf(560).lpenv(1.8).lpdecay(0.1)
  .velocity("1 .7 .9 .7 .75 .8 .9 .7").gain(0.7);

const brass = stack(
  chord(PROGRESSION).voicing("close").anchor("g4").struct("x ~ ~ x ~ ~ x ~").during("7-13 28-33 37-41"),
  chord(PROGRESSION).voicing("close").anchor("g4").struct("x ~ ~ ~").during("24-28 41-42"),
  chord(PROGRESSION).voicing("close").anchor("e4").struct("x").attack(0.35).velocity(0.6).during("17-21"),
).sound("brassChord").gate(0.55).release(0.12).hpf(180).lpf(4200).gain(0.27);

const lead = stack(
  note(LEAD).sound("marimba").velocity(".95 .7 .9 .75 .9 .7 .85 .75").hpf(300).gain(0.95).during("2-41"),
  note(LEAD).sound("marimba").gain(0.95).during("41-42"),
  note(LEAD).sound("square").adsr(0.002, 0.11, 0, 0.04).lpf(3200).hpf(400).gain(0.09).during("7-13 28-33 37-42"),
  note(LEAD).sound("glass").transpose(12).gain(0.12).during("37-42"),
).pan(0.56).delay(0.12).delaysync(3 / 8).delayfeedback(0.25);

const kit = stack(
  sound("rimclick*4").velocity(".9 .5 .7 .5").gain(0.35).during("0-1.5"),
  sound("[~ ~ ~ ~ ~ ~ ~ ~ snare ~ snare ~ snare snare snare snare]").velocity(saw.range(0.3, 0.9)).gain(0.45).during("1.5-2"),
  sound("[kick ~ ~ ~ ~ ~ kick ~ kick ~ ~ ~ ~ ~ ~ ~]").gain(0.32).during("2-13 24-41"),
  sound("kick*4").gain(0.32).during("13-21 23-24"),
  sound("kick ~ ~ ~").gain(0.32).during("21-23 41-42"),
  sound("~ snare ~ snare").gain(0.38).during("2-6.5 7-12.5 13-21 24-27.75 28-32.5 33-36 37-41"),
  sound("~ cp ~ cp").gain(0.3).during("2-6.5 7-12.5 13-23 24-27.75 28-32.5 33-36 37-41"),
  sound("[~ ~ ~ ~ ~ ~ ~ ~ snare ~ snare snare snare snare snare snare]").velocity(".6 .7 .8 .9").gain(0.5)
    .during("6.5-7 12.5-13 32.5-33"),
  sound("[~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ snare snare snare snare]").gain(0.5).during("27.75-28"),
  sound("[snare*4 snare*4 snare*8 snare*16]").velocity(saw.range(0.25, 1)).gain(0.45).during("23-24 36-37"),
  sound("hh*8").velocity(".8 .5 .7 .5").gain(0.28).during("7-21 24-37"),
  sound("hh*16").velocity(".8 .45 .65 .45").gain(0.26).during("37-41"),
  sound("sh*16").velocity(".7 .4 .55 .4").hpf(1500).gain(0.22).during("2-21 23-41"),
  sound("[~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ cb ~]").gain(0.3).during("24-33"),
  sound("[~ tb]*4").gain(0.22).during("37-41"),
  sound("crash ~ ~ ~").gain(0.32).during("2-3 7-8 13-14 24-25 28-29 37-38 41-42"),
).nudge(rand.seed(3).range(0, 0.004));

const pop = (part) => part.sound("sine").adsr(0.001, 0.07, 0, 0.04).penv(12).pdecay(0.04).hpf(300);

const toys = stack(
  sound(timed(PRESSES.map(([t]) => [t, "rimclick"]))).speed(1.6).gain(1.43),
  sound(timed(PRESSES.map(([t]) => [t, "snap"]))).gain(1.08),
  pop(note(timed(PRESSES.map(([t, p]) => [t + 0.12, p])))).gain(0.95),
  note("<[c5 ~ g4 ~ c5 ~ e5 ~] [g5 ~ ~ ~ c6 ~ ~ ~]>").sound("kalimba").gain(1.9).during("0-2"),
  pop(note(perBar((bar) => (inBars(bar, 13, 21) ? `[~ ${LADDER[bar - 13].slice(1, -1).split(" ").join(" ~ ")}]` : "~")))).gain(0.76),
  pop(note(timed(CASCADE))).gain(0.85),
  pop(note("[~ ~ ~ g5 ~ ~ ~ ~ ~ ~ ~ c6 ~ ~ ~ ~]")).gain(0.57).during("24-28"),
  sound("[~ snap]*4").velocity(".9 .6 .8 .6").gain(0.71).during("33-37"),
  note("[c6 e6 g6 c7 ~@12]").sound("glass").gain(0.71).during("41-42"),
).pan(0.44);

const room = (track) => track.roomsize(1.4).roomlp(6000).roomdim(1200).room(0.18);
const master = { gain: 1.4, ceiling: -2.5, compressor: { threshold: -14, ratio: 2, attack: 0.015, release: 0.15 } };

export default song(
  { title: "Constructors Opening", bpm: 120, bars: BARS, loop: false, seed: 7, each: room, master },
  { kit, bass, brass, lead, toys },
);
