# Cost per building block (v0.5, rough, conservative)

How components and packs are sold: [kits.md](kits.md).

Status 2026-12-10: desk estimates in USD, not quotes. Nothing has been ordered. The lines most likely to move are the JLCPCB extended-part fees, the two radio modules, shipping, and US import duty on assembled boards. [Lookups still owed](#lookups-still-owed) lists what to price on JLCPCB and DigiKey to firm these up.

## Basis

- **MOQ 1:** the price of building one of each block. JLCPCB assembles at least 2 boards (and makes at least 5 bare PCBs), so one board's MOQ-1 price is the whole order. The "per board, 2 built" column splits that order across both boards.
- **Builder's own work:** builders cut their own wood and print their own parts, so laser and printer time are free. They buy their own screws and nuts, and bring their own AAA cells (3×AAA in the vehicle, 2×AAA in the remote), so the cells are left out.
- **Plywood:** 3 mm birch at $3.00 per 300 × 300 mm sheet, the pack price at the high end (packs of 20 run about $1.80 a sheet, and single sheets about $5). Every kit is laid out on 300 × 300 sheets (`reports/laser.json`, written by [`build.py`](../cad/solidcraft/build.py) `laser`). A vehicle kit is charged its whole sheets even when the last one is only part used.
- **Printed parts:** solid volume from the STLs at full density. PLA is $25/kg and TPU $35/kg. Real prints use less because of infill.
- **Hardware, each, at pack prices:**
  - M3 pan-head screw $0.12; M3 nylon-insert lock nut $0.10; M3 hex nut $0.06.
  - A cut length of M3 threaded rod $1.00.
  - 623ZZ bearing $0.90; GT2 6 mm 220 mm closed belt $2.50.
  - N20 6 V gearmotor $7.00 (generic metal-gear; a Pololu micro metal gearmotor is about $24).
- **Counts** come from the models: pivot hardware from `reports/hardware.json`, and leadscrews, bearings, belts, motors and cell clips from the bodies in each design.
- **Not included:** tools, the printer and laser, the SWD programmer, and the one-time FCC testing ([architecture](architecture.md#cost-per-set-v03-estimates-aluminum-chassis-still-in-the-vehicle-total)).

## Summary

| Block | MOQ 1 | Per board, 2 built | What drives it |
| --- | ---: | ---: | --- |
| Skateboard, wheeled, with assembled PCB | **$174** | $103 | JLCPCB order $142 (2 boards), three N20s $21, two belts $5 |
| Track set | about $0.60 | | Two printed TPU bands. They slip over the standard wheels, so any skateboard becomes tracked with no other parts |
| Remote, with assembled PCB | **$110** | $57 | JLCPCB order $106 (2 boards) |
| Loader | **$11** | | 2 sheets $6, 10 screws, 8 lock nuts, leadscrew, 623 bearing |
| Dump truck | **$9** | | 1 sheet, 3 rod lengths (hinge, tailgate, leadscrew), bearing |
| Garbage truck | **$8** | | 1 sheet, 2 rod lengths, bearing |
| Forklift | **$7** | | 1 sheet, 2 rod lengths (upright screw, PTO screw), bearing |
| Grabber head (on a forklift) | **$4** | | 1 sheet, 4 screws, 2 lock nuts, 2 rubber bands. Bolts to the forklift's carriage |
| Grabber, without a forklift | **$11** | | Forklift base plus the head |
| Platform | **$3** | | 1 sheet: a 160 mm square leaves only offcuts |
| Ramp | **$3.25** | | 1 sheet plus glue |
| Pylon (2 short blades + foot) | **$0.50** | | 4 % of a sheet |
| Crate | **$0.75** | | 17 % of a sheet plus glue |
| Playground starter kit | **$9** | | 3 sheets: 1 platform, 2 ramps, 12 blades, 8 feet, 8 blocks, crate ([playground](playground.md#parts)) |

A first full set (wheeled skateboard, remote, one of each add-on, a platform, a ramp and two pylons) comes to about **$330** at MOQ 1, or about $315 if both boards are ordered in one shipment. The second set, built on the spare boards from that order, costs about **$85** more: motors, belts, wood, filament and hardware.

## Assembled PCBs from JLCPCB

Economic PCBA, top side only, 2 boards. The vehicle board must be regenerated for v0.5 first: [`pcb/gen.py`](../pcb/gen.py) still describes the v0.3 40 × 56 mm board with JST ports, so its parts list below is the v0.5 intent from [v0.5](v0.5.md) B1–B5 and the [PCB README](../pcb/README.md).

| Line | Vehicle | Remote |
| --- | ---: | ---: |
| 5 bare PCBs, 2 layers, 1.6 mm | $12 (111.6 × 54.1 mm, over the 100 × 100 price tier) | $8 (100 × 56 mm, yellow mask, 8 routed slots) |
| Setup + stencil | $9.50 | $9.50 |
| Extended-part feeder fees, $3 per part type | $30 (10 types) | $15 (5 types) |
| Hand soldering (through-hole parts) | $3.50 (cell clips) | $3.50 (2×AAA holder) |
| SMT joints | $0.70 | $0.70 |
| Parts for 2 boards | $36 | $29 |
| Global sourcing of the module | $5 | $5 |
| Shipping to the US | $20 | $20 |
| Import duty, placeholder | $25 | $15 |
| **Order total** | **$142** | **$106** |

- **Vehicle parts per board, $18:** NORA-B226 $8, 2× DRV8833 $3, six AAA cell clips $2.40, side-push button and side slide switch $1.50, four side-view LEDs $0.60, LDO, FETs and passives $2.50.
- **Remote parts per board, $14.50:** Raytac AN54LQ-P05 $7, MPD BC2AAAPC 2×AAA holder $3.50, eight PTS645 tall buttons $2, slide switch $0.50, inductor, LEDs, FET and passives $1.50.
- **Both boards in one order:** one shipment and one duty line, about $232 for 2 vehicle and 2 remote boards, instead of $248 ordered apart.
- **The motors are not on the JLCPCB order.** The three bare-lug N20s clip down onto SMD pogo contacts (BWCD-L5.0W2.0H2.5, LCSC C2826549, 2 per motor, 10 per 4WD board: 8 × C2826549 at about $0.04 and 2 × tall YTC1P-8535-01, C5221289, at about $0.10 for the aux motor; two extended part types) that JLCPCB places, so the builder solders nothing on the motors (decision 2026-12-13).

## One-time purchases at MOQ 1

Most hardware is sold in packs, so a first build pays for more than it uses. The extra makes several more vehicles.

| Pack | About | Covers |
| --- | ---: | --- |
| M3 pan-head screw and lock nut assortment (8–25 mm) | $15 | All screws and nuts for a full set |
| M3 threaded rod, 1 m | $5 | All leadscrews and hinge rods |
| 623ZZ bearings, 10 | $8 | 10 add-ons |
| GT2 6 mm 220 mm closed belts, 5 | $10 | 2 skateboards |
| N20 gearmotors: 3× 50:1 (one motor everywhere) | $21 | 1 skateboard (counted in the table above) |
| 3 mm birch plywood, 20 sheets | $36 | A full set uses about 10 |
| PLA 1 kg, TPU 1 kg | $25 + $35 | A full set uses about 165 g PLA and 18 g TPU |

## Lookups still owed

Will to price these, then replace the estimates above.

**JLCPCB (instant quote and PCBA quote):**

1. Bare PCB, 2 layers, 1.6 mm FR-4, HASL lead-free, qty 5:
   - 111.6 × 54.1 mm, green;
   - 100 × 56 mm, yellow mask with black silkscreen, with 8 internal routed slots.
2. Economic PCBA, qty 2, top side: setup fee, stencil fee, and the feeder fee per extended part type.
3. Basic or extended, and unit price, for:
   - C50506 DRV8833PWPR, C14289 HT7533-1, C15127 AO3401A;
   - C45783 22 µF 0805, C57112 10 nF, C23630 2.2 µF;
   - C318884 TS-1187A.
4. An LCSC part number, basic or extended, and a price for each new v0.5 part:
   - side-view green and amber LEDs (Lite-On LTST-S270KGKT / LTST-S270KSKT class);
   - side-push tact switch (Panasonic EVQ-P7J01P class);
   - side-actuated slide switch (C&K PCM12SMTR);
   - AAA cell clips (Keystone 92 class, 6 per board, or a 3×AAA holder);
   - 6 × 6 mm tall SMD tact switch (C&K PTS645SL70SMTR92 class);
   - MPD BC2AAAPC 2×AAA holder;
   - 4.7 µH 0603 inductor (≥ 300 mA).
5. Global sourcing price, with JLCPCB's fee, for NORA-B226-00B and AN54LQ-P05, qty 2 each.
6. Checkout: DHL or cheapest tracked shipping to the US, and the tariff or duty line, for one order holding both boards.

**DigiKey (US):**

1. NORA-B226-00B, qty 1 and 2.
2. Raytac AN54LQ-P05 (marketplace 3271-AN54LQ-P05-ND), qty 1 and 2.
3. MPD BC2AAAPC, Keystone 92, LTST-S270KGKT, LTST-S270KSKT, EVQ-P7J01P, PCM12SMTR and PTS645SL70SMTR92 LFS, qty 2 each, as a check on the LCSC prices.
4. A 6 V N20 gearmotor at 50:1, qty 1, generic and Pololu, to bound the motor line.
