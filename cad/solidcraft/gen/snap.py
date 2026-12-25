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


def pin(s: Script, body: str, c: Pt, head_face: float, far_face: float, group: str) -> None:
    sgn = 1 if far_face > head_face else -1
    d, h = P.V05_PIVOT_HEAD
    s.cyl_y(body, c[0], c[1], d, head_face - sgn * h, head_face, color=PRINTED, group=group)
    s.cyl_y(body, c[0], c[1], P.V05_PIVOT_D, head_face - sgn * 0.01, far_face + sgn * (P.V05_PIVOT_PLAY + 0.01), op="join")
    _tip(s, body, c, far_face, sgn)
    _flat(s, body, c, head_face - sgn * (h + 1.0), far_face + sgn * (tip_length() + 1.0))
    hw.USED[f"printed snap pin, {abs(far_face - head_face):g} mm grip"] += 1
