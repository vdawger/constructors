"""SPDT slide switch with a shield pin, for footprints whose mounting tabs are pads named SH (Shouhan MSK12C02)."""
def spdt_shield_sexpr():
    f = "(effects (font (size 1.27 1.27)))"
    def pin(num, name, x, y, ang):
        return f'(pin passive line (at {x} {y} {ang}) (length 2.54) (name "{name}" {f}) (number "{num}" {f}))'
    props = (f'(property "Reference" "SW" (at 0 5.08 0) {f}) (property "Value" "SW_SPDT_Shield" (at 0 -8.89 0) {f}) '
             f'(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) '
             f'(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) '
             f'(property "Description" "Switch, single pole double throw, shield (mounting tabs) pin" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))')
    art = ('(circle (center -2.032 0) (radius 0.4572) (stroke (width 0) (type default)) (fill (type none))) '
           '(polyline (pts (xy -1.651 0.254) (xy 1.651 2.286)) (stroke (width 0) (type default)) (fill (type none))) '
           '(circle (center 2.032 2.54) (radius 0.4572) (stroke (width 0) (type default)) (fill (type none))) '
           '(circle (center 2.032 -2.54) (radius 0.4572) (stroke (width 0) (type default)) (fill (type none))) '
           '(rectangle (start -3.175 3.81) (end 3.175 -3.81) (stroke (width 0) (type default)) (fill (type background)))')
    pins = " ".join([pin("1", "A", 5.08, 2.54, 180), pin("2", "B", -5.08, 0, 0), pin("3", "C", 5.08, -2.54, 180), pin("SH", "SH", 0, -6.35, 90)])
    return (f'(symbol "SW_SPDT_Shield" (pin_names (offset 0) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes) {props} '
            f'(symbol "SW_SPDT_Shield_0_1" {art}) (symbol "SW_SPDT_Shield_1_1" {pins}))')
