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

Order settings: 2 layers, 1.6 mm (the base board is a structural part, so not thinner), ENIG finish (flat pads for the radio module and the motor contacts), assembly on the top side. Ask for a yellow remote board if the order page offers white print on it.

Before paying, check in JLCPCB's placement preview:

- **Every polarised or one-way part faces the right way:** LEDs, D1, the three 220 µF capacitors, Q1, Q2, U1, U2, U3, the radio module, both rear-edge switches, and the battery clips (tall back plate toward the board's long edges). KiCad and JLCPCB draw some parts turned differently, and the difference belongs to the JLCPCB part number, not the package. `TURN` in `jlcpcb.py` holds one correction per part with its source, and the script lists every part whose correction is not confirmed. Do not work a correction out from a STEP file: JLCPCB's footprint can be turned relative to its own 3D model. When the preview shows a wrong part, correct its `TURN` entry and export again.
- **Battery clips:** no source gives their rotation, and the two part numbers may differ. The tall plate must sit on the thick printed bar.
- **Both radio modules are on the order**, matched to the ones bought for it (see [Radio modules](#radio-modules)).
- **Via covering.** Keep the default covered (tented) vias: the motor drivers' heat vias sit beside the solder area.
- **Reflow temperature.** Tell JLCPCB the remote's power switch is rated for 250 °C at most.
- **Tall contacts.** PG5 and PG6 stand 12 mm on a 2 mm foot. Ask JLCPCB to confirm it can place them upright.
- **Rear-edge parts.** The four LEDs hang 0.2 mm over the edge and the two switches sit on it, so JLCPCB may ask to add a rail there. That is fine if it snaps off cleanly.

### Radio modules

JLCPCB fits both modules (Will, 2026-12-23) but stocks neither, so get them into its warehouse before placing the assembly order:

1. **Base board, NORA-B226-00B:** try JLCPCB's [Global Sourcing](https://jlcpcb.com/help/article/how-to-use-jlcpcb-global-sourcing-parts-service) first. JLCPCB buys the part itself, so there is nothing to ship. These orders cannot be cancelled once paid.
2. **Remote, AN54LQ-P05:** search Global Sourcing too. DigiKey sells it only through its Marketplace, so it may not be listed. If it is not, buy it and [consign it](https://jlcpcb.com/help/article/how-to-consign-parts-to-jlcpcb): JLCPCB reviews the declared price and gives a Hong Kong address and packing rules, and you pay duty, a refundable VAT deposit and a handling fee.
3. **Buy spares of both.** JLCPCB asks for extra pieces to cover assembly losses but publishes no number for modules, so use the minimum its site shows.
4. **On the BOM page,** pick the module from your own parts if it is not matched automatically. C53023852 is JLCPCB's listing for the remote's module; its stock has not been checked.

Not on the order: the motors (they clip in without solder), the remote's 2×AAA holder (hand-soldered, listed below), and the four front motor contacts, which a 4WD board needs.

## Status (2026-12-24)

- **Base board v0.5:** placed and routed, all checks pass. Not ordered, built or powered.
- **Remote v0.5:** placed and routed, all checks pass. Not ordered, built or powered.
- **Found while placing the base board:**
  - The battery clip footprint held the clips 2.3 mm too far apart, so a cell would have sat loose against its spring. They now follow the data sheet.
  - The slide switch's side tabs would have hung over the board edge.
  - No part may sit on the thin strip beside a motor-clip slot, so the three channel LEDs are below it and the power LED is past it. The CAD stops if one does.
- **Not checked:** no signal or antenna measurements. The footprints and 3D models were compared with the data sheets, not with JLCPCB's own footprints.

## Defaults taken in the base board schematic (Will to confirm)

These follow the research recommendations; each is a one-line change in `gen.py`, followed by a new route.

1. LED colours: green power LED, amber channel LEDs (AlInGaP, about 2 V, so they stay lit as the pack sags).
2. Rsense 0R47 on every bridge (about 0.43 A each, about 1.3 A worst case for three stalled motors).
3. No Hall sensor (Will, 2026-12-22): there is no add-on detection.
4. NORA-B226 stays; see [Radio modules](#radio-modules) for how to get it.
5. U3 bridge B is unused (inputs grounded, outputs open).
6. 2WD now, 4WD later on the same board (2026-12-11): the front motor contacts are wired in parallel with the rear ones and are not fitted on a 2WD build. A 4WD build fits them (PG7–PG10) with C23 and C24, and changes R2/R3 to 0R22 rated 0.5 W: the driver's highest trip voltage puts 0.26 W in each. Why: [`../docs/v0.5.md`](../docs/v0.5.md) B2.

7. U1 is a 3.0 V TPS7A2030, not a 3.3 V part (Will, 2026-12-24), so three NiMH cells keep the radio rail steady. D1 sits in front of it, so the rail follows the pack below about 3.3 V. Its `EN` pin is tied to its input. Do not power the 3.0 V rail from the debugger with the battery off: the regulator has no reverse blocking.

## Remote: parts from the research, and what is still open

[`../docs/remote-options.md`](../docs/remote-options.md) has the options. Taken in `gen.py`: the SMD MSS12C02LS-BB2.0 power switch, XL-1608SYGC-06 (green) and XL-1608UYC-06 (amber) LEDs through 470 Ω, and KH-6X6X7H-STM 7 mm buttons. The buttons' land pattern (±3.975 × ±2.25 mm) matches KiCad's PTS645 pads, which the local KH-6X6X7H-STM footprint keeps.

Open:

1. Power switch: MSS12C02LS-BB2.0 (C3008585, 51 k stock, about $0.07), SMD so JLC places it and nothing is hand-soldered. Footprint `lib/rokenbox.pretty/SW_SPDT_Shouhan_MSS12C02LS` is drawn from the data sheet land pattern; the knob is 3.9 mm above the board, against 8.7 mm for the old C&K part. Check the knob feel on a sample.
2. Battery holder: MPD BC2AAAPC, 2×AAA, so every cell in the kit is AAA (Will, 2026-12-24). `lib/rokenbox.pretty/BatteryHolder_MPD_BC2AAAPC_2xAAA` follows MPD's drawing rev L. The drawing marks polarity on the cradle, not on the pins: check with a meter that the square pad is + before soldering. The holder is hand-soldered from DigiKey, so it is left out of the JLC BOM.
3. Bench checks: LED brightness at 470 Ω on a half-used pack, and the module's GPIO drop at 2–3 mA.

4. BT1's two solder joints come up on the remote's top face and are live with the switch off. Trim them flush and cover them.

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
- J1 (JST-PH battery jack) is replaced by BT1, a Keystone 2462 2×AA holder with PC pins on the bottom side. The MPD BC2AAAPC, a 2×AAA holder, replaced it on 2026-12-24.
- Eight routed slots (`remote_slots()`) take the shell walls' tabs. The silkscreen (`remote_silk()`) carries the labels, rings, arrows and hazard stripes. Order a yellow mask; JLCPCB's FAQ lists white silkscreen on yellow while its colour guide lists black, so check the order page.
- Why: no caps, top plate or battery wires to make, and the shell is reduced to a base and four walls. Shell fit: `../docs/v0.5.md` B12.
