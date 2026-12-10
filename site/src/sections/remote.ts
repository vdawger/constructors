import {
  Box3,
  Color,
  Group,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  type Object3D,
  SphereGeometry,
  Vector3,
} from "three";
import { after, ease, reducedMotion, tween } from "../frame";
import { Pulse } from "../three/effects";
import { type AddonId, loadModel } from "../three/models";
import { Stage } from "../three/stage";
import { Vehicle } from "../three/vehicle";
import { plywoodDisc } from "../three/wood";
import { $, radios } from "../ui";

const FLEET: readonly AddonId[] = ["loader", "dump", "forklift"];
const SLOTS = [
  { x: -0.25, z: -0.06, yaw: -Math.PI / 2 + 0.75 },
  { x: 0, z: -0.14, yaw: -Math.PI / 2 + 0.55 },
  { x: 0.25, z: -0.06, yaw: -Math.PI / 2 - 0.55 },
] as const;
const LED_ON = new Color("#3dfa7a");

function glow(o: Object3D | undefined): MeshStandardMaterial | undefined {
  if (!(o instanceof Mesh) || !(o.material instanceof MeshStandardMaterial)) return undefined;
  const m = o.material.clone();
  o.material = m;
  return m;
}

export async function mount(host: HTMLElement): Promise<void> {
  const section = host.closest("section") ?? document;
  const channels = radios($("[data-radios=channels]", section));
  const stage = new Stage(host, { spin: false, autoSpin: 0, shadowSize: 0.5 });

  const [remote, ...fleet] = await Promise.all([
    loadModel("remote"),
    ...FLEET.map((id) => Vehicle.create(id, false)),
  ]);
  const remoteHolder = new Group();
  remoteHolder.add(remote.root);
  remoteHolder.position.set(0, 0.004, 0.17);
  remoteHolder.scale.setScalar(1.5);
  stage.scene.add(remoteHolder);

  const leds = ["remote_led_d2", "remote_led_d3", "remote_led_d4"].map((n) =>
    glow(remote.root.getObjectByName(n)),
  );
  const chButton = remote.root.getObjectByName("remote_switch_sw8");
  const chRest = chButton?.position.clone();

  const pads: Pulse[] = [];
  fleet.forEach((v, i) => {
    const slot = SLOTS[i];
    if (!slot) return;
    const pad = plywoodDisc(0.13, 0.004);
    const holder = new Group();
    holder.position.set(slot.x, 0, slot.z);
    holder.add(pad);
    v.group.rotation.y = slot.yaw;
    holder.add(v.group);
    const pulse = new Pulse(0.11, "#3dfa7a");
    pulse.mesh.position.y = 0.003;
    holder.add(pulse.mesh);
    pads.push(pulse);
    stage.scene.add(holder);
    stage.onUpdate((dt) => v.update(dt));
  });

  const beam = new Group();
  stage.scene.add(beam);
  const dot = new SphereGeometry(0.006, 16, 12);
  const send = (to: Vector3) => {
    const from = new Vector3(0, 0.04, 0.17);
    for (let k = 0; k < 4; k++) {
      const m = new Mesh(dot, new MeshBasicMaterial({ color: LED_ON, transparent: true }));
      beam.add(m);
      after(k * 0.09, () =>
        tween(
          0.55,
          (t) => {
            const e = ease.inOut(t);
            m.position.lerpVectors(from, to, e);
            m.position.y += Math.sin(Math.PI * e) * 0.08;
            m.material.opacity = 1 - t * 0.6;
          },
          () => beam.remove(m),
        ),
      );
    }
  };

  let active = -1;
  const select = (i: number) => {
    if (i === active) return;
    active = i;
    channels.set(String(i));
    leds.forEach((m, k) => {
      if (!m) return;
      m.emissive.copy(k === i ? LED_ON : new Color(0));
      m.emissiveIntensity = k === i ? 2.5 : 0;
    });
    if (chButton && chRest) {
      tween(0.25, (t) => {
        chButton.position.copy(chRest);
        chButton.position.z -= Math.sin(Math.PI * t) * 1.2;
      });
    }
    const slot = SLOTS[i];
    if (slot) send(new Vector3(slot.x, 0.06, slot.z));
    after(0.6, () => {
      if (active !== i) return;
      pads[i]?.fire(0.9, 1.6);
      fleet.forEach((v, k) => {
        if (k === i) v.playOnce();
        else v.rest();
      });
    });
  };

  let auto = !reducedMotion();
  let cancel: (() => void) | undefined;
  const loop = () => {
    cancel = after(5, () => {
      if (!auto) return;
      select((active + 1) % FLEET.length);
      loop();
    });
  };
  channels.onChange((v) => {
    auto = false;
    cancel?.();
    select(Number(v));
  });

  stage.frame(new Box3(new Vector3(-0.36, 0, -0.24), new Vector3(0.36, 0.1, 0.26)), {
    elevation: 0.5,
    azimuth: 0,
    fill: 0.66,
  });
  select(Number(channels.value() ?? 0));
  loop();
  stage.ready();
}
