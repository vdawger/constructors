import { reportEndpointError } from "../connectivity.ts";
import { Pulse } from "../three/effects";
import { isAddon } from "../three/models";
import { Stage } from "../three/stage";
import { Vehicle } from "../three/vehicle";
import { plywoodDisc } from "../three/wood";
import { $, radios } from "../ui";

export async function mount(host: HTMLElement): Promise<void> {
  const section = host.closest("section") ?? document;
  const addons = radios($("[data-radios=picker]", section));
  const drive = radios($("[data-radios=toggle]", section));

  const stage = new Stage(host, { autoSpin: 0.22, shadowSize: 0.35, yaw: -0.5 });
  stage.turntable.add(plywoodDisc(0.2));
  const vehicle = await Vehicle.create(null);
  stage.turntable.add(vehicle.group);

  const pulse = new Pulse(0.06);
  pulse.mesh.position.y = 0.0405;
  stage.turntable.add(pulse.mesh);
  vehicle.onSnap = () => pulse.fire();
  stage.onUpdate((dt) => vehicle.update(dt));

  const first = addons.value();
  await vehicle.mount(isAddon(first) ? first : "loader", false);
  if (drive.value() === "tracks") await vehicle.setTracks(true);
  stage.frame(vehicle.group, { elevation: 0.32, azimuth: 0.62, fill: 0.92 });
  stage.ready();

  addons.onChange((v) => {
    if (isAddon(v) && v !== vehicle.addon) {
      void vehicle.mount(v).catch((err) => {
        console.error(err);
        reportEndpointError(`/models/${v}.glb`, "model_swap", undefined, false);
      });
    }
  });
  drive.onChange((v) => {
    void vehicle.setTracks(v === "tracks").catch((err) => {
      console.error(err);
      reportEndpointError("/models/tracks.glb", "model_swap", undefined, false);
    });
  });
}
