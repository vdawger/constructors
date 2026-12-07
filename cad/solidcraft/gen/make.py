import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SC = os.path.dirname(HERE)
CAD = os.path.dirname(SC)
sys.path.insert(0, HERE)
sys.path.insert(0, CAD)

import addons  # noqa: E402
import asm  # noqa: E402
import skate  # noqa: E402
from sc import Script  # noqa: E402

SCRIPTS = os.path.join(SC, "scripts")


def skateboard_script(sliders: bool = True) -> Script:
    s = Script()
    skate.build(s)
    s.finish()
    asm.skate_assembly(s, with_build_sliders=sliders)
    return s


def vehicle_script(which: str) -> Script:
    s = Script()
    skate.build(s)
    if which == "loader":
        addons.emit_loader(s)
    else:
        addons.emit_dump(s)
    s.finish()
    asm.skate_assembly(s, with_build_sliders=False)
    if which == "loader":
        asm.loader_components(s)
        asm.loader_joints(s)
    else:
        asm.dump_components(s)
        asm.dump_joints(s)
    return s


def main(argv):
    os.makedirs(SCRIPTS, exist_ok=True)
    which = argv[1] if len(argv) > 1 else "skateboard"
    if which == "smoke":
        s = Script()
        f = skate.bulkhead()
        from flats import emit_flat
        from sc import frame_yz
        emit_flat(s, f, frame_yz(37.0), "bulkhead_front", 3.0, "#e3c99a", "frame")
        s.box("blk", 0, 0, 0, 10, 10, 10, color="#2f7fc1")
        s.cyl_y("blk", 5, 5, 3, -1, 11, op="cut")
        s.finish()
        s.dump(os.path.join(SCRIPTS, "smoke.json"))
    if which in ("skateboard", "all"):
        skateboard_script().dump(os.path.join(SCRIPTS, "skateboard.json"))
    if which in ("loader", "all"):
        vehicle_script("loader").dump(os.path.join(SCRIPTS, "vehicle_loader.json"))
    if which in ("dump", "all"):
        vehicle_script("dump").dump(os.path.join(SCRIPTS, "vehicle_dump.json"))


if __name__ == "__main__":
    main(sys.argv)
