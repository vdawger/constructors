"""Raytac AN54LQ-P05 (nRF54L05, PCB antenna) symbol + footprint.
Source: Raytac "AN54LQ-P15/P10/P05" data sheet Ver. 1.3 (2026-11-20), sec. 2.1 pin indication, 2.2 recommended solder pad
(41 pads 0.5 x 0.4 mm, 0.7 mm pitch, module 9.5 x 13.7 mm), 2.3 "no ground pad" area (top 3.3 mm, as wide as possible), sec. 8 reference circuit.
Data-sheet coordinates are top view from the module's bottom-left corner; footprint origin = module centre (4.75, 6.85)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
CX, CY = 4.75, 6.85
PINS = {1: "GND", 2: "P1.09", 3: "P1.10", 4: "P1.11/AIN4", 5: "P1.12/AIN5", 6: "P1.13/AIN6", 7: "P1.14/AIN7", 8: "DECD", 9: "DCC",
        10: "GND", 11: "VDD_NRF", 12: "P1.00/XL1", 13: "P1.01/XL2", 14: "GND", 15: "P1.02/NFC1", 16: "P1.03/NFC2", 17: "P1.04",
        18: "P1.05", 19: "P1.06", 20: "P1.07", 21: "P1.08", 22: "P2.00", 23: "P2.01", 24: "P2.02", 25: "P2.03", 26: "GND",
        27: "P2.04", 28: "P2.05", 29: "P2.06", 30: "P2.07", 31: "P2.08", 32: "P2.09", 33: "P2.10", 34: "P0.00", 35: "P0.01",
        36: "SWDIO", 37: "SWDCLK", 38: "P0.03", 39: "RESET", 40: "P0.04", 41: "P0.02"}
def pad_geom(n):
    """(x, y) in data-sheet frame + (w, h)."""
    if 1 <= n <= 13:
        return 0.5, 9.95 - 0.7 * (n - 1), 0.5, 0.4
    if 14 <= n <= 26:
        return 0.55 + 0.7 * (n - 14), 0.5, 0.4, 0.5
    if 27 <= n <= 39:
        return 9.0, 1.55 + 0.7 * (n - 27), 0.5, 0.4
    return 8.1, {40: 9.65, 41: 8.85}[n], 0.5, 0.4
def kicad_xy(n):
    x, y, w, h = pad_geom(n)
    return round(x - CX, 3), round(CY - y, 3), w, h
ANT_Y_TOP = 13.7 - 3.3   # data-sheet y above which no copper (antenna area)
def footprint_text():
    L = ['(footprint "AN54LQ-P05"', '\t(version 20240108)', '\t(generator "rokenbox_gen")', '\t(layer "F.Cu")',
         '\t(descr "Raytac AN54LQ-P05 nRF54L05 module, PCB antenna, 9.5x13.7mm, 41 pads 0.5x0.4 @0.7mm, data sheet V1.3 sec 2.2. No copper in the top 3.3 mm (antenna) on any layer, as wide as possible.")',
         '\t(tags "nRF54L05 BLE module Raytac AN54LQ")',
         '\t(property "Reference" "REF**" (at 0 -8.0 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
         '\t(property "Value" "AN54LQ-P05" (at 0 8.0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
         '\t(attr smd)',
         '\t(fp_rect (start -4.75 -6.85) (end 4.75 6.85) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))',
         '\t(fp_line (start -4.87 -5.4) (end -4.87 6.97) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
         '\t(fp_line (start -4.87 6.97) (end 4.87 6.97) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
         '\t(fp_line (start 4.87 6.97) (end 4.87 -5.4) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',  # silk open at the antenna end (module sits on the board edge)
         '\t(fp_rect (start -5.0 -7.1) (end 5.0 7.1) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
         f'\t(fp_line (start -4.75 {CY - ANT_Y_TOP:.2f}) (end 4.75 {CY - ANT_Y_TOP:.2f}) (stroke (width 0.1) (type dash)) (layer "F.Fab"))',
         '\t(fp_text user "ANTENNA - NO COPPER" (at 0 -5.2 0) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))',
         '\t(fp_circle (center -5.4 -3.1) (end -5.15 -3.1) (stroke (width 0.2) (type solid)) (fill solid) (layer "F.SilkS"))']
    for n in PINS:
        x, y, w, h = kicad_xy(n)
        L.append(f'\t(pad "{n}" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask"))')
    L.append('\t(model "${KIPRJMOD}/../components/step/AN54LQ-P05_Raytac-AN54LQ-P15-model.step" (offset (xyz 0 0 0.61)) (scale (xyz 1 1 1)) (rotate (xyz -90 0 0)))')
    L.append(")")
    return "\n".join(L) + "\n"
def _pin(num, name, etype, x, y, ang, hide=False):
    h = " (hide yes)" if hide else ""
    return (f'(pin {etype} line (at {x} {y} {ang}) (length 2.54){h} (name "{name}" (effects (font (size 1.27 1.27)))) '
            f'(number "{num}" (effects (font (size 1.27 1.27)))))')
def symbol_sexpr():
    left = [12, 13, 15, 16, 17, 18, 19, 20, 21, 2, 3, 4, 5, 6, 7, None, 34, 35, 41, 38, 40]
    right = [22, 23, 24, 25, 27, 28, 29, 30, 31, 32, 33, None, 36, 37, 39, None, 8, 9]
    pins = []
    for i, n in enumerate(left):
        if n: pins.append(_pin(n, PINS[n], "bidirectional", -20.32, round(25.4 - 2.54 * i, 2), 0))
    for i, n in enumerate(right):
        if n:
            et = {36: "bidirectional", 37: "input", 39: "passive", 8: "passive", 9: "passive"}.get(n, "bidirectional")
            pins.append(_pin(n, PINS[n], et, 20.32, round(25.4 - 2.54 * i, 2), 180))
    pins.append(_pin(11, "VDD_NRF", "power_in", 0, 30.48, 270))
    for k, n in enumerate((1, 10, 14, 26)):
        pins.append(_pin(n, "GND", "power_in" if k == 0 else "passive", 0, -30.48, 90, hide=k > 0))
    props = [("Reference", "U", 0, 31.75, False), ("Value", "AN54LQ-P05", 0, -33.02, False), ("Footprint", "rokenbox:AN54LQ-P05", 0, -35.56, True),
             ("Datasheet", "https://www.raytac.com/download/index.php?index_id=74", 0, -38.1, True),
             ("Description", "Raytac AN54LQ-P05 BLE module, nRF54L05, PCB antenna, FCC ID SH6AN54LQ", 0, -40.64, True),
             ("LCSC", "", 0, 0, True), ("MPN", "AN54LQ-P05", 0, 0, True)]
    ptxt = " ".join(f'(property "{n}" "{v}" (at {x} {y} 0) (effects (font (size 1.27 1.27)){" (hide yes)" if h else ""}))' for n, v, x, y, h in props)
    return (f'(symbol "AN54LQ-P05" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes) {ptxt} '
            f'(symbol "AN54LQ-P05_0_1" (rectangle (start -17.78 27.94) (end 17.78 -27.94) (stroke (width 0.254) (type default)) (fill (type background)))) '
            f'(symbol "AN54LQ-P05_1_1" {" ".join(pins)}))')
def write_footprint():
    with open(os.path.join(HERE, "lib", "rokenbox.pretty", "AN54LQ-P05.kicad_mod"), "w") as f:
        f.write(footprint_text())
if __name__ == "__main__":
    write_footprint(); print(len(PINS), "pads", kicad_xy(1), kicad_xy(14), kicad_xy(39), kicad_xy(40))
