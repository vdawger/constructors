import math
from typing import Dict, List, Tuple

import addons as A
import etch as E
import g2
import hw
import kin
import params as P
from flats import Flat, emit_flat
from sc import Script, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
O2 = kin.O2
P0 = P.LOADER_P_DOWN
MX = P.V05_FORK_MAST_X
MY0, MY1 = P.V05_FORK_MAST_Y
MZ0 = P.V05_FORK_MAST_Z0
BOLT = P.V05_FORK_MAST_BOLT
GZ = P.V05_FORK_GUIDE_Z
BX = P.V05_FORK_BACK_X
BZ0, BZ1 = P.V05_FORK_BACK_Z
SIDE_TAB_Z = ((BZ0 + 6.0, BZ0 + 14.0), (BZ1 - 14.0, BZ1 - 6.0))
TINE_TAB_Z = (BZ0 + 12.0, BZ0 + 30.0)
YI, YO = P.LOADER_BUCKET_Y
TINE_PAIRS = (P.V05_FORK_TINE_Y, P.V05_FORK_TINE_Y_OUTER)
ARM_Y0, ARM_Y1 = P.LOADER_ARM_Y
ARM_REACH = P.LOADER_ARM_W / 2 + 0.5
SLOT_R = P.BUSHING_HOLE / 2
GUIDE_R = P.V05_FORK_GUIDE_SLOT_W / 2
SAMPLES = 240


def pin_path() -> List[Tuple[float, float]]:
    return [kin.loader_pose(i / SAMPLES).p for i in range(SAMPLES + 1)]


PATH = pin_path()
LIFT_MAX = PATH[-1][1] - P0[1]
SLOT_X = (min(p[0] for p in PATH) - 0.3, max(p[0] for p in PATH) + 0.3)
SLOT_TOP = GZ[1] + LIFT_MAX + GUIDE_R + 0.3
TIE_Z = (SLOT_TOP + 4.0, SLOT_TOP + 14.0)
MAST_TOP = TIE_Z[1] + 3.0


def lift(t: float) -> float:
    return kin.loader_pose(t).p[1] - P0[1]


def arm_deg_for_lift(h: float) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if lift(m) < h:
            lo = m
        else:
            hi = m
    return math.degrees(kin.TRAVEL * hi)


def check_layout() -> None:
    gap = (MX - P.V05_FORK_GUIDE_PIN_D / 2) - (max(p[0] for p in PATH) + ARM_REACH)
    if gap < P.V05_FORK_ARM_CLR:
        raise SystemExit(f"loader arm tip comes within {gap:.2f} mm of the fork guide pins")
    if any(b[1] < a[1] for a, b in zip(PATH, PATH[1:])):
        raise SystemExit("fork carriage would drop while the arm rises")
    if BX < MX + GUIDE_R + 3.5 + 0.5:
        raise SystemExit("fork backplate overlaps the mast")


def fk_mast() -> Flat:
    f = Flat("fork_mast", "FK-MAST", qty=2, kit="forklift")
    hw_ = GUIDE_R + 3.5
    bar = [(MX - hw_, MZ0), (MX + hw_, MZ0), (MX + hw_, MAST_TOP), (MX - hw_, MAST_TOP)]
    f.add_hulls += [((), bar),
                    ([(O2[0], O2[1], 7.0), (MX, MAST_TOP - 6.0, 6.0)], ()),
                    ([(BOLT[0], BOLT[1], 6.0)], [(MX, MZ0), (MX, MZ0 + 12.0)])]
    f.cut_hulls.append(([(MX, GZ[0] - 0.3, GUIDE_R), (MX, SLOT_TOP - GUIDE_R, GUIDE_R)], ()))
    f.cut_polys.append(g2.rect_pts(MX - T / 2 - C / 2, TIE_Z[0] + 2.0 - C / 2, MX + T / 2 + C / 2, TIE_Z[1] - 2.0 + C / 2))
    f.holes += [(O2[0], O2[1], P.HOLE_M3), (BOLT[0], BOLT[1], P.HOLE_M3)]
    f.etch.append(E.stripes(MX - hw_ + 2.0, MAST_TOP - 30.0, MX + hw_ - 2.0, MAST_TOP - 18.0, 2.5))
    f.etch_text.append(("F4", 0.5 * (O2[0] + MX), 0.5 * (O2[1] + MAST_TOP) - 2.0, 6.0))
    f.etch_faces = ("near", "far")
    return f


def fk_tie() -> Flat:
    f = Flat("fork_mast_tie", "FK-TIE", kit="forklift")
    f.add_rects += [(-MY0 + C, TIE_Z[0], MY0 - C, TIE_Z[1]), (-MY1 - 1.0, TIE_Z[0] + 2.0, MY1 + 1.0, TIE_Z[1] - 2.0)]
    return f


def fk_side() -> Flat:
    f = Flat("fork_side", "FK-SIDE", qty=2, kit="forklift")
    z = P0[1]
    f.add_hulls.append(([(SLOT_X[0], z, 6.5), (SLOT_X[1], z, 6.5), (MX, GZ[0], 6.0), (MX, GZ[1], 6.0)],
                        [(BX, BZ0), (BX + T + 3.0, BZ0), (BX + T + 3.0, BZ1), (BX, BZ1)]))
    f.cut_hulls.append(([(SLOT_X[0], z, SLOT_R), (SLOT_X[1], z, SLOT_R)], ()))
    f.cut_polys += [g2.rect_pts(BX - C / 2, z0 - C / 2, BX + T + C / 2, z1 + C / 2) for z0, z1 in SIDE_TAB_Z]
    f.holes += [(MX, gz, P.HOLE_M3) for gz in GZ]
    f.etch_text.append(("F4", 0.5 * (SLOT_X[0] + MX), z + 14.0, 5.0))
    f.etch_faces = ("near", "far")
    return f


def fk_back() -> Flat:
    f = Flat("fork_back", "FK-BACK", kit="forklift")
    f.add_rects.append((-YI + C, BZ0, YI - C, BZ1))
    f.add_rects += [(-YO, z0, YO, z1) for z0, z1 in SIDE_TAB_Z]
    for s, (t0, t1) in ((s, p) for s in (1, -1) for p in TINE_PAIRS):
        a, b = sorted((s * t0, s * t1))
        f.cut_rects.append((a - C / 2, TINE_TAB_Z[0] - C / 2, b + C / 2, TINE_TAB_Z[1] + C / 2))
    f.etch.append(E.stripes(-YI + 3.0, BZ1 - 8.0, YI - 3.0, BZ1 - 2.5, 3.0))
    f.etch_text.append((f"MAX {P.LOADER_PAYLOAD_G:.0f}G", 0.0, BZ1 - 13.0, 2.6))
    f.etch_faces = ("far",)
    return f


def fk_tine() -> Flat:
    f = Flat("fork_tine", "FK-TINE", qty=4, kit="forklift")
    x1 = BX + T
    f.add_rects += [(x1, BZ0, P.V05_FORK_SHANK_X1, P.V05_FORK_SHANK_Z1), (x1, BZ0, P.V05_FORK_TINE_TIP_X, BZ0 + P.V05_FORK_TINE_T),
                    (BX, TINE_TAB_Z[0], x1 + 1.0, TINE_TAB_Z[1])]
    return f


def flats() -> List[Flat]:
    return [fk_mast(), fk_tie(), fk_side(), fk_back(), fk_tine()]


def _tag(side: int) -> str:
    return "left" if side > 0 else "right"


def _guide_pins(s: Script, g: str) -> None:
    flange = MY1 + 2.0
    for sg in (1, -1):
        for i, gz in enumerate(GZ):
            name = f"fork_guide_{i}_{_tag(sg)}"
            c = (MX, gz)
            nut = MY0 - 1.3
            hw.bolt(s, name, "y", c, sg * YO, sg * nut, g)
            body = f"{name}_spacer"
            s.cyl_y(body, MX, gz, P.BUSHING_OD, *sorted((sg * (YI - 0.05), sg * flange)), color=A.PRINTED, group=g)
            s.cyl_y(body, MX, gz, P.BUSHING_FLANGE_D, *sorted((sg * flange, sg * (MY1 + 0.3))), op="join")
            s.cyl_y(body, MX, gz, P.V05_FORK_GUIDE_PIN_D, *sorted((sg * (MY1 + 0.3), sg * (MY0 - 0.3))), op="join")
            s.cyl_y(body, MX, gz, P.BUSHING_FLANGE_D, *sorted((sg * (MY0 - 0.3), sg * nut)), op="join")
            s.cyl_y(body, MX, gz, 3.3, *sorted((sg * (YI + 0.1), sg * (nut - 0.1))), op="cut")


def _arm_pin(s: Script, g: str) -> None:
    for sg in (1, -1):
        name = f"fork_p_{_tag(sg)}"
        nut = YO + 0.3
        hw.bolt(s, name, "y", P0, sg * ARM_Y0, sg * nut, g)
        body = f"{name}_roller"
        s.cyl_y(body, P0[0], P0[1], P.BUSHING_OD, *sorted((sg * (ARM_Y1 + 0.2), sg * nut)), color=A.PRINTED, group=g)
        s.cyl_y(body, P0[0], P0[1], 3.3, *sorted((sg * (ARM_Y1 + 0.1), sg * (nut + 0.1))), op="cut")
    hw.bushings(s, "fork_p", P0, [((sg * ARM_Y0, sg * ARM_Y1), "loader_rotor") for sg in (1, -1)])


def _mast_bolts(s: Script, fr: str) -> None:
    for sg in (1, -1):
        for name, c in (("fork_mast_o2", O2), ("fork_mast_low", BOLT)):
            hw.bolt(s, f"{name}_{_tag(sg)}", "y", c, sg * P.LOADER_TOWER_Y[1], sg * MY0, fr)
    hw.bushings(s, "fork_mast_o2", O2, [((sg * P.LOADER_TOWER_Y[0], sg * P.LOADER_TOWER_Y[1]), fr) for sg in (1, -1)])


def emit(s: Script) -> Dict[str, List[str]]:
    W, WD = A.WOOD, A.WOOD_DARK
    fr = "loader_frame"
    A.emit_loader_base(s, o2_spacer=False)
    A.emit_drive_pins(s)
    mast = fk_mast()
    for side, f in A.pair_frames_xz(MY0, MY1):
        emit_flat(s, mast, f, f"fork_mast_{_tag(side)}", T, W, fr, copy=0 if side > 0 else 1)
    emit_flat(s, fk_tie(), frame_yz(MX - T / 2), "fork_mast_tie", T, W, fr)
    _mast_bolts(s, fr)
    g = "fork_carriage"
    sd = fk_side()
    for side, f in A.pair_frames_xz(YI, YO):
        emit_flat(s, sd, f, f"fork_side_{_tag(side)}", T, WD, g, copy=0 if side > 0 else 1)
    emit_flat(s, fk_back(), frame_yz(BX), "fork_back", T, WD, g)
    tn = fk_tine()
    for (t0, t1), pos in zip(TINE_PAIRS, ("", "_outer")):
        for side, f in A.pair_frames_xz(t0, t1):
            emit_flat(s, tn, f, f"fork_tine{pos}_{_tag(side)}", T, W, g)
    _guide_pins(s, g)
    _arm_pin(s, "fork_p_pin")
    return s.groups
