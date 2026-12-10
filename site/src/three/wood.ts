import {
  CanvasTexture,
  Color,
  CylinderGeometry,
  Mesh,
  MeshStandardMaterial,
  RepeatWrapping,
  SRGBColorSpace,
} from "three";

function seeded(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

let grain: CanvasTexture | undefined;

export function plywoodTexture(): CanvasTexture {
  if (grain) return grain;
  const size = 512;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const g = canvas.getContext("2d");
  if (g) {
    const rand = seeded(7);
    g.fillStyle = "#e6cc9d";
    g.fillRect(0, 0, size, size);
    for (let i = 0; i < 140; i++) {
      const y = rand() * size;
      const amp = 2 + rand() * 6;
      const freq = 0.004 + rand() * 0.01;
      const phase = rand() * Math.PI * 2;
      g.strokeStyle = `rgba(120, 78, 36, ${0.04 + rand() * 0.1})`;
      g.lineWidth = 0.6 + rand() * 2.2;
      g.beginPath();
      for (let x = -4; x <= size + 4; x += 8) {
        const yy = y + Math.sin(x * freq + phase) * amp;
        if (x < 0) g.moveTo(x, yy);
        else g.lineTo(x, yy);
      }
      g.stroke();
    }
  }
  grain = new CanvasTexture(canvas);
  grain.colorSpace = SRGBColorSpace;
  grain.wrapS = RepeatWrapping;
  grain.wrapT = RepeatWrapping;
  grain.anisotropy = 4;
  return grain;
}

export function plywoodDisc(radius: number, thickness = 0.006): Mesh {
  const map = plywoodTexture();
  const top = new MeshStandardMaterial({ map, roughness: 0.85, color: new Color("#ffffff") });
  const edge = new MeshStandardMaterial({ color: new Color("#c9a66e"), roughness: 0.9 });
  const disc = new Mesh(new CylinderGeometry(radius, radius, thickness, 96, 1), [edge, top, top]);
  disc.position.y = -thickness / 2;
  disc.receiveShadow = true;
  return disc;
}
