# Constructors v3 pricing for 500 robots: radio and motors (2026-12-12)

> **Decision 2026-12-13 (Will): spring/pogo motor contacts.** Bare-lug N20s clip down onto BAT WIRELESS BWCD-L5.0W2.0H2.5 SMD pogo contacts (LCSC C2826549, 2 per motor) placed by JLCPCB. This replaces options A, B and C below for the vehicle; the options are kept as the research record. 3×AAA, 7 mm wheels and 14 mm tracks are also decided. Details: [contacts/README.md](../motor-options/contacts/README.md). The aux (PTO) motor sits 5.75 mm higher, so it uses 2 × YIYUAN YTC1P-8535-01 (LCSC C5221289, 12 mm free, about $0.10): see contacts/README.md.


Status: recommendation for Will. Schematics and `pcb/gen.py` are unchanged on this branch. Prices are from pages fetched 2026-12-12; estimates are marked. Nothing has been ordered.

## Summary
- **Radio: keep the current design.** Use NORA-B226 on the vehicle and AN54LQ-P05 on the remote. Both use the Nordic nRF54L05, so they share one firmware and run straight off the cells (1.7–3.6 V) with no buck-boost. Each module's FCC grant suits its board. What's missing is sourcing: consign both modules to JLCPCB.
- **ESP32-C3 is dropped.** Its modem-sleep floor is 13–23 mA and its radio RX is 82 mA, where the nRF54L05 draws 3.3 mA. It also needs 3.0 V or more, which forced a buck-boost.
- **Motors: keep the N20 body and the DRV8833 drivers.** Preferred: **C, N20 with factory leads and a PH2.0 plug** into an SMD PH2.0 header that JLCPCB places. That is 0 in-house joints and no glue, if Aslong's adder for leads and plug is small. Fallback: **A, motor tabs soldered into plated PCB slots** (6 joints per robot, no extra parts).

## Radio comparison
| Module (SoC) | FCC ID / exposure condition | Supply | BLE RX / TX 0 dBm / off | Price, stock | Fit |
|---|---|---|---|---|---|
| **u-blox NORA-B226** (nRF54L05) | XPYNORAB2, Single Modular (2025-06-18). Needs at least **1.5 cm** separation from people | 1.7–3.6 V | 3.3 mA / 4.8 mA / 0.6 µA System OFF (NORA-B2 datasheet) | DigiKey $4.5375 at the 500 tier, **3,000 in stock**; LCSC 0 | Vehicle: already in the schematic, all 15 signals + SWD assigned |
| **Raytac AN54LQ-P05** (nRF54L05) | SH6AN54LQ. Original grant 2025-07-30 required 20 cm; **C2PC 2026-08-13 "for portable use evaluation"**: portable exposure is evaluated for the specific host | 1.7–3.6 V | RX 3.3–3.6 mA, TX 5–8.3 mA (DigiKey parameters) | DigiKey Marketplace $4.65 at qty 1, 50 in stock, ships in about 14 days from Raytac. **Get a Raytac quote for 505** | Remote: already in the schematic; runs on 2×AA directly |
| Raytac MDBT42Q (nRF52832) | SH6MDBT42Q, 20 cm (C2PCs add antennas) | 1.7–3.6 V | Older nRF52, higher current | DigiKey Marketplace $4.80 at qty 1, 37 in stock | No benefit, needs rework |
| Raytac MDBT42V (nRF52832) | SH6MDBT42V, 5 cm; C2PC 2026-10-16 "updating RF exposure environment" | 1.7–3.6 V | as above | DigiKey 30 in stock | No benefit |
| Raytac MDBT50Q (nRF52840) | SH6MDBT50Q, "This is a portable device" | 1.7–5.5 V | Higher current | DigiKey Marketplace $6.40 | Costs more |
| Silicon Labs BGM220PC22HNA2R (EFR32BG22) | Grant not checked (fccid.io page failed to load) | 1.8–3.8 V | Low power | DigiKey **$5.34171 at 1,000**, 1,332 in stock | New firmware stack and a new schematic. Runner-up only if Nordic sourcing fails |
| u-blox ANNA-B112 (nRF52832) | XPYANNAB1, stand-alone, SAR-exempt at 5 mm (C2PC 2024-06-04) | 1.7–3.6 V | Older nRF52 | DigiKey reel only; LCSC 15 at $14 | Costs more |
| Espressif ESP32-C3-WROOM-02 (rejected) | 2AC7Z-ESPC3WROOM, portable C2PC | **3.0–3.6 V** | RX 82 mA, modem-sleep 13–23 mA | $2.08, JLCPCB stock 8,413 | Needs a buck-boost and costs battery life |

**Pick:** the current split, NORA-B226 on the vehicle and AN54LQ-P05 on the remote. Reasons:
- No schematic rework, and one SoC and one firmware for both boards.
- Best battery life of the candidates.
- The vehicle module's 1.5 cm limit is fine for a floor toy.
- The remote module's portable C2PC is the better fit for a handheld.

**Runner-up:** NORA-B226 on both boards. This is the fallback if Raytac can't supply 505 at a price close to $4.65.
- It means one purchase from DigiKey, which has 3,000 in stock.
- Cost: the remote schematic and footprint need rework (pin re-map in `gen.py`; the shell CAD may need to move).
- FCC: the 1.5 cm condition has to be checked with a TCB. At up to 8 dBm (6.3 mW), KDB 447498 SAR exclusion still holds at 5 mm, but the grant condition is the deciding factor.

**One module type on both boards vs two:** we already have one SoC on both. Two module part numbers only add a second purchase, not a second firmware.

**What the FCC path still needs:**
- Part 15B testing of each finished board as an unintentional emitter.
- "Contains FCC ID: XPYNORAB2" and "Contains FCC ID: SH6AN54LQ" labels.
- The installation and manual text each module maker requires.
- For the remote, the host-specific portable RF-exposure assessment that the AN54LQ C2PC calls for.

## Consignment, as costed
- **JLCPCB consignment terms** (https://jlcpcb.com/help/article/consignment-part-terms-conditions):
  - Import handling is 2% of declared value, with a $10 minimum per shipment.
  - Import duty plus 13% VAT is a **refundable deposit**.
  - Loose parts cost $0.142 each, so ship on tape and reel. DigiKey sells NORA on T&R.
- **Global sourcing** (https://jlcpcb.com/help/article/how-to-use-jlcpcb-global-sourcing-parts-service): no shipping charge, but modules may carry 3–30% customs fees. Consigning from DigiKey costs less and is easier to predict.
- **Costed in v3:**
  - 2% handling: $92.79 per 500.
  - Inbound courier: $150 ESTIMATE.

## Motors
Baseline: 3× Aslong N20 50:1, 6 V, 300 rpm. $4.50 each from the RobotShop 50-pack at $225, "In stock (1000 units)". Leads are soldered to 2.54 mm pads and the motor is glued. That is about 12 joints per robot plus 6 wires and glue.

| Option | In-house joints / robot | Extra parts | Motor $ / robot | Rework | Source |
|---|---:|---|---:|---|---|
| **C. N20 with factory leads + PH2.0 plug** | **0** | 3× HX-PH2.0-2ALB SMD header C52016421 ($0.0197, 26,369 in stock), placed by JLCPCB | $13.50 + Aslong adder (**not quoted**) | Footprint swap M1–M5 from 2.54 pads to the PH2.0 SMD header; leave room for leads in the CAD. Motor clip unchanged | Aslong JGA12-N20 "With Lead Wire" (MOQ 100, price on request, 5–8 work days, 5,000/day): https://www.aslongdcmotor.com/sale-41270082-aslong-jga12-n20-custom-threaded-shaft-with-lead-wire-6v-10-1500rpm-micro-dc-reduction-motor-brushed.html |
| C2. DFRobot N20 with PH2.0 socket | 0 | Header + PH2.0 cable (not priced) | $3.40 each, but only 1:150 / 133 rpm confirmed | as C | https://www.dfrobot.com/product-3176.html |
| **A. Tabs soldered into plated slots** | 6 | none | $13.50 | Footprint becomes 2 plated slots at each motor's tail; the clip has to hold the tail tight to the board | RobotShop Aslong link above |
| B. Pololu JST-SH connector board | 6 (board onto motor) | 3 boards ($0.76 each: 5096 2-pack $1.52 at the 100 tier) + 3× SM02B-SRSS-TB + 3 cables (not priced) | $16.00 + cables | Footprint swap | https://www.pololu.com/product/5096 |

Stall current at 6 V for this motor class: Pololu HP 6 V 50:1 is 1.6 A. Our 0R47 sense resistors limit each DRV8833 bridge to about 0.43 A, so the driver protects the motor. No driver change is needed for any option.

**Recommendation:**
1. Ask Aslong to quote JGA12-N20 50:1 6 V with 80–100 mm leads crimped into a JST PH2.0 2-pin housing, 1,500 pcs.
2. If the adder is at or below about $0.30 per motor, pick C. It means no soldering in house, no glue, and only a footprint swap on the board.
3. Otherwise pick A.

Every option keeps the N20 body, so the drive train and wheels stay as they are.

Images, in `docs/bom/motor-options/images/`:
- `C_aslong-jga12-n20-with-lead-wire.jpg`
- `C2_dfrobot-n20-ph2.0-plug_main.jpg`, `C2_dfrobot-n20-ph2.0-plug_back.jpg`, `C2_dfrobot-n20-ph2.0-plug_dimensions.jpg`
- `A_aslong-n20-bare-terminal-tabs.jpg`
- `B_pololu-5096-jst-sh-connector-board-on-motor.jpg`

Drawings and datasheets are in `docs/bom/motor-options/docs/`.

## Cost per robot / per 500 (details in `pricing-500-v3/`)
| Variant | Per robot | Per 500 |
|---|---:|---:|
| Baseline v0.5 (LCSC list price for NORA, Unikeyic AN54LQ, glued N20) | $50.17 | $25,083 |
| ESP32-C3 version (rejected) | $41.85 | $20,925 |
| **v3-A**: consigned NORA + AN54LQ, tab-in-slot N20 | **$47.92** | **$23,960** |
| **v3-C**: same, pre-wired PH2.0 N20 (adder excluded) | **$48.02** + ~$0.33 per $0.10/motor adder | **$24,010** + ~$165 per $0.10 |
| v3-B: connector boards (cables excluded) | $50.68 | $25,342 |

## Open decisions
1. Get Raytac's volume quote for AN54LQ-P05; if it isn't available, switch the remote to NORA-B226 (rework).
2. Get Aslong's quote for the leads + PH2.0 adder, then choose motor option C or A.
3. Confirm the remote's portable RF-exposure path with a test lab or TCB.
4. Still open: vehicle and remote layouts (still v0.3), the 4WD 0R22 resistor, and wheel production.
