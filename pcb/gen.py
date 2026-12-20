"""Generate vehicle + remote KiCad projects (schematic, placed PCB, BOM). Run with system python3 (needs pcbnew)."""
import os, sys, csv, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kigen import Part, write_schematic, write_project, KICAD_SHARE
import nora_lib
HERE = os.path.dirname(os.path.abspath(__file__))
FPDIR = os.path.join(KICAD_SHARE, "footprints")
FP = dict(R0603="Resistor_SMD:R_0603_1608Metric", R1206="Resistor_SMD:R_1206_3216Metric", C0603="Capacitor_SMD:C_0603_1608Metric",
          C0805="Capacitor_SMD:C_0805_2012Metric", CP="Capacitor_SMD:CP_Elec_6.3x5.4", LED="LED_SMD:LED_0603_1608Metric",
          LED_SIDE="rokenbox:LED_LiteOn_LTST-S270", SOT23="Package_TO_SOT_SMD:SOT-23", SOD123="Diode_SMD:D_SOD-123",
          HTSSOP="Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm",
          PTS645="Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92", EVQP7C="rokenbox:SW_SPST_EVQP7C",
          MSK12C02="Button_Switch_SMD:SW_SPDT_Shouhan_MSK12C02", SLIDE_SMD="rokenbox:SW_SPDT_Shouhan_MSS12C02LS",
          TC2030="Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", TP="TestPoint:TestPoint_Pad_D1.0mm",
          NORA="rokenbox:NORA-B226", RAYTAC="rokenbox:AN54LQ-P05", L0603="Inductor_SMD:L_0603_1608Metric",
          BT2462="rokenbox:BatteryHolder_Keystone_2462_2xAA", AAA_CLIP="rokenbox:BatteryClip_MYOUNG_MY-AAA_SMT",
          POGO="rokenbox:Pogo_BWCD-L5.0W2.0H2.5", POGO_TALL="rokenbox:Pogo_YTC1P-8535-01")
CAT = {
    "1k": ("C21190", "0603WAF1001T5E", True), "10k": ("C25804", "0603WAF1002T5E", True), "100k": ("C25803", "0603WAF1003T5E", True),
    "1M": ("C22935", "0603WAF1004T5E", True), "330k": ("C23137", "0603WAF3303T5E", True), "0R47": ("C327076", "RL1206FR-070R47L", True),
    "100n": ("C14663", "CC0603KRX7R9BB104", True), "1u": ("C15849", "CL10A105KB8NNNC", True), "10n": ("C57112", "FH 0603B103K500NT", True),
    "2u2": ("C23630", "CL10A225KO8NNNC", True), "10u": ("C15850", "CL21A106KAYNNNE", True), "22u": ("C45783", "CL21A226MAQNNNE", True),
    "220u": ("C72494", "RVT1A221M0605", True), "B5819W": ("C8598", "B5819W SL", True),
    "AO3401A": ("C15127", "AO3401A", True), "XC6206P332MR-G": ("C5446", "XC6206P332MR-G", True), "AO3415A": ("C133233", "AO3415A", True), "DRV8833PWPR": ("C50506", "DRV8833PWPR", True),
    "DRV5032FADBZR": ("C140921", "DRV5032FADBZR", True),
    "NORA-B226-00B": ("C48581114", "u-blox NORA-B226-00B (0 at LCSC: DigiKey 672-NORA-B226-00BCT-ND and consign, or NORA-B206/B216 for a first run)", False),
    "AN54LQ-P05": ("", "Raytac AN54LQ-P05 (DigiKey Marketplace 3271-AN54LQ-P05-ND; consign to JLC)", False),
    "4u7H": ("C114862", "LQM18PN4R7MFRL", True),
    "LTST-S270KGKT": ("C125113", "LTST-S270KGKT", True), "LTST-S270KSKT": ("C133119", "LTST-S270KSKT", True),
    "LED_G": ("C965805", "XL-1608SYGC-06", True), "LED_Y": ("C965802", "XL-1608UYC-06", True), "470": ("C23179", "0603WAF4700T5E", True),
    "EVQP7C01P": ("C388883", "EVQP7C01P", True), "MSK12C02": ("C431540", "MSK12C02", True),
    "TACT7": ("C2837533", "KH-6X6X7H-STM", True),
    "MSS12C02LS": ("C3008585", "MSS12C02LS-BB2.0", True),
    "MY-AAA-19-J": ("C6937104", "MY-AAA-19-J", True), "MY-AAA-20-J": ("C6937107", "MY-AAA-20-J", True),
    "N20": ("", "N20 gearmotor 50:1 with bare lugs (no wires), clipped down onto the pogo contacts", True),
    "YTC1P8535": ("C5221289", "YIYUAN YTC1P-8535-01 SMD pogo contact, 12 mm free (aux motor, 2 per board)", True),
    "BWCD": ("C2826549", "BAT WIRELESS BWCD-L5.0W2.0H2.5 SMD pogo contact (2 per motor)", True),
    "TC2030": ("", "Tag-Connect TC2030-IDC-NL footprint (no part)", True), "TP": ("", "test pad (no part)", True),
    "BT2462": ("C3029547", "Keystone 2462 (123 at LCSC: DigiKey 36-2462-ND, hand-solder)", True)}
DATASHEETS = {"MY-AAA-19-J": "battery/MY-AAA-19-J.pdf", "MY-AAA-20-J": "battery/MY-AAA-20-J.pdf", "NORA-B226-00B": "modules/NORA-B2_DataSheet.pdf",
              "LTST-S270KGKT": "leds/LTST-S270KGKT.pdf", "LTST-S270KSKT": "leds/LTST-S270KSKT.pdf", "EVQP7C01P": "switches/EVQP7C01P.pdf",
              "MSK12C02": "switches/MSK12C02.pdf", "B5819W": "power/B5819W-SL.pdf",
              "220u": "power/RVT1A221M0605.pdf", "DRV8833PWPR": "motor-drivers/DRV8833PWPR.pdf", "DRV5032FADBZR": "sensors/DRV5032FADBZR.pdf",
              "LED_G": "remote/leds/XL-1608SYGC-06.pdf", "LED_Y": "remote/leds/XL-1608UYC-06.pdf", "TACT7": "remote/buttons/KH-6X6X7H-STM.pdf",
              "MSS12C02LS": "remote/switches/MSS12C02LS-BB2.0.pdf", "BT2462": "remote/holders/Keystone-2462.pdf"}
LIB = {"R": "Device:R", "C": "Device:C", "CP": "Device:C_Polarized", "D": "Device:D_Schottky", "LED": "Device:LED",
       "Q": "Transistor_FET:AO3401A", "LDO": "Regulator_Linear:XC6206PxxxMR", "DRV": "Driver_Motor:DRV8833PWP",
       "U": "rokenbox:NORA-B226", "UR": "rokenbox:AN54LQ-P05", "HALL": "Sensor_Magnetic:DRV5033FAxDBZ", "L": "Device:L",
       "SW": "Switch:SW_Push", "SPDT": "Switch:SW_SPDT", "SPDTS": "rokenbox:SW_SPDT_Shield", "TC": "Connector:Conn_ARM_SWD_TagConnect_TC2030", "TP": "Connector:TestPoint",
       "MH": "Mechanical:MountingHole", "BT": "Device:Battery", "CLIP": "Connector_Generic:Conn_01x01", "M": "Motor:Motor_DC", "POGO": "Connector_Generic:Conn_01x01", "POGOT": "Connector_Generic:Conn_01x01"}
LED_FP = {"LTST-S270KGKT": FP["LED_SIDE"], "LTST-S270KSKT": FP["LED_SIDE"]}
LED_COLOUR = {"LTST-S270KGKT": "green", "LTST-S270KSKT": "amber", "LED_G": "green", "LED_Y": "amber"}
SWITCH_FP = {"TACT7": FP["PTS645"], "EVQP7C01P": FP["EVQP7C"], "MSK12C02": FP["MSK12C02"], "MSS12C02LS": FP["SLIDE_SMD"]}
NOT_ASSEMBLED = ("TP", "TC", "MH", "M", "BT")
def mk(ref, kind, value, pins, pos=None, rot=0, side="F", sch_rot=None, cat=None, dnp=False, group=""):
    key = cat or value
    lc, mpn, ok = CAT.get(key, ("", "", False))
    fp = {"R": FP["R1206"] if value == "0R47" else FP["R0603"], "C": FP["C0805"] if value in ("10u", "22u") else FP["C0603"], "CP": FP["CP"],
          "D": FP["SOD123"], "LED": LED_FP.get(key, FP["LED"]), "Q": FP["SOT23"], "LDO": FP["SOT23"], "DRV": FP["HTSSOP"], "U": FP["NORA"],
          "UR": FP["RAYTAC"], "HALL": FP["SOT23"], "L": FP["L0603"], "SW": SWITCH_FP.get(key, ""), "SPDT": SWITCH_FP.get(key, ""), "SPDTS": SWITCH_FP.get(key, ""),
          "TC": FP["TC2030"], "TP": FP["TP"], "MH": "MountingHole:MountingHole_3.2mm_M3", "BT": FP["BT2462"], "CLIP": FP["AAA_CLIP"],
          "M": "", "POGO": FP["POGO"], "POGOT": FP["POGO_TALL"]}[kind]
    p = Part(ref, LIB[kind], LED_COLOUR[key] if kind == "LED" else value, fp, pins, lcsc=lc, mpn=mpn,
             note="" if ok else "VERIFY LCSC/MPN", rot=sch_rot if sch_rot is not None else (90 if kind in ("R", "C", "CP") else 0),
             pos=pos, side=side, fp_rot=rot, dnp=dnp)
    p.kind, p.group = kind, group
    p.in_bom = kind not in NOT_ASSEMBLED
    p.datasheet = "${KIPRJMOD}/../../docs/datasheets/" + DATASHEETS[key] if key in DATASHEETS else ""
    return p
def R(ref, v, a, b, pos=None, rot=0, **k): return mk(ref, "R", v, {"1": a, "2": b}, pos, rot, **k)
def C(ref, v, a, b, pos=None, rot=0, **k): return mk(ref, "CP" if v == "220u" else "C", v, {"1": a, "2": b}, pos, rot, **k)
def LED(ref, cat, anode, cathode, pos=None, rot=0, **k): return mk(ref, "LED", cat, {"2": anode, "1": cathode}, pos, rot, cat=cat, **k)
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
# ---------------------------------------------------------------- vehicle board outline and motor pogo contacts (placement level; from cad/params.py)
sys.path.insert(0, os.path.join(HERE, "..", "cad"))
import params as CADP
VEH_W = round(2 * (CADP.END_X0 - CADP.V05_PCB_CLR), 3)                       # 111.6 along x
VEH_H = round(2 * (CADP.V05_BODY_HALF_W - CADP.PLY_T - CADP.V05_PCB_CLR), 3)   # 54.1 across y (wall inner face minus clearance)
POGO_BACK, POGO_PAD, LUG_PITCH = 1.1, 2.4, 6.9   # pogo centre behind the motor cap, estimated pad diameter, N20 lug pitch (Pololu drawing)
def pogo_layout():
    """Pad centres (x, y) in board coordinates (origin = body centre) for every N20: ref -> [(pad A xy), (pad B xy)]."""
    mlen = CADP.N20_GB + CADP.N20_CAN
    f = CADP.V05_DRIVE_MOTOR_FACE_Y
    cap = f - mlen                                    # |y| of the rear end cap of a side motor
    out = {}
    for ref, x, side in (("M1", CADP.V05_X_REAR, 1), ("M2", CADP.V05_X_REAR, -1), ("M4", CADP.V05_X_FRONT, 1), ("M5", CADP.V05_X_FRONT, -1)):
        y = side * (cap - POGO_BACK)
        out[ref] = [(x + side * LUG_PITCH / 2, y), (x - side * LUG_PITCH / 2, y)]
    ax0 = CADP.V05_AUX_FACE_X + CADP.V05_AUX_DIR * mlen                          # aux motor rear cap (along +x)
    xa = ax0 + CADP.V05_AUX_DIR * POGO_BACK
    out["M3"] = [(xa, CADP.V05_AUX_Y + LUG_PITCH / 2), (xa, CADP.V05_AUX_Y - LUG_PITCH / 2)]
    return out
def pogos(motor, net, dnp, group):
    n = {"M1": 1, "M2": 2, "M3": 3, "M4": 4, "M5": 5}[motor]
    lay = pogo_layout()[motor]
    kind, val, cat = ("POGOT", "YTC1P-8535-01", "YTC1P8535") if motor == "M3" else ("POGO", "BWCD-L5.0W2.0H2.5", "BWCD")
    return [mk(f"PG{2 * n - 1 + i}", kind, val, {"1": f"{net}_{'AB'[i]}"}, pos=lay[i], cat=cat, dnp=dnp, group=group) for i in (0, 1)]
def check_vehicle_outline():
    """Placement-level check: pogo pads inside the board, off the walls and each other; outline matches the CAD PCB."""
    lay = pogo_layout()
    wy, ex = VEH_H / 2, VEH_W / 2
    pads = [(r, i, xy) for r, v in lay.items() for i, xy in enumerate(v)]
    bad = []
    for r, i, (x, y) in pads:
        if abs(x) + POGO_PAD / 2 > ex or abs(y) + POGO_PAD / 2 > wy:
            bad.append(f"{r} pad {i} outside the {VEH_W} x {VEH_H} outline")
    for a in range(len(pads)):
        for b in range(a + 1, len(pads)):
            (ra, _, (xa, ya)), (rb, _, (xb, yb)) = pads[a], pads[b]
            gap = math.hypot(xa - xb, ya - yb) - POGO_PAD
            if gap < 0.5:
                bad.append(f"{ra}/{rb} pogo pads {gap:.2f} mm apart (< 0.5)")
    for x0, y0, x1, y1 in CADP.v05_latch_slots():
        if max(abs(x0), abs(x1)) > ex - 1.0 or max(abs(y0), abs(y1)) > wy - 1.0:
            bad.append(f"latch slot at x {x0:.2f}..{x1:.2f}, y {y0:.2f}..{y1:.2f} within 1 mm of the board edge")
        for r, i, (x, y) in pads:
            d = math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) - POGO_PAD / 2
            if d < 1.0:
                bad.append(f"{r} pad {i} {d:.2f} mm from a latch slot (< 1.0)")
    gaps = sorted(math.hypot(pads[a][2][0] - pads[b][2][0], pads[a][2][1] - pads[b][2][1]) - POGO_PAD for a in range(len(pads)) for b in range(a + 1, len(pads)))
    print(f"vehicle outline {VEH_W} x {VEH_H} mm; pogo pads {len(pads)}, smallest copper gap {gaps[0]:.2f} mm" + ("; PROBLEMS: " + "; ".join(bad) if bad else "; ok"))
    if bad:
        raise SystemExit("vehicle pogo placement check failed")
def vehicle():
    P = []
    g = "power"
    cells = [("GND", "CELL1P"), ("CELL1P", "CELL2P"), ("CELL2P", "BAT_IN")]
    for i, (neg, pos) in enumerate(cells):
        P.append(mk(f"BT{2 * i + 1}", "CLIP", f"AAA{i + 1}-", {"1": neg}, cat="MY-AAA-19-J", group=g))
        P.append(mk(f"BT{2 * i + 2}", "CLIP", f"AAA{i + 1}+", {"1": pos}, cat="MY-AAA-20-J", group=g))
    P.append(mk("Q1", "Q", "AO3401A", {"1": "PGATE", "2": "PSRC", "3": "BAT_IN"}, group=g))
    P.append(mk("Q2", "Q", "AO3401A", {"1": "PGATE", "2": "PSRC", "3": "VBAT"}, group=g))
    P.append(R("R1", "100k", "PSRC", "PGATE", group=g))
    P.append(mk("SW1", "SPDTS", "POWER", {"2": "PGATE", "1": "GND", "3": None, "SH": "GND"}, cat="MSK12C02", group=g))
    P.append(C("C1", "220u", "VBAT", "GND", group=g))
    P.append(C("C2", "220u", "VBAT", "GND", group=g))
    P.append(C("C3", "22u", "VBAT", "GND", group=g))
    P.append(C("C4", "22u", "VBAT", "GND", group=g))
    P.append(mk("D1", "D", "B5819W", {"2": "VBAT", "1": "VIN_LDO"}, group=g))
    P.append(C("C5", "220u", "VIN_LDO", "GND", group=g))
    P.append(C("C6", "10u", "VIN_LDO", "GND", group=g))
    P.append(mk("U1", "LDO", "XC6206P332MR-G", {"3": "VIN_LDO", "2": "+3V3", "1": "GND"}, group=g))
    P.append(C("C7", "10u", "+3V3", "GND", group=g))
    P.append(C("C8", "100n", "+3V3", "GND", group=g))
    g = "radio"
    P.append(mk("U4", "U", "NORA-B226-00B", module_pins({
        "VCC": "+3V3", "P0.00": "BTN_CH", "P0.01": "MOT_SLEEP", "P0.03": "MOT_FAULT", "P0.04": "HALL",
        "P1.04": "DRV_L_IN1", "P1.05": "DRV_L_IN2", "P1.06": "DRV_R_IN1", "P1.07": "DRV_R_IN2",
        "P1.09": "AUX_IN1", "P1.10": "AUX_IN2", "P1.11": "VBAT_SENSE", "P1.12": "AUX_ISENSE",
        "P2.01": "LED_CH0", "P2.03": "LED_CH1", "P2.05": "LED_CH2",
        "P2.08": "UART_TX", "SWDIO": "SWDIO", "SWDCLK": "SWDCLK", "RESET_N": "RESET_N"}), group=g))
    P.append(C("C9", "10u", "+3V3", "GND", group=g))
    P.append(C("C10", "100n", "+3V3", "GND", group=g))
    P.append(mk("J1", "TC", "SWD TC2030", {"1": "+3V3", "2": "SWDIO", "3": "RESET_N", "4": "SWDCLK", "5": "GND", "6": None}, cat="TC2030", group=g))
    P.append(mk("TP1", "TP", "UART_TX", {"1": "UART_TX"}, cat="TP", group=g))
    def drv(ref, n, ins, outs, isen, caps, group):
        pins = {"1": "MOT_SLEEP", "11": f"VCP{n}", "3": isen[0], "6": isen[1], "16": ins[0], "15": ins[1], "9": ins[2], "10": ins[3],
                "13": "GND", "17": "GND", "14": f"VINT{n}", "12": "VBAT", "8": "MOT_FAULT", "2": outs[0], "4": outs[1], "7": outs[2], "5": outs[3]}
        return [mk(ref, "DRV", "DRV8833PWPR", pins, group=group), C(caps[0], "10n", f"VCP{n}", "VBAT", group=group),
                C(caps[1], "2u2", f"VINT{n}", "GND", group=group), C(caps[2], "100n", "VBAT", "GND", group=group),
                C(caps[3], "10u", "VBAT", "GND", group=group)]
    g = "drive"
    P += drv("U2", 1, ("DRV_L_IN1", "DRV_L_IN2", "DRV_R_IN1", "DRV_R_IN2"), ("MOT_L_A", "MOT_L_B", "MOT_R_A", "MOT_R_B"),
             ("ISEN1A", "ISEN1B"), ("C11", "C12", "C13", "C25"), g)
    P.append(R("R2", "0R47", "ISEN1A", "GND", group=g))
    P.append(R("R3", "0R47", "ISEN1B", "GND", group=g))
    P.append(R("R6", "10k", "+3V3", "MOT_FAULT", group=g))
    for m, c, net, label, fourwd in (("M1", "C18", "MOT_L", "N20 left rear 50:1", False), ("M2", "C19", "MOT_R", "N20 right rear 50:1", False),
                                     ("M4", "C23", "MOT_L", "N20 left front 50:1 (4WD)", True), ("M5", "C24", "MOT_R", "N20 right front 50:1 (4WD)", True)):
        P.append(mk(m, "M", label, {"1": f"{net}_A", "2": f"{net}_B"}, cat="N20", dnp=fourwd, group=g))
        P.append(C(c, "100n", f"{net}_A", f"{net}_B", group=g))
        P += pogos(m, net, fourwd, g)
    g = "aux"
    P += drv("U3", 2, ("AUX_IN1", "AUX_IN2", "GND", "GND"), ("MOT_AUX_A", "MOT_AUX_B", None, None), ("ISEN2A", "ISEN2A"), ("C14", "C15", "C16", "C26"), g)
    P.append(R("R4", "0R47", "ISEN2A", "GND", group=g))
    P.append(R("R5", "10k", "ISEN2A", "AUX_ISENSE", group=g))
    P.append(C("C17", "100n", "AUX_ISENSE", "GND", group=g))
    P.append(mk("M3", "M", "N20 aux (PTO) 50:1", {"1": "MOT_AUX_A", "2": "MOT_AUX_B"}, cat="N20", group=g))
    P += pogos("M3", "MOT_AUX", False, g)
    P.append(C("C20", "100n", "MOT_AUX_A", "MOT_AUX_B", group=g))
    g = "sense"
    P.append(R("R7", "1M", "VBAT", "VBAT_SENSE", group=g))
    P.append(R("R8", "330k", "VBAT_SENSE", "GND", group=g))
    P.append(C("C21", "100n", "VBAT_SENSE", "GND", group=g))
    P.append(mk("U5", "HALL", "DRV5032FADBZR", {"1": "+3V3", "2": "HALL", "3": "GND"}, group=g))
    P.append(C("C22", "100n", "+3V3", "GND", group=g))
    g = "ui"
    P.append(mk("SW2", "SW", "CH", {"1": "BTN_CH", "2": "GND"}, cat="EVQP7C01P", group=g))
    P.append(LED("D2", "LTST-S270KGKT", "LED_PWR_A", "GND", group=g))
    P.append(R("R9", "1k", "+3V3", "LED_PWR_A", group=g))
    for i in range(3):
        P.append(LED(f"D{i + 3}", "LTST-S270KSKT", f"LED{i}_A", "GND", group=g))
        P.append(R(f"R{10 + i}", "1k", f"LED_CH{i}", f"LED{i}_A", group=g))
    groups = [("power", "Power: 3×AAA, soft power switch, isolated radio rail", 150), ("radio", "Radio: u-blox NORA-B226 (nRF54L05)", 120),
              ("drive", "Drive motors: U2 DRV8833, left and right N20 (rear; front pads for 4WD)", 150), ("aux", "Aux (PTO) motor: U3 DRV8833 bridge A, current sense", 150),
              ("sense", "Battery voltage and add-on Hall sensor", 120), ("ui", "Rear-edge controls and lights (side-facing parts)", 140)]
    notes = ["Vehicle v0.5 schematic, first pass. Layout is not started: the board is 111.6 x 54.1 mm and is the skateboard floor (docs/v0.5.md B1).",
             "Parts and the reasons for them: docs/bom-options.md (sourcing research, 2026-12-10). Open decisions are listed in pcb/README.md.",
             "Power: Q1/Q2 back-to-back P-FETs block a reversed pack; SW1 grounds PGATE to switch on. D1 + C5/C6 hold the radio rail through motor-start dips.",
             "Current limit: DRV8833 trips at 160-240 mV over Rsense, so 0R47 gives about 0.43 A per bridge (about 1.3 A for three stalled motors).",
             "2WD or 4WD: M4/M5 pads sit in parallel with M1/M2 on the same bridge. 2WD leaves them empty; 4WD solders front motors there and fits R2/R3 0R22 (about 0.9 A per bridge).",
             "Aux end of travel: ISEN2A (0-0.2 V) is filtered by R5/C17 into AIN5 (P1.12). Sample during PWM on-time; treat it as a trend.",
             "U3 bridge B is unused: inputs grounded, outputs open, and its sense pin shares R4 (no current flows while its outputs are off).",
             "Motors: bare N20 lugs clip down onto two SMD pogo contacts each (BWCD-L5.0W2.0H2.5, LCSC C2826549, PG1-PG10; no motor solder joints); C18-C20, C23 and C24 sit across each motor's pogo pair to keep brush noise off the radio.",
             f"Motor clips: each drive-motor clip leg is a split snap hook through a routed slot ({len(CADP.v05_latch_slots())} slots from the CAD v05_latch_slots(), rear and front bays on every board, router radius up to {CADP.V05_LATCH_ROUTER_R} mm); keep copper 0.5 mm off the slot edges.",
             "Pogo pad positions are from the CAD (pogo_layout()); the pad size is a 2.4 mm placeholder until the EasyEDA footprint is imported. Polarity is fixed by pad position. M3 (aux) sits at PTO height, so PG5/PG6 are the tall YTC1P-8535-01 (C5221289, 12 mm free, 11 mm working, 1.25 mm compressed at the lug).",
             "Battery: VBAT x 0.248 into AIN4 (P1.11). Hall: DRV5032FA omnipolar push-pull on P0.04 tells the firmware an add-on is fitted.",
             "Antenna: NORA-B2 SIM 3.2.4 - module centred on a board edge, no copper 8.2 x 2.4 mm at the antenna, 10 mm ground around, nothing tall within 10 mm."]
    return dict(name="vehicle", title="Constructors skateboard controller v0.5 (NORA-B226, 3xAAA, N20 2WD/4WD + PTO, pogo motor contacts)", parts=P, flags=["GND", "VBAT", "VIN_LDO", "VINT1", "VINT2"],
                notes=notes, groups=groups, holes=[], slots=CADP.v05_latch_slots(), rev="v0.5 first pass", size=(VEH_W, VEH_H))
# ---------------------------------------------------------------- remote
def remote():
    P = []
    P.append(mk("BT1", "BT", "2xAA", {"1": "BAT_IN", "2": "GND"}, (27.165, -1.5), 0, side="B", cat="BT2462"))
    P.append(mk("SW1", "SPDT", "POWER", {"2": "BAT_IN", "1": "BAT_SW", "3": None}, (-20, -18.5), 0, cat="MSS12C02LS"))
    P.append(mk("Q1", "Q", "AO3415A", {"1": "GND", "3": "BAT_SW", "2": "VDD"}, (-11.5, -15.5), 0))
    P.append(C("C1", "10u", "VDD", "GND", (-9.8, -11.6), 90))
    P.append(C("C2", "100n", "VDD", "GND", (-7.2, -11.6), 90))
    P.append(mk("L1", "L", "4.7uH", {"1": "DCC", "2": "DECD"}, (-7.2, -15.0), 90, cat="4u7H"))
    P.append(mk("U4", "UR", "AN54LQ-P05", raytac_pins({
        "VDD_NRF": "VDD", "DECD": "DECD", "DCC": "DCC",
        "P1.09": "BTN_UP", "P1.10": "BTN_DN", "P1.11": "BTN_LT", "P1.12": "BTN_RT", "P0.00": "BTN_A", "P0.01": "BTN_B",
        "P1.04": "BTN_CH", "P1.08": "BTN_AUX", "P1.05": "LED_PWR", "P1.06": "LED_CH0", "P2.01": "LED_CH1", "P2.03": "LED_CH2",
        "P2.07": "SWO", "P2.02": "UART_TX", "SWDIO": "SWDIO", "SWDCLK": "SWDCLK", "RESET": "RESET_N"}), (0, -21.1)))
    btn = [("SW2", "BTN_UP", (DPAD[0], DPAD[1] - DPAD_PITCH)), ("SW3", "BTN_DN", (DPAD[0], DPAD[1] + DPAD_PITCH)),
           ("SW4", "BTN_LT", (DPAD[0] - DPAD_PITCH, DPAD[1])), ("SW5", "BTN_RT", (DPAD[0] + DPAD_PITCH, DPAD[1])),
           ("SW6", "BTN_A", (33.5, -8)), ("SW7", "BTN_B", (33.5, 8)), ("SW8", "BTN_CH", (-8, 14)), ("SW9", "BTN_AUX", (8, 14))]
    for ref, net, pos in btn:
        P.append(mk(ref, "SW", net.replace("BTN_", ""), {"1": net, "2": "GND"}, pos, 0, cat="TACT7"))
    leds = [("D1", "LED_G", "LED_PWR", -9), ("D2", "LED_Y", "LED_CH0", -3), ("D3", "LED_Y", "LED_CH1", 3), ("D4", "LED_Y", "LED_CH2", 9)]
    for i, (ref, col, net, x) in enumerate(leds):
        P.append(LED(ref, col, f"{ref}_A", "GND", (x, -6.0)))
        P.append(R(f"R{i+1}", "470", net, f"{ref}_A", (x, -8.2)))
    P.append(mk("J6", "TC", "SWD TC2030", {"1": "VDD", "2": "SWDIO", "3": "RESET_N", "4": "SWDCLK", "5": "GND", "6": "SWO"}, (18, -15), 0, cat="TC2030"))
    P.append(mk("TP1", "TP", "UART_TX", {"1": "UART_TX"}, (25, -19), 0, cat="TP"))
    for p in P:
        p.group = ("power" if p.ref in ("BT1", "SW1", "Q1", "C1", "C2", "L1") else "radio" if p.ref in ("U4", "J6", "TP1")
                   else "buttons" if p.ref.startswith("SW") else "lights")
    groups = [("power", "Power: 2xAA straight to the module, reverse-polarity FET, DC/DC inductor", 150),
              ("radio", "Radio: Raytac AN54LQ-P05 (nRF54L05)", 150), ("buttons", "Buttons: eight 7 mm 6x6 tactiles pressed directly", 190),
              ("lights", "Lights: power (green) and three channel (amber) LEDs", 150)]
    notes = ["Remote v0.5 schematic. Runs straight off 2xAA (1.7-3.5 V module range); Q1 = reverse-polarity P-FET (gate to GND). Part positions feed the shell CAD (cad/solidcraft/gen/remote.py).",
             "Buttons use nRF internal pull-ups, active low. Battery voltage measured internally (VDD channel), so no divider.",
             "Module: Raytac AN54LQ-P05 (FCC ID SH6AN54LQ, Class II permissive change 2026-08-13: portable use, no separation distance). Label: 'Contains FCC ID: SH6AN54LQ'.",
             "L1 4.7uH DCC-DECD enables the nRF54 DC/DC (module auto-detects; without L1 it stays in LDO mode). DECD 2.2uF is inside the module.",
             "No 32.768 kHz crystal: firmware must select the internal RC LFCLK (CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y); Raytac's NCS default expects an external crystal."]
    return dict(name="remote", title="Constructors remote v0.5 (Raytac AN54LQ-P05, 2xAA)", parts=P, flags=["GND", "VDD"], notes=notes,
                groups=groups, rev="v0.5",
                size=(100, 56), holes=[(-42, -20), (-42, 20), (42, -20), (42, 20)], corner=8.0,
                keepout=[(-15.0, -28.0, 15.0, -24.7)], slots=remote_slots(), silk=remote_silk())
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
        key = (p.value if p.kind in ("R", "C", "CP", "D", "LED", "Q", "LDO", "DRV", "U", "UR", "HALL", "L") else p.mpn.split(" (")[0], p.fp, p.lcsc, p.mpn)
        rows.setdefault(key, []).append(p)
    with open(os.path.join(outdir, f"{d['name']}_BOM_JLC.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Qty", "Assembly", "Note"])
        for (v, fp, lc, mpn), ps in sorted(rows.items(), key=lambda kv: kv[1][0].ref):
            tht = ps[0].kind == "BT" or "THT" in fp
            asm = "hand-solder (THT)" if tht else ("consigned/global sourcing" if ps[0].kind in ("U", "UR") else "JLC SMT")
            w.writerow([v, ",".join(sorted((p.ref for p in ps), key=lambda r: (r.rstrip("0123456789"), int("0" + r[len(r.rstrip("0123456789")):])))),
                        fp.split(":")[1], lc, mpn, len(ps), asm, ps[0].note])
def pcb(d, outdir, sch_root):
    import pcbnew
    b = pcbnew.BOARD()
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
def main(argv):
    with_pcb = "--pcb" in argv
    which = [a for a in argv if not a.startswith("--")] or ["vehicle", "remote"]
    nora_lib.write_libs()
    if "vehicle" in which:
        check_vehicle_outline()
    for d in [{"vehicle": vehicle, "remote": remote}[w]() for w in which]:
        outdir = os.path.join(HERE, d["name"]); os.makedirs(outdir, exist_ok=True)
        if with_pcb or not os.path.exists(os.path.join(outdir, d["name"] + ".kicad_pro")):
            write_project(outdir, d["name"])
        d["parts"] += [mk(f"H{i+1}", "MH", "M3", {}, xy, group=d["groups"][0][0]) for i, xy in enumerate(d["holes"])]
        root = write_schematic(os.path.join(outdir, d["name"] + ".kicad_sch"), d["name"], d["title"], d["parts"], d["flags"], d["groups"],
                               notes=d["notes"], rev=d["rev"], date=SCH_DATE)
        bom(d, outdir)
        print(d["name"], "parts:", len(d["parts"]), "schematic:", d["name"] + "/" + d["name"] + ".kicad_sch")
        if with_pcb:
            if any(p.pos is None for p in d["parts"]):
                raise SystemExit(f"{d['name']}: no board placement yet, so no PCB")
            path, missing = pcb(d, outdir, root)
            print(d["name"], "pcb:", path, "unassigned pads:", missing)
SCH_DATE = "2026-12-11"
if __name__ == "__main__":
    main(sys.argv[1:])
