import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SC = os.path.dirname(HERE)
CAD = os.path.dirname(SC)
sys.path.insert(0, HERE)
sys.path.insert(0, CAD)

import addons  # noqa: E402
import asm  # noqa: E402
import combo  # noqa: E402
import fork  # noqa: E402
import params as P  # noqa: E402
import playground  # noqa: E402
import remote  # noqa: E402
import skate  # noqa: E402
from sc import Script  # noqa: E402

SCRIPTS = os.path.join(SC, "scripts")


def skateboard_script(sliders: bool = True, tracked: bool = False) -> Script:
    s = Script()
    skate.build(s, tracked)
    s.lift(P.V05_LIFT)
    s.finish()
    asm.skate_assembly(s, with_build_sliders=sliders)
    return s


EMIT = {"loader": addons.emit_loader, "dump": addons.emit_dump, "combo": combo.emit, "forklift": fork.emit}
PREFIXES = {"loader": ("loader_",), "dump": ("dump_",), "combo": ("combo_",), "forklift": ("loader_", "fork_")}
JOINTS = {"loader": asm.loader_joints, "dump": asm.dump_joints, "combo": asm.combo_joints, "forklift": asm.forklift_joints}


def vehicle_script(which: str, tracked: bool = False) -> Script:
    addons.check_layout()
    combo.check_layout(set(skate.lego_holes()))
    fork.check_layout()
    s = Script()
    skate.build(s, tracked)
    EMIT[which](s)
    s.lift(P.V05_LIFT)
    s.finish()
    asm.skate_assembly(s, with_build_sliders=False)
    asm.addon_components(s, PREFIXES[which])
    JOINTS[which](s)
    return s


def bridge_site_script() -> Script:
    s = vehicle_script("loader")
    s.finish(playground.bridge(s, "wood", 0.0, 25.0))
    return s


def site_script() -> Script:
    s = vehicle_script("loader")
    remote.add_to_site(s, {"pla": (-45.0, -135.0, 0.0), "wood": (95.0, -135.0, 0.0)})
    return s


def main(argv):
    os.makedirs(SCRIPTS, exist_ok=True)
    which = argv[1] if len(argv) > 1 else "skateboard"
    if which in ("skateboard", "all"):
        skateboard_script().dump(os.path.join(SCRIPTS, "skateboard.json"))
    if which in ("loader", "all"):
        vehicle_script("loader").dump(os.path.join(SCRIPTS, "vehicle_loader.json"))
    for name in ("dump", "combo", "forklift"):
        if which in (name, "all"):
            vehicle_script(name).dump(os.path.join(SCRIPTS, f"vehicle_{name}.json"))


if __name__ == "__main__":
    main(sys.argv)
