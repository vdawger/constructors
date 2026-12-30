"""Where every base board part sits, in the CAD frame (x forward, y left, seen from above). Angles are KiCad's, counter-clockwise."""
from typing import Dict, List, Tuple
import params as P
Place = Tuple[float, float, float]
Rect = Tuple[float, float, float, float]
Keepout = Tuple[str, Rect, str, bool, bool, bool]
RADIO_IN = 8.05
EDGE_X = -(P.END_X0 - P.V05_PCB_CLR)
EDGE_Y = P.V05_WALL_Y0 - P.V05_PCB_CLR
LED_X, SWITCH_X, BUTTON_X = EDGE_X + 0.7, EDGE_X + 1.76, EDGE_X + 1.56
CLIP_Y = 18.6
SCREW_ROOM = 0.5
RADIO_X = (P.V05_RADIO_BOX[0] + P.V05_RADIO_BOX[2]) / 2
RADIO_Y = -EDGE_Y + RADIO_IN


def _clips() -> Dict[str, Place]:
    out: Dict[str, Place] = {}
    for i, x in enumerate(P.V05_CELL_X):
        plus = -1 if i == 1 else 1
        out[f"BT{2 * i + 1}"] = (x, -plus * CLIP_Y, -plus * 90 % 360)
        out[f"BT{2 * i + 2}"] = (x, plus * CLIP_Y, plus * 90 % 360)
    return out


VEHICLE: Dict[str, Place] = {
    "SW1": (SWITCH_X, P.V05_UI_SWITCH_Y, 270), "SW2": (BUTTON_X, P.V05_UI_BUTTON_Y, 270),
    "D2": (LED_X, P.V05_UI_POWER_LED_Y, 90), "D3": (LED_X, P.V05_UI_CH_LED_Y[0], 90),
    "D4": (LED_X, P.V05_UI_CH_LED_Y[1], 90), "D5": (LED_X, P.V05_UI_CH_LED_Y[2], 90),
    "R9": (-54.2, 23.4, 270), "R10": (-39.4, 3.3, 90), "R11": (-39.4, 6.6, 90), "R12": (-39.4, 9.9, 90),
    "C18": (P.V05_X_REAR, 1.3, 180), "C19": (P.V05_X_REAR, -1.3, 0), "C23": (P.V05_X_FRONT, 1.3, 180), "C24": (P.V05_X_FRONT, -1.3, 0),
    "Q1": (-0.65, 10.0, 90), "Q2": (-0.65, 5.9, 270), "R1": (-0.65, 3.0, 0), "C4": (-0.65, 1.1, 0), "C3": (-0.65, -1.0, 0),
    "C1": (4.0, 21.5, 90),
    "U2": (15.5, 17.5, 0), "R2": (9.3, 21.4, 90), "R3": (9.3, 13.2, 270), "R13": (10.0, 25.3, 0), "C22": (13.4, 25.5, 0),
    "R14": (10.3, 9.7, 0), "C27": (13.9, 9.7, 0), "C11": (20.9, 15.2, 0), "C13": (20.9, 17.0, 0), "C12": (21.2, 19.0, 0), "C25": (22.0, 22.4, 0),
    "C2": (29.5, 23.35, 0), "U3": (31.3, 12.8, 90), "R4": (24.9, 10.2, 0), "R5": (24.9, 12.5, 0), "C17": (21.4, 12.5, 0),
    "C14": (30.0, 18.4, 180), "C16": (24.2, 19.0, 0), "C15": (26.6, 17.0, 180), "C26": (33.25, 18.4, 0), "R6": (18.0, 11.1, 0),
    "C20": (P.V05_AUX_FACE_X + P.N20_GB + P.N20_CAN + P.V05_AUX_REAR_STOP["x1"] + 0.74, 0.0, 90),
    "U4": (RADIO_X, RADIO_Y, 180), "C9": (23.3, -10.7, 0), "C10": (20.0, -11.0, 0),
    "J1": (3.0, -20.8, 270), "TP1": (8.6, -14.2, 0),
    "C5": (32.1, -13.6, 90), "D1": (26.3, -11.4, 90), "U1": (26.5, -20.4, 180), "C6": (31.0, -19.4, 0), "C7": (26.5, -23.5, 0), "C8": (26.1, -16.0, 0),
    "R7": (31.0, -21.6, 0), "R8": (31.0, -23.4, 0), "C21": (31.0, -25.2, 0),
    **_clips(),
}


def _both(x0: float, y0: float, x1: float, y1: float) -> List[Rect]:
    return [(x0, y0, x1, y1), (x0, -y1, x1, -y0)]


def _mounts() -> List[Tuple[str, Rect, float]]:
    """The printed motor mounts, each with the height left between the board and its underside."""
    out: List[Tuple[str, Rect, float]] = []
    half, wall = P.N20_W / 2 + P.V05_MOTOR_CLR, P.V05_WALL_Y0 - P.V05_WALL_CLR
    notch_y, notch_z = P.V05_BRIDGE_NOTCH
    wall_t, wall_y1, wall_z = P.V05_BRIDGE_CELL_WALL
    for pos, xm, way in (("rear", P.V05_X_REAR, 1), ("front", P.V05_X_FRONT, -1)):
        def strip(a: float, b: float, y0: float, y1: float) -> List[Rect]:
            x0, x1 = sorted((xm - way * a, xm - way * b))
            return _both(x0, y0, x1, y1)
        post_w, post_y0 = P.V05_BRIDGE_POST[pos]
        out += [("motor bridge leg", r, 0.0) for r in strip(half, half + P.V05_BRIDGE_LEG, P.V05_BRIDGE_Y0, notch_y)]
        out += [("motor bridge leg, raised", r, notch_z - P.V05_PCB_Z1) for r in strip(half, half + P.V05_BRIDGE_LEG, notch_y, wall)]
        out += [("motor bridge post", r, 0.0) for r in strip(-half, -half - post_w, post_y0, wall)]
        if pos == "rear":
            out += [("motor bridge wall", r, wall_z - P.V05_PCB_Z1) for r in strip(-half, -half - wall_t, P.V05_BRIDGE_Y0, wall_y1)]
    x0, x1 = (P.V05_X_FRONT + d for d in P.V05_BEAM_CORNER_X)
    out += [("front beam foot", r, P.V05_BEAM_FOOT_Z - P.V05_PCB_Z1) for r in _both(x0, P.V05_CORNER_Y0, x1, wall)]
    cx0, cx1 = P.V05_AUX_CRADLE_X
    cy, rear = half + P.V05_AUX_CRADLE_WALL, P.V05_AUX_REAR_STOP
    out.append(("add-on motor cradle", (cx0, -cy, cx1, cy), 0.0))
    out.append(("add-on motor cradle's rear stop", (cx1, -rear["half_y"], P.V05_AUX_FACE_X + P.N20_GB + P.N20_CAN + rear["x1"], rear["half_y"]), rear["under"]))
    return out


def blocked() -> List[Tuple[str, Rect, float]]:
    """Floor areas that other parts of the car use, each with the height left above the board."""
    out: List[Tuple[str, Rect, float]] = []
    face = P.V05_DRIVE_MOTOR_FACE_Y
    inner = face - P.N20_GB - P.N20_CAN
    for xm in (P.V05_X_REAR, P.V05_X_FRONT):
        out += [("drive gearbox", r, 0.0) for r in _both(xm - 6.0, face - P.N20_GB, xm + 6.0, face)]
        out += [("drive motor can", r, 0.0) for r in _both(xm - 4.3, inner, xm + 4.3, face - P.N20_GB)]
    out += _mounts()
    out.append(("PTO slot", P.v05_pto_slot(), 0.0))
    out.append(("PTO gear", (P.V05_PTO_X - 2.0, -P.V05_PTO_TIP_R, P.V05_PTO_X + 2.0, P.V05_PTO_TIP_R), 3.0))
    room = P.V05_CELL_Z - P.V05_CELL_D / 2 - P.V05_PCB_Z1
    out += [("cell", (x - 3.3, -P.V05_CELL_L / 2, x + 3.3, P.V05_CELL_L / 2), room) for x in P.V05_CELL_X]
    return out


def antenna(x: float, edge: float) -> List[Keepout]:
    """The NORA-B2x6 antenna area with the module on the board's low-y edge (integration manual R03, figure 6)."""
    return [("ANTENNA", (x - 4.1, edge + 1.0, x + 4.1, edge + 3.35), "FB", True, True, True), ("ANTENNA", (x - 3.0, edge, x + 3.0, edge + 1.0), "FB", True, True, True)]


def keepouts() -> List[Keepout]:
    """(name, area, copper layers, no tracks, no vias, no pour)."""
    out = antenna(RADIO_X, -EDGE_Y)
    head = P.V05_M3_HEAD[0] / 2 + SCREW_ROOM
    out += [("SCREW_HEAD", (x - head, y - head, x + head, y + head), "B", True, True, True) for x, y in P.v05_board_holes()]
    out.append(("REAR_EDGE", (EDGE_X, -EDGE_Y, EDGE_X + 0.2, EDGE_Y), "FB", True, True, False))
    x0, y0, x1, y1 = P.v05_pto_slot()
    out.append(("SLOT_EDGE", (x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3), "FB", True, True, False))
    face = P.V05_DRIVE_MOTOR_FACE_Y
    inner = face - P.N20_GB - P.N20_CAN
    for xm in (P.V05_X_REAR, P.V05_X_FRONT):
        out += [("MOTOR_METAL", r, "FB", False, True, False) for r in _both(xm - 6.0, inner, xm + 6.0, face)]
    return out
