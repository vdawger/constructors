# Board-mounted lug contacts for bare N20 motors (clip-down, no solder)

Goal: JLC solders a contact under each N20 lug; the operator drops the motor into its clip and the lugs land on the contacts. Polarity is fixed by pad position.

## Geometry (from cad/params.py + Pololu drawing, docs/bom/motor-options/docs/micro-metal-gearmotor-dimensions.pdf p4)
- PCB top Z = 10.2 mm (V05_PCB_Z0 8.6 + 1.6); motor axis Z = 15.2 (PCB top + N20_H/2).
- Lugs: flat brass tabs ~0.3 mm thick (thickness estimated), 1.5 mm tall, protruding 1.6-1.8 mm behind the end cap, 6.9 mm apart, centred on the axis height. Tab plane is vertical (thin across the motor).
- Lug bottom edge = axis - 0.75 = **4.25 mm above the PCB top**. A vertical contact from below must reach 4.25 mm and press on a 0.3 x ~1.7 mm edge.
- Bending lugs 90 deg down is not practical (that is an in-plane bend of the tab). The one-time jig alternative is a 90 deg *twist* of each tab so its 1.5 x 1.7 mm face points down (face at ~PCB + 5.05 mm). Fallback only if edge contact proves unreliable.

## Ranked candidates (500 robots: 3 motors x 2 = 6 per robot = 3,000 pcs; 4WD 5 motors = 5,000)
Prices: LCSC, fetched 2026-12-12; JLC "Extended" parts (assumed, the $3 per-order extended fee applies), SMT assembly per JLC part pages.

| Rank | Part | LCSC | Free / working height | Stroke | Force | Current | Plating | Unit @3k | Per robot (6) | 500 robots | Stock | STEP |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | BAT WIRELESS BWCD-L5.0W2.0H2.5 SMD pogo | [C2826549](https://www.lcsc.com/product-detail/C2826549.html) | 5.0 / ~4.25 at the lug (0.75 mm compressed) | ~1.5 mm (body 3.5) | 75 g +-20 | 1.5 A | Au over brass, SS spring | $0.0413 | $0.25 | $124 | 59,370 | yes (EasyEDA, SolidWorks export) |
| 2 | YIYUAN YTC1P-4015-01 SMD pogo | [C5221281](https://www.lcsc.com/product-detail/C5221281.html) | 5.5 / 4.2 (nominal working height = lug height) | 1.5 | 100 g +-20 | 1.5 A | Au 10u" plunger | $0.0757 | $0.45 | $227 | 780 (pre-order needed); JLC "Standard" PCBA only | no |
| 3 | BAT WIRELESS BWCD-L5.5W2.0H3.0 SMD pogo | [C2826550](https://www.lcsc.com/product-detail/C2826550.html) | 5.5 / 1.25 mm compressed at the lug | ~2.0 (assumed) | ~75 g | 1.5 A | Au | $0.0389 | $0.23 | $117 | 3,355 (2WD only, not 4WD) | yes |
| 4 | YIYUAN YTC1P-4020-01 SMD pogo | [C5221284](https://www.lcsc.com/product-detail/C5221284.html) | 6.0 / 4.6 (1.75 of 2.0 mm used at the lug: near bottom-out) | 2.0 | 100 g | 1.5 A | Au | $0.0844 | $0.51 | $253 | 3,280 | yes |

Not ranked:
- Harwin S7051-42R SMT spring finger: 6.0 free, 4.5 working, 4.0 min, 1.2 N, 4 A, Au. 4.25 mm sits near its minimum working height. Not stocked at LCSC; DigiKey price not checked. Datasheet: https://www.harwin.com/products/S7051-42R/
- Xinyangze YZ00615050R / YZR0135-17055-01: right height but $0.18-0.31 and low stock (datasheets kept for reference).
- No Keystone part was needed, so no will@stat-tis.com download.

## Why #1
Cheapest, by far the deepest stock (59k covers 4WD at 500 robots with margin), gold plating, 1.5 A against N20 stall ~0.55 A, and the lug lands near mid-stroke so motor height tolerance (+-0.5 mm) stays inside the stroke.

## Risks / open items
- **Edge contact**: tip dia 0.9 mm presses on a ~0.3 mm lug edge. Lateral (X) misalignment beyond ~+-0.45 mm (tab position tolerance + clip play) slides off. Verify on real Aslong motors; twisting the tabs is the fallback.
- **Retention**: 2 x 75 g push the motor tail up; the clip must hold it without the gearbox rocking. Vibration could cause micro-breaks (brush noise); consider a clip that bears on the can right above the lugs.
- **Polarity**: an N20 can go into the clip rotated 180 deg about its axis, which swaps the lugs and reverses direction. Either key the clip to the end cap, mark the + lug (red dot) on the silkscreen, or add a per-motor direction flag in firmware (zero-cost safety net).
- Lug thickness (0.3 mm) and vertical position are from the Pololu drawing; Aslong parts are not drawn. Measure a sample.
- Basic vs Extended status not confirmed on the JLC site; assumed Extended.

## Current design (2026-12-13)
Chosen: **C2826549, 2 per motor**. Superseded by the compact skateboard on main: body 118 x 60.5, PCB 111.6 x 54.1, motor faces at |y| 26.75 with the gearbox through the wall, M1/M2 end caps 5.5 mm apart (pogo pads 0.9 mm apart), 7 mm wheels, 14 mm tracks, 3xAAA. Pad centres come from pcb/gen.py pogo_layout(). The aux (PTO) motor rides 5.75 mm above a 5 mm pogo tip, so it uses the tall **YIYUAN YTC1P-8535-01 (C5221289)** instead: see "Aux motor contact" below.

## Aux motor contact (2026-12-13): tall pogo
Aux lugs bottom at PCB top + 10.75 mm (PTO_Z 21.7 - 0.75 - 10.2). Need about 12 mm free height for 1 to 1.5 mm of compression, gold, at least 1 A, JLC SMT, about 1,000 pcs (500 robots x 2).

| Rank | Part | LCSC | Free / working / plunger travel | Force | Current | Stock | Price at 1k | At the lug |
|---|---|---|---|---|---|---|---|---|
| **Pick** | YIYUAN YTC1P-8535-01 SMD pogo, same family as the YTC1P-4020 above | [C5221289](https://www.lcsc.com/product-detail/C5221289.html) | 12.0 / 11.0 / 3.5 | 100 g +-20 at 1.0 mm | 1.5 A (LCSC lists 2.5 A) | 2,160 | $0.104 (JLC $0.103) | 1.25 mm compressed (about 125 g per pin), 2.25 mm left |
| 2 | YIYUAN YTC1P-8530-01 | [C5221283](https://www.lcsc.com/product-detail/C5221283.html) | 11.5 / 10.5 / 3.0 | 100 g +-20 at 1.0 mm | 1.5 A | 1,760 | $0.106 | 0.75 mm (about 75 g); works, less margin if the motor sits low |
| 3 | Xinyangze YZ02615125R-01 | [C54799669](https://www.lcsc.com/product-detail/C54799669.html) | 12.5 / 11.0 / n.a. | not read from the drawing | 1 A | 330 | $0.465 | 1.75 mm; stock too thin and 4.5x the price |
| 4 | kinghelm KH-PG2011005-DZ | [C2842935](https://www.lcsc.com/product-detail/C2842935.html) | 11 mm class, no working height or force published | n.a. | 1 A | 995 | about $0.17 at 2k | Not enough data to design with |

Other tall pins are through-hole (Xinyangze YZP0462-15110-01, 11 mm, working 7.3; YZP0354-20100-01, 10 mm, working 6.3: both too short when working) or out of stock (YTC1P-8540-01, 11.5 working; YTC1P-8525, 8020 and 8025 are shorter).

Pick: same vendor and flange as the YTC1P-4020 (D2.0 SMD flange, 2.3 mm round pad per the EasyEDA footprint), the most stock of any pin that reaches 10.75 mm with margin; 2,160 in stock covers 1,000 pcs twice. Motor height tolerance of +-0.5 mm keeps compression between 0.75 and 1.75 mm of 3.5 mm.

Files: datasheet listed in docs/datasheets/sources.csv (category contacts; one sheet covers the whole YTC1P series). STEP step/C5221289_YTC1P-8535-01_datasheet-model.step is built from the datasheet drawing (flange D2.0 x 0.5, barrel D1.5 to 8.5, plunger D0.9 to 12.0), because the vendor 3D model is behind a bot check. Footprint pcb/lib/rokenbox.pretty/Pogo_YTC1P-8535-01.kicad_mod.

Risks: a 12 mm pin on a 2 mm SMD flange takes the 125 g push per pin and any sideways lug drag at the solder joint (about 11 mm lever), so pull-test the first boards. JLC lists it as Extended; check the PCBA quote for tall parts. Lugs are edge contacts, as with the short pogos.

## Widened base, first study (V05_WIDEN = 2.5 mm per side; superseded, numbers below are from that study)
- Body footprint: 118 x 68 mm -> **118 x 73 mm**. PCB: 111.6 x 61.6 mm -> **111.6 x 66.6 mm**.
- M1/M2 (and M4/M5) end-cap gap: 0.5 mm -> **5.5 mm**. Motor face Y 24.25 -> 26.75. Walls, wheels, clips, axles and the radio box move out with the motors, so face-to-wall gap (6.75 mm) and drive-hub length (9.75 mm) are unchanged.
- 2.5 mm is the larger of: leads turned sideways at the cap (2.0 mm per motor) and pogo lug contacts with 2.4 mm pads (2.3 mm per motor), rounded up to 0.25 mm.
- At the 5.5 mm gap (wired-options-video/clearance.py): bare lugs +2.3 mm, leads sideways +1.5 mm, pogo pads 0.9 mm apart; leads straight out the back still 0.5 mm short.
- Combo add-on: the widened deck, side walls and front end wall hit the combo scoop arms (6 overlaps in combo stowed and tracked combo). Fixed by moving the combo scoop sides, arms and rails out by V05_WIDEN too, keeping their spacing.

## Interference checks after widening (cad/solidcraft build.py designs checks, copy in /tmp)
Static interference, 0 overlaps in every state checked:
- skateboard, 4WD skateboard, tracked skateboard: 0
- loader lowered/raised, tracked loader: 0
- dump stowed/tipped, tracked dump: 0
- combo stowed/scoop up/bed tipped, tracked combo: 0 (was 6 before the combo side move)
- forklift lowered/raised, tracked forklift: 0
- grabber open/shut, tracked grabber: 0
- remote, playground_bridge, playground_plateau, blocks_loader, blocks_dump: 0
- forklift_crate, forklift_pylon, forklift_fence, forklift_platform, grabber_pylon, grabber_pylon_carry, grabber_block, grabber_block_carry: 0

LED view: 0 blocked in all 7 states.
Motion: loader, dump, combo, forklift, grabber and "loader into dump bed" all clear.
Pose/lift checks for forklift and grabber: 0 error.

**Failed:** the loader/dump pair placement check "low edge inside dump wall by" = 2.3 mm, needs >= 3.0 mm. The wheels and axles moved out 2.5 mm with the base, so the dump vehicle's outer half-width went 59.0 -> 61.5 mm; the dump bed sides stayed at Y 42-45. Parked side by side by outer width, the loader bucket reaches 2.5 mm less far over the dump bed. Not fixed yet: options are to widen the dump bed sides by 2.5 mm, or park by the body instead of the wheels. The motion check of the loader dumping into the bed still reports clear.

Not run: strength, laser, STL, renders and video stages. The pogo pins are modelled only in the contacts render, not in the SolidCraft designs, so these checks do not include them.
