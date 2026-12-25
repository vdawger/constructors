"""u-blox NORA-B226 (nRF54L05) symbol + footprint, from NORA-B2 data sheet UBXDOC-1023859458-38975 R04 (Fig. 3, Fig. 5, Table 6)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
COLS = {n: 4.4 - 1.1 * (n - 1) for n in range(1, 10)}
ROWS = {r: -5.5 + 1.1 * i for i, r in enumerate("ABCDEFGHJK")}
ROWS.update(L=5.9, M=7.4)
PRESENT = {
    "A": [1, 2, 3, 4, 5, 6, 7, 8, 9], "B": [1, 2, 3, 4, 5, 6, 7, 8, 9], "C": [1, 2, 4, 5, 6, 8, 9],
    "D": [1, 2, 3, 7, 8, 9], "E": [1, 2, 3, 4, 5, 7, 8, 9], "F": [1, 2, 3, 4, 5, 7, 8, 9],
    "G": [1, 2, 3, 4, 5, 7, 8, 9], "H": [1, 2, 3, 7, 8, 9], "J": [1, 2, 3, 4, 5, 7, 8, 9],
    "K": [1, 2, 3, 5, 7, 8, 9], "L": [1, 9], "M": [1, 2, 8, 9]}
def pad_xy(name):
    """top-view coordinates (y up, antenna end +y)."""
    r, c = name[0], int(name[1:])
    y = ROWS[r]
    if r in "EFGJ" and c in (4, 5):
        x = 0.55 if c == 4 else -0.55
    elif r == "K" and c == 5:
        x = 0.0
    else:
        x = COLS[c]
    return x, y
PADS = [f"{r}{c}" for r in PRESENT for c in PRESENT[r]]
assert len(PADS) == 82, len(PADS)
GND = "A1 A9 B2 B8 E4 E5 F4 F5 K2 K3 K5 K7 K8 L1 L9 M1 M2 M8 M9".split()
VCC = "A7 A8 B7".split()
SIG = {  # pad -> signal name
    "H2": "SWDIO", "J2": "SWDCLK", "J3": "RESET_N",
    "A5": "P0.00", "A6": "P0.01", "C8": "P0.02",  # G7 = same pin (internally connected per Table 6) -> left unconnected
    "J9": "P0.03", "H8": "P0.04",
    "B6": "P1.00/XL1", "C6": "P1.01/XL2", "C5": "P1.02/NFC1", "B5": "P1.03/NFC2",
    "G8": "P1.04/AIN0", "G9": "P1.05/AIN1", "F8": "P1.06/AIN2", "F9": "P1.07/AIN3", "E9": "P1.08", "D8": "P1.09", "H9": "P1.10",
    "A3": "P1.11/AIN4", "B4": "P1.12/AIN5", "J8": "P1.13/AIN6",  # G5 = same pin as J8 -> left unconnected
    "E8": "P1.14/AIN7",
    "F2": "P2.00", "F1": "P2.01", "D2": "P2.02", "D1": "P2.03", "E2": "P2.04", "E1": "P2.05",
    "B1": "P2.06", "C4": "P2.07/SWO", "C2": "P2.08/TXD", "C1": "P2.09", "B3": "P2.10"}
NC = [p for p in PADS if p not in GND + VCC + list(SIG)]
def footprint_text():
    L = ['(footprint "NORA-B226"', '\t(version 20240108)', '\t(generator "rokenbox_gen")', '\t(layer "F.Cu")',
         '\t(descr "u-blox NORA-B226 nRF54L05 module, PCB antenna, 10.4x14.3mm 82-pad LGA, per NORA-B2 data sheet R04 Fig.5. Keep copper out of the area above row K (antenna end) on all layers.")',
         '\t(tags "nRF54L05 BLE module u-blox NORA-B2")',
         '\t(property "Reference" "REF**" (at 0 -9.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
         '\t(property "Value" "NORA-B226-00B" (at 0 7.4 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
         '\t(attr smd)',
         '\t(fp_rect (start -5.2 -8.05) (end 5.2 6.25) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))',
         '\t(fp_line (start -5.32 -6.6) (end -5.32 6.37) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
         '\t(fp_line (start -5.32 6.37) (end 5.32 6.37) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
         '\t(fp_line (start 5.32 6.37) (end 5.32 -6.6) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',  # silk open at the antenna end (module sits on the board edge)
         '\t(fp_rect (start -5.45 -8.3) (end 5.45 6.5) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
         '\t(fp_line (start -5.2 -4.7) (end 5.2 -4.7) (stroke (width 0.1) (type dash)) (layer "F.Fab"))',
         '\t(fp_text user "ANTENNA KEEP-OUT" (at 0 -6.6 0) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))',
         '\t(fp_circle (center 5.9 5.5) (end 6.15 5.5) (stroke (width 0.2) (type solid)) (fill solid) (layer "F.SilkS"))']
    for p in PADS:
        x, y = pad_xy(p)
        L.append(f'\t(pad "{p}" smd rect (at {x:.2f} {-y:.2f}) (size 0.6 0.6) (layers "F.Cu" "F.Paste" "F.Mask"))')
    L.append('\t(model "${KIPRJMOD}/../components/step/NORA-B226-00B.step" (offset (xyz -5.2 -6.25 0.51)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    L.append(")")
    return "\n".join(L) + "\n"
def _pin(num, name, etype, x, y, ang, hide=False):
    h = " (hide yes)" if hide else ""
    return (f'(pin {etype} line (at {x} {y} {ang}) (length 2.54){h} (name "{name}" (effects (font (size 1.27 1.27)))) '
            f'(number "{num}" (effects (font (size 1.27 1.27)))))')
def symbol_sexpr(libname="rokenbox"):
    """Returns symbol body text (named 'NORA-B226')."""
    left = ["P0.00", "P0.01", "P0.02", "P0.03", "P0.04", None, "P1.00/XL1", "P1.01/XL2", "P1.02/NFC1", "P1.03/NFC2",
            "P1.04/AIN0", "P1.05/AIN1", "P1.06/AIN2", "P1.07/AIN3", "P1.08", "P1.09", "P1.10", "P1.11/AIN4", "P1.12/AIN5", "P1.13/AIN6", "P1.14/AIN7"]
    right = ["P2.00", "P2.01", "P2.02", "P2.03", "P2.04", "P2.05", "P2.06", "P2.07/SWO", "P2.08/TXD", "P2.09", "P2.10",
             None, "SWDIO", "SWDCLK", "RESET_N"]
    bysig = {}
    for pad, s in SIG.items():
        bysig.setdefault(s, []).append(pad)
    pins = []
    top = 25.4
    for i, s in enumerate(left):
        if s is None: continue
        y = round(top - 2.54 * i, 2)
        for k, pad in enumerate(sorted(bysig[s])):
            pins.append(_pin(pad, s, "bidirectional", -20.32, y, 0, hide=k > 0))
    for i, s in enumerate(right):
        if s is None: continue
        y = round(top - 2.54 * i, 2)
        et = {"SWDCLK": "input", "RESET_N": "passive"}.get(s, "bidirectional")
        for k, pad in enumerate(sorted(bysig[s])):
            pins.append(_pin(pad, s, et, 20.32, y, 180, hide=k > 0))
    for k, pad in enumerate(VCC):
        pins.append(_pin(pad, "VCC", "power_in" if k == 0 else "passive", 0, 30.48, 270, hide=k > 0))
    for k, pad in enumerate(GND):
        pins.append(_pin(pad, "GND", "power_in" if k == 0 else "passive", 0, -30.48, 90, hide=k > 0))
    props = [("Reference", "U", 0, 31.75, False), ("Value", "NORA-B226-00B", 0, -33.02, False),
             ("Footprint", f"{libname}:NORA-B226", 0, -35.56, True),
             ("Datasheet", "https://www.u-blox.com/en/docs/UBXDOC-1023859458-38975", 0, -38.1, True),
             ("Description", "u-blox NORA-B226 Bluetooth LE module, nRF54L05, PCB antenna, FCC ID XPYNORAB2", 0, -40.64, True),
             ("LCSC", "", 0, 0, True), ("MPN", "NORA-B226-00B", 0, 0, True)]
    ptxt = " ".join(f'(property "{n}" "{v}" (at {x} {y} 0) (effects (font (size 1.27 1.27)){" (hide yes)" if h else ""}))'
                    for n, v, x, y, h in props)
    body = (f'(symbol "NORA-B226" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes) {ptxt} '
            f'(symbol "NORA-B226_0_1" (rectangle (start -17.78 27.94) (end 17.78 -27.94) (stroke (width 0.254) (type default)) (fill (type background)))) '
            f'(symbol "NORA-B226_1_1" {" ".join(pins)}))')
    return body
def write_libs():
    with open(os.path.join(HERE, "lib", "rokenbox.pretty", "NORA-B226.kicad_mod"), "w") as f:
        f.write(footprint_text())
    with open(os.path.join(HERE, "lib", "rokenbox.kicad_sym"), "w") as f:
        import raytac_lib
        raytac_lib.write_footprint()
        import switch_lib
        f.write('(kicad_symbol_lib (version 20241209) (generator "rokenbox_gen") (generator_version "9.0")\n' + symbol_sexpr() + "\n" + raytac_lib.symbol_sexpr() + "\n" + switch_lib.spdt_shield_sexpr() + "\n)\n")
if __name__ == "__main__":
    write_libs(); print(len(PADS), "pads;", len(NC), "NC:", " ".join(NC))
