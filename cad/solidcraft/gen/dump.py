from typing import Dict, List

import addons as A
import etch as E
import params as P
from flats import Flat
from sc import Script
from tipper import FRAME_TOP, SZ1, Tipper, push_drive

CAB = P.V05_DUMP_CAB
TRUCK = Tipper(name="dump", code="DB", drive=push_drive("dump_act"), bed_x1=P.V05_DUMP_BED_X1, side_top=P.V05_DUMP_BED_TOP, head_top=P.V05_DUMP_HEAD_TOP,
               bed_tabs_x=(-46.0, -4.0, 38.0), head_tab_z=(66.0, 76.0), brand=(-2.0, 6.6), cab=CAB, frame_tabs_x=(-22.0, 8.0, 30.0), roof_tabs_x=(66.0, 78.0),
               front_tabs_z=((21.0, 31.0), (44.0, 54.0)), beacon=(71.0, 0.0), roof_ov=A.LD_ROOF_OV,
               windows=((-45.0, 42.5, -5.0, 50.5), (3.0, 38.0, 35.0, 50.5), (65.0, 60.0, 77.0, 77.0)))


def side() -> Flat:
    f = TRUCK.side()
    f.add_rects.append((P.END_X1 + 1.2, CAB["z0"], CAB["x1"], SZ1 + 1.0))
    f.etch += [E.bolts([(x, FRAME_TOP - 3.2) for x in range(-46, 56, 8)], 1.2), E.frame(61.5, 36.0, 80.5, 79.5, 0.6), E.line((74.0, 56.5), (78.0, 56.5), 0.9),
               E.stripes(62.0, 20.0, 80.0, 26.0, 2.2)]
    f.etch_text.append(("D2", 71.0, 47.0, 6.0))
    return f


def cab_front() -> Flat:
    f = TRUCK.cab_front()
    f.cut_rects.append((-19.0, 60.0, 19.0, 77.0))
    f.etch += [E.grille(-15.0, 34.0, 15.0, 54.0, 6, 1.4), E.bolts([(-20.5, 40.0), (20.5, 40.0)], 6.0), E.stripes(-23.0, 20.0, 23.0, 26.0, 2.2)]
    return f


def check_layout() -> None:
    TRUCK.check()


def flats() -> List[Flat]:
    return [TRUCK.saddle(), side(), cab_front(), TRUCK.cab_roof(), TRUCK.floor(), TRUCK.bed_side(), TRUCK.head()]


def emit(s: Script) -> Dict[str, List[str]]:
    TRUCK.emit_frame(s, TRUCK.saddle(), side(), cab_front(), TRUCK.cab_roof())
    TRUCK.emit_bed(s)
    return s.groups
