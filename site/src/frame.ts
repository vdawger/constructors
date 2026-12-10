type Tick = (dt: number, now: number) => void;

const ticks = new Set<Tick>();
let last = 0;
let running = false;

function loop(time: number): void {
  const now = time / 1000;
  const dt = Math.min(0.05, Math.max(0, now - last));
  last = now;
  for (const tick of ticks) tick(dt, now);
  if (ticks.size > 0) requestAnimationFrame(loop);
  else running = false;
}

export function onFrame(tick: Tick): () => void {
  ticks.add(tick);
  if (!running) {
    running = true;
    last = performance.now() / 1000;
    requestAnimationFrame(loop);
  }
  return () => {
    ticks.delete(tick);
  };
}

export function after(seconds: number, run: () => void): () => void {
  let left = seconds;
  const stop = onFrame((dt) => {
    left -= dt;
    if (left <= 0) {
      stop();
      run();
    }
  });
  return stop;
}

export function tween(seconds: number, step: (t: number) => void, done?: () => void): () => void {
  let t = 0;
  const stop = onFrame((dt) => {
    t = Math.min(1, t + dt / seconds);
    step(t);
    if (t >= 1) {
      stop();
      done?.();
    }
  });
  return stop;
}

export const ease = {
  inOut: (t: number): number => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2),
  out: (t: number): number => 1 - (1 - t) ** 3,
  in: (t: number): number => t * t * t,
  bounce: (t: number): number => {
    const n = 7.5625;
    const d = 2.75;
    if (t < 1 / d) return n * t * t;
    if (t < 2 / d) return n * (t - 1.5 / d) ** 2 + 0.75;
    if (t < 2.5 / d) return n * (t - 2.25 / d) ** 2 + 0.9375;
    return n * (t - 2.625 / d) ** 2 + 0.984375;
  },
};

export const reducedMotion = (): boolean => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
