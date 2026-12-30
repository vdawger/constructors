# Vehicle v0.5 BOM options (open items)

Status 2026-12-11: research only, nothing is ordered. The recommended picks are now in the v0.5 schematics (\`pcb/gen.py\`; defaults taken are listed in [\`pcb/README.md\`](../pcb/README.md)).
Stock and prices are live JLCPCB parts-library values, pulled 2026-12-10 22:10–22:45 PT (JLCPCB assembly unit price in USD at 100 and 1000 pcs).
**Basic** means no $3 feeder fee per order. Every other part here is **Extended**; none came back as Preferred.
The datasheets are not kept in git. [\`datasheets/sources.csv\`](datasheets/sources.csv) lists each file's LCSC number and source URL, and \`python3 docs/datasheets/fetch.py\` downloads them into \`docs/datasheets/\`, one folder per category.

Sourcing rule for this project: JLCPCB/LCSC parts. Pick quality parts at the lowest price with the highest stock, and keep the board simple and robust.

## Summary: recommended picks

| Item | Pick | LCSC | Lib | Stock | $/100 | $/1000 | Qty/board |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| AAA clip, negative (spring) | MYOUNG MY-AAA-19-J (SMT) | C6937104 | Ext | 2,951 | 0.154 | 0.114 | 3 |
| AAA clip, positive | MYOUNG MY-AAA-20-J (SMT) | C6937107 | Ext | 5,604 | 0.116 | 0.091 | 3 |
| Motor connection | Short wires to plated through-holes, 100 nF across each motor | C14663 (cap) | Basic | 37 M | 0.005 | 0.004 | 3 caps |
| Power LED (green) | Lite-On LTST-S270KGKT, 571 nm, AlInGaP | C125113 | Ext | 44,708 | 0.030 | 0.019 | 1 |
| Channel LEDs (amber) | Lite-On LTST-S270KSKT, 588 nm, AlInGaP | C133119 | Ext | 6,903 | 0.037 | 0.023 | 3 |
| CH button, side push | Panasonic EVQP7C01P (with locating boss) | C388883 | Ext | 11,589 | 0.147 | 0.113 | 1 |
| Power switch, side slide | SHOU HAN MSK12C02 | C431540 | Ext | 246,702 | 0.041 | 0.036 | 1 |
| 3.3 V LDO | Holtek HT7533-1 (keep) | C14289 | **Basic** | 262,458 | 0.104 | 0.076 | 1 |
| Bulk cap on VBAT | ROQANG RVT1A221M0605, 220 µF 10 V, 6.3×5.4 mm | C72494 | Ext | 913,374 | 0.026 | 0.016 | 2 |
| LDO input isolation | B5819W SL Schottky | C8598 | **Basic** | 1,729,407 | 0.024 | 0.015 | 1 |
| Motor drivers | TI DRV8833PWPR ×2 (keep) | C50506 | Ext | 33,951 | 1.076 | 0.987 | 2 |
| Hall sensor (if fitted) | TI DRV5032FADBZR | C140921 | Ext | 150,655 | 0.133 | 0.097 | 1 |
| Radio module | u-blox NORA-B206-00B (chosen 2026-12-28; was NORA-B226-00B, C48581114, 0 stock) | C42859754 | Ext | 63 at JLCPCB on 2026-12-27 | — | — | 1 |

Rough per-board cost of these lines, NORA excluded and Hall included: about $3.60 at 100 pcs. The DRV8833s are $2.15 of that.

---

## 1. AAA cell clips

**CAD assumption:** a 9 mm wide clip beyond each cell end (|y| 22.35–25.1), top at z 20 (9.8 mm above the board), cell centre 6.45 mm above the board, cells at x 13.5 / 24.5 / 35.5 (11 mm pitch).

| Option | MPN | LCSC | Stock | $/100 | $/1000 | Key dims | Notes |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| **A (rec.)** | MY-AAA-19-J (−, spring) + MY-AAA-20-J (+) | C6937104 + C6937107 | 2,951 / 5,604 | 0.154 / 0.116 | 0.114 / 0.091 | Clip 11.0 ±0.8 wide at the arms, 7.0 at the base, 10.46 tall. Base 10 × 5 mm. Pad layout: two pads of at least 9 × 5 mm with a 28 mm gap between them | **SMT**, so JLCPCB places them and nobody hand-solders. Each clip cradles the cell and makes the end contact, and the series links are copper. Spring steel, Ni plated, 3 A |
| B | MY-AAA-5214 (bridge plate, 2 contacts at 11.5 mm pitch) ×2 + MY-AAA-5203 (− spring plate) + one + plate | C5371791 / C5371792 | 754 / 5,036 | 0.177 / 0.179 | 0.130 / 0.131 | 5214: 21 × 11 mm plate, contact centre about 7–7.5 mm above the board. 5203: 8 × 8 mm plate | Through-hole end plates (Keystone 5203/5214 style). These match the CAD's clip-at-the-cell-end model best, but they need hand soldering, and the bridge's 11.5 mm pitch moves the cells. No matching single + plate was picked yet |
| C (reject) | Keystone 92 | C2909889 | 681 | 0.487 | 0.363 | — | **Keystone 92 is an AA/CR2 body clip (13.5–16.9 mm cells), not AAA.** \`docs/cost.md\` names "Keystone 92 class" for AAA, which is wrong. The AAA body clip is Keystone 82 (C5921847), which has **0 stock** at LCSC. A body clip also gives no end contacts |
| D (reject here; used on the remote) | MYOUNG BH-AAA-B5AA001 **2×AAA** SMT holder | C964881 | 7,154 | 0.901 | 0.794 | 62.2 × 22.4 × 11.3 mm | Robust plastic holder for two cells with four separate terminals, but 62.2 mm long. That is longer than the 61.6 mm board width the cells lie across |

**Recommendation: A.** It is the simplest build: machine-placed, no hand soldering, and the clips both hold and connect each cell. Deviations from the CAD:
- The clip is 11 mm wide, not 9. At 11 mm cell pitch, neighbouring clips would touch, and in a series pack the neighbours are at different potentials. **Widen the pitch to 12–12.5 mm** (for example x 12.5 / 24.5 / 36.5) and check it against the 34 mm hatch opening (x 8.5–42.5), or stagger the clips along y.
- The clip is 10.46 mm tall (CAD 9.8) and sits under the cell ends (|y| about 14–23), not past them, so the end-wall envelope shrinks.
- Stock covers about 980 boards (−) and 1,860 boards (+). LCSC also lists 600 / 4,460.

## 2. Motor connection (three N20s in printed clips)

> **Decided 2026-12-13: spring/pogo contacts** (BWCD-L5.0W2.0H2.5, LCSC C2826549, 2 per motor, JLC-placed) instead of any option below; see [bom/motor-options/contacts/README.md](bom/motor-options/contacts/README.md). The table is kept as the research record.

| Option | Parts | Notes |
| --- | --- | --- |
| **A (rec.): short wires to plated through-holes** | 2 PTH pads per motor (1.0 mm drill, 2.54 mm apart), 3–6 mm behind the motor's rear tabs. 100 nF X7R 0603 across each motor's pads: CC0603KRX7R9BB104, **C14663 Basic**, 37 M stock | Cheapest and most forgiving. Tolerates clip position error and keeps clip loads off the solder joints. The builder already solders the motors (\`docs/cost.md\`). Many N20 listings come with leads already attached. The 100 nF caps cut brush noise near the 2.4 GHz antenna |
| B: tabs soldered straight to pads | none | Rejected. The N20 tabs sit about 5 mm up at the motor's rear face, so a rigid joint carries vibration and clip preload into the brush cap. It is a known way to crack the end cap or lift pads |
| C: 2-pin JST PH per motor | S2B-PH-K-S (side entry) **C173752**, 121,726 stock, $0.040 / $0.027; or B2B-PH-K-S (top entry) C131337, 221,493 stock, $0.031 / $0.021 | Swappable motors, but each one needs a crimped lead. Through-hole, so it adds hand or wave soldering. Use it only if field replacement matters |

## 3. Side-view LEDs and the colour decision

The CAD (\`skate.py\`) has a green power LED and amber channel LEDs. \`gen.py\` has red and green. **Proposal: follow the CAD (green power, amber/yellow channels), using AlInGaP parts.**
Reason: the 3.3 V rail follows the pack down to about 3.0 V and lower. Emerald-green and blue InGaN LEDs need 2.8–3.4 V forward and go dark late in the battery's life. AlInGaP yellow-green, yellow and red need about 2.0 V.
The CAD assumes a 3.2 × 1.4 mm part with its optical axis 0.7 mm above the board. The LTST-S270 is 1.65 × 0.6 × 1.20 mm with its emitter about 0.7 mm up, so it suits the 3 mm light pipes.

| Option | MPN | LCSC | Stock | $/100 | $/1000 | Colour / Vf | Size |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| **Power (rec.)** | Lite-On LTST-S270KGKT | C125113 | 44,708 | 0.030 | 0.019 | 571 nm yellow-green, 2.0 V | 1.65×0.6×1.2 |
| **Channel (rec.)** | Lite-On LTST-S270KSKT | C133119 | 6,903 | 0.037 | 0.023 | 588 nm yellow (amber), 2.0 V | same |
| Alt power | XINGLIGHT XL-1606SYGC | C965864 | 46,215 | 0.018 | 0.014 | 570 nm, 2.4 V max | 1.7×0.6×1.1 |
| Alt channel | XINGLIGHT XL-1606UYC | C965862 | 21,353 | 0.019 | 0.015 | 588 nm | same |
| Alt (gen.py red) | Lite-On LTST-S270KRKT / XL-1606SURC | C125114 / C965860 | 26,025 / 105,939 | 0.034 / 0.013 | 0.024 / 0.011 | 631 / 625 nm red | — |
| Avoid | XL-1606UGC (emerald green) | C965863 | 149,453 | 0.014 | 0.011 | 525 nm **InGaN, 3.4 V** | — |

- Simplest single-part option: all four LEDs as LTST-S270KGKT. That is one feeder fee, with position alone telling power from channel.
- The current 1 k series resistors on 3.3 V give about 1.3 mA. Check the brightness through 6 mm of light pipe plus 3 mm of wall, and drop to 470 Ω if it is too dim.
- The current gen.py LED_G (C72043) and LED_Y (C72038) both have **0 stock** and are top-view anyway, so replace them.

## 4. Side-push tact switch (CH button)

The CAD box is 3.5 × 3.4 × **2.9 mm tall**, with the actuator 1.4 mm above the board. The EVQ-P7 family is a 3.5 × 2.9 mm footprint, **1.35 mm tall**, and its 1.7 mm wide knob is centred roughly 0.7–0.8 mm above the board (read off the drawing). So 2.9 is the depth, not the height. **Re-align the plunger axis to the knob**, or make the plunger face at least 2.2 mm across.

| Option | MPN | LCSC | Stock | $/100 | $/1000 | Notes |
| --- | --- | --- | ---: | ---: | ---: | --- |
| **Rec.** | Panasonic EVQP7C01P | C388883 | 11,589 | 0.147 | 0.113 | 2.2 N. Has the locating boss, which takes side load from the plunger. Highest EVQ-P7 stock |
| Alt | Panasonic EVQP7J01P (the CAD's reference) | C2828254 | 3,650 | 0.168 | 0.150 | 1.6 N, no boss |
| Alt | Panasonic EVQP7A01P | C79167 | 6,453 | 0.142 | 0.108 | 2.2 N, no boss |
| Cheap, unverified fit | HYP 1TS003B-1600-3500A-CT | C255808 | 61,947 | 0.035 | 0.030 | 4.6 × 1.8 mm side switch. The actuator height isn't checked against the plunger yet |

## 5. Side-actuated slide switch (power)

The CAD box is 6.7 wide × 2.9 deep × 2.0 mm tall, with the actuator 1.4 mm above the board. It only switches the AO3401A soft-power gate, so a 50–100 mA rating is enough.

| Option | MPN | LCSC | Stock | $/100 | $/1000 | Notes |
| --- | --- | --- | ---: | ---: | ---: | --- |
| **Rec.** | SHOU HAN MSK12C02 | C431540 | 246,702 | 0.041 | 0.036 | 8 × 2.8 mm with tabs, actuator 1.4 mm up (matches the CAD). It is already in the repo catalogue (gen.py), so one part serves both boards. It is 8 mm wide against 6.7 in the CAD: check the gap to the CH plunger at y 8.5 (about 1.2 mm) |
| Alt (6.7 mm body) | HanElectricity MSK12C02G15-B | C22435661 | 45,694 | 0.028 | 0.019 | 6.7 × 2.8 mm body, 1.45 mm tall, 1.5 mm knob. Fits the CAD envelope exactly |
| CAD reference | C&K PCM12SMTR | C221841 | 6,438 | 0.806 | 0.716 | Same footprint class, 20× the price |

## 6. 3.3 V regulator

Needs: 4.5–4.95 V in fresh, about 3.0 V near empty. **The NORA-B2 operating range is 1.7–3.5 V** (data sheet table, absolute max 3.8 V), so the brief's "3.6 V limit" is a little generous. Radio peak is 9.8 mA at +7 dBm (data sheet table 14). All the LDOs below pass the pack straight through once it drops under 3.3 V.

| Option | MPN | LCSC | Lib | Stock | $/100 | $/1000 | Iout / Iq / Vin max | Notes |
| --- | --- | --- | --- | ---: | ---: | ---: | --- | --- |
| **Rec. (keep)** | Holtek HT7533-1, SOT-89 | C14289 | **Basic** | 262,458 | 0.104 | 0.076 | 100 mA / 2.5 µA / 30 V | Already in the schematic. 100 mA is about 4× the board's 3V3 load once the add-on 3V3 pins are gone. 30 V input survives any wrong pack |
| Alt | Torex XC6206P332MR-G, SOT-23 | C5446 | **Basic** | 733,087 | 0.103 | 0.078 | 200 mA / 1 µA / 6 V | Smaller. Fresh alkalines (up to 4.95 V) sit inside its 6 V max |
| Alt | Richtek RT9080-33GJ5, TSOT-23-5 | C841192 | Ext | 6,287 | 0.097 | 0.077 | 600 mA / 2 µA / 5.5 V | Has an EN pin. A TECH PUBLIC version, C20617299, has 29,037 stock |
| Alt | TI TPS7A0233DBVR | C5142805 | Ext | 3,490 | 0.445 | 0.417 | 200 mA / 25 nA / 6 V | Lowest Iq, but the soft-power switch already cuts all off-state drain |

## 7. Brown-out under stall (about 1.65 A, three motors)

Capacitors alone can't hold the rail through a stall that lasts until firmware notices. 220 µF supplying 1.65 A droops 1 V in about 0.13 ms. Recommended layers, cheapest first:
1. **Isolate the radio rail.** Feed the LDO from VBAT through a Schottky (B5819W SL, **C8598 Basic**, 1.73 M stock, $0.024) into a 22 µF + 100 µF reservoir. The module (about 10 mA) then rides through motor-start dips of tens of ms, and the reservoir can't be drained back into the motors. The cost is about 0.3 V of headroom, which is harmless because the module runs to 1.7 V.
2. **Bulk on VBAT at the drivers:** 2 × 220 µF 10 V aluminium, RVT1A221M0605, **C72494**, 913 k stock, $0.026 / $0.016, 6.3 × 5.4 mm. Keep the existing 2 × 22 µF 0805 (C45783, Basic).
   - Optional ceramic: CL31A476MQHNNNE 47 µF 1206, C68361, 670 k stock, $0.12.
   - Avoid the Basic tantalum TAJB107K006RNJ (C16133). A 6.3 V tantalum on a rail up to about 5 V breaks the usual 50 % derating.
3. **Cap stall current in hardware.** The DRV8833 trips at VTRIP 160–240 mV / Rsense. Today's 0R33 gives about 0.6 A per bridge. **0R47 gives about 0.43 A**: RL1206FR-070R47L, C327076, 10,499 stock, $0.023. That is about the N20's own stall current at 4.5 V, so no torque is lost on a fresh pack, and the worst case is held to about 1.3 A for three motors.
4. **Firmware:** stop on stall (current or nFAULT plus timeout), and read VBAT before a heavy move. The nRF54L POF comparator gives an early warning.
5. **Test** on a nearly flat pack (about 1.0 V per cell) with all three motors stalled.

## 8. Motor drivers and aux end-of-travel sensing

| Option | Parts | LCSC | Stock | $/100 | Notes |
| --- | --- | --- | ---: | ---: | --- |
| **Rec.: keep 2 × DRV8833PWPR** | TI DRV8833PWPR | C50506 | 33,951 | 1.076 ($0.987 @1000) | One part type and already placed. Put the aux motor alone on U3 bridge A, and run **U3's AISEN node through 10 k / 100 nF to a free AIN pin**. That pin reads 0–0.2 V for 0–0.43 A (with 0R47), so the firmware sees the current rise at end of travel with no new IC. The spare bridge stays free for later |
| Alt (cost) | ZHONGKEWEI AT8833CT, pin-compatible with DRV8833 | C575404 | 10,063 | 0.228 ($0.174) | Saves about $1.70 a board. Data sheet in the repo. Second-source quality isn't proven: bench-test before switching |
| Alt: aux on a single-channel part | TI DRV8837DSGR, WSON-8 | C39159 | 27,016 | 0.164 ($0.117) | **No current sense output.** A ground shunt would also shift its logic ground. That leaves only a timeout. It also adds a second part type, so no saving at small runs |
| Alt: aux, cheapest | Fuman TC118S, SOP-8, 2.4–7.2 V | C88308 | 179,125 | 0.055 ($0.042) | No sense. Its 2.4 V minimum is fine for this pack |
| Not rec. | DRV8212DRLR / DRV8210PDSGR / RZ7899-MS | C3681309 / C5218852 / C22462553 | 5,732 / 939 / 38,932 | 0.60 / 0.54 / 0.37 | Dearer or low stock. The DRV8231(A) has a current output (IPROPI) but needs VM ≥ 4.5 V, so it won't work on 3×AAA |

Note on ISEN sensing: during PWM slow decay the current recirculates through the low-side FETs and skips Rsense. Sample in the on-time or low-pass the signal, and treat the reading as a trend.

## 9. Add-on detection: Hall sensor (not used)

Dropped 2026-12-22: the remote runs the add-on motor whether or not an add-on is fitted, so nothing needs to know. The research is kept in case that changes.

| Option | MPN | LCSC | Stock | $/100 | $/1000 | Vdd / Iavg / Bop | Notes |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| **Rec.** | TI DRV5032FADBZR, SOT-23 | C140921 | 150,655 | 0.133 | 0.097 | 1.65–5.5 V / 1.6 µA at 20 Hz / ±4.8 mT omnipolar, push-pull | Works down the whole battery range (to 1.65 V), and omnipolar means magnet polarity doesn't matter |
| Alt (cheap) | Hallwee HAL2041SO, SOT-23 | C22400320 | 152,798 | 0.042 | 0.037 | 2.0–5.5 V / 2.5 µA / ±2.5–3.5 mT, open-drain | One-third the price. Its 2.0 V minimum is above the module's 1.7 V floor |
| Alt | Diodes AH1806-W-7 | C126663 | 21,380 | 0.208 | 0.153 | 2.5–5.5 V / 8 µA | Higher minimum supply |

One sensor gives present / absent only. Telling 4 add-ons apart needs either 2 sensors (2 bits) or magnets at different positions. Choosing on the remote needs no hardware.

## 10. NORA-B226 availability

- **LCSC/JLCPCB:** listed as **C48581114, 0 stock** (list prices $12.39 @100, $4.70 @1000). Assembly needs JLCPCB global sourcing (not checked; needs a JLCPCB login) or consigned parts.
- **DigiKey:** 672-NORA-B226-00BCT-ND (cut tape) / -TR-ND (reel). **In stock: 3,000**, $5.55 @1, $4.5375 @500 (reel). The manufacturer's standard lead time is 20 weeks, but that only bites once the stock is gone. The 17-week figure in the open list is stale.
- **Others (from Octopart, not verified):** Future $4.28 @500 reel, Avnet / Arrow $4.54 @500, Braemac $4.50, Rochester (NORA-B226-00B-00) $3.82–4.54 @500. Mouser fetch returned 403 (not checked).
- **Same-family parts in stock at LCSC now (small quantities):** NORA-B206-00B (nRF54L15) **C42859754, 21 pcs, $8.75**; NORA-B216-00B (nRF54L10) **C48541627, 10 pcs, $8.66**. They share the NORA-B2x6 package and trace antenna. Confirm the pinout against \`nora_lib.py\` before swapping. Either would unblock a 2–5 board JLCPCB run with no consignment.
- No third-party nRF54L05 module turned up at LCSC (nRF54L15 bare QFN C42458750 is in stock but needs an RF layout, so not recommended).

## 11. Antenna keep-out (NORA-B2 SIM UBXDOC-465451970 R03 §3.2.4, Fig. 6)

- Put the module **at the centre of a board edge**, antenna end at the edge.
- Antenna keep-out: **no copper on any layer, 8.2 mm wide (6.0 mm core) × 2.4 mm deep**, plus a 0.8 mm board-edge strip with no metal traces.
- Host ground plane **≥ 10 mm on the three non-edge sides** of the module. Solid GND under the module except under the antenna. Stitch plenty of vias.
- **No tall or large parts within 10 mm** of the antenna. **10 mm clearance to the casing** (PC/ABS are best). No metal enclosure, metal-flake plastic or metallic paint.
- **Placement suggestion for v0.5 (needs a CAD check):** the front short edge (x +55.8), centred at y 0, between the add-on nut blocks at y ±17. The steel M3 screws there would be about 13 mm from the antenna edge. The cells end about 12 mm back (x ≤ 40.75), and the printed front axle is plastic.
  - Things to check: the 3 mm plywood end wall sits right at the edge (inside the 10 mm casing guideline; wood is a low-loss dielectric, but expect some detuning), and that no add-on screw or nut comes within 10 mm.
  - Alternative: a side-edge centre, if the axle blocks leave a 30 mm copper-free span.

## 12. gen.py catalogue lines flagged "verify"

| gen.py key | Current entry | Result |
| --- | --- | --- |
| 330k | C23137 0603WAF3303T5E | ✅ Basic, 664,785 stock, $0.0017 |
| 10n | C57112, MPN CC0603KRX7R9BB103 | ⚠ The C-number is right (Basic, 4.1 M stock), but it is **FH 0603B103K500NT**, not the Yageo part. Fix the MPN string |
| 2u2 | C23630 CL10A225KO8NNNC | ✅ Basic, 3.1 M stock |
| LED_G | C72043 Everlight 19-217 | ❌ 0 stock and top-view. Replace with the side-view picks in §3 |
| LED_Y | C72038 Everlight 19-213 | ❌ 0 stock. Replace as above |
| PTS645 (remote) | PTS645SL70SMTR92LFS | ❌ C285485, **2 in stock**. Use PTS645SK43SMTR92LFS **C221871** (4.3 mm, 11,509 stock, $0.209 / $0.158) or PTS645SK50SMTR92LFS **C221872** (5.0 mm, 8,950, $0.267 / $0.193). Check the cap height |
| SLIDE_V (remote) | C&K OS102011MS2QN1 | ❌ C221829, 1 in stock. OS102011MS2QN1C **C2800116** has 450 ($0.667 / $0.479). SS-12D00-G3 **C22355741** has 12,293 ($0.030 / $0.025), but its pitch and footprint differ from the OS102011 footprint |
| 4u7H (remote) | Murata LQM18PN4R7MFRL "pick a JLC part" | ✅ **C114862**, 89,729 stock, $0.069 / $0.053 (620 mA). Cheaper: Chilisin CPY160808T-4R7M-NP C295681, 147,297 stock, $0.034 |
| BT2462 (remote) | Keystone 2462 | ⚠ C3029547, only 123 stock, $1.00. Through-hole and hand-soldered anyway, so buy from DigiKey |
| NORA-B226-00B | — | See §10 (C48581114, 0 stock) |
| AN54LQ-P05 (remote) | — | Not listed at LCSC (search found nothing). DigiKey Marketplace only, as already noted |
| Already ✅ in gen.py, re-checked live | C21190, C25804, C25803, C22935, C14663, C15849, C15850, C45783, C15127, C14289 (all Basic), C22393, C50506, C318884 (TS-1187A, Basic), C431540, C131337, C131342 | All in stock |

**Delete from the v0.5 board, per the open list:** J4/J5 add-on JST PH6 (C131342), R7/R8 ID pull-ups, R9/R10 AUX series resistors and the AUX/ID nets. The motors no longer use JST (J2/J3), see §2.
**Battery divider retune:** 1 M / 330 k gives VBAT × 0.248, which is 1.23 V at 4.95 V. Check that against the nRF54L05 SAADC range and reference you plan to use.

## Decisions still needed from Will

1. **Cell pitch** 11 → about 12.5 mm for the SMT clips (or pick option B through-hole plates and accept hand soldering).
2. **LED colours:** green power + amber channels (rec.), or a single colour for all four.
3. **Plunger and knob re-alignment** to the real part heights (button 1.35 mm tall, switch about 1.45 mm tall; actuator centres about 0.7–1.0 mm, not 1.4).
4. **Hall sensor or choose-on-remote.** If Hall: one sensor (present / absent) or two (ID).
5. **Rsense 0R33 → 0R47** to cap stall current.
6. **NORA source:** decided 2026-12-28, NORA-B206-00B (C42859754) on both boards.
7. **Antenna edge:** front short edge centre (suggested) vs a side edge, once the CAD check is done.
