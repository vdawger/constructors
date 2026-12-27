import params as P
from flats import Rect
from sc import Script

T = P.PLY_T
C = P.SLOT_CLR
BEACON = "#ff8c1a"
STACK = "#3b4046"


def slot(x0: float, y0: float, x1: float, y1: float) -> Rect:
    return (x0 - C / 2, y0 - C / 2, x1 + C / 2, y1 + C / 2)


def emit_beacon(s: Script, name: str, x: float, y: float, z: float, group: str) -> None:
    s.cyl_z(name, x, y, P.V05_BODY_PEG_D, z - T, z + 0.01, color=BEACON, group=group)
    s.cyl_z(name, x, y, 7.0, z, z + 2.0, op="join")
    s.cyl_z(name, x, y, 5.6, z + 2.0, z + 6.0, op="join")
