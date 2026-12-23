# PCBs

KiCad projects for the vehicle (skateboard) and remote boards. `gen.py` is the source: its pin maps own the netlist, and `drawings.py` only draws it. `ci.sh` regenerates both schematics, runs KiCad ERC, checks that the wires KiCad reads match the pin maps, and fails if the committed files differ from the generator output. The generator also stops if text or symbols overlap. Change the generator, not the `.kicad_sch` files.

```bash
bash pcb/ci.sh
```

`python3 pcb/gen.py` writes the schematics only. `python3 pcb/gen.py --pcb remote` also places a new board (it needs KiCad's `pcbnew` Python), and `run.sh` does that plus routing and exports.

## Status (2026-12-22)

- **Skateboard v0.5 schematic:** drawn, ERC 0 errors / 0 warnings. 3×AAA in SMT clips, soft power switch, Schottky-isolated radio rail, XC6206P332MR-G, NORA-B226, two DRV8833 (drive on U2, PTO aux on U3 bridge A with its sense into an ADC pin), N20s on pogo contacts, current sensing on every motor channel, and the rear-edge switch, button and side-view LEDs. Part picks follow [`../docs/bom-options.md`](../docs/bom-options.md). No layout yet: `vehicle/vehicle.kicad_pcb` is still the v0.3 40 × 56 mm board and is obsolete.
- **Remote v0.5 schematic:** regenerated from `gen.py` with the in-stock parts from the sourcing research and [`../docs/remote-options.md`](../docs/remote-options.md). Placement and footprints are unchanged, so the shell CAD is unchanged. `remote/remote.kicad_pcb` is still the routed v0.3 board and needs `run.sh remote` before ordering.
- New footprints in `lib/rokenbox.pretty/`: the MYOUNG MY-AAA SMT clip (one 9 × 5 mm pad) and the Lite-On LTST-S270 side-view LED, both from the data sheets in `docs/datasheets/`.

## Defaults taken in the skateboard schematic (Will to confirm)

These follow the research recommendations; each is a one-line change in `gen.py`.

1. LED colours: green power LED, amber channel LEDs (AlInGaP, about 2 V, so they stay lit as the pack sags).
2. Rsense 0R47 on every bridge (about 0.43 A each, about 1.3 A worst case for three stalled motors).
3. No Hall sensor (Will, 2026-12-22): there is no add-on detection.
4. NORA-B226 stays; LCSC has none, so it is consigned from DigiKey or swapped for NORA-B206/B216 on a first run.
5. U3 bridge B is unused (inputs grounded, outputs open).
6. 2WD now, 4WD later on the same board (2026-12-11): front motor pads M4/M5 sit in parallel with M1/M2, not fitted on a 2WD build. A 4WD build solders the front motors there and changes R2/R3 to 0R22. Why: [`../docs/v0.5.md`](../docs/v0.5.md) B2.

Placement inputs from the CAD ([`../cad/params.py`](../cad/params.py)): cell positions `V05_CELL_X` (all three behind the PTO at a 12 mm pitch for the 11 mm clips), the PTO gear slot at `V05_PTO_X`, the radio module `V05_RADIO_BOX` on the right-hand long edge with its antenna outward, the axle-block and aux-cradle peg holes from `skate.block_pegs()`, and the drive-motor clip latch slots from `v05_latch_slots()` (already in `gen.py`'s vehicle board as routed slots). `skate.check_antenna` stops the CAD build if a tall part comes within 10 mm of the antenna. Still to place: the motor pads beside each motor's tail.

## Remote: parts from the research, and what is still open

[`../docs/remote-options.md`](../docs/remote-options.md) has the options. Taken in `gen.py`: the SMD MSS12C02LS-BB2.0 power switch, XL-1608SYGC-06 (green) and XL-1608UYC-06 (amber) LEDs through 470 Ω, and KH-6X6X7H-STM 7 mm buttons. The buttons' land pattern (±3.975 × ±2.25 mm) matches the PTS645 footprint, so the footprint and shell are unchanged.

Open:

1. Power switch: MSS12C02LS-BB2.0 (C3008585, 51 k stock, about $0.07), SMD so JLC places it and nothing is hand-soldered. Footprint `lib/rokenbox.pretty/SW_SPDT_Shouhan_MSS12C02LS` is drawn from the data sheet land pattern; the knob is 3.9 mm above the board, against 8.7 mm for the old C&K part. Check the knob feel on a sample.
2. Keystone 2462 footprint: `lib/rokenbox.pretty/BatteryHolder_Keystone_2462_2xAA` follows the rev K drawing (terminals 14.50 mm, Ø3.50 locating holes 15.00 mm apart). The holder is hand-soldered, so it is left out of the JLC BOM.
3. Bench checks: LED brightness at 470 Ω on a half-used pack, and the module's GPIO drop at 2–3 mA.

## History

The v0.3 boards were completed on the frozen bot box and recovered here as KiCad files only. Requirements added by v0.4.1 (2026-12-07), superseded by v0.5:

- Power LED (green), 3 channel LEDs (amber), CH button and power switch move to the board's **+y long edge**, side-facing, within 0.5 mm of the edge, at 9.0, 13.0, 17.0, 21.0 mm (LEDs), 26.0 mm (button) and 33.5 mm (switch) from the board's rear edge. They face out through the left plywood side wall via 3 mm light pipes and printed actuators; no daughterboard.
- Candidate parts: side-view 1206 LEDs (Lite-On LTST-S270KGKT green, LTST-S270KSKT-class amber), side-push SMD tact switch (Panasonic EVQ-P7J01P class), side-actuated SMD slide switch (C&K PCM12SMTR; it only drives the AO3401A soft-power gate).
- Keep-out at that edge: board x 5 to 37.5 mm, from the board edge to 3 mm beyond it, up to 4.4 mm above the board top.
- The battery is now a 2×2 AA stack in a cradle in front of the board (x 3 to 35 mm in vehicle coordinates); two pack wires come up to the board.

Details: `../docs/v0.4.1-wood.md`.

Remote changes (2026-12-09), in `gen.py` but not yet in the routed board files under `remote/`. Re-place, re-route and regenerate gerbers, BOM and CPL with `run.sh remote` before ordering.
- The board is the remote's top face, 100 × 56 mm (still in the cheapest ≤ 100 × 100 price tier), corner radius 8, M3 holes at (±42, ±20).
- Buttons are C&K PTS645-class 6 × 6 mm SMD tactile switches with a tall round actuator, pressed directly by a finger. They are SMD so that no pins come through under the battery holder.
- J1 (JST-PH battery jack) is replaced by BT1, a Keystone 2462 2×AA holder with PC pins on the bottom side (`Battery:BatteryHolder_Keystone_2462_2xAA`).
- Eight routed slots (`remote_slots()`) take the shell walls' tabs. The silkscreen (`remote_silk()`) carries the labels, rings, arrows and hazard stripes. Order a yellow mask; JLCPCB's FAQ lists white silkscreen on yellow while its colour guide lists black, so check the order page.
- Why: no caps, top plate or battery wires to make, and the shell is reduced to a base and four walls. Shell fit: `../docs/v0.5.md` B12.
