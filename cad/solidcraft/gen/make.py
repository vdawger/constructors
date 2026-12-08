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
    addons.check_layout()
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
    if which in ("skateboard", "all"):
        skateboard_script().dump(os.path.join(SCRIPTS, "skateboard.json"))
    if which in ("loader", "all"):
        vehicle_script("loader").dump(os.path.join(SCRIPTS, "vehicle_loader.json"))
    if which in ("dump", "all"):
        vehicle_script("dump").dump(os.path.join(SCRIPTS, "vehicle_dump.json"))


if __name__ == "__main__":
    main(sys.argv)
