"""Generate vehicle + remote KiCad projects (schematic, placed PCB, BOM). Run with system python3 (needs pcbnew)."""
import os, sys, csv, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kigen import Part, write_schematic, write_project, U
import nora_lib
HERE = os.path.dirname(os.path.abspath(__file__))
FPDIR = "/usr/share/kicad/footprints"
# ---------------------------------------------------------------- parts catalogue
# lcsc_ok: True = LCSC number checked on the web during this session; False = from memory / needs checking
FP = dict(R0603="Resistor_SMD:R_0603_1608Metric", R1206="Resistor_SMD:R_1206_3216Metric", C0603="Capacitor_SMD:C_0603_1608Metric",
          C0805="Capacitor_SMD:C_0805_2012Metric", LED="LED_SMD:LED_0603_1608Metric", SOT23="Package_TO_SOT_SMD:SOT-23",
          SOT89="Package_TO_SOT_SMD:SOT-89-3", HTSSOP="Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm",
          PH2="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical", PH6="Connector_JST:JST_PH_B6B-PH-K_1x06_P2.00mm_Vertical",
          TACT="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", PTS645="Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92", PCM12="Button_Switch_SMD:SW_SPDT_PCM12",
          SLIDE_V="Button_Switch_THT:SW_Slide_SPDT_Straight_CK_OS102011MS2Q",
          TC2030="Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", TP="TestPoint:TestPoint_Pad_D1.0mm",
          NORA="rokenbox:NORA-B226", RAYTAC="rokenbox:AN54LQ-P05", L0603="Inductor_SMD:L_0603_1608Metric",
          BT2462="Battery:BatteryHolder_Keystone_2462_2xAA")
CAT = {  # value -> (lcsc, mpn, lcsc_checked)
    "1k": ("C21190", "0603WAF1001T5E", True), "10k": ("C25804", "0603WAF1002T5E", True), "100k": ("C25803", "0603WAF1003T5E", True),
    "1M": ("C22935", "0603WAF1004T5E", True), "330k": ("C23137", "0603WAF3303T5E", False), "0R33": ("C22393", "RL1206FR-070R33L (0.33R 1% 0.25W)", True),
    "100n": ("C14663", "CC0603KRX7R9BB104", True), "1u": ("C15849", "CL10A105KB8NNNC", True), "10n": ("C57112", "CC0603KRX7R9BB103", False),
    "2u2": ("C23630", "CL10A225KO8NNNC", False), "10u": ("C15850", "CL21A106KAYNNNE", True), "22u": ("C45783", "CL21A226MAQNNNE", True),
    "AO3401A": ("C15127", "AO3401A", True), "HT7533-1": ("C14289", "HT7533-1 (SOT-89)", True), "DRV8833PWPR": ("C50506", "DRV8833PWPR", True),
    "NORA-B226-00B": ("", "u-blox NORA-B226-00B (DigiKey/Mouser; consign to JLC)", False),
    "AN54LQ-P05": ("", "Raytac AN54LQ-P05 (DigiKey Marketplace 3271-AN54LQ-P05-ND / Unikeyic / Tindie; consign to JLC)", False),
    "4u7H": ("", "4.7uH 0603 >=300mA, e.g. Murata LQM18PN4R7MFRL or Sunlord MPH160808S4R7MT - pick a JLC stock part", False),
    "LED_R": ("C2286", "KT-0603R", True), "LED_G": ("C72043", "19-217/GHC-YR1S2/3T", False), "LED_Y": ("C72038", "19-213/Y2C-CQ2R2L/3T", False),
    "TS-1187A": ("C318884", "TS-1187A-B-A-B", True), "PTS645": ("", "C&K PTS645 6x6 SMD tactile, tall round actuator (PTS645SL70SMTR92 class: pick the height)", False), "MSK12C02": ("C431540", "MSK12C02", True),
    "SLIDE_V": ("", "C&K OS102011MS2QN1 (or SS-12D00G3 if pinout/pitch match - verify)", False),
    "PH2": ("C131337", "B2B-PH-K-S(LF)(SN)", True), "PH6": ("C131342", "B6B-PH-K-S(LF)(SN)", True), "TC2030": ("", "Tag-Connect TC2030-IDC-NL footprint (no part)", True),
    "TP": ("", "test pad (no part)", True), "BT2462": ("", "Keystone 2462 (2xAA holder, PC pins)", False)}
def mk(ref, kind, value, pins, pos=None, rot=0, side="F", fp_rot=None, sch_rot=None, cat=None, dnp=False):
    lib = {"R": "Device:R", "C": "Device:C", "LED": "Device:LED", "Q": "Transistor_FET:AO3401A", "LDO": "Regulator_Linear:HT75xx-1-SOT89",
           "DRV": "Driver_Motor:DRV8833PWP", "U": "rokenbox:NORA-B226", "UR": "rokenbox:AN54LQ-P05", "L": "Device:L", "SW": "Switch:SW_Push", "SPDT": "Switch:SW_SPDT",
           "J2": "Connector_Generic:Conn_01x02", "J6": "Connector_Generic:Conn_01x06", "TC": "Connector:Conn_ARM_SWD_TagConnect_TC2030",
           "TP": "Connector:TestPoint", "MH": "Mechanical:MountingHole", "BT": "Device:Battery"}[kind]
    lc, mpn, ok = CAT.get(cat or value, ("", "", False))
    fp = {"R": FP["R1206"] if value == "0R33" else FP["R0603"], "C": FP["C0805"] if value in ("10u", "22u") else FP["C0603"],
          "LED": FP["LED"], "Q": FP["SOT23"], "LDO": FP["SOT89"], "DRV": FP["HTSSOP"], "U": FP["NORA"], "UR": FP["RAYTAC"], "L": FP["L0603"], "SW": FP["PTS645"] if cat == "PTS645" else FP["TACT"],
          "J2": FP["PH2"], "J6": FP["PH6"], "TC": FP["TC2030"], "TP": FP["TP"], "MH": "MountingHole:MountingHole_3.2mm_M3", "BT": FP["BT2462"]}.get(kind)
    if kind == "SPDT":
        fp = FP["SLIDE_V"] if cat == "SLIDE_V" else FP["PCM12"]
    p = Part(ref, lib, value if kind != "LED" else {"LED_R": "red", "LED_G": "green", "LED_Y": "yellow"}[cat], fp, pins, lcsc=lc, mpn=mpn,
             note="" if ok else "VERIFY LCSC/MPN", rot=sch_rot if sch_rot is not None else (90 if kind in ("R", "C") else 0),
             pos=pos, side=side, fp_rot=rot, dnp=dnp)
    p.kind = kind
    p.in_bom = kind not in ("TP", "TC", "MH")
    return p
def R(ref, v, a, b, pos, rot=0, **k): return mk(ref, "R", v, {"1": a, "2": b}, pos, rot, **k)
def C(ref, v, a, b, pos, rot=0, **k): return mk(ref, "C", v, {"1": a, "2": b}, pos, rot, **k)
def LED(ref, col, anode, cathode, pos, rot=0): return mk(ref, "LED", col, {"2": anode, "1": cathode}, pos, rot, cat=col)
def raytac_pins(assign):
    import raytac_lib
    pins = {}
    for n, sig in raytac_lib.PINS.items():
        pins[str(n)] = "GND" if sig == "GND" else assign.get(sig.split("/")[0], assign.get(sig))
    return pins
def module_pins(assign):
    """assign: signal-name -> net. Unlisted signals -> no-connect."""
    pins = {}
    for pad in nora_lib.VCC: pins[pad] = assign["VCC"]
    for pad in nora_lib.GND: pins[pad] = "GND"
    for pad, sig in nora_lib.SIG.items(): pins[pad] = assign.get(sig.split("/")[0], assign.get(sig))
    return pins
# ---------------------------------------------------------------- vehicle
def vehicle():
    P = []
    P.append(mk("J1", "J2", "BATT 4xAA", {"1": "BAT_IN", "2": "GND"}, (-11, 17.6), cat="PH2"))
    P.append(mk("Q1", "Q", "AO3401A", {"1": "PGATE", "2": "PSRC", "3": "BAT_IN"}, (-3.2, 22.5), 0))
    P.append(mk("Q2", "Q", "AO3401A", {"1": "PGATE", "2": "PSRC", "3": "VBAT"}, (1.6, 22.5), 0))
    P.append(R("R1", "100k", "PSRC", "PGATE", (-0.8, 26)))
    P.append(mk("SW1", "SPDT", "POWER", {"2": "PGATE", "1": "GND", "3": None}, (5, 13), 0, cat="SLIDE_V"))
    P.append(C("C1", "22u", "VBAT", "GND", (-18, 6.2)))
    P.append(C("C2", "22u", "VBAT", "GND", (-18, 9.4)))
    P.append(mk("U1", "LDO", "HT7533-1", {"2": "VBAT", "3": "+3V3", "1": "GND"}, (10, 20.5), 0))
    P.append(C("C3", "10u", "VBAT", "GND", (6, 20.5), 90))
    P.append(C("C4", "10u", "+3V3", "GND", (14.4, 16.5), 90))
    P.append(C("C5", "100n", "+3V3", "GND", (17.2, 16.5), 90))
    # module
    P.append(mk("U4", "U", "NORA-B226-00B", module_pins({
        "VCC": "+3V3", "P0.00": "BTN_CH", "P0.01": "MOT_SLEEP", "P0.03": "MOT_FAULT", "P0.04": "FRONT_AUX_IO",
        "P1.04": "DRV_L_IN1", "P1.05": "DRV_L_IN2", "P1.06": "DRV_R_IN1", "P1.07": "DRV_R_IN2",
        "P1.09": "FRONT_IN1", "P1.10": "FRONT_IN2", "P1.14": "REAR_IN1", "P1.08": "REAR_IN2",
        "P1.11": "VBAT_SENSE", "P1.12": "FRONT_ID", "P1.13": "REAR_ID",
        "P2.01": "LED_CH0", "P2.03": "LED_CH1", "P2.05": "LED_CH2", "P2.06": "REAR_AUX_IO",  # outer-ring pads (routability)
        "P2.08": "UART_TX", "SWDIO": "SWDIO", "SWDCLK": "SWDCLK", "RESET_N": "RESET_N"}), (1, -19.95)))
    P.append(C("C6", "10u", "+3V3", "GND", (-7.2, -17), 90))
    P.append(C("C7", "100n", "+3V3", "GND", (-7.2, -20.6), 90))
    # drive driver U2 (left/right N20)
    def drv(ref, x, a1, a2, b1, b2, ao1, ao2, bo1, bo2, n, rs, cvcp, cvint, cvm, sgn):
        out = [mk(ref, "DRV", "DRV8833PWPR", {"1": "MOT_SLEEP", "11": f"VCP{n}", "3": f"ISEN{n}A", "6": f"ISEN{n}B", "16": a1, "15": a2,
                                              "9": b1, "10": b2, "13": "GND", "17": "GND", "14": f"VINT{n}", "12": "VBAT",
                                              "8": "MOT_FAULT", "2": ao1, "4": ao2, "7": bo1, "5": bo2}, (x, 0), 180 if sgn > 0 else 0)]   # outputs/ISEN face the sense resistors + connectors
        out.append(R(rs[0], "0R33", f"ISEN{n}A", "GND", (x + sgn * 7, -2.2), 90))
        out.append(R(rs[1], "0R33", f"ISEN{n}B", "GND", (x + sgn * 7, 2.4), 90))
        out.append(C(cvcp, "10n", f"VCP{n}", "VBAT", (x, -4.6)))
        out.append(C(cvint, "2u2", f"VINT{n}", "GND", (x, 4.6)))
        out.append(C(cvm, "100n", "VBAT", "GND", (x + sgn * 3.4, -4.6)))
        return out
    P += drv("U2", -10, "DRV_L_IN1", "DRV_L_IN2", "DRV_R_IN1", "DRV_R_IN2", "MOT_L_A", "MOT_L_B", "MOT_R_A", "MOT_R_B", 1,
             ("R2", "R3"), "C8", "C9", "C10", -1)
    P += drv("U3", 11, "FRONT_IN1", "FRONT_IN2", "REAR_IN1", "REAR_IN2", "FRONT_MA", "FRONT_MB", "REAR_MA", "REAR_MB", 2,
             ("R4", "R5"), "C11", "C12", "C13", 1)
    P.append(mk("J2", "J2", "MOTOR_L", {"1": "MOT_L_A", "2": "MOT_L_B"}, (-5, -7), 0, side="B", cat="PH2"))
    P.append(mk("J3", "J2", "MOTOR_R", {"1": "MOT_R_A", "2": "MOT_R_B"}, (-5, 7), 0, side="B", cat="PH2"))
    P.append(mk("J4", "J6", "ADDON_FRONT", {"1": "FRONT_MA", "2": "FRONT_MB", "3": "GND", "4": "+3V3", "5": "FRONT_ID", "6": "FRONT_AUX"}, (15, -7), 0, side="B", cat="PH6"))
    P.append(mk("J5", "J6", "ADDON_REAR", {"1": "REAR_MA", "2": "REAR_MB", "3": "GND", "4": "+3V3", "5": "REAR_ID", "6": "REAR_AUX"}, (15, 7), 0, side="B", cat="PH6"))
    P.append(R("R6", "10k", "+3V3", "MOT_FAULT", (-10.8, -17), 90))
    P.append(R("R7", "10k", "+3V3", "FRONT_ID", (-10.8, -20.6), 90))
    P.append(R("R8", "10k", "+3V3", "REAR_ID", (-14.2, -17), 90))
    P.append(R("R9", "1k", "FRONT_AUX_IO", "FRONT_AUX", (-17.6, -17), 90))
    P.append(R("R10", "1k", "REAR_AUX_IO", "REAR_AUX", (10, -20.6), 90))
    P.append(R("R11", "1M", "VBAT", "VBAT_SENSE", (10, -17), 90))
    P.append(R("R12", "330k", "VBAT_SENSE", "GND", (13.4, -17), 90))
    P.append(C("C14", "100n", "VBAT_SENSE", "GND", (16.8, -17), 90))
    # LEDs + button (positions match deck openings)
    P.append(LED("D1", "LED_R", "LED_PWR_A", "GND", (-11, -12)))
    P.append(R("R13", "1k", "+3V3", "LED_PWR_A", (-11, -9.6)))
    for i, (x, col) in enumerate(((-3, "LED_G"), (5, "LED_G"), (13, "LED_G"))):
        P.append(LED(f"D{i+2}", col, f"LED{i}_A", "GND", (x, -12)))
        P.append(R(f"R{14+i}", "1k", f"LED_CH{i}", f"LED{i}_A", (x, -9.6)))
    P.append(mk("SW2", "SW", "CHANNEL", {"1": "BTN_CH", "2": "GND"}, (-11, 12), 0, cat="TS-1187A"))
    P.append(mk("J6", "TC", "SWD TC2030", {"1": "+3V3", "2": "SWDIO", "3": "RESET_N", "4": "SWDCLK", "5": "GND", "6": None}, (0.5, 0), 0, cat="TC2030"))
    P.append(mk("TP1", "TP", "UART_TX", {"1": "UART_TX"}, (13.4, -20.6), 0, cat="TP"))
    flags = ["GND", "VBAT", "VINT1", "VINT2"]
    notes = ["Vehicle v0 - FIRST PASS, NOT REVIEWED, UNROUTED. Q1/Q2 back-to-back P-FETs = reverse-polarity + soft power switch (SW1 grounds PGATE).",
             "DRV8833 current limit: I = 0.2 V / Rsense = ~0.6 A with 0R33 (check DRV8833 VTRIP 160-240 mV). Stall timeout is firmware (nFAULT + current/RPM).",
             "HT7533-1: Vin max 30 V, Iout 100 mA -> budget ~50 mA total for add-on 3V3 pins. ADC pin map (AIN4/5/6) must be checked vs nRF54L05 datasheet.",
             "Add-on connector: 1 MOT_A, 2 MOT_B, 3 GND, 4 3V3, 5 ID (10k pull-up here; add-on puts R to GND), 6 AUX (1k series)."]
    return dict(name="vehicle", title="Rokenbox vehicle controller v0 (nRF54L05 / NORA-B226)", parts=P, flags=flags, notes=notes,
                size=(40, 56), holes=[(-16.5, -24), (-16.5, 24), (16.5, -24), (16.5, 24)], corner=2.0,
                keepout=[(-2.0, -28.0, 4.0, -24.65), (-20.0, -28.0, -4.45, -24.65), (6.45, -28.0, 20.0, -24.65)], paper=("A2", 594, 420))
# ---------------------------------------------------------------- remote
def remote():
    P = []
    P.append(mk("BT1", "BT", "2xAA", {"1": "BAT_IN", "2": "GND"}, (27.165, -1.5), 0, side="B", cat="BT2462"))
    P.append(mk("SW1", "SPDT", "POWER", {"2": "BAT_IN", "1": "BAT_SW", "3": None}, (-22, -18.5), 0, cat="SLIDE_V"))
    P.append(mk("Q1", "Q", "AO3401A", {"1": "GND", "3": "BAT_SW", "2": "VDD"}, (-11.5, -15.5), 0))
    P.append(C("C1", "10u", "VDD", "GND", (-9.8, -11.6), 90))
    P.append(C("C2", "100n", "VDD", "GND", (-7.2, -11.6), 90))
    P.append(mk("L1", "L", "4.7uH", {"1": "DCC", "2": "DECD"}, (-7.2, -15.0), 90, cat="4u7H"))
    # Raytac AN54LQ-P05 at the top edge, antenna (top 3.3 mm) overhanging nothing but a copper-free strip
    P.append(mk("U4", "UR", "AN54LQ-P05", raytac_pins({
        "VDD_NRF": "VDD", "DECD": "DECD", "DCC": "DCC",
        "P1.09": "BTN_UP", "P1.10": "BTN_DN", "P1.11": "BTN_LT", "P1.12": "BTN_RT", "P0.00": "BTN_A", "P0.01": "BTN_B",
        "P1.04": "BTN_CH", "P1.08": "BTN_AUX", "P1.05": "LED_PWR", "P1.06": "LED_CH0", "P2.01": "LED_CH1", "P2.03": "LED_CH2",
        "P2.07": "SWO", "P2.02": "UART_TX", "SWDIO": "SWDIO", "SWDCLK": "SWDCLK", "RESET": "RESET_N"}), (0, -21.1)))
    btn = [("SW2", "BTN_UP", (DPAD[0], DPAD[1] - DPAD_PITCH)), ("SW3", "BTN_DN", (DPAD[0], DPAD[1] + DPAD_PITCH)),
           ("SW4", "BTN_LT", (DPAD[0] - DPAD_PITCH, DPAD[1])), ("SW5", "BTN_RT", (DPAD[0] + DPAD_PITCH, DPAD[1])),
           ("SW6", "BTN_A", (33.5, -8)), ("SW7", "BTN_B", (33.5, 8)), ("SW8", "BTN_CH", (-8, 14)), ("SW9", "BTN_AUX", (8, 14))]
    for ref, net, pos in btn:
        P.append(mk(ref, "SW", net.replace("BTN_", ""), {"1": net, "2": "GND"}, pos, 0, cat="PTS645"))
    leds = [("D1", "LED_R", "LED_PWR", -9), ("D2", "LED_G", "LED_CH0", -3), ("D3", "LED_G", "LED_CH1", 3), ("D4", "LED_G", "LED_CH2", 9)]
    for i, (ref, col, net, x) in enumerate(leds):
        P.append(LED(ref, col, f"{ref}_A", "GND", (x, -6.0)))
        P.append(R(f"R{i+1}", "1k", net, f"{ref}_A", (x, -8.2)))
    P.append(mk("J6", "TC", "SWD TC2030", {"1": "VDD", "2": "SWDIO", "3": "RESET_N", "4": "SWDCLK", "5": "GND", "6": "SWO"}, (18, -15), 0, cat="TC2030"))
    P.append(mk("TP1", "TP", "UART_TX", {"1": "UART_TX"}, (25, -19), 0, cat="TP"))
    notes = ["Remote v0 - FIRST PASS, NOT REVIEWED, UNROUTED. Runs straight off 2xAA (1.7-3.5 V module range); Q1 = reverse-polarity P-FET (gate to GND).",
             "Buttons use nRF internal pull-ups, active low. Battery voltage measured internally (VDD channel), so no divider.",
             "Module: Raytac AN54LQ-P05 (FCC ID SH6AN54LQ, Class II permissive change 2026-08-13: portable use, no separation distance). Label: 'Contains FCC ID: SH6AN54LQ'.",
             "L1 4.7uH DCC-DECD enables the nRF54 DC/DC (module auto-detects; without L1 it stays in LDO mode). DECD 2.2uF is inside the module.",
             "No 32.768 kHz crystal: firmware must select the internal RC LFCLK (CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y); Raytac's NCS default expects an external crystal."]
    return dict(name="remote", title="Rokenbox remote v0 (nRF54L05 / Raytac AN54LQ-P05, 2xAA)", parts=P, flags=["GND", "VDD"], notes=notes,
                size=(100, 56), holes=[(-42, -20), (-42, 20), (42, -20), (42, 20)], corner=8.0,
                keepout=[(-15.0, -28.0, 15.0, -24.7)], paper=("A3", 420, 297), slots=remote_slots(), silk=remote_silk())
# ---------------------------------------------------------------- remote face: the board is the remote's top
DPAD, DPAD_PITCH = (-30.0, 0.0), 9.0
SHELL = dict(inset=1.0, ply=3.0, clr=0.2, tab=10.0, side_tabs=(-21.0, 21.0), end_tabs=(-7.0, 7.0))
def remote_slots():
    W, H, s = 100.0, 56.0, SHELL
    hx, hy, t, c, a = W / 2 - s["inset"], H / 2 - s["inset"], s["ply"], s["clr"] / 2, s["tab"] / 2
    out = [(x - a - c, sy * hy - (t if sy > 0 else 0) - c, x + a + c, sy * hy + (t if sy < 0 else 0) + c) for x in s["side_tabs"] for sy in (1, -1)]
    out += [(sx * hx - (t if sx > 0 else 0) - c, y - a - c, sx * hx + (t if sx < 0 else 0) + c, y + a + c) for y in s["end_tabs"] for sx in (1, -1)]
    return out
def remote_silk():
    dx, dy = DPAD
    tri = lambda cx, cy, ux, uy, s: [(cx + ux * s, cy + uy * s), (cx - ux * s * 0.6 - uy * s * 0.9, cy - uy * s * 0.6 + ux * s * 0.9),
                                     (cx - ux * s * 0.6 + uy * s * 0.9, cy - uy * s * 0.6 - ux * s * 0.9)]
    out = [("ring", dx, dy, 15.0, 0.6)]
    out += [("poly", tri(dx + ux * 3.2, dy + uy * 3.2, ux, uy, 1.6)) for ux, uy in ((0, -1), (0, 1), (-1, 0), (1, 0))]
    out += [("ring", 33.5, y, 6.8, 0.8) for y in (-8, 8)]
    out += [("poly", tri(42.5, -8, 0, -1, 1.8)), ("poly", tri(42.5, 8, 0, 1, 1.8)), ("text", "ARM", 20.0, 0, 2.5)]
    out += [("text", "CH", -16.5, 14, 2.5), ("text", "AUX", 17.5, 14, 2.5), ("text", "POWER", -32, -18.5, 1.8)]
    out += [("rect", -12.0, -9.4, 12.0, -4.4, 0.5), ("text", "CONSTRUCTORS", 3.0, 6.5, 2.6)]
    x0, x1, y0, y1, w = -34.0, 34.0, 18.5, 22.5, 2.0
    x = x0
    while x + w + (y1 - y0) <= x1:
        out.append(("poly", [(x, y1), (x + w, y1), (x + w + (y1 - y0), y0), (x + (y1 - y0), y0)]))
        x += 2 * w
    out += [("ring", hx, hy, 4.4, 0.6) for hx, hy in ((-42, -20), (-42, 20), (42, -20), (42, 20))]
    return out
# ---------------------------------------------------------------- outputs
def bom(d, outdir):
    rows = {}
    for p in d["parts"]:
        if not p.in_bom:
            continue
        key = (p.value if p.kind in ("R", "C", "LED", "Q", "LDO", "DRV", "U", "UR", "L") else p.mpn.split(" (")[0], p.fp, p.lcsc, p.mpn)
        rows.setdefault(key, []).append(p)
    with open(os.path.join(outdir, f"{d['name']}_BOM_JLC.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Qty", "Assembly", "Note"])
        for (v, fp, lc, mpn), ps in sorted(rows.items(), key=lambda kv: kv[1][0].ref):
            tht = ps[0].kind in ("J2", "J6", "BT") or "THT" in fp
            asm = "hand-solder (THT)" if tht else ("consigned/global sourcing" if ps[0].kind in ("U", "UR") else "JLC SMT")
            w.writerow([v, ",".join(sorted((p.ref for p in ps), key=lambda r: (r.rstrip("0123456789"), int("0" + r[len(r.rstrip("0123456789")):])))),
                        fp.split(":")[1], lc, mpn, len(ps), asm, ps[0].note])
def pcb(d, outdir, sch_root):
    import pcbnew
    b = pcbnew.BOARD()
    ds = b.GetDesignSettings()
    W, H = d["size"]; OX, OY = 100.0, 100.0
    V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))
    nets = {}
    def net(n):
        if n not in nets:
            ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
        return nets[n]
    missing = []
    for p in d["parts"]:
        lib, name = p.fp.split(":")
        lp = os.path.join(HERE, "lib", "rokenbox.pretty") if lib == "rokenbox" else os.path.join(FPDIR, lib + ".pretty")
        fp = pcbnew.FootprintLoad(lp, name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(p.ref); fp.SetValue(p.value)
        fp.SetPath(pcbnew.KIID_PATH("/" + p.uuid))
        b.Add(fp)
        fp.SetPosition(V(*p.pos)); fp.SetOrientationDegrees(p.fp_rot)
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.SetLocalClearance(None)   # library HTSSOP carries a 0.2 mm local clearance the autorouter does not see; board rules (0.127/0.15) apply   # dense board: designators live on the assembly (Fab) layer, not silk
        if p.side == "B":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if not num:
                continue
            if num in p.pinmap:
                if p.pinmap[num]:
                    pad.SetNet(net("/" + p.pinmap[num]))
            else:
                missing.append(f"{p.ref}.{num}")
    # outline with rounded corners
    r = d["corner"]; x0, y0, x1, y1 = -W / 2, -H / 2, W / 2, H / 2
    def seg(a, c):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1))
        s.SetStart(V(*a)); s.SetEnd(V(*c)); b.Add(s)
    def arc(cx, cy, a0):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1))
        pts = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in (a0, a0 + 45, a0 + 90)]
        s.SetArcGeometry(V(*pts[0]), V(*pts[1]), V(*pts[2])); b.Add(s)
    seg((x0 + r, y0), (x1 - r, y0)); seg((x1, y0 + r), (x1, y1 - r)); seg((x1 - r, y1), (x0 + r, y1)); seg((x0, y1 - r), (x0, y0 + r))
    arc(x1 - r, y0 + r, 270); arc(x1 - r, y1 - r, 0); arc(x0 + r, y1 - r, 90); arc(x0 + r, y0 + r, 180)
    for sx0, sy0, sx1, sy1 in d.get("slots", []):
        seg((sx0, sy0), (sx1, sy0)); seg((sx1, sy0), (sx1, sy1)); seg((sx1, sy1), (sx0, sy1)); seg((sx0, sy1), (sx0, sy0))
    for item in d.get("silk", []):
        kind, args = item[0], item[1:]
        if kind == "text":
            s, x, y, h = args
            st = pcbnew.PCB_TEXT(b); st.SetText(s); st.SetLayer(pcbnew.F_SilkS); st.SetPosition(V(x, y))
            st.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(h), pcbnew.FromMM(h))); st.SetTextThickness(pcbnew.FromMM(h * 0.15)); b.Add(st)
            continue
        sh = pcbnew.PCB_SHAPE(b); sh.SetLayer(pcbnew.F_SilkS)
        if kind == "ring":
            x, y, rr, w = args
            sh.SetShape(pcbnew.SHAPE_T_CIRCLE); sh.SetCenter(V(x, y)); sh.SetEnd(V(x + rr, y)); sh.SetWidth(pcbnew.FromMM(w))
        elif kind == "rect":
            rx0, ry0, rx1, ry1, w = args
            sh.SetShape(pcbnew.SHAPE_T_RECT); sh.SetStart(V(rx0, ry0)); sh.SetEnd(V(rx1, ry1)); sh.SetWidth(pcbnew.FromMM(w))
        else:
            sh.SetShape(pcbnew.SHAPE_T_POLY); sh.SetFilled(True); sh.SetWidth(0)
            sh.SetPolyPoints([V(*q) for q in args[0]])
        b.Add(sh)
    def poly(zone, pts):
        o = zone.Outline(); o.NewOutline()
        for x, y in pts: o.Append(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))
    # antenna keep-out (all copper, both layers)
    for (kx0, ky0, kx1, ky1), layer in [(k, l) for k in d["keepout"] for l in (pcbnew.F_Cu, pcbnew.B_Cu)]:
        z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetLayer(layer)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        z.SetZoneName("ANTENNA_KEEPOUT"); poly(z, [(kx0, ky0), (kx1, ky0), (kx1, ky1), (kx0, ky1)]); b.Add(z)
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net("/GND")); z.SetZoneName("GND")
        z.SetMinThickness(pcbnew.FromMM(0.2)); z.SetLocalClearance(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        poly(z, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]); b.Add(z)
    # silkscreen title
    t = pcbnew.PCB_TEXT(b); t.SetText(f"ROKENBOX {d['name'].upper()} v0"); t.SetLayer(pcbnew.B_SilkS); t.SetPosition(V(0, y1 - 3 if d['name'] == 'vehicle' else y1 - 2.5))
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.0))); t.SetMirrored(True); b.Add(t)
    path = os.path.join(outdir, d["name"] + ".kicad_pcb")
    b.SetFileName(path)
    pass
    pcbnew.SaveBoard(path, b)
    return path, missing
def main(which):
    pcbnew_ok = True
    nora_lib.write_libs()
    for d in [{"vehicle": vehicle, "remote": remote}[w]() for w in which]:
        outdir = os.path.join(HERE, d["name"]); os.makedirs(outdir, exist_ok=True)
        write_project(outdir, d["name"])
        d["parts"] += [mk(f"H{i+1}", "MH", "M3", {}, xy) for i, xy in enumerate(d["holes"])]
        paper, pw, ph = d["paper"]
        root = write_schematic(os.path.join(outdir, d["name"] + ".kicad_sch"), d["name"], d["title"], d["parts"], d["flags"],
                               paper=paper, paper_w=pw, paper_h=ph, notes=d["notes"])
        bom(d, outdir)
        path, missing = pcb(d, outdir, root)
        print(d["name"], "parts:", len(d["parts"]), "pcb:", path, "unassigned pads:", missing)
if __name__ == "__main__":
    main(sys.argv[1:] or ["vehicle", "remote"])
