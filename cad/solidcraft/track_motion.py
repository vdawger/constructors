"""Folds two track links through their whole range, and runs the track on and off a turning track wheel, in section. Usage: python track_motion.py"""
import math
import os
import sys
from typing import Dict, List, NamedTuple

from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "gen"), os.path.dirname(HERE)]

import params as P  # noqa: E402
import skate  # noqa: E402

TOUCH_MM2 = 0.002
ENTRY_LIFT = 3.0


class Zone(NamedTuple):
    name: str
    link: BaseGeometry
    peg: BaseGeometry


def zones() -> List[Zone]:
    end, out = P.V05_TRACK_PITCH - P.V05_LINK_GAP, P.V05_LINK_OUT
    root = Polygon(skate.link_root())
    round_peg = Point(0.0, 0.0).buffer(P.V05_LINK_PEG_R, 64)
    body = box(P.V05_LINK_NOTCH, 0.0, end, out)
    centre = unary_union([root.difference(box(P.V05_LINK_ROOT, -1.0, end + 0.1, P.V05_LINK_POCKET)), round_peg])
    hook = unary_union([body, Polygon(skate.link_hook())])
    flat = unary_union([body, Polygon(skate.link_flat_peg())])
    return [Zone("centre", centre, centre), Zone("edge", unary_union([root, round_peg]), unary_union([root, round_peg])), Zone("hook", hook, flat)]


def folded(shape: BaseGeometry, fold: float, lift: float = 0.0) -> BaseGeometry:
    """The next link, its peg in this link's hook, folded towards the wheel side by `fold` degrees and drawn out of the mouth by `lift`."""
    return affinity.translate(affinity.rotate(shape, -fold, origin=(0.0, 0.0)), skate.link_bore_u(), -lift)


def fold_hits() -> Dict[str, List[float]]:
    out: Dict[str, List[float]] = {}
    for z in zones():
        hits = [float(a) for a in range(-int(P.V05_LINK_BEND["out"]), 91) if z.link.intersection(folded(z.peg, a)).area > TOUCH_MM2]
        if hits:
            out[z.name] = hits
    return out


def way_in_hits() -> List[str]:
    return [z.name for z in zones() for i in range(int(ENTRY_LIFT * 10)) if z.link.intersection(folded(z.peg, 90.0, i / 10)).area > TOUCH_MM2]


def locked_from() -> float:
    """The smallest inward fold at which a link can be pulled out of its hook."""
    hook = next(z for z in zones() if z.name == "hook")
    for a in range(0, 91):
        if all(hook.link.intersection(folded(hook.peg, a, i / 20)).area <= TOUCH_MM2 for i in range(int(ENTRY_LIFT * 20))):
            return float(a)
    return 90.0


def wheel_hits(steps: int = 30) -> List[str]:
    """One tooth's turn of the track wheel, with the track arriving along the top and leaving underneath."""
    n, p, r = P.V05_TRACK_TEETH, P.V05_TRACK_PITCH, P.V05_TRACK_PITCH_R
    teeth = affinity.translate(Polygon(skate.tooth_ring(0.0, 99.0)), 0.0, -skate.AX)
    rim = Point(0.0, 0.0).buffer(P.V05_SPROCKET_RIM_R, 90)
    centre, _, hook = zones()
    bad: List[str] = []
    for i in range(steps):
        turn = 360.0 / n * i / steps
        on = [90.0 - turn - 360.0 / n * k for k in range(n // 2 + 1) if 90.0 - turn - 360.0 / n * k >= -90.0]
        pegs = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in on]
        first, last = pegs[0], pegs[-1]
        before = (first[0] - math.sqrt(p * p - (r - first[1]) ** 2), r)
        after = (last[0] - math.sqrt(p * p - (r + last[1]) ** 2), -r)
        path = [(before[0] - p, r), before] + pegs + [after, (after[0] - p, -r)]
        wheel = affinity.rotate(teeth, -turn, origin=(0.0, 0.0))
        for (x0, z0), (x1, z1) in zip(path, path[1:]):
            a = math.degrees(math.atan2(z1 - z0, x1 - x0))
            for part, against in ((centre.link, wheel), (hook.link, rim)):
                area = affinity.translate(affinity.rotate(part, a, origin=(0.0, 0.0)), x0, z0).intersection(against).area
                if area > TOUCH_MM2:
                    bad.append(f"turn {turn:.0f}, link at x {x0:.1f} z {z0:.1f}: {area:.3f} mm2")
    return bad


def check() -> Dict[str, object]:
    out: Dict[str, object] = {"fold": fold_hits(), "way in": way_in_hits(), "wheel": wheel_hits(), "comes apart from": locked_from()}
    bad = [f"{k}: {v}" for k, v in out.items() if k != "comes apart from" and v]
    if locked_from() <= P.V05_LINK_BEND["in"]:
        bad.append(f"links come apart at {locked_from():.0f} degrees")
    if bad:
        raise SystemExit("track motion: " + "; ".join(bad)[:1500])
    return out


if __name__ == "__main__":
    print(check())
