from dataclasses import dataclass, field
from typing import Callable, Dict, List, Tuple

import playground as pg
from sc import Script

Vec = Tuple[float, float, float]
UP: Vec = (0.0, 0.0, 1.0)
SIDE: Vec = (0.0, -1.0, 0.0)
PARK = 2500.0
DROP = 90.0
MOVE, HOLD = 16, 18
STUDY = "Build"


@dataclass
class Beat:
    caption: str
    parts: List[Tuple[List[str], Vec, float]] = field(default_factory=list)


@dataclass
class Clip:
    name: str
    title: str
    script: Script
    steps: int
    captions: List[Tuple[int, str]]
    camera: Tuple[Vec, float, float, float]


class Seq:
    def __init__(self, material: str = "wood") -> None:
        self.s = Script()
        self.b = pg.Builder(self.s, material)
        self.ground: List[str] = []
        self.beats: List[Beat] = []

    def base(self, bodies: List[str]) -> None:
        self.ground += bodies

    def beat(self, caption: str) -> None:
        self.beats.append(Beat(caption))

    def add(self, bodies: List[str], d: Vec = UP, dist: float = DROP) -> None:
        self.beats[-1].parts.append((bodies, d, dist))

    def clip(self, name: str, title: str, camera: Tuple[Vec, float, float, float]) -> Clip:
        s = self.s
        s.finish()
        comps: Dict[str, List[str]] = {"pg_base": self.ground}
        joints: List[Tuple[str, Vec, float, int]] = []
        for i, bt in enumerate(self.beats):
            t0 = HOLD + i * (MOVE + HOLD)
            for bodies, d, dist in bt.parts:
                c = f"pg_part_{len(comps)}"
                comps[c] = bodies
                joints.append((c, d, dist, t0))
        for c, bodies in comps.items():
            s.cmd("component.create", name=c, parent="root", activate=False)
            s.cmd("component.move_bodies", bodies=bodies, component=c)
        s.cmd("occurrence.ground", occurrence="pg_base:1", grounded=True)
        total = HOLD + len(self.beats) * (MOVE + HOLD) + HOLD
        keys = []
        for c, d, dist, t0 in joints:
            s.cmd("joint.create", type="slider", name=f"in {c}", flip=True, limits=[[0, PARK + 10]],
                  a={"occurrence": "pg_base:1", "point": [0, 0, 0], "z": list(d)},
                  b={"occurrence": f"{c}:1", "point": [0, 0, 0], "z": list(d)}, quiet=True)
            keys.append({"joint": f"in {c}", "points": [[0, PARK], [t0 - 1, PARK], [t0, dist], [t0 + MOVE - 5, round(dist * 0.12, 3)],
                                                         [t0 + MOVE, 0], [total, 0]]})
        s.cmd("motion.study", name=STUDY, steps=total, keys=keys)
        captions = [(HOLD + i * (MOVE + HOLD) - HOLD // 2 if i else 0, bt.caption) for i, bt in enumerate(self.beats)]
        return Clip(name, title, s, total, captions, camera)


def pylon_clip() -> Clip:
    q = Seq()
    b = q.b
    q.base(b.foot(0.0, 0.0) + b.foot(80.0, 0.0))
    q.beat("A short blade stands in a foot, slot up")
    q.add(b.blade("pg_short_1", 0.0, 0.0, "x", pg.T))
    q.beat("A second blade crosses it, slot down")
    q.add(b.blade("pg_short_1", 0.0, 0.0, "y", pg.T, flip=True))
    q.beat("Two-level blades make a taller pylon")
    q.add(b.blade("pg_short_2", 80.0, 0.0, "x", pg.T))
    q.add(b.blade("pg_short_2", 80.0, 0.0, "y", pg.T, flip=True), dist=DROP + 40.0)
    return q.clip("1_pylon", "Pylon: two short blades cross", ((40.0, 0.0, 40.0), -35.0, 22.0, 300.0))


def portal_clip() -> Clip:
    q = Seq()
    b = q.b
    g = pg.GRID / 2
    q.base(b.foot(-g, 0.0) + b.foot(g, 0.0))
    q.beat("A long blade spans two feet")
    q.add(b.blade("pg_long_1", 0.0, 0.0, "x", pg.T))
    q.beat("A short blade crosses each end")
    q.add(b.blade("pg_short_1", -g, 0.0, "y", pg.T, flip=True))
    q.add(b.blade("pg_short_1", g, 0.0, "y", pg.T, flip=True))
    return q.clip("2_portal", "Portal: two pylons tied by a long blade", ((0.0, 0.0, 28.0), -35.0, 22.0, 250.0))


def platform_clip() -> Clip:
    q = Seq()
    b = q.b
    g = pg.GRID / 2
    xs = (-pg.DECK_L / 2 + g, pg.DECK_L / 2 - g)
    q.base([n for x in xs for y in (-g, g) for n in b.foot(x, y)])
    q.beat("Two portals stand in four feet")
    for x in xs:
        q.add(b.blade("pg_long_1", x, 0.0, "y", pg.T))
        for y in (-g, g):
            q.add(b.blade("pg_short_1", x, y, "x", pg.T, flip=True))
    top = pg.LEVEL + pg.T
    q.beat("Platform slots drop over the blade tabs")
    q.add(b.deck(0.0, 0.0, top), dist=DROP + 30.0)
    q.beat("A pylon stacks on top in the same slots")
    q.add(b.blade("pg_short_1", xs[0], -g, "x", top))
    q.add(b.blade("pg_short_1", xs[0], -g, "y", top, flip=True), dist=DROP + 40.0)
    q.beat("A long blade on top is a fence")
    q.add(b.blade("pg_long_1", 2 * g, -pg.DECK_W / 2 + g, "x", top))
    return q.clip("3_platform", "Platform: slots at every 40 mm node", ((0.0, 0.0, 35.0), -35.0, 30.0, 720.0))


def ramp_clip() -> Clip:
    q = Seq()
    b = q.b
    b.ramp(0.0, 0.0, pg.T, 1)
    wall_a, low, high, deck, wall_b = b.pieces[-5:]
    q.base(wall_a)
    q.beat("Both landings tab into one side wall")
    q.add(low, SIDE, 120.0)
    q.add(high, SIDE, 120.0)
    q.beat("The sloped deck tabs into the angled slots")
    q.add(deck, SIDE, 120.0)
    q.beat("The second wall closes it; glue the five flats")
    q.add(wall_b, SIDE, 120.0)
    return q.clip("4_ramp", "Ramp: five flats, one level over one platform length", ((80.0, 0.0, 20.0), -40.0, 30.0, 620.0))


def plateau_clip() -> Clip:
    q = Seq()
    steps = pg.plateau(q.s, "wood")
    (cap0, first), rest = steps[0], steps[1:]
    q.base(first[0])
    q.beat(cap0)
    for p in first[1:]:
        q.add(p)
    for caption, pieces in rest:
        q.beat(caption)
        for p in pieces:
            q.add(p, dist=DROP + 40.0)
    return q.clip("plateau_build", "Building the plateau", ((-140.0, 0.0, 20.0), -30.0, 29.0, 1050.0))


CONNECTIONS: List[Callable[[], Clip]] = [pylon_clip, portal_clip, platform_clip, ramp_clip]
