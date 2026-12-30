"""Remote-only library parts: the MYOUNG BH-AAA-B5AA001 2xAAA holder (drawing MY-CP-0144) and plain SWD contact pads.
The holder's four terminals are separate; the board joins pads 2 and 3 to put the cells in series."""
import os
from typing import Dict, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
HOLDER, SWD = "BatteryHolder_MYOUNG_BH-AAA-B5AA001_2xAAA", "SWD_Pads_2x03_P2.54mm"
BODY_L, BODY_W, OVERALL_L = 54.5, 22.4, 62.2
PAD_X, PAD_Y, PAD_W, PAD_H = 27.875, 5.5, 7.45, 6.1
PEG, PEG_HOLE = (-23.45, -10.45), 1.8
TERMINALS: Dict[str, Tuple[int, int, str]] = {"1": (-1, 1, "+"), "2": (1, 1, "-"), "3": (1, -1, "+"), "4": (-1, -1, "-")}
SWD_PADS = {"1": (-2.54, 1.27, "3V"), "2": (-2.54, -1.27, "DIO"), "3": (0.0, 1.27, "RST"), "4": (0.0, -1.27, "CLK"), "5": (2.54, 1.27, "GND"), "6": (2.54, -1.27, "SWO")}


def _text(kind: str, s: str, x: float, y: float, layer: str, h: float) -> str:
    return f'\t({kind} "{s}" (at {x} {y} 0) (layer "{layer}") (effects (font (size {h} {h}) (thickness {round(h * 0.15, 3)}))))'


def _head(name: str, descr: str, tags: str, ref_y: float, attr: str) -> list:
    return [f'(footprint "{name}"', '\t(version 20240108)', '\t(generator "rokenbox_gen")', '\t(layer "F.Cu")', f'\t(descr "{descr}")', f'\t(tags "{tags}")',
            _text('property "Reference"', "REF**", 0, -ref_y, "F.SilkS", 1.0), _text('property "Value"', name, 0, ref_y, "F.Fab", 1.0), f"\t(attr {attr})"]


def _rect(hx: float, hy: float, width: float, layer: str) -> str:
    return f'\t(fp_rect (start {-hx} {-hy}) (end {hx} {hy}) (stroke (width {width}) (type solid)) (fill none) (layer "{layer}"))'


def holder_footprint() -> str:
    out = _head(HOLDER, "MYOUNG BH-AAA-B5AA001 2xAAA holder, SMT, drawing MY-CP-0144 rev A/0: 62.2 x 22.4 x 11.3 mm, lands 7.45 x 6.1 at 55.75 x 11.0, one 1.3 mm peg 0.9 mm long in a 1.8 mm hole. The cells face opposite ways and all four terminals are separate.",
                "battery holder AAA MYOUNG SMD", 13.0, "smd")
    out += [_rect(BODY_L / 2, BODY_W / 2, 0.1, "F.Fab"), _rect(31.85, BODY_W / 2 + 0.25, 0.05, "F.CrtYd")]
    for sy, x0 in ((-1, PEG[0] + 1.5), (1, -BODY_L / 2)):
        y = sy * (BODY_W / 2 + 0.12)
        out.append(f'\t(fp_line (start {x0} {y}) (end {BODY_L / 2} {y}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))')
    for num, (sx, sy, sign) in TERMINALS.items():
        out.append(_text("fp_text user", sign, sx * 33.4, sy * PAD_Y, "F.SilkS", 2.0))
        out.append(f'\t(pad "{num}" smd rect (at {sx * PAD_X} {sy * PAD_Y}) (size {PAD_W} {PAD_H}) (layers "F.Cu" "F.Paste" "F.Mask"))')
    out.append(f'\t(pad "" np_thru_hole circle (at {PEG[0]} {PEG[1]}) (size {PEG_HOLE} {PEG_HOLE}) (drill {PEG_HOLE}) (layers "*.Cu" "*.Mask"))')
    out += ['\t(model "${KIPRJMOD}/../components/step/BH-AAA-B5AA001.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))', ")"]
    return "\n".join(out) + "\n"


def swd_footprint() -> str:
    out = _head(SWD, "Six plain 1.5 mm contact pads at 2.54 mm for SWD, in the Tag-Connect TC2030 pin order. Nothing is fitted and there are no holes.", "SWD test pads", 4.2,
                "smd exclude_from_pos_files exclude_from_bom")
    out.append(_rect(3.6, 2.35, 0.05, "F.CrtYd"))
    for num, (x, y, label) in SWD_PADS.items():
        out.append(_text("fp_text user", label, x, y + (1.6 if y > 0 else -1.6), "F.SilkS", 0.8))
        out.append(f'\t(pad "{num}" smd circle (at {x} {y}) (size 1.5 1.5) (layers "F.Cu" "F.Mask"))')
    out.append(")")
    return "\n".join(out) + "\n"


def holder_symbol() -> str:
    f = "(effects (font (size 1.27 1.27)))"
    hidden = "(effects (font (size 1.27 1.27)) (hide yes))"
    pins = " ".join(f'(pin passive line (at 7.62 {y} 180) (length 2.54) (name "{name}" {f}) (number "{num}" {f}))'
                    for num, name, y in (("1", "1+", 5.08), ("2", "1-", 2.54), ("3", "2+", -2.54), ("4", "2-", -5.08)))
    props = (f'(property "Reference" "BT" (at 0 10.16 0) {f}) (property "Value" "BatteryHolder_2Cell" (at 0 -10.16 0) {f}) (property "Footprint" "" (at 0 0 0) {hidden}) '
             f'(property "Datasheet" "" (at 0 0 0) {hidden}) (property "Description" "Two-cell battery holder, four separate terminals" (at 0 0 0) {hidden})')
    return (f'(symbol "BatteryHolder_2Cell" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes) {props} '
            f'(symbol "BatteryHolder_2Cell_0_1" (rectangle (start -5.08 7.62) (end 5.08 -7.62) (stroke (width 0.254) (type default)) (fill (type background)))) '
            f'(symbol "BatteryHolder_2Cell_1_1" {pins}))')


def write_footprints() -> None:
    for name, body in ((HOLDER, holder_footprint()), (SWD, swd_footprint())):
        with open(os.path.join(HERE, "lib", "rokenbox.pretty", name + ".kicad_mod"), "w") as f:
            f.write(body)
