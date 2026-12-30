import {
  ACESFilmicToneMapping,
  Box3,
  BoxGeometry,
  CanvasTexture,
  Color,
  CylinderGeometry,
  DirectionalLight,
  Fog,
  Group,
  HemisphereLight,
  Mesh,
  MeshStandardMaterial,
  type Object3D,
  PCFSoftShadowMap,
  PerspectiveCamera,
  PlaneGeometry,
  PMREMGenerator,
  Raycaster,
  RepeatWrapping,
  Scene,
  SRGBColorSpace,
  Vector2,
  Vector3,
  WebGLRenderer,
} from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { onFrame, reducedMotion } from "../frame.ts";
import { kindOf, loadModel, type ModelName } from "../three/models.ts";
import { plywoodTexture } from "../three/wood.ts";
import {
  type CartItemId,
  COMPONENT_MODELS,
  type MissingTargetId,
  SCENE_PART_LABELS,
  type SceneBasePartId,
  type ScenePartId,
  type SceneRemotePartId,
} from "./catalog.ts";
import type {
  BaseSlotPlan,
  MountedAddonPlan,
  MountedTracksPlan,
  ObjectState,
  PlaygroundPlan,
  RemoteSlotPlan,
  ScenePlan,
} from "./plan.ts";

export type HitTarget = {
  objectId: string;
  componentId: ScenePartId;
  cartLineId: CartItemId | null;
  missingTargetId: MissingTargetId | null;
  state: ObjectState;
  optionalGhost: boolean;
  label: string;
};

export type HighlightQuery =
  | { kind: "none" }
  | { kind: "cartLine"; cartLineId: CartItemId }
  | { kind: "missing"; missingTargetId: MissingTargetId }
  | { kind: "object"; objectId: string };

type TrackedMesh = {
  mesh: Mesh;
  target: HitTarget;
  baseMaterial: MeshStandardMaterial;
  ghostMaterial: MeshStandardMaterial;
  highlightSolidMaterial: MeshStandardMaterial;
  highlightGhostMaterial: MeshStandardMaterial;
};

type SceneCallbacks = {
  onHover: (target: HitTarget | null) => void;
  onSelect: (target: HitTarget | null) => void;
};

function makeFloorTexture(): CanvasTexture {
  const size = 512;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const g = canvas.getContext("2d");
  if (g) {
    g.fillStyle = "#d9bc92";
    g.fillRect(0, 0, size, size);
    const planks = 8;
    const h = size / planks;
    for (let i = 0; i < planks; i++) {
      const shade = (i % 3) * 6 - 6;
      g.fillStyle = `rgb(${216 + shade}, ${184 + shade}, ${141 + shade})`;
      g.fillRect(0, i * h, size, h - 2);
      g.fillStyle = "rgba(110, 74, 38, 0.16)";
      g.fillRect(0, (i + 1) * h - 2, size, 2);
      const seamX = ((i * 197 + 80) % (size - 40)) + 20;
      g.fillRect(seamX, i * h, 2, h);
    }
  }
  const tex = new CanvasTexture(canvas);
  tex.colorSpace = SRGBColorSpace;
  tex.wrapS = RepeatWrapping;
  tex.wrapT = RepeatWrapping;
  tex.repeat.set(5, 5);
  return tex;
}

function makeRugTexture(): CanvasTexture {
  const w = 512;
  const h = 384;
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const g = canvas.getContext("2d");
  if (g) {
    g.fillStyle = "#f2eadb";
    g.fillRect(0, 0, w, h);
    g.strokeStyle = "rgba(130, 108, 82, 0.08)";
    g.lineWidth = 2;
    for (let y = 6; y < h; y += 8) {
      g.beginPath();
      g.moveTo(0, y);
      g.lineTo(w, y);
      g.stroke();
    }
    g.strokeStyle = "#d7b98a";
    g.lineWidth = 14;
    g.strokeRect(20, 20, w - 40, h - 40);
    g.strokeStyle = "#486b82";
    g.lineWidth = 4;
    g.strokeRect(36, 36, w - 72, h - 72);
  }
  const tex = new CanvasTexture(canvas);
  tex.colorSpace = SRGBColorSpace;
  return tex;
}

function buildLivingRoom(): Group {
  const room = new Group();

  const floor = new Mesh(
    new PlaneGeometry(6.4, 5.2),
    new MeshStandardMaterial({ map: makeFloorTexture(), roughness: 0.78 }),
  );
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(0, -0.001, -0.25);
  floor.receiveShadow = true;
  room.add(floor);

  const rug = new Mesh(
    new BoxGeometry(1.75, 0.004, 1.24),
    new MeshStandardMaterial({ map: makeRugTexture(), roughness: 0.94 }),
  );
  rug.position.set(0, -0.002, 0.04);
  rug.receiveShadow = true;
  room.add(rug);

  const wallMat = new MeshStandardMaterial({ color: "#f6f0e4", roughness: 0.92 });
  const trimMat = new MeshStandardMaterial({ color: "#ffffff", roughness: 0.65 });

  const backWall = new Mesh(new PlaneGeometry(6.4, 2.5), wallMat);
  backWall.position.set(0, 1.24, -1.28);
  backWall.receiveShadow = true;
  room.add(backWall);

  const baseboard = new Mesh(new BoxGeometry(6.4, 0.09, 0.02), trimMat);
  baseboard.position.set(0, 0.045, -1.27);
  baseboard.receiveShadow = true;
  room.add(baseboard);

  const artFrame = new Mesh(
    new BoxGeometry(0.62, 0.44, 0.022),
    new MeshStandardMaterial({ color: "#b68854", roughness: 0.7 }),
  );
  artFrame.position.set(0, 0.92, -1.265);
  artFrame.castShadow = true;
  room.add(artFrame);

  const artCanvas = new Mesh(
    new BoxGeometry(0.55, 0.37, 0.025),
    new MeshStandardMaterial({ color: "#faf6ee", roughness: 0.9 }),
  );
  artCanvas.position.set(0, 0.92, -1.264);
  room.add(artCanvas);

  const artSun = new Mesh(
    new CylinderGeometry(0.085, 0.085, 0.004, 28),
    new MeshStandardMaterial({ color: "#f2b705", roughness: 0.7 }),
  );
  artSun.rotation.x = Math.PI / 2;
  artSun.position.set(-0.09, 0.95, -1.25);
  room.add(artSun);

  const artHill = new Mesh(
    new BoxGeometry(0.24, 0.14, 0.004),
    new MeshStandardMaterial({ color: "#4e7c9c", roughness: 0.8 }),
  );
  artHill.position.set(0.08, 0.85, -1.25);
  room.add(artHill);

  const couch = new Group();
  couch.position.set(0, 0, -0.92);
  const fabric = new MeshStandardMaterial({ color: "#5a7382", roughness: 0.9 });
  const fabricSeat = new MeshStandardMaterial({ color: "#688496", roughness: 0.88 });
  const legWood = new MeshStandardMaterial({ color: "#9b6d3c", roughness: 0.72 });

  const couchBase = new Mesh(new BoxGeometry(1.52, 0.14, 0.56), fabric);
  couchBase.position.set(0, 0.13, 0);
  couchBase.castShadow = true;
  couchBase.receiveShadow = true;
  couch.add(couchBase);

  const couchBack = new Mesh(new BoxGeometry(1.52, 0.42, 0.16), fabric);
  couchBack.position.set(0, 0.36, -0.2);
  couchBack.castShadow = true;
  couchBack.receiveShadow = true;
  couch.add(couchBack);

  for (const side of [-1, 1]) {
    const arm = new Mesh(new BoxGeometry(0.14, 0.32, 0.58), fabric);
    arm.position.set(side * 0.72, 0.27, 0);
    arm.castShadow = true;
    arm.receiveShadow = true;
    couch.add(arm);

    const cushion = new Mesh(new BoxGeometry(0.62, 0.12, 0.44), fabricSeat);
    cushion.position.set(side * 0.32, 0.25, 0.05);
    cushion.castShadow = true;
    cushion.receiveShadow = true;
    couch.add(cushion);

    const backCushion = new Mesh(new BoxGeometry(0.6, 0.24, 0.12), fabricSeat);
    backCushion.position.set(side * 0.32, 0.41, -0.1);
    backCushion.rotation.x = -0.14;
    backCushion.castShadow = true;
    couch.add(backCushion);

    for (const depth of [-0.2, 0.2]) {
      const leg = new Mesh(new CylinderGeometry(0.018, 0.013, 0.08, 12), legWood);
      leg.position.set(side * 0.68, 0.04, depth);
      leg.castShadow = true;
      couch.add(leg);
    }
  }

  const pillowLeft = new Mesh(
    new BoxGeometry(0.22, 0.2, 0.08),
    new MeshStandardMaterial({ color: "#f2b705", roughness: 0.85 }),
  );
  pillowLeft.position.set(-0.5, 0.38, -0.02);
  pillowLeft.rotation.set(-0.2, 0.35, 0.12);
  pillowLeft.castShadow = true;
  couch.add(pillowLeft);

  const pillowRight = new Mesh(
    new BoxGeometry(0.2, 0.18, 0.08),
    new MeshStandardMaterial({ color: "#d67a50", roughness: 0.85 }),
  );
  pillowRight.position.set(0.5, 0.37, -0.02);
  pillowRight.rotation.set(-0.18, -0.32, -0.1);
  pillowRight.castShadow = true;
  couch.add(pillowRight);
  room.add(couch);

  const plant = new Group();
  plant.position.set(1.06, 0, -0.86);
  const pot = new Mesh(
    new CylinderGeometry(0.11, 0.08, 0.19, 20),
    new MeshStandardMaterial({ color: "#c46c47", roughness: 0.78 }),
  );
  pot.position.y = 0.095;
  pot.castShadow = true;
  pot.receiveShadow = true;
  plant.add(pot);

  const soil = new Mesh(
    new CylinderGeometry(0.098, 0.098, 0.015, 16),
    new MeshStandardMaterial({ color: "#4e3929", roughness: 0.95 }),
  );
  soil.position.y = 0.185;
  plant.add(soil);

  const leafMatA = new MeshStandardMaterial({ color: "#3d7a4c", roughness: 0.65 });
  const leafMatB = new MeshStandardMaterial({ color: "#529460", roughness: 0.62 });
  for (let i = 0; i < 8; i++) {
    const angle = (i / 8) * Math.PI * 2;
    const tall = i % 2 === 0;
    const stem = new Mesh(new CylinderGeometry(0.007, 0.009, tall ? 0.28 : 0.2, 8), leafMatA);
    stem.position.set(Math.cos(angle) * 0.04, 0.18 + (tall ? 0.12 : 0.09), Math.sin(angle) * 0.04);
    stem.rotation.z = -Math.cos(angle) * 0.38;
    stem.rotation.x = Math.sin(angle) * 0.38;
    plant.add(stem);

    const leaf = new Mesh(new BoxGeometry(0.1, 0.012, 0.16), tall ? leafMatB : leafMatA);
    leaf.position.set(Math.cos(angle) * 0.11, tall ? 0.42 : 0.33, Math.sin(angle) * 0.11);
    leaf.rotation.set(Math.sin(angle) * 0.45, -angle, -Math.cos(angle) * 0.45);
    leaf.castShadow = true;
    plant.add(leaf);
  }
  room.add(plant);

  const sideTable = new Group();
  sideTable.position.set(-1.05, 0, -0.84);
  const plyMat = new MeshStandardMaterial({ map: plywoodTexture(), roughness: 0.8 });
  const tableTop = new Mesh(new CylinderGeometry(0.19, 0.19, 0.022, 28), plyMat);
  tableTop.position.y = 0.34;
  tableTop.castShadow = true;
  tableTop.receiveShadow = true;
  sideTable.add(tableTop);
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2 + 0.4;
    const leg = new Mesh(new CylinderGeometry(0.012, 0.01, 0.34, 10), legWood);
    leg.position.set(Math.cos(a) * 0.12, 0.17, Math.sin(a) * 0.12);
    leg.castShadow = true;
    sideTable.add(leg);
  }
  const lampBase = new Mesh(
    new CylinderGeometry(0.055, 0.065, 0.04, 18),
    new MeshStandardMaterial({ color: "#23262b", roughness: 0.5 }),
  );
  lampBase.position.y = 0.37;
  sideTable.add(lampBase);
  const lampStem = new Mesh(
    new CylinderGeometry(0.009, 0.009, 0.16, 10),
    new MeshStandardMaterial({ color: "#23262b", roughness: 0.5 }),
  );
  lampStem.position.y = 0.45;
  sideTable.add(lampStem);
  const lampShade = new Mesh(
    new CylinderGeometry(0.075, 0.105, 0.12, 20),
    new MeshStandardMaterial({
      color: "#fff4d6",
      emissive: "#ffda85",
      emissiveIntensity: 0.35,
      roughness: 0.85,
    }),
  );
  lampShade.position.y = 0.54;
  lampShade.castShadow = true;
  sideTable.add(lampShade);
  room.add(sideTable);

  return room;
}

function buildPlaygroundPlaceholder(): Group {
  const group = new Group();
  const ply = new MeshStandardMaterial({ map: plywoodTexture(), roughness: 0.84 });
  const yellow = new MeshStandardMaterial({ color: "#f2b705", roughness: 0.45 });
  const orange = new MeshStandardMaterial({ color: "#e67e22", roughness: 0.45 });
  const dark = new MeshStandardMaterial({ color: "#363b42", roughness: 0.7 });

  const deck = new Mesh(new BoxGeometry(0.17, 0.012, 0.18), ply);
  deck.position.set(-0.07, 0.054, 0);
  deck.castShadow = true;
  deck.receiveShadow = true;
  group.add(deck);

  for (const sx of [-0.145, 0.005]) {
    for (const sz of [-0.078, 0.078]) {
      const post = new Mesh(new BoxGeometry(0.014, 0.052, 0.014), ply);
      post.position.set(sx, 0.026, sz);
      post.castShadow = true;
      group.add(post);
    }
  }

  const ramp = new Mesh(new BoxGeometry(0.17, 0.01, 0.16), ply);
  ramp.position.set(0.09, 0.028, 0);
  ramp.rotation.z = -0.32;
  ramp.castShadow = true;
  ramp.receiveShadow = true;
  group.add(ramp);

  const rail = new Mesh(new BoxGeometry(0.16, 0.012, 0.01), yellow);
  rail.position.set(-0.07, 0.066, -0.085);
  rail.castShadow = true;
  group.add(rail);

  const crate = new Mesh(new BoxGeometry(0.044, 0.036, 0.044), ply);
  crate.position.set(-0.08, 0.078, 0.02);
  crate.rotation.y = 0.25;
  crate.castShadow = true;
  group.add(crate);

  for (const zOff of [-0.095, 0.095]) {
    const coneBase = new Mesh(new BoxGeometry(0.024, 0.006, 0.024), dark);
    coneBase.position.set(0.18, 0.003, zOff);
    group.add(coneBase);
    const cone = new Mesh(new CylinderGeometry(0.003, 0.01, 0.034, 12), orange);
    cone.position.set(0.18, 0.02, zOff);
    cone.castShadow = true;
    group.add(cone);
  }

  return group;
}

function classifySkateMesh(mesh: Mesh): SceneBasePartId | "battery" {
  const names: string[] = [];
  let cur: Object3D | null = mesh;
  while (cur) {
    if (cur.name) names.push(cur.name.toLowerCase());
    cur = cur.parent;
  }
  const joined = names.join("/");
  if (joined.includes("battery") || joined.includes("cell_")) return "battery";
  if (joined.includes("wheels_")) return "wheels";
  const kind = kindOf(mesh);
  if (
    kind === "pcb" ||
    joined.includes("pcb") ||
    joined.includes("n20_") ||
    joined.includes("motor_bridge_") ||
    joined.includes("aux_motor_cradle")
  ) {
    return "base-board";
  }
  if (kind === "ply") return "base-wood";
  if (kind === "bought") return "base-hardware";
  return "base-print";
}

function classifyRemoteMesh(mesh: Mesh): SceneRemotePartId | "battery" {
  const name = mesh.name.toLowerCase();
  if (name.includes("cell_")) return "battery";
  if (kindOf(mesh) === "pcb" || name.includes("remote_pcb") || name.includes("remote_silk")) {
    return "remote-board";
  }
  return "remote-shell";
}

const FORKLIFT_BASE = /fork_(frame|arms|carriage)/i;

function isForkliftBaseMesh(mesh: Mesh): boolean {
  let cur: Object3D | null = mesh;
  while (cur) {
    if (FORKLIFT_BASE.test(cur.name)) return true;
    cur = cur.parent;
  }
  return false;
}

function makeMaterials(source: MeshStandardMaterial): {
  baseMaterial: MeshStandardMaterial;
  ghostMaterial: MeshStandardMaterial;
  highlightSolidMaterial: MeshStandardMaterial;
  highlightGhostMaterial: MeshStandardMaterial;
} {
  const baseMaterial = source.clone();
  const ghostMaterial = new MeshStandardMaterial({
    color: new Color("#6bb2f2"),
    roughness: 0.35,
    metalness: 0.05,
    transparent: true,
    opacity: 0.2,
    depthWrite: false,
  });
  const highlightSolidMaterial = source.clone();
  highlightSolidMaterial.emissive = new Color("#f2b705");
  highlightSolidMaterial.emissiveIntensity = 0.5;
  const highlightGhostMaterial = new MeshStandardMaterial({
    color: new Color("#2f7fc1"),
    emissive: new Color("#2f7fc1"),
    emissiveIntensity: 0.55,
    roughness: 0.3,
    transparent: true,
    opacity: 0.52,
    depthWrite: false,
  });
  return { baseMaterial, ghostMaterial, highlightSolidMaterial, highlightGhostMaterial };
}

export class BuildRoomScene {
  private readonly host: HTMLElement;
  private readonly scene = new Scene();
  private readonly camera: PerspectiveCamera;
  private readonly renderer: WebGLRenderer;
  private readonly itemsRoot = new Group();
  private readonly raycaster = new Raycaster();
  private readonly pointer = new Vector2();
  private readonly callbacks: SceneCallbacks;
  private tracked: TrackedMesh[] = [];
  private highlight: HighlightQuery = { kind: "none" };
  private hoveredObjectId: string | null = null;
  private renderToken = 0;

  private orbitAzimuth = 0.42;
  private orbitElevation = 0.52;
  private orbitDistance = 1.25;
  private orbitTarget = new Vector3(0, 0.06, 0.05);

  private desiredAzimuth = 0.42;
  private desiredElevation = 0.52;
  private desiredDistance = 1.25;
  private desiredTarget = new Vector3(0, 0.06, 0.05);

  private dragging = false;
  private pointerMoved = false;
  private downX = 0;
  private downY = 0;
  private lastX = 0;
  private lastY = 0;
  private stopLoop: (() => void) | undefined;
  private dirty = true;

  constructor(host: HTMLElement, callbacks: SceneCallbacks) {
    this.host = host;
    this.callbacks = callbacks;

    this.scene.background = new Color("#f3ece0");
    this.scene.fog = new Fog("#f3ece0", 2.8, 6.2);

    this.camera = new PerspectiveCamera(34, 1, 0.02, 16);
    this.renderer = new WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.outputColorSpace = SRGBColorSpace;
    this.renderer.toneMapping = ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 0.96;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFSoftShadowMap;
    host.prepend(this.renderer.domElement);

    const pmrem = new PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.42;
    pmrem.dispose();

    this.scene.add(new HemisphereLight(new Color("#fffdf7"), new Color("#cbb38f"), 0.85));

    const sun = new DirectionalLight(new Color("#fff3dd"), 1.75);
    sun.position.set(1.1, 2.1, 1.3);
    sun.castShadow = true;
    sun.shadow.mapSize.set(1024, 1024);
    sun.shadow.camera.left = -1.6;
    sun.shadow.camera.right = 1.6;
    sun.shadow.camera.top = 1.4;
    sun.shadow.camera.bottom = -1.4;
    sun.shadow.camera.near = 0.2;
    sun.shadow.camera.far = 5.5;
    sun.shadow.bias = -0.0005;
    sun.shadow.normalBias = 0.008;
    sun.shadow.radius = 4;
    this.scene.add(sun);

    this.scene.add(buildLivingRoom());
    this.scene.add(this.itemsRoot);

    new ResizeObserver(() => this.resize()).observe(host);
    new IntersectionObserver(
      (entries) => {
        for (const e of entries) this.setRunning(e.isIntersecting);
      },
      { rootMargin: "120px" },
    ).observe(host);

    this.bindPointer();
    this.applyCamera();
    this.resize();
    this.host.classList.add("ready");
  }

  resetView(): void {
    this.desiredAzimuth = 0.42;
    this.desiredElevation = 0.52;
    this.frameContent();
    this.dirty = true;
  }

  setHighlight(query: HighlightQuery): void {
    this.highlight = query;
    this.updateMaterialStates();
    this.dirty = true;
  }

  async sync(plan: ScenePlan): Promise<void> {
    const token = ++this.renderToken;
    const needed = new Set<ModelName>();
    if (plan.bases.length > 0) needed.add("skateboard");
    if (plan.bases.some((b) => b.tracks !== null) || plan.extraTracks.length > 0) needed.add("tracks");
    if (plan.remotes.length > 0) needed.add("remote");
    for (const b of plan.bases) {
      if (b.addon) needed.add(b.addon.addonId);
    }
    for (const a of plan.extraAddons) {
      needed.add(a.addonId);
    }

    await Promise.all([...needed].map((name) => loadModel(name)));
    if (token !== this.renderToken) return;

    this.disposeTracked();
    this.itemsRoot.clear();

    const buildTasks: Promise<void>[] = [];
    for (const base of plan.bases) {
      buildTasks.push(this.addBaseSlot(base));
    }
    for (const extra of plan.extraAddons) {
      if (extra.placement === "floor") {
        buildTasks.push(this.addFloorAddon(extra));
      }
    }
    for (const extraTrack of plan.extraTracks) {
      if (extraTrack.placement === "floor") {
        buildTasks.push(this.addFloorTracks(extraTrack));
      }
    }
    for (const remote of plan.remotes) {
      buildTasks.push(this.addRemoteSlot(remote));
    }
    for (const pg of plan.playgrounds) {
      this.addPlayground(pg);
    }

    await Promise.all(buildTasks);
    if (token !== this.renderToken) return;

    this.updateMaterialStates();
    this.frameContent();
    this.dirty = true;
  }

  private async addBaseSlot(base: BaseSlotPlan): Promise<void> {
    const group = new Group();
    group.position.set(base.position.x, base.position.y, base.position.z);
    group.rotation.y = base.position.yaw;

    const partById = new Map(base.parts.map((p) => [p.componentId, p]));
    const skate = await loadModel("skateboard");

    skate.root.traverse((obj) => {
      if (!(obj instanceof Mesh) || !(obj.material instanceof MeshStandardMaterial)) return;
      const role = classifySkateMesh(obj);
      if (role === "battery" || (role === "wheels" && base.tracks)) {
        obj.visible = false;
        return;
      }
      const status = partById.get(role);
      if (!status) return;
      this.registerMesh(obj, {
        objectId: status.objectId,
        componentId: status.componentId,
        cartLineId: status.cartLineId,
        missingTargetId: status.missingTargetId,
        state: status.state,
        optionalGhost: base.kind === "ghost-display",
        label:
          base.kind === "ghost-display"
            ? `${SCENE_PART_LABELS[status.componentId]} (optional extra base)`
            : SCENE_PART_LABELS[status.componentId],
      });
    });
    group.add(skate.root);

    if (base.tracks) {
      const tracks = await loadModel("tracks");
      const mountedTracks = base.tracks;
      tracks.root.traverse((obj) => {
        if (!(obj instanceof Mesh) || !(obj.material instanceof MeshStandardMaterial)) return;
        this.registerMesh(obj, {
          objectId: mountedTracks.objectId,
          componentId: "tracks",
          cartLineId: mountedTracks.cartLineId,
          missingTargetId: null,
          state: mountedTracks.state,
          optionalGhost: false,
          label: SCENE_PART_LABELS.tracks,
        });
      });
      group.add(tracks.root);
    }

    if (base.addon) {
      const addonRoot = await this.buildAddonObject(base.addon, false);
      group.add(addonRoot);
    }

    this.itemsRoot.add(group);
  }

  private async addFloorTracks(mountedTracks: MountedTracksPlan): Promise<void> {
    const group = new Group();
    group.position.set(mountedTracks.position.x, mountedTracks.position.y, mountedTracks.position.z);
    group.rotation.y = mountedTracks.position.yaw;
    const tracks = await loadModel("tracks");
    tracks.root.traverse((obj) => {
      if (!(obj instanceof Mesh) || !(obj.material instanceof MeshStandardMaterial)) return;
      this.registerMesh(obj, {
        objectId: mountedTracks.objectId,
        componentId: "tracks",
        cartLineId: mountedTracks.cartLineId,
        missingTargetId: null,
        state: mountedTracks.state,
        optionalGhost: false,
        label: SCENE_PART_LABELS.tracks,
      });
    });
    tracks.root.updateMatrixWorld(true);
    const box = new Box3().setFromObject(tracks.root);
    if (Number.isFinite(box.min.y)) {
      tracks.root.position.y -= box.min.y;
    }
    group.add(tracks.root);
    this.itemsRoot.add(group);
  }

  private async addFloorAddon(addon: MountedAddonPlan): Promise<void> {
    const group = new Group();
    group.position.set(addon.position.x, addon.position.y, addon.position.z);
    group.rotation.y = addon.position.yaw;
    const addonRoot = await this.buildAddonObject(addon, true);
    group.add(addonRoot);
    this.itemsRoot.add(group);
  }

  private async buildAddonObject(addon: MountedAddonPlan, onFloor: boolean): Promise<Object3D> {
    const mapping = COMPONENT_MODELS[addon.addonId];
    const modelName: ModelName = mapping.source === "glb" ? mapping.model : addon.addonId;
    const model = await loadModel(modelName);

    model.root.traverse((obj) => {
      if (!(obj instanceof Mesh) || !(obj.material instanceof MeshStandardMaterial)) return;
      if (addon.addonId === "grabber" && addon.withForklift && isForkliftBaseMesh(obj)) {
        this.registerMesh(obj, {
          objectId: addon.withForklift.objectId,
          componentId: "forklift",
          cartLineId: addon.withForklift.cartLineId,
          missingTargetId: addon.withForklift.state === "ghost" ? "forklift" : null,
          state: addon.withForklift.state,
          optionalGhost: false,
          label: SCENE_PART_LABELS.forklift,
        });
        return;
      }
      this.registerMesh(obj, {
        objectId: addon.objectId,
        componentId: addon.addonId,
        cartLineId: addon.cartLineId,
        missingTargetId: null,
        state: addon.state,
        optionalGhost: false,
        label: SCENE_PART_LABELS[addon.addonId],
      });
    });

    if (onFloor) {
      model.root.updateMatrixWorld(true);
      const box = new Box3().setFromObject(model.root);
      if (Number.isFinite(box.min.y)) {
        model.root.position.y -= box.min.y;
      }
    }
    return model.root;
  }

  private async addRemoteSlot(remote: RemoteSlotPlan): Promise<void> {
    const group = new Group();
    group.position.set(remote.position.x, remote.position.y, remote.position.z);
    group.rotation.y = remote.position.yaw;

    const partById = new Map(remote.parts.map((p) => [p.componentId, p]));
    const model = await loadModel("remote");

    model.root.traverse((obj) => {
      if (!(obj instanceof Mesh) || !(obj.material instanceof MeshStandardMaterial)) return;
      const role = classifyRemoteMesh(obj);
      if (role === "battery") {
        obj.visible = false;
        return;
      }
      const status = partById.get(role);
      if (!status) return;
      this.registerMesh(obj, {
        objectId: status.objectId,
        componentId: status.componentId,
        cartLineId: status.cartLineId,
        missingTargetId: status.missingTargetId,
        state: status.state,
        optionalGhost: false,
        label: SCENE_PART_LABELS[status.componentId],
      });
    });

    group.add(model.root);
    this.itemsRoot.add(group);
  }

  private addPlayground(pg: PlaygroundPlan): void {
    const group = buildPlaygroundPlaceholder();
    group.position.set(pg.position.x, pg.position.y, pg.position.z);
    group.rotation.y = pg.position.yaw;

    group.traverse((obj) => {
      if (!(obj instanceof Mesh) || !(obj.material instanceof MeshStandardMaterial)) return;
      this.registerMesh(obj, {
        objectId: pg.objectId,
        componentId: pg.cartLineId === "playground-plateau" ? "playground-plateau" : "playground",
        cartLineId: pg.cartLineId,
        missingTargetId: null,
        state: "bought",
        optionalGhost: false,
        label:
          pg.cartLineId === "playground-plateau"
            ? SCENE_PART_LABELS["playground-plateau"]
            : SCENE_PART_LABELS.playground,
      });
    });
    this.itemsRoot.add(group);
  }

  private registerMesh(mesh: Mesh, target: HitTarget): void {
    if (!(mesh.material instanceof MeshStandardMaterial)) return;
    const mats = makeMaterials(mesh.material);
    mesh.userData["hitTarget"] = target;
    mesh.castShadow = target.state === "bought";
    mesh.receiveShadow = target.state === "bought";
    this.tracked.push({ mesh, target, ...mats });
  }

  private isHighlighted(target: HitTarget): boolean {
    if (this.hoveredObjectId && target.objectId === this.hoveredObjectId) return true;
    if (this.highlight.kind === "none") return false;
    if (this.highlight.kind === "cartLine") {
      return target.state === "bought" && target.cartLineId === this.highlight.cartLineId;
    }
    if (this.highlight.kind === "missing") {
      return (
        target.state === "ghost" &&
        !target.optionalGhost &&
        target.missingTargetId === this.highlight.missingTargetId
      );
    }
    return target.objectId === this.highlight.objectId;
  }

  private updateMaterialStates(): void {
    for (const item of this.tracked) {
      const lit = this.isHighlighted(item.target);
      if (item.target.state === "bought") {
        item.mesh.material = lit ? item.highlightSolidMaterial : item.baseMaterial;
        item.mesh.castShadow = true;
      } else {
        item.mesh.material = lit ? item.highlightGhostMaterial : item.ghostMaterial;
        item.mesh.castShadow = false;
      }
    }
  }

  private frameContent(): void {
    if (this.itemsRoot.children.length === 0) {
      this.desiredTarget.set(0, 0.08, -0.08);
      this.desiredDistance = 1.45;
    } else {
      this.itemsRoot.updateMatrixWorld(true);
      const box = new Box3().setFromObject(this.itemsRoot);
      const center = box.getCenter(new Vector3());
      const size = box.getSize(new Vector3());
      const radius = Math.max(0.24, size.length() * 0.55);
      this.desiredTarget.set(center.x, Math.max(0.04, center.y * 0.65), center.z);
      this.desiredDistance = Math.min(2.35, Math.max(0.68, radius * 2.55));
    }

    if (reducedMotion()) {
      this.orbitTarget.copy(this.desiredTarget);
      this.orbitDistance = this.desiredDistance;
      this.orbitAzimuth = this.desiredAzimuth;
      this.orbitElevation = this.desiredElevation;
      this.applyCamera();
    }
  }

  private disposeTracked(): void {
    for (const item of this.tracked) {
      item.baseMaterial.dispose();
      item.ghostMaterial.dispose();
      item.highlightSolidMaterial.dispose();
      item.highlightGhostMaterial.dispose();
    }
    this.tracked = [];
  }

  private resize(): void {
    const w = Math.max(1, this.host.clientWidth);
    const h = Math.max(1, this.host.clientHeight);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.dirty = true;
    this.renderer.render(this.scene, this.camera);
  }

  private setRunning(on: boolean): void {
    if (on && !this.stopLoop) {
      this.stopLoop = onFrame((dt) => this.tick(dt));
    } else if (!on && this.stopLoop) {
      this.stopLoop();
      this.stopLoop = undefined;
    }
  }

  private applyCamera(): void {
    const r = this.orbitDistance;
    const x = this.orbitTarget.x + r * Math.cos(this.orbitElevation) * Math.sin(this.orbitAzimuth);
    const y = this.orbitTarget.y + r * Math.sin(this.orbitElevation);
    const z = this.orbitTarget.z + r * Math.cos(this.orbitElevation) * Math.cos(this.orbitAzimuth);
    this.camera.position.set(x, y, z);
    this.camera.lookAt(this.orbitTarget);
  }

  private tick(dt: number): void {
    const k = reducedMotion() ? 1 : Math.min(1, dt * 7);
    const dAz = this.desiredAzimuth - this.orbitAzimuth;
    const dEl = this.desiredElevation - this.orbitElevation;
    const dDist = this.desiredDistance - this.orbitDistance;
    const dTgt = this.desiredTarget.distanceTo(this.orbitTarget);

    if (Math.abs(dAz) > 1e-4 || Math.abs(dEl) > 1e-4 || Math.abs(dDist) > 1e-4 || dTgt > 1e-4) {
      this.orbitAzimuth += dAz * k;
      this.orbitElevation += dEl * k;
      this.orbitDistance += dDist * k;
      this.orbitTarget.lerp(this.desiredTarget, k);
      this.applyCamera();
      this.dirty = true;
    }

    if (this.dirty) {
      this.renderer.render(this.scene, this.camera);
      this.dirty = false;
    }
  }

  private hitTest(clientX: number, clientY: number): HitTarget | null {
    const rect = this.renderer.domElement.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return null;
    this.pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1;
    this.pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
    this.raycaster.setFromCamera(this.pointer, this.camera);
    const meshes = this.tracked.map((t) => t.mesh);
    const hits = this.raycaster.intersectObjects(meshes, false);
    for (const hit of hits) {
      const target = hit.object.userData["hitTarget"] as HitTarget | undefined;
      if (target) return target;
    }
    return null;
  }

  private bindPointer(): void {
    const el = this.renderer.domElement;

    el.addEventListener("pointerdown", (e) => {
      this.dragging = true;
      this.pointerMoved = false;
      this.downX = e.clientX;
      this.downY = e.clientY;
      this.lastX = e.clientX;
      this.lastY = e.clientY;
      el.setPointerCapture(e.pointerId);
    });

    el.addEventListener("pointermove", (e) => {
      if (this.dragging) {
        const dx = e.clientX - this.lastX;
        const dy = e.clientY - this.lastY;
        if (Math.hypot(e.clientX - this.downX, e.clientY - this.downY) > 5) {
          this.pointerMoved = true;
        }
        this.desiredAzimuth = Math.max(-1.25, Math.min(1.25, this.desiredAzimuth - dx * 0.007));
        this.desiredElevation = Math.max(0.22, Math.min(1.18, this.desiredElevation + dy * 0.005));
        if (reducedMotion()) {
          this.orbitAzimuth = this.desiredAzimuth;
          this.orbitElevation = this.desiredElevation;
          this.applyCamera();
        }
        this.lastX = e.clientX;
        this.lastY = e.clientY;
        this.dirty = true;
        return;
      }

      const hit = this.hitTest(e.clientX, e.clientY);
      const nextId = hit?.objectId ?? null;
      if (nextId !== this.hoveredObjectId) {
        this.hoveredObjectId = nextId;
        el.style.cursor = hit ? "pointer" : "grab";
        this.updateMaterialStates();
        this.dirty = true;
        this.callbacks.onHover(hit);
      }
    });

    const endDrag = (e: PointerEvent) => {
      if (!this.dragging) return;
      this.dragging = false;
      if (!this.pointerMoved) {
        const hit = this.hitTest(e.clientX, e.clientY);
        this.callbacks.onSelect(hit);
      }
    };

    el.addEventListener("pointerup", endDrag);
    el.addEventListener("pointercancel", () => {
      this.dragging = false;
    });
    el.addEventListener("pointerleave", () => {
      if (this.hoveredObjectId !== null) {
        this.hoveredObjectId = null;
        this.updateMaterialStates();
        this.dirty = true;
        this.callbacks.onHover(null);
      }
    });
    el.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        this.desiredDistance = Math.min(2.6, Math.max(0.55, this.desiredDistance + e.deltaY * 0.0012));
        this.dirty = true;
      },
      { passive: false },
    );
  }
}
