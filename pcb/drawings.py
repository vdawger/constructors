from typing import List
from kigen import Drawing, Part
def driver(d: Drawing, ref: str, x: float, y: float, vcp: str, vint: str, vm: List[str]) -> None:
    d.put(ref, x, y, ref_at=(2.5, 12, "left"), val_at=(2.5, 14, "left"))
    d.put(vcp, x - 27, y - 11, 180)
    d.wire(f"{ref}.11", f"{vcp}.1")
    d.label(d.parts[ref].pinmap["11"] or "", x - 22, y - 6)
    d.put(vint, x - 12, y - 18)
    d.wire(f"{ref}.14", (x + 4, y - 21), f"{vint}.1")
    d.label(d.parts[ref].pinmap["14"] or "", x - 9, y - 21)
    d.flag(x - 1, y - 21)
    right = x + 18 + 12 * (len(vm) - 1)
    d.wire(f"{ref}.12", (x + 6, y - 16), (right, y - 16))
    for i, c in enumerate(vm):
        d.put(c, x + 18 + 12 * i, y - 11)
        d.wire((x + 18 + 12 * i, y - 16), f"{c}.1")
    d.supply("VBAT", x + 12, y - 16)
def current_sense(d: Drawing, x: float, y: float, shunt: str, res: str, cap: str, net: str) -> None:
    d.put(shunt, x, y + 5)
    d.put(res, x - 7, y, 270, ref_at=(0, -2.2, "center"), val_at=(0, 2.2, "center"))
    d.put(cap, x - 14, y + 5)
    d.wire(f"{res}.1", (x, y), f"{shunt}.1")
    d.wire(f"{res}.2", (x - 14, y), f"{cap}.1")
    d.wire((x - 14, y), (x - 16, y))
    d.label(net, x - 16, y, "l")
def motor(d: Drawing, x: float, y_a: float, y_b: float, cap: str, pogo_a: str, pogo_b: str, ref: str) -> None:
    mid = (y_a + y_b) / 2
    d.put(cap, x, round(mid))
    d.wire((x, y_a), f"{cap}.1")
    d.wire((x, y_b), f"{cap}.2")
    d.put(pogo_a, x + 5, y_a - 4, 90, ref_at=(1.8, 0, "left"), show_value=False)
    d.wire(f"{pogo_a}.1", (x + 5, y_a))
    d.put(pogo_b, x + 5, y_b + 4, 270, ref_at=(1.8, 0, "left"), show_value=False)
    d.wire(f"{pogo_b}.1", (x + 5, y_b))
    d.put(ref, x + 12, round(mid) - 1)
    d.wire((x + 12, y_a), f"{ref}.1")
    d.wire((x + 12, y_b), f"{ref}.2")
def led_row(d: Drawing, x: float, y: float, res: str, led: str) -> None:
    d.put(res, x, y, 90, ref_at=(0, -2.0, "center"), val_at=(0, 2.0, "center"))
    d.put(led, x + 15, y, 180, ref_at=(0, -2.9, "center"), val_at=(0, 2.2, "center"))
    d.wire(f"{res}.2", f"{led}.2")
    d.label(d.parts[res].pinmap["2"], x + 3, y)
def vehicle(parts: List[Part]) -> Drawing:
    d = Drawing("A3", parts)
    d.frame("Power: 3xAAA, soft switch, reverse-polarity block, isolated radio rail", 11, 11, 232, 55)
    for i, y in enumerate((42, 38, 34, 30, 26, 22)):
        d.put(f"BT{i + 1}", 24, y, mirror=True, ref_at=(-7.5, 0, "right"), val_at=(-2, 0, "right"))
    d.wire("BT2.1", (31, 38), (31, 34), "BT3.1")
    d.wire("BT4.1", (31, 30), (31, 26), "BT5.1")
    d.label("CELL1P", 31, 36)
    d.label("CELL2P", 31, 28)
    d.put("Q1", 44, 24, 90, ref_at=(-2, -7, "center"), val_at=(-2, -5.4, "center"))
    d.put("Q2", 62, 24, 90, mirror=True, ref_at=(2, -7, "center"), val_at=(2, -5.4, "center"))
    d.wire("BT6.1", "Q1.3")
    d.label("BAT_IN", 30, 22)
    d.wire("Q1.2", "Q2.2")
    d.label("PSRC", 51, 22)
    d.put("R1", 53, 27)
    d.wire((53, 22), "R1.1")
    d.wire("Q1.1", (44, 32), (62, 32), "Q2.1")
    d.put("SW1", 61, 42, ref_at=(0, -6.6, "center"), val_at=(0, -4.8, "center"))
    d.wire("R1.2", (53, 32))
    d.wire((53, 32), (53, 42), "SW1.2")
    d.label("PGATE", 44, 32)
    d.put("D1", 148, 22, 180)
    d.wire("Q2.3", "D1.2")
    d.supply("VBAT", 70, 22)
    d.flag(82, 22)
    for c, x in (("C1", 76), ("C2", 88), ("C3", 100), ("C4", 112)):
        d.put(c, x, 27)
        d.wire((x, 22), f"{c}.1")
    d.put("R7", 126, 27)
    d.put("R8", 126, 37)
    d.put("C21", 137, 37)
    d.wire((126, 22), "R7.1")
    d.wire("R7.2", "R8.1")
    d.wire((126, 32), (137, 32), "C21.1")
    d.wire((137, 32), (140, 32))
    d.label("VBAT_SENSE", 140, 32)
    d.put("U1", 192, 24, ref_at=(0, -7.6, "center"), val_at=(0, -6, "center"))
    d.wire("D1.1", "U1.1")
    d.wire("U1.3", (183, 24), (183, 22))
    d.label("VIN_LDO", 153, 22)
    for c, x in (("C5", 163), ("C6", 175)):
        d.put(c, x, 27)
        d.wire((x, 22), f"{c}.1")
    d.flag(169, 22)
    d.wire("U1.5", (222, 22))
    d.supply("+3V0", 222, 22)
    for c, x in (("C7", 205), ("C8", 216)):
        d.put(c, x, 27)
        d.wire((x, 22), f"{c}.1")
    d.flag(210, 40)
    d.supply("GND", 210, 40)
    d.frame("Rear-edge lights and channel button", 236, 11, 319, 55)
    for y, r, led in ((20, "R9", "D2"), (28, "R10", "D3"), (36, "R11", "D4"), (44, "R12", "D5")):
        led_row(d, 262, y, r, led)
    d.put("SW2", 268, 51, ref_at=(-1.5, -3, "right"), val_at=(1.5, -3, "left"))
    d.frame("Radio: u-blox NORA-B206 (nRF54L15)", 11, 59, 112, 125)
    d.put("U4", 50, 93, ref_at=(-14, -24, "left"), val_at=(3, -24, "left"))
    d.put("C9", 88, 71)
    d.put("C10", 100, 71)
    d.put("TP1", 82, 89, 0, ref_at=(1.5, -2.2, "left"), show_value=False)
    d.wire("U4.C2", "TP1.1")
    d.label("UART_TX", 68, 89)
    d.put("J1", 98, 101, mirror=True, ref_at=(4, -9, "left"), val_at=(4, -7, "left"))
    d.frame("Drive motors: rear pair on every board, front pair for 4WD", 116, 59, 319, 147)
    driver(d, "U2", 182, 92, "C11", "C12", ["C13", "C25"])
    d.wire("U2.3", (144, 88))
    d.label("ISEN1A", 154, 88, "l")
    current_sense(d, 144, 88, "R2", "R13", "C22", "DRV_L_ISENSE")
    d.wire("U2.6", (152, 90), (152, 108), (144, 108))
    d.label("ISEN1B", 157, 90)
    current_sense(d, 144, 108, "R3", "R14", "C27", "DRV_R_ISENSE")
    d.put("R6", 222, 85)
    d.wire("U2.8", (222, 90), "R6.2")
    d.label("MOT_FAULT", 200, 90)
    d.wire("U2.2", (228, 94), (228, 75), (288, 75))
    d.wire("U2.4", (288, 96))
    d.label("MOT_L_A", 229, 75)
    d.label("MOT_L_B", 229, 96)
    motor(d, 239, 75, 96, "C18", "PG1", "PG2", "M1")
    motor(d, 276, 75, 96, "C23", "PG7", "PG8", "M4")
    d.wire("U2.7", (226, 98), (226, 113), (288, 113))
    d.wire("U2.5", (224, 100), (224, 134), (288, 134))
    d.label("MOT_R_A", 229, 113)
    d.label("MOT_R_B", 229, 134)
    motor(d, 239, 113, 134, "C19", "PG3", "PG4", "M2")
    motor(d, 276, 113, 134, "C24", "PG9", "PG10", "M5")
    d.frame("Add-on (PTO) motor", 11, 151, 168, 206)
    driver(d, "U3", 74, 184, "C14", "C15", ["C16", "C26"])
    d.wire("U3.3", (40, 180))
    d.wire("U3.6", (60, 182), (60, 180))
    d.label("ISEN2A", 48, 180)
    current_sense(d, 40, 180, "R4", "R5", "C17", "AUX_ISENSE")
    d.wire("U3.9", (62, 190), (62, 192), "U3.10")
    d.wire((62, 192), (62, 194))
    d.supply("GND", 62, 194)
    d.wire("U3.2", (116, 186), (116, 175), (143, 175))
    d.wire("U3.4", (116, 188), (116, 196), (143, 196))
    d.label("MOT_AUX_A", 117, 175)
    d.label("MOT_AUX_B", 117, 196)
    motor(d, 131, 175, 196, "C20", "PG5", "PG6", "M3")
    d.note([
        "Battery: Q1 and Q2 are back to back, so a reversed pack is blocked both ways. SW1 pulls PGATE low to turn the car on.",
        "Radio rail: D1 with C5 and C6 keeps the radio alive while a motor start pulls VBAT down. U1 holds 3.0 V until VBAT is about 3.3 V, then follows it.",
        "Battery voltage: VBAT x 0.248 into AIN1.",
        "Current limit: the DRV8833 chops at 160-240 mV on its sense pin, about 0.43 A per side with 0R47.",
        "4WD build: fit M4, M5 and PG7-PG10, C23 and C24, and change R2 and R3 to 0R22 rated 0.5 W because two motors then share each side.",
        "Current sense: each 10k and 100n averages over the PWM cycle, so the reading is the motor current times the duty cycle.",
        "Firmware must brake (slow decay) in the PWM off-time and divide by duty. The cut-off rules are in firmware/README.md.",
        "U3 bridge B is unused: inputs grounded, outputs open, sense pin tied to bridge A.",
        "Motors have no wires. Each bare lug rests on a pogo contact (PG1-PG10), and its capacitor keeps brush noise off the radio.",
        "Motor clips snap through routed slots in the board. Keep copper 0.5 mm away from them.",
        "Antenna: U4 centred on a long board edge, no copper under the antenna, nothing tall within 10 mm.",
    ], 176, 156)
    return d
def remote(parts: List[Part]) -> Drawing:
    d = Drawing("A4", parts)
    d.frame("Power: 2xAAA straight to the module", 11, 11, 112, 49)
    d.put("BT1", 21, 32, ref_at=(0, -7.6, "center"), val_at=(0, 7.6, "center"))
    d.put("SW1", 36, 23, ref_at=(0, -5.8, "center"), val_at=(0, -4.2, "center"))
    d.wire("BT1.1", (27, 23), "SW1.2")
    d.label("BAT_IN", 27, 23)
    d.wire("BT1.2", (29, 30), (29, 34), "BT1.3")
    d.label("CELL_MID", 29, 34)
    d.put("Q1", 58, 23, 90, ref_at=(-2, -7, "center"), val_at=(-2, -5.4, "center"))
    d.wire("SW1.1", "Q1.3")
    d.label("BAT_SW", 44, 21)
    d.wire("Q1.2", (100, 21))
    d.supply("VDD", 100, 21)
    for c, x in (("C1", 76), ("C2", 88)):
        d.put(c, x, 28)
        d.wire((x, 21), f"{c}.1")
    d.flag(70, 21)
    d.flag(100, 36)
    d.supply("GND", 100, 36)
    d.frame("Buttons: internal pull-ups, active low", 116, 11, 222, 49)
    for i, ref in enumerate(("SW2", "SW3", "SW4", "SW5", "SW6", "SW7", "SW8", "SW9")):
        d.put(ref, 142 + 54 * (i // 4), 20 + 8 * (i % 4), ref_at=(-1.5, -3, "right"), val_at=(1.5, -3, "left"))
    d.frame("Radio: u-blox NORA-B206 (nRF54L15)", 11, 53, 136, 120)
    d.put("U4", 48, 88, ref_at=(-14, -24, "left"), val_at=(3, -24, "left"))
    d.put("TP1", 82, 84, ref_at=(1.5, -2.2, "left"), show_value=False)
    d.wire("U4.C2", "TP1.1")
    d.label("UART_TX", 67, 84)
    d.put("J6", 112, 89, mirror=True, ref_at=(4, -9, "left"), val_at=(4, -7, "left"))
    d.frame("Lights", 140, 53, 222, 92)
    for i in range(4):
        led_row(d, 166, 62 + 8 * i, f"R{i + 1}", f"D{i + 1}")
    d.frame("Mounting holes", 140, 96, 222, 110)
    for i in range(4):
        d.put(f"H{i + 1}", 150 + 20 * i, 104, ref_at=(1.8, -0.9, "left"), val_at=(1.8, 0.9, "left"))
    d.note([
        "Power: runs straight off 2xAAA; the module takes 1.7-3.5 V. Q1 blocks a reversed pack.",
        "Battery voltage is read inside the chip (VDD channel), so there is no divider.",
        "The holder keeps the cells separate: the board joins cell 1 - to cell 2 + (CELL_MID).",
        "No 32 kHz crystal: firmware must select the internal RC low-frequency clock.",
        "Label the remote 'Contains FCC ID: XPYNORAB2'.",
        "Firmware must hold the remote's transmit power at -4 dBm or less (see pcb/README.md).",
        "Part positions also shape the shell (cad/solidcraft/gen/remote.py).",
    ], 13, 128)
    return d
