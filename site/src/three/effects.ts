import { Color, DoubleSide, Mesh, MeshBasicMaterial, RingGeometry } from "three";
import { ease, tween } from "../frame";

export class Pulse {
  readonly mesh: Mesh<RingGeometry, MeshBasicMaterial>;

  constructor(radius: number, color = "#f2b705") {
    this.mesh = new Mesh(
      new RingGeometry(radius * 0.86, radius, 64),
      new MeshBasicMaterial({
        color: new Color(color),
        transparent: true,
        opacity: 0,
        side: DoubleSide,
        depthWrite: false,
      }),
    );
    this.mesh.rotation.x = -Math.PI / 2;
    this.mesh.renderOrder = 2;
  }

  fire(seconds = 0.7, grow = 2.4): void {
    tween(seconds, (t) => {
      const s = 1 + ease.out(t) * (grow - 1);
      this.mesh.scale.set(s, s, s);
      this.mesh.material.opacity = 0.85 * (1 - t);
    });
  }
}
