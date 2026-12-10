import { type AnimationAction, AnimationMixer, Group, LoopOnce } from "three";
import { after, ease, tween } from "../frame";
import { type AddonId, clip, loadModel, type Model, occurrence } from "./models";

const DROP = 0.16;
const WHEELED = ["belt_left", "belt_right", "wheels_left", "wheels_right"];

type Mounted = { id: AddonId; model: Model; action: AnimationAction | undefined };

export class Vehicle {
  readonly group = new Group();
  readonly mixer: AnimationMixer;
  onSnap: ((id: AddonId) => void) | undefined;
  private readonly skate: Model;
  private tracks: Model | undefined;
  private current: Mounted | undefined;
  private token = 0;
  private hold = 0.7;
  private cycling = true;
  private cancelHold: (() => void) | undefined;

  private constructor(skate: Model) {
    this.skate = skate;
    this.group.add(skate.root);
    this.mixer = new AnimationMixer(this.group);
    this.mixer.addEventListener("finished", (e) => {
      const action = this.current?.action;
      if (!action || e.action !== action || !this.cycling) return;
      this.cancelHold?.();
      this.cancelHold = after(this.hold, () => {
        action.timeScale = -action.timeScale;
        action.paused = false;
      });
    });
  }

  static async create(addon: AddonId | null, play = true): Promise<Vehicle> {
    const v = new Vehicle(await loadModel("skateboard"));
    if (addon) await v.mount(addon, false, play);
    return v;
  }

  get addon(): AddonId | undefined {
    return this.current?.id;
  }

  get skateboard(): Model {
    return this.skate;
  }

  update(dt: number): void {
    this.mixer.update(dt);
  }

  setCycling(on: boolean, hold = 0.7): void {
    this.cycling = on;
    this.hold = hold;
    const action = this.current?.action;
    if (!action) return;
    if (on && action.paused) {
      action.timeScale = -action.timeScale;
      action.paused = false;
    }
  }

  playOnce(): void {
    const action = this.current?.action;
    if (!action) return;
    this.cancelHold?.();
    action.reset();
    action.timeScale = 1;
    action.play();
    this.cycling = true;
  }

  rest(): void {
    this.cycling = false;
    this.cancelHold?.();
    const action = this.current?.action;
    if (!action || (!action.isRunning() && action.time <= 0)) return;
    action.timeScale = -Math.abs(action.timeScale);
    action.paused = false;
  }

  async mount(id: AddonId | null, animate = true, play = true): Promise<void> {
    const token = ++this.token;
    const old = this.current;
    this.current = undefined;
    this.cancelHold?.();
    if (old) {
      const root = old.model.root;
      const y0 = root.position.y;
      if (animate) {
        tween(
          0.4,
          (t) => {
            root.position.y = y0 + ease.in(t) * DROP * 1.4;
          },
          () => {
            old.action?.stop();
            this.group.remove(root);
          },
        );
      } else {
        old.action?.stop();
        this.group.remove(root);
      }
    }
    if (!id) return;
    const model = await loadModel(id);
    if (token !== this.token) return;
    const action = this.makeAction(model);
    this.current = { id, model, action };
    this.group.add(model.root);
    if (!animate) {
      if (play) action?.play();
      return;
    }
    model.root.position.y = DROP;
    model.root.visible = false;
    after(old ? 0.25 : 0, () => {
      if (token !== this.token) return;
      model.root.visible = true;
      tween(
        0.75,
        (t) => {
          model.root.position.y = DROP * (1 - ease.bounce(t));
        },
        () => {
          if (token !== this.token) return;
          this.onSnap?.(id);
          after(0.35, () => {
            if (token === this.token) action?.play();
          });
        },
      );
    });
  }

  async setTracks(on: boolean): Promise<void> {
    if (on && !this.tracks) {
      this.tracks = await loadModel("tracks");
    }
    for (const name of WHEELED) {
      const o = occurrence(this.skate.root, name);
      if (o) o.visible = !on;
    }
    if (this.tracks) {
      if (on) this.group.add(this.tracks.root);
      else this.group.remove(this.tracks.root);
    }
  }

  private makeAction(model: Model): AnimationAction | undefined {
    const c = clip(model, "action");
    if (!c) return undefined;
    const action = this.mixer.clipAction(c, model.root);
    action.setLoop(LoopOnce, 1);
    action.clampWhenFinished = true;
    action.timeScale = 1;
    return action;
  }
}
