from typing import Dict, List, Sequence, Tuple

Row = Tuple[str, str, object, str]


def skateboard_hardware() -> List[Row]:
    return [
        ("N20 gearmotor 6 V 100:1, 3 mm D-shaft, 12 x 10 mm gearbox", "generic N20 (no single maker part number; check 120 rpm / ~1.75 kg-cm stall)", 2, "drive, one per side"),
        ("M1.6 x 3 screw", "ISO 7045 M1.6x3", 4, "N20 gearbox face to drive pod"),
        ("GT2 closed-loop belt 200 mm, 6 mm wide, 100 T", "generic GT2-200-6 closed loop", 2, "rear-to-front link, 1:1"),
        ("623ZZ bearing 3 x 10 x 4", "623ZZ (any maker)", 2, "belt tensioner idler"),
        ("LEGO wheel 30.4 x 20 with tire", "LEGO 56145c02 (rim 56145 + tire)", 4, "BrickLink IDs; verify tire fit on the printed hub"),
        ("LEGO Technic axle 7L", "LEGO 44294", 4, "one per wheel"),
        ("M3 x 20 pan head + M3 nut", "ISO 7045 M3x20 + ISO 4032 M3", 5, "drive pod through lower wall and belt spine"),
        ("M3 x 16 pan head + M3 nut", "ISO 7045 M3x16 + ISO 4032 M3", 2, "front bearing block clamp"),
        ("M3 x 12 pan head + M3 nylock", "ISO 7045 M3x12 + DIN 985 M3", 2, "tensioner pivot (friction clamp)"),
        ("M3 x 10 pan head + M3 nylock", "ISO 7045 M3x10 + DIN 985 M3", 2, "tensioner bearing axle"),
        ("M3 x 8 pan head + M3 nut", "ISO 7045 M3x8 + ISO 4032 M3", 4, "deck to printed corner blocks (removable deck)"),
        ("M3 x 6 pan head + M3 nut", "ISO 7045 M3x6 + ISO 4032 M3", 2, "4xAA holder to base plate"),
        ("M3 hex nut (captive)", "ISO 4032 M3", 8, "front + rear flange nut plates"),
        ("M3 x 14 nylon standoff F-F + 8 x M3 x 5", "generic nylon standoff", 4, "vehicle PCB"),
        ("M2 x 6 self-tapping screw", "generic (PT/plastite style)", 4, "wheel hub retention through the 1.8 mm radial hole (or 1.6 mm pin)"),
        ("4xAA side-by-side holder", "UNKNOWN: pick one that fits 58 x 62.7 x 16 mm (verify)", 1, "envelope from params.BATT"),
        ("Vehicle PCB v0.3 (NORA-B226, 2x DRV8833, JST-PH 6-pin x2)", "see pcb/README.md", 1, "unchanged electronics"),
        ("JST PH 6-pin PCB header", "JST B6B-PH-K-S (top) or S6B-PH-K-S (side)", 2, "front + rear add-on ports"),
        ("Baltic birch plywood 3.0 mm, B/BB, 300 x 300 mm", "generic; measure actual thickness", "see sheets", "laser-cut frame and deck"),
        ("PVA wood glue", "e.g. Titebond II", 1, "tab-and-slot joints"),
    ]


def actuator_hardware(rod_mm: float) -> List[Row]:
    return [
        ("N20 gearmotor 6 V 50:1, 3 mm D-shaft", "generic N20, same motor as the drive motors (one motor everywhere)", 1, "aux motor on U3 via JST-PH MOT_A/MOT_B"),
        ("M1.6 x 3 screw", "ISO 7045 M1.6x3", 2, "N20 face to drive block"),
        (f"M3 threaded rod, cut to {rod_mm:.0f} mm", "DIN 976-1 M3 A2 stainless", 1, "leadscrew, 0.5 mm lead (self-locking)"),
        ("623ZZ bearing 3 x 10 x 4", "623ZZ", 1, "screw thrust bearing in the drive block"),
        ("M3 brass hex nut", "DIN 934 M3 brass", 1, "carriage leadscrew nut (brass for lower friction)"),
        ("M3 hex nut", "ISO 4032 M3", 1, "captured in the printed coupler"),
        ("M3 nylock nut", "DIN 985 M3", 1, "jam nut clamping the 623ZZ inner race"),
        ("M3 x 8 countersunk + M3 nut", "DIN 7991 M3x8 + ISO 4032 M3", 4, "drive and tail blocks through the saddle into nut traps"),
        ("Microswitch, hinge lever, 3 A", "Omron D2F-L", 2, "end-of-travel, in series with the motor"),
        ("Schottky diode 1 A 40 V", "1N5819", 2, "bypass across each limit switch (reverse drive out of the limit)"),
        ("JST PH 6-pin housing + 6 crimps", "JST PHR-6 + SPH-002T-P0.5S", 1, "add-on harness"),
        ("Wire 26 AWG, 6 cores, ~250 mm", "generic", 1, "harness"),
        ("LEGO Technic pin without friction", "LEGO 3673", 4, "locates the saddle in the deck Technic holes"),
        ("M3 x 12 pan head", "ISO 7045 M3x12", 4, "flange: add-on plate + end wall into the vehicle nut plate"),
        ("M3 x 8 self-tapping or machine screw", "ISO 7045 M3x8", 2, "link to carriage boss (2.5 mm pilot)"),
    ]


def loader_hardware() -> List[Row]:
    return [
        ("ID resistor 4.7 kOhm 1 % 0.25 W", "Yageo MFR-25FBF52-4K7", 1, "ID pin to GND inside the harness"),
        ("LEGO Technic axle 9L", "LEGO 60485", 1, "arm cross shaft, carries both hubs and horn plates"),
        ("LEGO Technic bush 1/2", "LEGO 4265c (or 32123)", 2, "axial stops beside the horn plates"),
        ("M2 x 6 self-tapping screw", "generic", 4, "arm to printed hub"),
        ("M3 x 20 pan head + nylock", "ISO 7045 M3x20 + DIN 985", 2, "O2 leveling-link pivot through tower and spacer"),
        ("M3 x 10 pan head + nylock", "ISO 7045 M3x10 + DIN 985", 4, "P (arm-bucket) and Q (bucket-link) pivots"),
        ("M3 x 8 pan head + nylock", "ISO 7045 M3x8 + DIN 985", 2, "horn plate to actuator link"),
    ]


def dump_hardware() -> List[Row]:
    return [
        ("ID resistor 10 kOhm 1 % 0.25 W", "Yageo MFR-25FBF52-10K", 1, "ID pin to GND inside the harness"),
        ("M3 threaded rod 55 mm + 2 nylock", "DIN 976-1 M3 A2 + DIN 985", 1, "bed hinge through ears and hinge lugs"),
        ("M3 threaded rod 94 mm + 2 nylock", "DIN 976-1 M3 A2 + DIN 985", 1, "tailgate pivot"),
        ("M3 x 8 pan head + nylock", "ISO 7045 M3x8 + DIN 985", 2, "lift lug to actuator link"),
    ]


def table(rows: Sequence[Row]) -> str:
    out = ["| Item | Part number / spec | Qty | Use |", "| --- | --- | ---: | --- |"]
    for item, pn, q, use in rows:
        out.append(f"| {item} | {pn} | {q} | {use} |")
    return "\n".join(out)


def counted(rows: Dict[str, int], note: Dict[str, str]) -> str:
    out = ["| Part | Qty | Notes |", "| --- | ---: | --- |"]
    for k in sorted(rows):
        out.append(f"| `{k}` | {rows[k]} | {note.get(k, '')} |")
    return "\n".join(out)


PRINT_NOTES = {
    "drive_pod_left": "N20 cradle + face screws; bolts through the lower wall",
    "drive_pod_right": "mirror layout (motor behind the axle)",
    "front_bearing_block": "front axle boss",
    "belt_spine_left": "outboard plate: axle bosses + tensioner pivot carry belt tension",
    "belt_spine_right": "",
    "tensioner_arm": "623ZZ swing arm",
    "gear_20T_m1": "module 1.0, cross bore",
    "pinion_10T_m1": "module 1.0, +0.3 shift, D bore",
    "gt2_pulley_20T_cross": "LEGO cross bore",
    "wheel_hub_56145": "LEGO 56145 rim hub",
    "flange_nut_plate": "captive M3 nuts behind each end wall",
    "deck_corner_block": "glued in the corners, M3 nut trap for the deck screws",
    "act_drive_block": "N20 clamp + 623ZZ seat + nut traps",
    "act_coupler_d3_m3": "D-bore + captive M3 nut",
    "act_tail_block": "plain bearing for the screw end",
    "act_carriage": "brass M3 nut pocket, key in the saddle slot",
    "loader_arm_hub": "cross bore; runs in the tower hole, M2 to the arm",
    "loader_horn": "cross bore; 20 mm horn",
    "loader_spacer_o2": "",
    "dump_tailgate_clip": "glued on the tailgate top edge",
    "flanged_bushing_m3": "pressed into every 6.1 mm wood pivot hole",
}
