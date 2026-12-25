import {
  ACESFilmicToneMapping,
  Box3,
  CircleGeometry,
  Color,
  DirectionalLight,
  Group,
  HemisphereLight,
  Mesh,
  type Object3D,
  PCFSoftShadowMap,
  PerspectiveCamera,
  PMREMGenerator,
  Scene,
  ShadowMaterial,
  SRGBColorSpace,
  Vector3,
  WebGLRenderer,
} from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { onFrame } from "../frame";

export type StageOptions = {
  fov?: number;
  spin?: boolean;
  autoSpin?: number;
  shadowSize?: number;
  yaw?: number;
  shiftX?: number;
  shiftY?: number;
};

export class Stage {
  readonly scene = new Scene();
  readonly camera: PerspectiveCamera;
  readonly renderer: WebGLRenderer;
  readonly turntable = new Group();
  readonly sun: DirectionalLight;
  private readonly updates = new Set<(dt: number, now: number) => void>();
  private stopLoop: (() => void) | undefined;
  private yaw = 0;
  private yawVelocity = 0;
  private dragging = false;
  private idle = 0;
  private readonly autoSpin: number;
  private readonly shiftX: number;
  private readonly shiftY: number;
  private readonly host: HTMLElement;
  private framed:
    | { center: Vector3; radius: number; elevation: number; azimuth: number; fill: number }
    | undefined;

  constructor(host: HTMLElement, options: StageOptions = {}) {
    this.host = host;
    this.autoSpin = options.autoSpin ?? 0.18;
    this.yaw = options.yaw ?? 0;
    this.shiftX = options.shiftX ?? 0;
    this.shiftY = options.shiftY ?? 0;
    this.camera = new PerspectiveCamera(options.fov ?? 30, 1, 0.005, 20);
    this.renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.outputColorSpace = SRGBColorSpace;
    this.renderer.toneMapping = ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 0.92;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFSoftShadowMap;
    host.prepend(this.renderer.domElement);

    const pmrem = new PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.45;
    pmrem.dispose();

    this.scene.add(new HemisphereLight(new Color("#ffffff"), new Color("#c9b08a"), 0.75));
    const size = options.shadowSize ?? 0.5;
    this.sun = new DirectionalLight(new Color("#fff3e0"), 1.9);
    this.sun.position.set(0.5, 1.2, 0.7);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.camera.left = -size;
    this.sun.shadow.camera.right = size;
    this.sun.shadow.camera.top = size;
    this.sun.shadow.camera.bottom = -size;
    this.sun.shadow.camera.near = 0.1;
    this.sun.shadow.camera.far = 3;
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.002;
    this.sun.shadow.radius = 6;
    this.scene.add(this.sun);

    const ground = new Mesh(
      new CircleGeometry(size * 2.4, 64),
      new ShadowMaterial({ opacity: 0.16, depthWrite: false }),
    );
    ground.rotation.x = -Math.PI / 2;
    // Sit just below y = 0 so the catcher does not z-fight with the plywood disc top or wheel bottoms.
    ground.position.y = -0.0015;
    ground.receiveShadow = true;
    this.scene.add(ground);
    this.scene.add(this.turntable);

    new ResizeObserver(() => this.resize()).observe(host);
    new IntersectionObserver(
      (entries) => {
        for (const e of entries) this.setRunning(e.isIntersecting);
      },
      { rootMargin: "100px" },
    ).observe(host);
    if (options.spin !== false) this.bindSpin();
    this.resize();
  }

  onUpdate(update: (dt: number, now: number) => void): () => void {
    this.updates.add(update);
    return () => {
      this.updates.delete(update);
    };
  }

  frame(
    target: Object3D | Box3,
    options: { elevation?: number; azimuth?: number; fill?: number } = {},
  ): void {
    let box: Box3;
    if (target instanceof Box3) box = target;
    else {
      target.updateMatrixWorld(true);
      box = new Box3().setFromObject(target);
    }
    const center = box.getCenter(new Vector3());
    const radius = box.getSize(new Vector3()).length() / 2;
    this.framed = {
      center,
      radius,
      elevation: options.elevation ?? 0.42,
      azimuth: options.azimuth ?? 0.75,
      fill: options.fill ?? 1,
    };
    this.placeCamera();
  }

  ready(): void {
    this.host.classList.add("ready");
  }

  private placeCamera(): void {
    const f = this.framed;
    if (!f) return;
    const vfov = (this.camera.fov * Math.PI) / 180;
    const hfov = 2 * Math.atan(Math.tan(vfov / 2) * this.camera.aspect);
    const dist = (f.radius / Math.sin(Math.min(vfov, hfov) / 2)) * f.fill;
    const dir = new Vector3(
      Math.cos(f.elevation) * Math.sin(f.azimuth),
      Math.sin(f.elevation),
      Math.cos(f.elevation) * Math.cos(f.azimuth),
    );
    this.camera.position.copy(f.center).addScaledVector(dir, dist);
    this.camera.lookAt(f.center);
    this.camera.updateProjectionMatrix();
  }

  private resize(): void {
    const w = Math.max(1, this.host.clientWidth);
    const h = Math.max(1, this.host.clientHeight);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    if (this.shiftX && w / h > 1.25) this.camera.setViewOffset(w, h, -w * this.shiftX, 0, w, h);
    else if (this.shiftY && w / h < 0.9) this.camera.setViewOffset(w, h, 0, h * this.shiftY, w, h);
    else this.camera.clearViewOffset();
    this.camera.updateProjectionMatrix();
    this.placeCamera();
    this.render();
  }

  private setRunning(on: boolean): void {
    if (on && !this.stopLoop) {
      this.stopLoop = onFrame((dt, now) => this.tick(dt, now));
    } else if (!on && this.stopLoop) {
      this.stopLoop();
      this.stopLoop = undefined;
    }
  }

  private tick(dt: number, now: number): void {
    for (const u of this.updates) u(dt, now);
    if (!this.dragging) {
      this.idle += dt;
      const target = this.idle > 2.5 ? this.autoSpin : 0;
      this.yawVelocity += (target - this.yawVelocity) * Math.min(1, dt * (this.idle > 2.5 ? 0.8 : 3));
      this.yaw += this.yawVelocity * dt;
    }
    this.turntable.rotation.y = this.yaw;
    this.render();
  }

  private render(): void {
    this.renderer.render(this.scene, this.camera);
  }

  private bindSpin(): void {
    const el = this.renderer.domElement;
    let lastX = 0;
    let lastT = 0;
    el.addEventListener("pointerdown", (e) => {
      this.dragging = true;
      this.idle = 0;
      lastX = e.clientX;
      lastT = e.timeStamp;
      this.yawVelocity = 0;
      el.setPointerCapture(e.pointerId);
      this.host.classList.add("spun");
    });
    el.addEventListener("pointermove", (e) => {
      if (!this.dragging) return;
      const dx = e.clientX - lastX;
      const dt = Math.max(1, e.timeStamp - lastT) / 1000;
      const delta = (dx / Math.max(200, el.clientWidth)) * Math.PI * 1.6;
      this.yaw += delta;
      this.yawVelocity = delta / dt;
      lastX = e.clientX;
      lastT = e.timeStamp;
    });
    const end = () => {
      this.dragging = false;
      this.idle = 0;
    };
    el.addEventListener("pointerup", end);
    el.addEventListener("pointercancel", end);
  }
}
