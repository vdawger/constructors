from typing import Tuple

import hw
import params as P
from sc import PRINTED, Script

Pt = Tuple[float, float]


def tip_length() -> float:
    return P.V05_PIVOT_PLAY + P.V05_PIVOT_LIP[1] + P.V05_PIVOT_LEAD[1]


def _tip(s: Script, body: str, c: Pt, face: float, sgn: int) -> None:
    lip_d, lip_t = P.V05_PIVOT_LIP
    y0 = face + sgn * P.V05_PIVOT_PLAY
    s.cyl_y(body, c[0], c[1], lip_d, y0, y0 + sgn * lip_t, op="join")
    s.cone_y(body, c[0], c[1], lip_d, P.V05_PIVOT_LEAD[0], y0 + sgn * (lip_t - 0.01), y0 + sgn * (lip_t + P.V05_PIVOT_LEAD[1]), op="join")
    end = y0 + sgn * (lip_t + P.V05_PIVOT_LEAD[1])
    w = P.V05_PIVOT_SLOT / 2
    s.box(body, c[0] - w, end + sgn * 0.1, c[1] - 6.0, c[0] + w, end - sgn * P.V05_PIVOT_FLEX, c[1] + 6.0, op="cut")


def _flat(s: Script, body: str, c: Pt, y0: float, y1: float) -> None:
    s.box(body, c[0] - 6.0, y0, c[1] - 6.0, c[0] + 6.0, y1, c[1] - P.V05_PIVOT_FLAT, op="cut")


def lock_pin(s: Script, body: str, at: Pt, top: float, under: float, group: str) -> None:
    x, y = at
    d, lip, ramp = P.V05_LOCK_PIN_D, P.V05_LOCK_PIN_LIP, P.V05_LOCK_PIN_RAMP
    collar_d, collar_h = P.V05_LOCK_PIN_COLLAR
    outer, inner = P.V05_LOCK_PIN_RING
    flat = P.V05_LOCK_PIN_FLAT
    lead = P.V05_PIVOT_LEAD[1]
    z = under - P.V05_PIVOT_PLAY
    s.cyl_z(body, x, y, collar_d, top, top + collar_h, color=PRINTED, group=group)
    s.cyl_z(body, x, y, d, z - 0.01, top + 0.01, op="join")
    s.cone_z(body, x, y, lip, d, z - ramp, z, op="join")
    end = z - ramp - lead
    s.cone_z(body, x, y, d - 2 * lead / 3, lip, end, z - ramp + 0.01, op="join")
    zc = top + collar_h + outer / 2 - 0.8
    s.cyl_y(body, x, zc, outer, y - flat, y + flat, op="join")
    s.cyl_y(body, x, zc, inner, y - flat - 0.1, y + flat + 0.1, op="cut")
    s.box(body, x - outer, y - collar_d, end - 1.0, x + outer, y - flat, top + collar_h + outer, op="cut")
    w = P.V05_LOCK_PIN_SLOT / 2
    s.box(body, x - w, y - d, end - 0.1, x + w, y + d, end + P.V05_LOCK_PIN_FLEX, op="cut")
    hw.USED["printed lock pin"] += 1


def pin(s: Script, body: str, c: Pt, head_face: float, far_face: float, group: str) -> None:
    sgn = 1 if far_face > head_face else -1
    d, h = P.V05_PIVOT_HEAD
    s.cyl_y(body, c[0], c[1], d, head_face - sgn * h, head_face, color=PRINTED, group=group)
    s.cyl_y(body, c[0], c[1], P.V05_PIVOT_D, head_face - sgn * 0.01, far_face + sgn * (P.V05_PIVOT_PLAY + 0.01), op="join")
    _tip(s, body, c, far_face, sgn)
    _flat(s, body, c, head_face - sgn * (h + 1.0), far_face + sgn * (tip_length() + 1.0))
    hw.USED[f"printed snap pin, {abs(far_face - head_face):g} mm grip"] += 1


def shoulder_pin_z(s: Script, body: str, at: Pt, head_z: float, shoulder_z: float, far_z: float, group: str) -> None:
    c = (at[0], 0.0)
    d, h = P.V05_SHOULDER_PIN_HEAD
    s.cyl_y(body, *c, d, head_z, head_z + h, color=PRINTED, group=group)
    s.cyl_y(body, *c, P.V05_SHOULDER_PIN_D, shoulder_z, head_z + 0.01, op="join")
    s.cyl_y(body, *c, P.V05_PIVOT_D, far_z - P.V05_PIVOT_PLAY - 0.01, shoulder_z + 0.01, op="join")
    _tip(s, body, c, far_z, -1)
    _flat(s, body, c, far_z - tip_length() - 1.0, head_z + h + 1.0)
    s.move([body], [1, 0, 0, 0, 0, 0, -1, at[1], 0, 1, 0, 0])
    hw.USED["printed shoulder pin"] += 1
