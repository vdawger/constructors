# PCBs

KiCad projects for the vehicle (controllable base) and remote boards. `gen.py` is the source: its pin maps own the netlist, `drawings.py` draws it, and `placement.py` says where each base board part sits, using the CAD's own dimensions. Change those files, not the KiCad files.

```bash
bash pcb/ci.sh
```

`ci.sh` regenerates both schematics and runs KiCad's electrical check. It then checks that the wires match the pin maps, that each routed board passes every design rule with nothing unconnected, and that parts still sit where the generator puts them. It fails if the committed files differ from the generator output.

## Changing a board

The routed `.kicad_pcb` files are committed, because the router gives a different result every time. After a change to parts, pins or placement, place and route again. This needs KiCad's own Python and [Freerouting 1.9.0](https://github.com/freerouting/freerouting/releases/tag/v1.9.0), and opens a router window for about a minute:

```bash
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
$KPY pcb/gen.py --pcb vehicle
FR_JAR=~/code/freerouting-1.9.0.jar $KPY pcb/route.py pcb/vehicle/vehicle.kicad_pcb
```

`gen.py --pcb` stops if a part sits where a motor, cell, clip or gear needs the room. `route.py` retries until every connection closes.

## Ordering from JLCPCB

```bash
python3 pcb/jlcpcb.py
```

It refuses to write anything unless the board passes the checks above. The files land in `pcb/jlcpcb/` (not committed): one Gerber zip, one BOM and one placement file per board.

Order settings for both boards: 2 layers, 1.6 mm (the base board is a structural part, so not thinner), **ENIG** finish (flat pads under the radio module and the contacts), Standard PCBA (both the radio module and the remote's battery holder are "Standard Only" at JLCPCB).

| | Base board | Remote |
| --- | --- | --- |
| Solder mask, print | any, white print | **black mask, white print** (stored in the board file too) |
| Assembly side | top | **both sides** |
| Reflow order | one pass | **front first (buttons and lights), then back with the radio and battery holder facing up** |

Put the remote's reflow order in the order notes. u-blox advises against reflowing its module upside down and allows two passes at most (integration manual R03, 5.3.1), and the holder is the heaviest part on the board. The front parts go through both passes. JLCPCB rates the module MSL 5 and requires X-ray inspection for it.

Before paying, check in JLCPCB's placement preview:

- **Every part the script lists faces the right way.** It prints what to look for on each one. KiCad and JLCPCB draw some parts turned differently, and the difference belongs to the JLCPCB part number, not the package.
  - Until all of them have been seen, the placement file is named `_cpl_UNCHECKED.csv`. That file is for the preview only; do not pay with it.
  - When a part looks right, put the date in `turn_seen` in [`components/audit.csv`](components/audit.csv). When it looks wrong, correct `turn`, export and upload again, then look once more.
  - "It lines up with its pads" is not enough. Capacitors, LEDs, diodes, the battery clips and the CH button line up just as well when reversed. Check the mark, the back plate or the knob.
  - `jlc_pads` and `jlc_origin` in `audit.csv` hold pad positions from JLCPCB's own drawing of a part. The script puts that drawing where the order file says and stops if its pads miss ours, on either side of the board. It cannot see a mark, a knob or a back plate, so it does not replace the preview.
  - Do not work a turn out from a STEP file, or copy it from a list for the package. That is how the three 220 µF capacitors came out reversed ([why](#why-the-capacitors-were-reversed-2026-12-27)).
- **Bottom-side parts sit on their pads.** Turns on the back are counted as seen from below. `jlcpcb.py` works them out and checks them, but the remote is the first two-sided board, so look at every part on its back.
- **The radio module is on both orders** (see [Radio modules](#radio-modules)).
- **Via covering.** Keep the default covered (tented) vias: the motor drivers' heat vias sit beside the solder area.
- **Reflow temperature.** Tell JLCPCB the remote's amber LED data sheet recommends 240 ± 5 °C for 6 s. The battery holder is PA9T and sold for high-temperature reflow, but its drawing gives no peak temperature.
- **Tall contacts.** PG5 and PG6 stand 12 mm on a 2 mm foot. Ask JLCPCB to confirm it can place them upright.
- **Rear-edge parts.** The four LEDs hang 0.2 mm over the edge and the two switches sit on it, so JLCPCB may ask to add a rail there. That is fine if it snaps off cleanly.

### Radio modules

Both boards use the u-blox **NORA-B206-00B** (C42859754, nRF54L15). It has the same pads and pins as the NORA-B226 it replaces.

- **Stock is thin.** On 2026-12-28 JLCPCB showed 63 and LCSC showed 0. Reserve the modules before placing the order. If they are gone, NORA-B216 and NORA-B226 fit the same pads.
- **Buy spares.** JLCPCB asks for extra pieces to cover assembly losses.

#### Remote transmit power and the FCC condition

- **Firmware must hold the remote at -4 dBm or less.** FCC rules exempt a transmitter of 1 mW or less at any distance from the body (47 CFR 1.1307(b)(3)(i)(A)), counted with its tolerance. At the ±2 dB listed for this chip family, 0 dBm could reach 1.6 mW and -4 dBm stays near 0.6 mW. Confirm it with a conducted measurement.
- **This does not settle the module's grant.** FCC ID XPYNORAB2 asks for 1.5 cm between the antenna and people, and a finger on the remote is closer. u-blox or a certification body has to confirm how to cover that before the remote is sold.
- Label both products "Contains FCC ID: XPYNORAB2".

Not on the order: the motors (they clip in without solder), the four front motor contacts, which a 4WD board needs, and the remote's SWD pads, which are bare copper.

## Status (2026-12-28)

- **Base board v0.5:** routed, all checks pass. Only the radio module's part number changed; its pads are identical, so the tracks were kept. Not ordered, built or powered.
- **Remote v0.5:** re-placed and re-routed with parts on both sides, all checks pass. Not ordered, built or powered.
- **Found on 2026-12-28:** JLCPCB draws NORA-B206 a quarter turn from ours and centred 0.95 mm away, and draws U1 half a turn from ours. The order files had 0° and 270° for them; they now have 90° and 180°.
- **Found while placing the base board:**
  - The battery clip footprint held the clips 2.3 mm too far apart, so a cell would have sat loose against its spring. They now follow the data sheet.
  - The slide switch's side tabs would have hung over the board edge.
  - No part may sit on the thin strip beside a motor-clip slot, so the three channel LEDs are below it and the power LED is past it. The CAD stops if one does.
- **Not checked:** no signal or antenna measurements. Every part was compared with its data sheet ([`components/audit.csv`](components/audit.csv), 2026-12-27), not with JLCPCB's own footprints.

### Why the capacitors were reversed (2026-12-27)

JLCPCB's preview showed C1, C2 and C5 turned 180°. The board was right: pad 1, the printed + and the nets all agree with the data sheet. Only the placement file was wrong.

- **First mistake (2026-12-22):** the script turned every `CP_Elec` part by 180° as "general practice" for the package. The part itself was never looked up.
- **Second mistake (2026-12-24):** a review found two other 6.3 mm capacitors that need 0°, and another project that measured both directions among electrolytics. The value was marked as disputed but left at 180°.
- **Why nothing caught it:** design-rule and netlist checks compare the board with itself. They never see how JLCPCB draws a part. The script only printed a warning and wrote an ordinary-looking order file.
- **Why most turns were never confirmed:** a data sheet cannot settle them, because the zero angle is JLCPCB's own choice. Only its part drawing or its preview shows that. The drawing lookup was not permitted, and no preview had been done.
- **What stops it now:** [`audit.py`](audit.py) fails CI when a part, part number or footprint has no reviewed row in `components/audit.csv`, and an unseen turn shows in the order file's name.

## Defaults taken in the base board schematic (Will to confirm)

These follow the research recommendations; each is a one-line change in `gen.py`, followed by a new route.

1. LED colours: green power LED, amber channel LEDs (AlInGaP, about 2 V, so they stay lit as the pack sags).
2. Rsense 0R47 on every bridge (about 0.43 A each, about 1.3 A worst case for three stalled motors).
3. No Hall sensor (Will, 2026-12-22): there is no add-on detection.
4. NORA-B206 on both boards (Will, 2026-12-28); see [Radio modules](#radio-modules).
5. U3 bridge B is unused (inputs grounded, outputs open).
6. 2WD now, 4WD later on the same board (2026-12-11): the front motor contacts are wired in parallel with the rear ones and are not fitted on a 2WD build. A 4WD build fits them (PG7–PG10) with C23 and C24, and changes R2/R3 to 0R22 rated 0.5 W: the driver's highest trip voltage puts 0.26 W in each. Why: [`../docs/v0.5.md`](../docs/v0.5.md) B2.

7. U1 is a 3.0 V TPS7A2030, not a 3.3 V part (Will, 2026-12-24), so three NiMH cells keep the radio rail steady. D1 sits in front of it, so the rail follows the pack below about 3.3 V. Its `EN` pin is tied to its input. Do not power the 3.0 V rail from the debugger with the battery off: the regulator has no reverse blocking.

## Remote

The front face carries only the buttons and lights; `gen.py` stops if anything else is placed there. Everything else is on the back, inside the wooden case. [`../docs/remote-options.md`](../docs/remote-options.md) has the part research.

- **Radio:** centred on the front edge, antenna end flush with it. Only the small antenna area is free of copper, on both layers. The front layer under and beside the module carries no tracks, so its ground stays whole.
- **Battery holder:** MYOUNG BH-AAA-B5AA001 (C964881), 2×AAA, placed by JLCPCB. Its four terminals are separate and its cells face opposite ways; the board joins them in series. The + and - are printed beside each terminal. Its one peg is 0.9 mm long, so it stays inside the 1.6 mm board, but the hole shows on the front.
- **Power switch:** MSK12C02 (C431540), the same side switch as the base board. It is reached through a notch in the front wall; sliding it left, seen from the front, turns the remote on. It is rated 50 mA, and the remote is estimated at about 20 mA.
- **SWD:** six bare pads (J6) between the radio and the battery holder, in TC2030 pin order. Lift the board out of the case to reach them.

Open:

1. Bench checks: LED brightness at 470 Ω on a half-used pack, and the module's GPIO drop at 2–3 mA.
2. Antenna range with the plywood wall round it. u-blox asks for 10 mm to the case; here the wood is about 1 mm away.
3. Try the switch with a fingernail in the notch before cutting many cases.

## History

The v0.3 boards were completed on the frozen bot box and recovered here as KiCad files only. Requirements added by v0.4.1 (2026-12-07), superseded by v0.5:

- Power LED (green), 3 channel LEDs (amber), CH button and power switch move to the board's **+y long edge**, side-facing, within 0.5 mm of the edge, at 9.0, 13.0, 17.0, 21.0 mm (LEDs), 26.0 mm (button) and 33.5 mm (switch) from the board's rear edge. They face out through the left plywood side wall via 3 mm light pipes and printed actuators; no daughterboard.
- Candidate parts: side-view 1206 LEDs (Lite-On LTST-S270KGKT green, LTST-S270KSKT-class amber), side-push SMD tact switch (Panasonic EVQ-P7J01P class), side-actuated SMD slide switch (C&K PCM12SMTR; it only drives the AO3401A soft-power gate).
- Keep-out at that edge: board x 5 to 37.5 mm, from the board edge to 3 mm beyond it, up to 4.4 mm above the board top.
- The battery is now a 2×2 AA stack in a cradle in front of the board (x 3 to 35 mm in vehicle coordinates); two pack wires come up to the board.

Details: `../docs/v0.4.1-wood.md`.

Remote changes from v0.3 (2026-12-09):
- The board is the remote's top face, 100 × 56 mm (still in the cheapest ≤ 100 × 100 price tier), corner radius 8, M3 holes at (±42, ±20).
- Buttons are C&K PTS645-class 6 × 6 mm SMD tactile switches with a tall round actuator, pressed directly by a finger. They are SMD so that no pins come through under the battery holder.
- J1 (JST-PH battery jack) is replaced by BT1, a Keystone 2462 2×AA holder with PC pins on the bottom side. The MPD BC2AAAPC, a 2×AAA holder, replaced it on 2026-12-24, and the SMD BH-AAA-B5AA001 replaced that on 2026-12-28.
- Eight routed slots (`remote_slots()`) take the shell walls' tabs. The silkscreen (`remote_silk()`) carries the labels, rings, arrows and hazard stripes. The mask was yellow until 2026-12-28; it is now black with white print.
- Why: no caps, top plate or battery wires to make, and the shell is reduced to a base and four walls. Shell fit: `../docs/v0.5.md` B12.
