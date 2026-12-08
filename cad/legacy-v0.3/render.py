"""Matplotlib previews from exported STLs/DXF (no GPU needed)."""
import os, sys, glob
import numpy as np, trimesh, ezdxf
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.join(HERE, "exports"); REN = os.path.join(HERE, "renders")
os.makedirs(REN, exist_ok=True)
LIGHT = np.array([0.4, -0.5, 0.8]); LIGHT /= np.linalg.norm(LIGHT)

def draw(ax, path, color, alpha=1.0):
    m = trimesh.load(path)
    if len(m.faces) > 60000:
        m = m.simplify_quadric_decimation(face_count=60000) if hasattr(m, "simplify_quadric_decimation") else m
    tri = m.vertices[m.faces]
    shade = 0.45 + 0.55 * np.clip(m.face_normals @ LIGHT, 0, 1)
    c = np.array(matplotlib.colors.to_rgb(color))
    fc = np.clip(c[None, :] * shade[:, None], 0, 1)
    pc = Poly3DCollection(tri, facecolors=np.c_[fc, np.full(len(fc), alpha)], edgecolor="none", linewidths=0)
    ax.add_collection3d(pc)
    return m.bounds

def scene(items, out, elev=25, azim=-55, title=None, lims=None, size=(10, 7)):
    fig = plt.figure(figsize=size, dpi=130); ax = fig.add_subplot(111, projection="3d")
    bb = []
    for p, c, a in items: bb.append(draw(ax, p, c, a))
    bb = np.array(bb); lo = bb[:, 0].min(0); hi = bb[:, 1].max(0)
    if lims is not None: lo, hi = np.array(lims[0]), np.array(lims[1])
    ctr = (lo + hi) / 2; r = (hi - lo).max() / 2
    ax.set_xlim(ctr[0] - r, ctr[0] + r); ax.set_ylim(ctr[1] - r, ctr[1] + r); ax.set_zlim(ctr[2] - r, ctr[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=elev, azim=azim); ax.set_axis_off()
    if title: ax.set_title(title, fontsize=11)
    fig.tight_layout(); fig.savefig(out, bbox_inches="tight", facecolor="white"); plt.close(fig)
    print("wrote", out)

def E(n): return os.path.join(EXP, n)

def vehicle():
    ALU, PLA, GRY, BLK, RED, GRN = "#b9bec6", "#f2b705", "#8a8f99", "#262626", "#c0392b", "#1e7a3c"
    base = [(E("chassis_formed.stl"), ALU, 1.0)]
    for n in ("drive_pod_left", "drive_pod_right", "front_bearing_block_left", "front_bearing_block_right"):
        base.append((E(n + ".stl"), GRY, 1.0))
    for p in glob.glob(E("_ref_*.stl")):
        k = os.path.basename(p)
        c = BLK if "wheel" in k else RED if "n20" in k else GRN if "pcb" in k else "#333a44" if "battery" in k else PLA
        base.append((p, c, 1.0))
    scene(base + [(E("deck_14x9.stl"), PLA, 1.0)], os.path.join(REN, "vehicle_assembly_iso.png"), title="Vehicle v0: chassis + deck + wheels (LEGO 56145)")
    scene(base, os.path.join(REN, "vehicle_no_deck_iso.png"), elev=30, azim=-130, title="Deck removed: 4xAA envelope, PCB, wheels")
    scene(base, os.path.join(REN, "vehicle_underside.png"), elev=-35, azim=-60, title="Underside: N20 motors, printed pods, 10T:20T gear stage")
    scene([(E("chassis_formed.stl"), ALU, 1.0)], os.path.join(REN, "chassis_formed.png"), elev=28, azim=-50, title="5052 0.080in formed chassis (bends shown sharp)")
    parts = [("gear_20T_m1", PLA), ("pinion_10T_m1", PLA), ("coupler_n20_to_cross", PLA), ("drive_pod_left", GRY), ("front_bearing_block_left", GRY)]
    fig = plt.figure(figsize=(15, 3.6), dpi=120)
    for i, (n, c) in enumerate(parts):
        ax = fig.add_subplot(1, len(parts), i + 1, projection="3d")
        b = draw(ax, E(n + ".stl"), c); ctr = b.mean(0); r = (b[1] - b[0]).max() / 2
        ax.set_xlim(ctr[0] - r, ctr[0] + r); ax.set_ylim(ctr[1] - r, ctr[1] + r); ax.set_zlim(ctr[2] - r, ctr[2] + r)
        ax.set_box_aspect((1, 1, 1)); ax.view_init(35, -60); ax.set_axis_off(); ax.set_title(n, fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(REN, "printed_parts.png"), facecolor="white"); plt.close(fig)
    scene([(E("deck_14x9.stl"), PLA, 1.0)], os.path.join(REN, "deck.png"), elev=40, azim=-60, title="Printed deck: 14x9 studs, LED/button/switch openings, side tabs")

def flat():
    doc = ezdxf.readfile(E("chassis_flat_with_bendlines.dxf")); msp = doc.modelspace()
    fig, ax = plt.subplots(figsize=(11, 8), dpi=130)
    for e in msp:
        if e.dxftype() == "LWPOLYLINE":
            pts = np.array([p[:2] for p in e.get_points()]); pts = np.vstack([pts, pts[:1]])
            ax.plot(pts[:, 0], pts[:, 1], "k-", lw=1)
        elif e.dxftype() == "CIRCLE":
            ax.add_patch(plt.Circle((e.dxf.center.x, e.dxf.center.y), e.dxf.radius, fill=False, color="k", lw=0.8))
        elif e.dxftype() == "LINE":
            ax.plot([e.dxf.start[0], e.dxf.end[0]], [e.dxf.start[1], e.dxf.end[1]], "r--", lw=1)
    ax.set_aspect("equal"); ax.grid(alpha=0.2)
    ax.set_title("Flat pattern, 5052-H32 0.080in (red dashed = bend lines, all 90 deg same direction)\nOverall %s" % "158.1 x 110.1 mm")
    ax.set_xlabel("mm"); fig.tight_layout(); fig.savefig(os.path.join(REN, "chassis_flat_pattern.png"), facecolor="white"); plt.close(fig)
    print("wrote flat")

def remote():
    PLA, BLU, GRN, BLK = "#f2b705", "#2e86de", "#1e7a3c", "#333a44"
    items = [(E("remote_shell_bottom.stl"), BLU, 1.0), (E("remote_shell_top.stl"), PLA, 1.0)]
    for p in glob.glob(E("_rref_*.stl")): items.append((p, GRN if "pcb" in p else BLK, 1.0))
    items += [(E("remote_dpad_cap.stl"), "#c0392b", 1.0), (E("remote_button_cap.stl"), "#c0392b", 1.0)]
    scene(items, os.path.join(REN, "remote_shell_iso.png"), elev=35, azim=-65, title="Remote v0: 2-part printed shell (top yellow, bottom blue)")
    scene([(E("remote_shell_bottom.stl"), BLU, 1.0)] + [(p, GRN if "pcb" in p else BLK, 1.0) for p in glob.glob(E("_rref_*.stl"))],
          os.path.join(REN, "remote_open.png"), elev=50, azim=-70, title="Remote with top shell removed: PCB over 2xAA bay")

if __name__ == "__main__":
    what = sys.argv[1:] or ["vehicle", "flat"]
    for w in what: globals()[w]()
