"""Datasheet review of every part, read from components/audit.csv. A part, footprint or part number that was not reviewed stops the build.
jlc_pads holds pad centres from JLCPCB's own drawing (mm, y down, unturned, from that drawing's origin, under our pad names).
jlc_origin is where that origin sits in our footprint, for parts where the two drawings use a different centre."""
import csv
import os
import sys
from typing import Any, Dict, List, NamedTuple, Optional, Tuple

COMPONENTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "components")
ONE_WAY = ("CLIP", "CP", "D", "LED", "Q", "LDO", "DRV", "SW", "SPDTS", "U", "HOLDER")
NO_PART = ("TP", "TC", "MH", "M")

Point = Tuple[float, float]


class Review(NamedTuple):
    lcsc: str
    footprint: str
    datasheet: str
    turn: Optional[float]
    turn_seen: str
    turn_evidence: str
    look_for: str
    jlc_pads: Dict[str, Point]
    jlc_origin: Point


def point(text: str) -> Point:
    x, y = (text or "0,0").split(",")
    return float(x), float(y)


def load() -> Dict[str, Review]:
    with open(os.path.join(COMPONENTS, "audit.csv"), newline="") as f:
        return {r["mpn"]: Review(r["lcsc"], r["footprint"], r["datasheet"], float(r["turn"]) if r["turn"] else None,
                                 r["turn_seen"], r["turn_evidence"], r["look_for"],
                                 {k: point(v) for k, v in (s.split(":") for s in r["jlc_pads"].split())}, point(r["jlc_origin"])) for r in csv.DictReader(f)}


REVIEWS = load()


def problems(board: Dict[str, Any]) -> List[str]:
    bad = []
    for p in board["parts"]:
        if p.kind in NO_PART:
            continue
        r = REVIEWS.get(p.mpn)
        if r is None:
            bad.append(f"{p.ref} {p.mpn}: not in components/audit.csv; compare it with its datasheet and add a row")
            continue
        if (r.lcsc, r.footprint) != (p.lcsc, p.fp.split(":")[1]):
            bad.append(f"{p.ref} {p.mpn}: reviewed as {r.lcsc} on {r.footprint}, now {p.lcsc} on {p.fp.split(':')[1]}; review it again")
        if not os.path.isfile(os.path.join(COMPONENTS, "datasheets", r.datasheet)):
            bad.append(f"{p.ref} {p.mpn}: datasheet {r.datasheet or '(none)'} is not in components/datasheets")
        if p.kind in ONE_WAY and (r.turn is None or not r.look_for):
            bad.append(f"{p.ref} {p.mpn}: fits only one way, so audit.csv needs its turn and what to look for")
    return bad


def main() -> int:
    import gen
    bad = [f"{name} {b}" for name, make in gen.BOARDS.items() for b in problems(make())]
    print("\n".join(bad) if bad else f"audit: every part on {' and '.join(gen.BOARDS)} has a reviewed datasheet and footprint")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
