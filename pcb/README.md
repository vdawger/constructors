# PCBs

KiCad projects for the vehicle and remote boards.

Nothing was recovered onto this Mac. The v0.3 boards were completed on the frozen bot box (`/workspace/rokenbox`): both schematics passed ERC (0 errors, 0 warnings) and both boards were routed with 0 DRC violations and 0 unconnected pads. Gerbers, drill files, BOM, CPL, and ERC/DRC reports were generated there and still need to be regenerated.

Intended contents:

- Vehicle PCB, 40 × 56 mm — u-blox NORA-B226, HT7533-1 LDO, 2× DRV8833
- Remote PCB, 100 × 46 mm — Raytac AN54LQ-P05, 2×AA direct, 4.7 µH L1, eight tact switches, four LEDs, Tag-Connect SWD

Requirements added by v0.4.1 (2026-12-07), for the regenerated vehicle board:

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
