# Mechanical parts: what can't be printed or cut, and where to buy it

Status 2026-12-11: research only. Nothing is ordered. Prices and stock are what each shop's page showed on 2026-12-11, about 02:15–02:55 PT. Anything a page did not show says "not shown". No price here is invented or converted: EUR stays EUR.
Datasheets and drawings are in [datasheets/mechanical/](datasheets/mechanical/), one folder per category, and [datasheets/mechanical/sources.csv](datasheets/mechanical/sources.csv) lists each file's source URL.
Format follows [bom-options.md](bom-options.md) and [remote-options.md](remote-options.md). Sourcing rule for this project: China-sourced and bulk parts are fine; quality at the lowest price with the highest stock, simple and robust.

**Which design this reads.** The current v0.5 design on main (commit 8a39869, 2026-12-10), not the old v0.4 list in cad/bom.py (4×AA, LEGO wheels, microswitches), which is stale. main dropped the deck hatch, heat-set inserts, corner and nut blocks, and the plunger/knob/light pipes on 2026-12-10, so none of those are sourced. docs/cost.md still lists some of them. cad/solidcraft/reports/hardware.json is not checked in, so per-add-on counts below come from docs/v0.5.md, docs/cost.md and the cad/solidcraft/gen/*.py hardware calls. Counts marked "assumed" are mine.

## What the design needs that is neither printed nor laser-cut

| Part | Qty | Where in the repo |
| --- | --- | --- |
| N20 gearmotor 6 V, 150:1, 3 mm D shaft (drive) | 2 per skateboard | v0.5.md B2; params.py N20_* (12 × 10 mm gearbox, 15 mm can, 10 mm shaft); N20_RPM_100 = 120, N20_STALL_KGCM_100 = 1.75, N20_STALL_A = 0.55 |
| N20 gearmotor 6 V, 10:1 (aux, drives the PTO) | 1 per skateboard | v0.5.md B3 (about 1200 rpm class) |
| GT2 closed-loop belt, 220 mm, 110 teeth, 6 mm wide | 2 per wheeled skateboard, 0 tracked | v0.5.md B2 and B8 |
| Tracks (printed TPU band, 42 × 7.5 mm pitch, 20 mm wide, 315 mm loop) | 2 per tracked skateboard | v0.5.md B9 |
| M3 pan-head screws, 6–25 mm | about 10 per loader, 2–4 per other add-on, 4 per remote | v0.5.md B13, gen/hw.py (lengths 6, 8, 10, 12, 14, 16, 18, 20, 25, 30, 35, 40, 45, 50) |
| M3 nylon-insert lock nuts (DIN 985) | 8 per loader, about 4–8 per other add-on, 2 per belt tensioner | v0.5.md B13 |
| M3 hex nuts (nut pockets in the 16T, carriage, forklift gears) | about 4 per add-on (assumed) | gen/fork.py, gen/sc_actuator.py |
| M3 threaded rod, cut to length (leadscrews, hinges) | 1 (loader), 3 (dump), 2 (garbage truck), 2 (forklift) | v0.5.md B13, cost.md |
| 623ZZ bearing, 3 × 10 × 4 | 1 per add-on | v0.5.md B3, gen/sc_actuator.py |
| M3 × 8 countersunk screws (remote standoffs) and M3 × 20 pan-head (remote board) | 4 + 4 | v0.5.md B12 |
| Epoxy for the two drive pinions | a drop | v0.5.md B2 and B8 |
| Rubber bands (grabber claws) | 2 per grabber head | v0.5.md B7 |
| Magnet for a Hall sensor | optional, only if the Hall sensor is fitted | v0.5.md Still open; bom-options.md section 9 |

Not needed, so not sourced: LEGO wheels, axles and pins (v0.4 only; the deck's pegs are printed, and the hitch hole is only pin-sized for a future trailer), heat-set inserts, JST harnesses, microswitches, 4×AA holders. Tyres, sprockets, gears, axles, pulleys and idlers are printed (TPU 95A for tyres and tracks, see below). The AAA clips and the 2×AA holder are on the electronics BOM.

## Summary: recommended picks

Unit prices are USD each, from the cited listing. "@100" and "@1000" are the listing's own quantity tier when it has one; otherwise the one price shown is repeated and flagged.

| Part | Pick | Source | $ @100 | $ @1000 | Stock shown |
| --- | --- | --- | ---: | ---: | --- |
| Drive motor, 6 V 150:1 N20 (prototype) | Pololu 150:1 Micro Metal Gearmotor LP 6V, #1097 (90 rpm, 1.1 kg·cm, 0.36 A stall) | pololu.com/product/1097 | 18.65 | not shown | InStock (count not shown) |
| Drive motor (volume) | Generic GA12-N20 6 V from a Chinese maker, ratio picked to hit 80–100 rpm. Listing: Leison Motor on Made-in-China | see section 1 | 3.98 | 3.28 | not shown; spec must be confirmed with a sample |
| Aux motor, 6 V 10:1 N20 | Pololu 10:1 LP 6V, #1099 (1300 rpm) | pololu.com/product/1099 | 18.65 | not shown | InStock |
| GT2 belt 220-6 | Harfington 10-pack of 220-2GT-6 (US$10.11 per 10) | harfington.com/products/p-2234942 | 1.01 | not shown | "In stock, ready to ship" |
| Tracks | Print the TPU 95A band as designed (Polymaker PolyFlex TPU95, US$29.99/kg) | shop.polymaker.com | about 2.1 per skateboard of tracks | — | InStock (some colours sold out) |
| M3 pan-head screw, A2 stainless | American Fastener Corp PPMMX03-0xx, box of 100 | americanfasteners.com | 0.028–0.049 | not shown | 300–5,800 per length |
| M3 nylon lock nut DIN 985 | American Fastener Corp NEM-03 (zinc steel) | americanfasteners.com | 0.046 | not shown | 13,200 |
| M3 hex nut | American Fastener Corp HNMZ-03 (8.8 zinc), box of 100 | americanfasteners.com | 0.0091 | not shown | 35,475 |
| M3 countersunk screw (remote) | American Fastener Corp FPMMX03-008 (A2, Phillips flat), box of 100 | americanfasteners.com | 0.029 | not shown | 849 |
| M3 threaded rod, 1 m | OneSource A2 (US$5.45) is out of stock; SIM Supply 316 (US$13.19) is in stock | see section 5 | not shown | not shown | OneSource out, SIM in |
| 623ZZ bearing | Chipskey 623ZZ "motor level" | chipskey.cc | 0.15 | 0.15 (tiers end at 100+) | 9,988 |
| Hall magnet (optional) | N52 disc, 3 × 1 mm, pack of 100 (GSW €8.20) | greenstuffworld.com | €0.082 | not shown | In stock |

## What each skateboard and add-on costs in mechanical parts

Computed from the prices above at the 100-piece tier. Fasteners use the box-of-100 price, which is the only price shown. Rods are priced at the OneSource US$5.45 per metre (out of stock today; SIM Supply's $13.19 would add about $1–2 per add-on) for 55–100 mm lengths. Counts are from the repo where it states them and assumed where it does not.

| Item | Generic bulk N20 ($3.98 each) | With Pololu LP motors ($18.65 each) |
| --- | ---: | ---: |
| Wheeled skateboard: 3 motors, 2 belts ($1.01 each), 2 tensioner screws and lock nuts | **$14.13** | $58.14 |
| Tracked skateboard: 3 motors, no belts, no tensioner | **$11.94** (plus the TPU, below) | $55.95 |
| Prototype at quantity 1: 2 × DFRobot 1:150 ($3.40) + 1 × Pololu 10:1 ($23.95) + belts | $32.94 | — |
| Loader (10 screws, 8 lock nuts, leadscrew, 623, nuts) | $1.39 | |
| Dump truck (3 rod lengths, 623, 2 screws, 8 lock nuts) | $1.87 | |
| Garbage truck (2 rod lengths, 623, 2 screws, 4 lock nuts) | $1.20 | |
| Forklift (2 rod lengths, 623, 2 M3 × 16, 2 lock nuts) | $1.34 | |
| Grabber head (4 screws, 2 lock nuts, 2 rubber bands) | $0.27 | |
| Remote (4 × M3 × 20, 4 × M3 × 8 countersunk) | $0.30 | |
| **First full set** (wheeled skateboard, remote, one of each add-on) | **$20.51** | about $64.50 |

The motors are the whole story: with generic N20s every other mechanical part together is about $8; with Pololu motors the set is about three times as much. docs/cost.md assumes $7.00 per N20, $2.50 per belt and $0.12 per screw. The generic bulk price shown ($3.28–$3.98) is below the $7.00 assumed, the belt ($1.01) and fasteners are well below the cost.md figures, and a Pololu micro metal gearmotor is $18.65 at 100 and $23.95 at 1 (cost.md says about $24).

One-time purchase minimums for a first build: AFC sells screws and hex nuts in boxes of 100, so the seven pan-head lengths 6/8/10/12/16/20/25 mm are about $27.08 in total (100 of each), 100 lock nuts are $4.63, 100 hex nuts $0.91, 100 countersunk M3 × 8 $2.90. Bearings in 10s are $1.60 at Chipskey. Shipping is not shown for any of them.

---

## 1. Gearmotors, N20 6 V (three per skateboard)

**Design assumption.** 12 × 10 mm gearbox, 15 mm can, 3 mm D shaft 10 mm long, 6 V rated, solder tabs on the board. params.py models a generic 6 V N20 at 100:1 as 120 rpm, 1.75 kg·cm stall and 0.55 A stall, so 150:1 is about 80 rpm and 2.6 kg·cm at 6 V (v0.5.md: about 69 wheel rpm and 18 cm/s; 0.193 N·m at the pinion at 4.5 V). The aux motor is 10:1, about 1200 rpm.

**Finding: no listed 150:1 part has the modelled torque.** Every catalogue figure I could find for a 6 V N20 at 150:1 is lower in torque than the model, and most are faster:

| Option | Ratio | Voltage | No-load rpm | Stall torque | Stall current | Price | Stock |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| Design (params.py, scaled to 150:1) | 150:1 | 6 V | about 80 | about 2.6 kg·cm | 0.55 A | — | — |
| Pololu LP 6V #1097 | 150:1 | 6 V | 90 | 1.1 kg·cm | 0.36 A | $23.95 / 5: $22.03 / 25: $20.27 / 100: $18.65 | InStock |
| Pololu MP 6V #2368 | 150:1 | 6 V | 150 | 1.3 kg·cm | 0.67 A | same price tiers | InStock |
| Pololu HPCB 6V #3066 | 150:1 | 6 V | 220 | 2.0 kg·cm | 1.5 A | $26.45 / 5: $24.33 / 25: $22.39 / 100: $20.60 | InStock |
| DFRobot DFR1278 | 1:150 | 6 V | 133 | 1.0 kg·cm | not shown (32 mA no load) | $3.40 | InStock |
| HESTORE N20-06-150 | not stated | 6 V | 150 | 29 mNm rated (about 0.3 kg·cm) | 0.67 A (datasheet, generic GA12-N20 family) | €3.762 (1+), €2.877 (50+), excl. VAT | "Raktáron >10" (in stock, more than 10) |

Pololu's own limit for these gearboxes is 2 kg·cm instantaneous (guide, in datasheets/mechanical/motors/). Pololu's table figures are theoretical stall values.

What that means for the design, to check before ordering (my arithmetic, rough): on the 49.4 mm tyres, 133 rpm no-load at 6 V is about 114 wheel rpm, about 30 cm/s, not 18 cm/s; the 90 rpm Pololu LP is about 20 cm/s. The design's "if too fast, use 210:1" note applies to the DFRobot and MP/HPCB parts. The torque gap does not break the strength checks (real motors put in less than the modelled stall), but it lowers hill-climb and push force. Pick the ratio by rpm and torque, not by the "150:1" label.

### Drive motor (2 per skateboard)

| Option | Source / URL | Price | Key facts | Fit notes |
| --- | --- | --- | --- | --- |
| **A (prototype, known spec)** | Pololu LP 6V 150:1 [#1097](https://www.pololu.com/product/1097) | $23.95 @1, $18.65 @100, @1000 not shown | 90 rpm, 1.1 kg·cm, 0.36 A stall, brass gears; Pololu gives one dimension drawing for all micro metal gearmotors (datasheets/mechanical/motors/) | Closest to the design's 80 rpm. Weak torque. Backorders allowed, count not shown |
| B (volume, cheapest) | Leison Motor, "N20 3V 6V 12V 12 mm DC Micro Metal Small Geared Motors" [Made-in-China](https://leisonmotor.en.made-in-china.com/product/HBaERvXdnKkA/China-N20-3V-6V-12V-12mm-DC-Micro-Metal-Small-Geared-Motors.html) | US$6.00 for 5–99, US$3.98 for 100–999, US$3.28 for 1,000+ | Ratio and voltage are chosen at order; the listing's MOQ depends on model. Generic datasheet: datasheets/mechanical/motors/GA12-N20-generic-datasheet-handsontec.pdf | The price is for an unspecified model. Order samples at 6 V and the ratio you want and measure rpm and stall before committing. Stock not shown |
| C (cheap, in stock now, US) | DFRobot [DFR1278](https://www.dfrobot.com/product-3176.html) | $3.40 each, no volume tiers shown | 6 V, 1:150, 133 rpm, 1.0 kg·cm, 20,000 rpm base motor, PH2.0-2P pluggable cable. Listed size 41.1 × 12 × 17.5 mm, 10 g | The 17.5 mm height is not the 10 mm gearbox the board assumes; it probably includes the connector and cable. Check the drawing before buying. Fast |
| D (EU) | HESTORE [N20-06-150](https://www.hestore.eu/en/prod_10042723.html) | €3.762 at 1, €3.165 at 5, €3.054 at 10, €2.973 at 20, €2.877 at 50, excl. VAT | 150 rpm, 6 V, metal gears, D shaft 3 mm, 26 × 10 × 12 mm | Hungary-based; shipping to the US not shown |
| E (more torque, more current) | Pololu HPCB 6V 150:1 [#3066](https://www.pololu.com/product/3066) | $26.45 @1, $20.60 @100 | 220 rpm, 2.0 kg·cm, 1.5 A stall | 1.5 A stall is far above the 0.55 A the design assumes (check the driver current limit); 220 rpm is too fast at this ratio |

### Aux motor, 10:1 (1 per skateboard)

| Option | Source / URL | Price | No-load rpm | Notes |
| --- | --- | --- | ---: | --- |
| **A** | Pololu 10:1 LP 6V [#1099](https://www.pololu.com/product/1099) | $23.95 @1, $18.65 @100 | 1300 | Best match to the design's 1200 rpm; 0.36 A stall. InStock |
| B | HESTORE [N20-06-1000](https://www.hestore.eu/en/prod_10042831.html) | €4.723 (1+), €3.960 (10+), €3.744 (50+), excl. VAT | 1000 | Hungary; "Raktáron >5" in stock |
| C | Pololu 10:1 MP 6V [#2363](https://www.pololu.com/product/2363) | $23.95 @1, $18.65 @100 | 2200 | Faster than designed, 0.67 A stall. InStock |

**Not sourced:** AliExpress (the pages need JavaScript and could not be read), LCSC and JLCPCB (JLCPCB's parts library returned no N20 motor, no 623ZZ, no GT2 belt and no M3 nut when searched; LCSC's search API refused the request, so I did not retry it), Amazon (the price does not show for the delivery location).

**Recommendation:** order the Pololu LP #1097 pair and #1099 for the first prototype (known spec, in stock, $23.95 each at 1). In parallel, order samples of the generic bulk part at the ratio that gives 80–100 rpm (about 250:1 on a 20,000 rpm motor) and measure stall torque. Switch to the bulk part only if the measured torque is at least that of the Pololu LP.

---

## 2. GT2 belt, closed loop, 220 mm, 110 teeth, 6 mm wide (2 per wheeled skateboard)

Design: stock 220 mm closed loop, wheelbase 90 mm, pulleys printed GT2 20T. A 2 mm pitch × 6 mm belt is Gates-standard 2MR/GT2; the Gates specs are in datasheets/mechanical/belts/ (Davall PowerGrip GT summary and the Gates Light Power and Precision design manual).

| Option | Source / URL | Price | Stock | Notes |
| --- | --- | --- | --- | --- |
| **A (rec.)** | Harfington, 10 pcs 220-2GT-6 [p-2234942](https://www.harfington.com/products/p-2234942) | US$10.11 per 10 = $1.01 each | "In stock, ready to ship" | Cheapest verified. @100 / @1000 not shown |
| B | RobotDigg 220-2GT-6, pack of 5, [Amazon B095JJV8HP](https://www.amazon.com/RD-ROBOTDIGG-220-2gt-6-Endless-Synchronous/dp/B095JJV8HP) | $12.80 per 5 = $2.56 each | "Only 12 left in stock" | Ships from Amazon, sold by RobotDigg |
| C (EU) | Rolyra GT2 220 mm × 6 mm 110 teeth [rolyra.com](https://rolyra.com/products/gt2-timing-belt-220-mm-long-6-mm-wide-110-teeth) | €7.32 each | InStock flag, but the page says "Only 0 in stock" with backorder in 2–3 days | Not a volume option |
| D (bulk RFQ) | BestArduino GT2-6-220 [3DP.1067](https://www.bestarduino.com/p2413/GT2-6-220-6MM-closed-loop-rubber-timing-belt-220.html); ZZR-Parts [220-2GT-6](https://www.zzr-parts.com/220-2gt-6/) | Quote only: "MOQ 10, unit price RFQ" | not shown | Ask for @100 and @1000 |

**Fit note:** check the tooth count (110) and width (6 mm) on arrival. Without belts the car still drives 2WD (v0.5.md B8).

---

## 3. Tracks: printed TPU or bought

**Design geometry (v0.5.md B9):** one-piece TPU 95A band, 20 mm wide, 2.4 mm thick, 315 mm round (42 pitches of 7.5 mm). Inside: a 6 mm wide, 2 mm tall drive lug per pitch. Outside: a 2 mm grouser per pitch, full width. Printed as an upright ring 100 mm across and 20 mm tall (track_band_print_upright.stl), no supports. Sprocket: printed 40.3 mm drum, 18 lug pockets, 6 mm hex bore. Wheelbase 90 mm is exactly 12 pitches and the 18T sprocket wraps 9. Pitch line 21.49 mm from the axle; the tracked build rides at the wheeled build's height (15.1 mm under the walls). The repo's check puts the stretch at a full jam at about 2.4 % at the low end of published TPU stiffness, below the 5 % at which the lugs ride out.

### Printing the TPU band

| Question | Answer |
| --- | --- |
| Material | TPU 95A. Polymaker PolyFlex TPU95: 95A, stress at 100 % strain 11.1 MPa, elongation at break about 551 %, density 1.20 g/cm³; datasheets/mechanical/filament/polymaker-polyflex-tpu95-tds.pdf. SUNLU TPU 95A has its own sheet in the same folder |
| Print settings (Polymaker, 0.4 mm nozzle) | Nozzle 210–230 °C, bed 25–60 °C, speed 30–50 mm/s, retraction 3–6 mm at 30–50 mm/s, fan on, textured PEI or PC, no enclosure needed, dry 70 °C for 8 h |
| Continuous band vs pin-jointed links | A one-piece band has no joints to wear and grips well on smooth floors. Its weak point is stretch under sustained load: it loses tension and at high torque the teeth deform and can jump (KapyCAD tracks guide). Pin-jointed links hold pitch but wear (plastic on plastic) and need a pin and assembly. For a toy at 18–30 cm/s and about 0.5 kg, the band is the simpler and more robust choice |
| Precedent | A 645 mm perimeter one-piece TPU band ran on the NoTanks model, printed in Creality TPU at 0.28 mm layers with build-plate support (Printables 253130); a small TPU/TPE band (Printables 613519). Both pages loaded in WebFetch; plain curl got a 403 |
| Durability and traction | Not tested by anyone for this design: the repo lists band stiffness, staying on at nominal length, lug wear and carpet skid-steer as untested (v0.5.md Still open). Print one band and two sprockets first, as the repo says |
| Filament cost | The repo budgets $4.80 of filament per tracked skateboard at $35/kg (cost.md). At Polymaker's US$29.99/kg that is about $4.11 (137 g) for tracks and sprockets together; SUNLU TPU 95A is €18.24/kg at one spool and €16.42/kg at ten (3dpartnershop.com, EU) |

### Bought tracks, checked against the sprocket geometry

| Option | Link | Price | Size | Fit to the design |
| --- | --- | --- | --- | --- |
| Pololu 22T / 30T track sets (silicone) | [#3030 22T](https://www.pololu.com/product/3030), [#3033 30T](https://www.pololu.com/product/3033) | 22T $14.95 @1, $13.46 @10, $11.96 @50; 30T $17.49 @1, $15.75 @10, $13.99 @50. Each set has a pair of tracks plus four sprockets | Track 14.6 mm wide. Sprockets 35 mm (3 mm D bore). 22T: 86 mm long, sprocket centres 48 mm (drawing in datasheets/mechanical/tracks/). 30T: about 85 mm centres in the drawing. Pitch is not stated by Pololu; from the drawings it is about 9.5 mm (derived, unverified) | **Does not fit.** Pitch about 9.5 mm vs 7.5, width 14.6 vs 20, a 90 mm wheelbase needs about 31 links (not sold; 30T is a 85 mm spacing), and the sprockets have 3 mm D bores not 6 mm hex. Costs 3–4 times the printed band. InStock |
| Tamiya 70100 track and wheel set | [Pololu #106](https://www.pololu.com/product/106) | $11.55 (Pololu, InStock). Island Hobby Nut lists $9.95 but shows OutOfStock | Two 30-link tracks, four 10-link, four 8-link. Per Pololu's FAQ: tracks about 17 mm wide, no pins, effective pin-to-pin pitch about 6.5 mm, drive sprocket 32 mm without teeth (37.5 mm with tread), 3 mm hex axle | **Does not fit as is.** Pitch 6.5 vs 7.5 mm and width 17 vs 20 mm. 18 teeth at 6.5 mm would be about 37.4 mm pitch diameter (derived), so the 90 mm wheelbase would need about 46 links, which you would have to join from the 30/10/8 pieces. Would need a re-cut printed sprocket and a different ride height |
| HTD 8M 20 mm rubber timing belt, 320 mm (40 teeth) | [Rolyra](https://rolyra.com/products/htd-8m-timing-belt-320-mm-long-20-mm-wide-40-teeth) | €9.06 each; page says "Only 0 in stock", backorder 2–3 days. Gates 8M belts are standard stock elsewhere | 8 mm pitch, 20 mm wide, tooth height 3.40 mm, belt thickness 6.0 mm (8M) or 5.60 mm (8MR) per Gates | Closest standard match in width. 320 mm needs a printed 18T at 8 mm pitch (45.8 mm pitch diameter) and an 88 mm wheelbase instead of 90. The back is smooth (no grousers) and 6 mm thick against the design's 2.4 mm band plus 2 mm grouser, which changes ride height. Not modelled |
| LEGO large tread link 57518 / 88323 | repo note only | not checked | v0.5.md B9 says pitch not confirmed | Not sourced; I could not confirm the pitch from a page |

**Recommendation: print the one-piece TPU 95A band as designed.** It is modelled, checked for interference, stretch and lug shear in the repo, costs about $4 of filament per tracked skateboard against $11–17 for a bought set, and no bought track matches the 7.5 mm pitch, 20 mm width and 6 mm hex axle together. If the printed band stretches or skips in the first test, the cheapest fallback in the repo is a band one pitch shorter (307.5 mm) with slotted front axles; the bought fallback is the HTD 8M 320 mm × 20 mm belt with a re-cut 8 mm sprocket and an 88 mm wheelbase.

---

## 4. Fasteners: M3 screws, lock nuts, hex nuts

**Design:** one size, M3. Pivots use pan-head screws of 8, 12, 14 and 25 mm with DIN 985 nylon-insert lock nuts and printed 6 mm OD bushings (v0.5.md B13). The remote uses M3 × 8 countersunk and M3 × 20 pan-head. All screws are bought; the hex-bore sprockets and gears are printed.

| Option | Source | Price (per piece, box of 100 unless stated) | Stock shown | Notes |
| --- | --- | --- | --- | --- |
| **A (rec.)** | American Fastener Corp [pan head, A2](https://americanfasteners.com/product/pan-head-machine-screws-metric-a2-stainless-steel/) | M3: 6 mm $0.0284, 8 mm $0.0312, 10 mm $0.0345, 12 mm $0.0393, 16 mm $0.0424, 20 mm $0.0463, 25 mm $0.0487, 30 mm $0.0535, 50 mm $0.0584 (box of 1) | 6 mm: 5,800; 8 mm: 300; 10 mm: 1,570; 12 mm: 1,950; 16 mm: 1,493; 20 mm: 1,000; 25 mm: 1,200 | **No M3 × 14** is listed; use 12 or 16 mm, or find a 14 mm elsewhere (the forklift backplate and grabber pivots call for it). No @1000 tier shown |
| A | AFC [nylon lock nuts, metric (DIN 985, zinc steel)](https://americanfasteners.com/product/nylon-lock-nuts-metric/) | NEM-03 M3: $0.0463 each (box of 1) | 13,200 | Zinc-plated steel, not stainless |
| A | AFC [hex nuts 8.8, metric](https://americanfasteners.com/product/hex-nuts-8-8-metric/) | HNMZ-03 M3: $0.0091 each | 35,475 | |
| A | AFC [flat Phillips, A2](https://americanfasteners.com/product/flat-phillips-machine-screws-metric-a2-stainless-steel/) | FPMMX03-008 M3 × 8: $0.0290 | 849 | Remote standoff screws |
| B | Global Industrial [M3 DIN 985 lock nut, 304 stainless, pack of 100](https://www.globalindustrial.com/p/m3-x-0-5-nylon-insert-lock-nut-304-stainless-steel-din-985-pkg-of-100) | $19.50 per 100 = $0.195 each | InStock, "ships in 2 business days" | Four times AFC's zinc nut; stainless |
| C | Amazon or AliExpress M3 assortment kits | not shown | not shown | Not priced; Amazon's price does not display for this location. Use only to get all lengths in one box |

**Recommendation:** AFC for screws and nuts. One-time minimum is a box of 100 per size, which is far more than one build needs but costs only $2–5 per size. The nylon lock nuts are zinc steel; swap to the stainless Global Industrial nut only if corrosion matters. Do not buy heat-set inserts: main no longer uses them.

---

## 5. M3 threaded rod (leadscrews, hinges)

**Design:** DIN 976-1 M3 rod, 0.5 mm lead, self-locking, cut to length. Lengths: dump hinge about 55 mm and tailgate about 94 mm (from the v0.4 hardware list in cad/bom.py); the v0.5 leadscrew and forklift lengths come from the model, and I assumed 80–100 mm. A 1 m rod makes many.

| Option | Source / URL | Price | Stock | Notes |
| --- | --- | --- | --- | --- |
| A | OneSource [M3 × 0.5 × 1 m, A2 18-8](https://onesourcesupplyco.com/products/m3-x-0-5-x-1-meter-coarse-passivated-a2-18-8-stainless-steel-threaded-rod) | $5.45 per metre | **Out of stock** | Cheapest, but unavailable today |
| B | SIM Supply [M3-0.5 × 1 m, 316 stainless](https://www.simsupply.com/departments/consumer/fasteners/threaded-rods-studs/sim-supply-fltdrd-316-sstl-m3-0-5mm-1m-1pk-m55070-030-1000-zo-g9051165/) | $13.19 per metre | InStock | 316 is overkill |
| C | McMaster-Carr 98847A series (M3 rod appears in search results) | not shown | not shown | The page needs JavaScript; I could not read a price or stock |

Open: find a US source at about $3–6 per metre in stock, or buy a multipack from Amazon or AliExpress. A cut M3 screw (the design uses M3 × 50) could replace a short rod hinge, but not a leadscrew.

---

## 6. 623ZZ bearing (1 per add-on)

**Design:** 3 × 10 × 4 mm on each add-on's screw thrust seat (v0.5.md B3).

| Option | Source / URL | Price | Stock | Notes |
| --- | --- | --- | --- | --- |
| **A (rec.)** | Chipskey [623ZZ 3×10×4, "motor level"](https://www.chipskey.cc/623zz-3104mm-ball-bearing-motor-level-p-19103.html) | $0.16 at 1–9, $0.16 at 10–99, $0.15 at 100+ | "9,988 Pieces available" | Ships from China. Datasheet used for dimensions: SMB 623ZZ sheet in datasheets/mechanical/bearings/ (chrome steel SAE52100, metal shields, dynamic 63 kgf, static 22 kgf, 50,000 rpm) |
| B | VXB [1,000-pack 623ZZ](https://vxb.com/products/wholesale-lot-of-1000-pcs-623zz-ball-bearing) | US$930 per 1,000 = $0.93 each | InStock | US stock, six times Chipskey |
| C | uxcell 10-pack on Amazon (B0FQ4VXYXM) | price not shown | not shown | Page loaded, but "cannot be shipped to selected delivery location" in the fetch |

---

## 7. Magnet for the Hall sensor (optional)

Needed only if the DRV5032FADBZR is fitted (bom-options.md section 9). The sensor is omnipolar and its sensitivity is ±4.8 mT, so polarity does not matter, but the distance from board to add-on is not in the repo.

| Option | Source / URL | Price | Stock |
| --- | --- | --- | --- |
| A | Greenstuff World [3 × 1 mm N52, 100 pcs](https://www.greenstuffworld.com/en/neodymium-magnets-n52/509-neodymium-magnets-3x1mm-100-units-n52.html) | €8.20 per 100 | In stock |
| B | JC Magnetics [3 × 1 mm N52](https://www.jc-magnetics.com/Magnet-Discs/Magnet-N52-3mmx1mm-Discs) | 100 pcs $14.75; "2 or more" $10.75 each; "10 or more" $7.75 each (listing wording) | In Stock |

A 3 × 1 mm disc may be too weak for a 10 mm-plus air gap (my estimate; not tested). Size up (for example 5 × 2 mm N52, same sellers) and check the sensor's trip distance on the bench. No datasheet to download for magnets; the key specs are above.

---

## 8. Small items

| Item | Note |
| --- | --- |
| Epoxy for the two pinions | Any 5-minute epoxy; a drop per pinion. Not sourced |
| Rubber bands (grabber) | Two small bands per grabber head; any size 16–19 office band. Not sourced |
| TPU 95A filament | Polymaker PolyFlex TPU95 [shop.polymaker.com](https://shop.polymaker.com/products/polyflex-tpu95): US$29.99 per kg, some colours InStock and some sold out. SUNLU TPU 95A (EU) €18.24 [3dpartnershop.com](https://3dpartnershop.com/product/sunlu-tpu-95a-3d-printer-filament-black-1-75-mm-1-kg/). Used for tyres (wheeled) and tracks (tracked) |

---

## Open decisions for Will

1. **Motor spec.** Real 6 V 150:1 N20s run 90–220 rpm with 1.0–2.0 kg·cm, against the design's 80 rpm and about 2.6 kg·cm. Pick: Pololu LP (90 rpm, 1.1 kg·cm, $18.65 at 100) for the prototype, or a generic bulk N20 ($3.28–$3.98) after sampling. Or change the ratio (210:1 or 250:1 for a 20,000 rpm motor) and update the speed numbers in v0.5.md.
2. **Motor shape.** DFRobot's part has a PH2.0 cable and is listed at 17.5 mm high; the board assumes a bare 12 × 10 mm N20 with solder tabs. Buy bare N20s.
3. **Aux motor source.** The only in-stock US 10:1 at about the design speed I verified is Pololu LP #1099 ($23.95 at 1). HESTORE's N20-06-1000 is cheaper but EU-based.
4. **Tracks.** Stay with the printed TPU band (recommended), or re-spec the sprocket for an 8M belt.
5. **M3 × 14.** AFC has no 14 mm. Move those pivots to 12 or 16 mm, or find another supplier.
6. **Lock nut finish.** Zinc steel $0.046, or stainless $0.195.
7. **Rod source.** The cheap source is out of stock; pick a source.
8. **Hall magnet size,** if the Hall sensor is fitted.

## What I could not verify

- Stock counts for the Pololu parts (the page shows InStock only), the Made-in-China motor (price tiers shown; stock and model not), and any @1000 tier for fasteners, belts and Pololu parts.
- AliExpress, Alibaba (except the one listing above), McMaster, Misumi, Amazon prices (JavaScript pages or a delivery-location block). LCSC's search endpoint returned Access Denied and was not retried.
- Pololu track pitch (about 9.5 mm is my derivation from the drawings) and Tamiya pitch (about 6.5 mm is from a Pololu FAQ answer; I did not measure a set).
- All count assumptions marked "assumed", and the rod lengths.
- JC Magnetics returned a 406 to plain curl but loaded in a browser-style fetch; Printables returned 403 to curl but loaded in WebFetch.
