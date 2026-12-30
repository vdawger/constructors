# Remote board: parts options (v0.5 follow-up)

Researched 2026-12-11. Live data: JLCPCB parts-library API (stock, tier prices; Basic/Extended), LCSC product pages (params), DigiKey/Octopart (holders). Prices are USD per piece from JLC at the 100 and 1000 breaks. Extended parts add a one-time $3 feeder fee per distinct part. Datasheets are not kept in git: [`datasheets/sources.csv`](datasheets/sources.csv) lists them under `remote/<category>/<MPN>` with their LCSC numbers, and `python3 docs/datasheets/fetch.py` downloads the ones that have a URL.

Context from the repo: remote powered by 2xAAA direct (about 3.2 V fresh to about 2.0 V near empty, nRF54L05 module runs 1.7 to 3.5 V). LEDs are driven straight from GPIO through a series resistor (currently 1 k). Shell constants in `cad/solidcraft/gen/remote.py`: TACT_H 7.0, SLIDE_BODY 8.6x4.3x4.7, SLIDE_ACT 2.0, SLIDE_TOP 8.7, holder 51.31x24.51x12.8 (MPD BC2AAAPC 2xAAA).

## 1. Green and amber 0603 LEDs, and resistor

Every Basic 0603 LED at JLC is red (KT-0603R C2286) or out of stock (Everlight C72043 green and C72041 blue show 0 stock), so green and amber are Extended whatever we pick. Use AlInGaP chips (yellow-green 570 nm, yellow-amber 590 nm, orange 605 nm). They have Vf 1.8 to 2.4 V at 20 mA and a knee near 1.9 to 2.0 V (curves in the XL-1608 datasheets), so they still light at about 2.4 V pack voltage. True InGaN "green" (520 to 525 nm, Vf 2.6 to 3.3 V, e.g. KT-0603G C12624, XL-1608UGC-04 C965804) goes dark below about 2.8 V and is not recommended on a direct 2xAAA GPIO drive.

| Colour | MPN | LCSC | Type | Stock | @100 | @1000 | Vf (20 mA) | Iv (20 mA) | Notes |
|---|---|---|---|---|---|---|---|---|---|
| Green (yellow-green 570 nm) | **XL-1608SYGC-06** (Xinglight) | C965805 | Ext | 1,052,589 | 0.0057 | 0.0044 | 1.8 to 2.4 V | 50 to 120 mcd | 1.6x0.8x0.6, 120 deg. Recommended. |
| Green | LTST-C190KGKT (Lite-On) | C125094 | Ext | 48,330 | 0.0177 | 0.0132 | 1.9 to 2.4 V | 18 to 71 mcd | Name brand, same part family as the earlier Lite-On choice. About 3x the price. |
| Green | TZ-P2-0603YGTCS1-0.6T (Tuozhan) | C916074 | Ext | 438,845 | 0.0084 | 0.0064 | 1.9 to 2.4 V | about 50 mcd | Second generic source. |
| Amber (yellow-amber 590 nm) | **XL-1608UYC-06** (Xinglight) | C965802 | Ext | 999,950 | 0.0073 | 0.0058 | 1.8 to 2.4 V | 80 to 210 mcd | Recommended. Same package and datasheet format as the green, so one footprint. |
| Amber | LTST-C190KSKT (Lite-On) | C125095 | Ext | 60,773 | n/a | n/a | 1.8 to 2.4 V | 28 to 180 mcd | Lite-On amber (584.5 to 597 nm). Price not re-verified with verify.py; JLC list price about 0.0233. |
| Amber/orange (605 nm) | XL-1608UOC-06 (Xinglight) | C965800 | Ext | 436,448 | 0.0071 | 0.0056 | 1.8 to 2.4 V | 80 to 210 mcd | Redder, reads as "orange" rather than amber. |
| Amber | TZ-P2-0603YTCS1-0.6T (Tuozhan) | C779454 | Ext | 153,517 | 0.0086 | 0.0067 | 1.8 to 2.4 V | about 200 mcd (LCSC) | Second generic source. |

Recommendation: XL-1608SYGC-06 (green) and XL-1608UYC-06 (amber). Both about $0.005 each at 1000 with about 1M in stock. They add two Extended feeder fees ($6 one-time) unless the remote has only one LED type.

### Resistor

Model: I = (VDD - Vf - Vdrop) / R with Vf of about 1.95 V near 2 mA (read off the Xinglight V-I curve; the datasheets only guarantee Vf at 20 mA) and an assumed 0.1 V GPIO drop. The GPIO drop and the per-pin current limit of the module are not verified, so check them on the bench.

| R | 3.2 V (fresh) | 3.0 V | 2.6 V | 2.4 V |
|---|---|---|---|---|
| 220 ohm | 5.2 mA | 4.3 mA | 2.5 mA | 1.6 mA |
| 330 ohm | 3.5 mA | 2.9 mA | 1.7 mA | 1.1 mA |
| **470 ohm** | **2.5 mA** | **2.0 mA** | **1.2 mA** | **0.7 mA** |
| 1 k (current) | 1.15 mA | 0.95 mA | 0.55 mA | 0.35 mA |

Recommendation: 470 ohm 0603 1% (**0603WAF4700T5E, C23179, Basic**, 4.6M stock, $0.0020 @100, $0.0016 @1000). It keeps fresh-cell current at or below about 2.5 mA (inside a standard-drive GPIO budget) and the LEDs still visible near 2.4 V. 330 ohm (C23138, Basic, 2.2M stock) is the brighter alternative if the GPIO is set to high drive. Relative luminance from the curve at 2 mA is about 0.15 to 0.2 of the 20 mA value, so 80 to 210 mcd parts give roughly 12 to 40 mcd, which is clearly visible. 1 k (C21190) is too dim on a half-used pack.

## 2. Power slide switch

Drawings were read from the datasheets. The shell has the actuator top at 8.7 mm above the PCB and an actuator pointing UP (top-face slider).

| MPN | LCSC | Type | Stock | @100 | @1000 | Mount | Footprint | Height (seating to top of knob) | Notes |
|---|---|---|---|---|---|---|---|---|---|
| C&K OS102011MS2QN1C (current) | C2800116 | Ext | 450 | 0.667 | 0.479 | THT, vertical knob | 3 pins, 2.0 mm pitch (existing KiCad CK footprint) | about 8.7 (shell assumption) | Stock too low and 16x the cost. |
| **SS-12D00-G3** (Sofng) | C22355741 | Ext | 12,211 | 0.0296 | 0.0252 | THT, vertical knob | **3 pins, 2.5 mm pitch (5.0 mm overall)**, 8.8 x 3.9 body, new footprint | body 3.5 + knob 3.0 = **6.5 mm** (datasheet header says H 7.2 max) | 2 mm travel, 0.5 A. |
| SS-12D01-G3 (Dealon) | C2998803 | Ext | 9,381 | 0.0337 | 0.0255 | THT, vertical knob | 3 pins, 2.5 mm pitch, 8.5 x 3.8 | 3.5 body + 1.5 knob, about 5.0 | Knob too short. |
| MSS12C02LS-BB2.0 (Shou Han) | C3008585 | Ext | 51,189 | 0.0908 | 0.0708 | **SMD**, vertical knob | 6.65 x 2.75 SMD tabs, 3 signal pads at 1.5 to 3.0 mm | about 3.4 (LCSC) | JLC places it, no pins under the holder. Short knob, needs a shell cut-out. |
| SK12D07VG4 / VG5 | C393937 / C431548 | Ext | 105,947 / 62,372 | 0.034 / n/a | 0.023 / n/a | THT, **horizontal (side) handle** | 3 pins 2.0 mm + 2 tabs | 4.7 body, handle on the side | Wrong actuator direction for a top-face slider. Rejected. |

Recommendation: **SS-12D00-G3 C22355741**, with these footprint and mechanical implications:

1. **New footprint**: 3 holes at 2.5 mm pitch (pins 5.0 mm span), not the 2.0 mm C&K pattern. SLIDE_PIN_TO_CENTRE changes from 2.0 to 2.5 in remote.py.
2. **Height**: 6.5 mm (maybe up to 7.2) against 8.7 now. Set SLIDE_BODY height 3.5 and SLIDE_TOP about 6.5, and recheck the shell cut-out.
3. **Pins 3.0 mm below the PCB**: SW1 (at -22, -18.5) is inside the footprint of the BT1 holder (about 59.5 x 32.9) on the other side, so 3 mm pins collide with the holder back. Either move SW1 off the holder area, or trim the pins (manual step), or pick the SMD MSS12C02LS-BB2.0 instead. I did not check the C&K part's pin length in this pass.
4. Pinout: common pin is the middle one, as in the C&K part.

## 3. Tactile button height (7 mm)

The 5.0 mm part (C&K PTS645SK50SMTR92LFS C221872: 8,950 stock, $0.267 @100, $0.193 @1000) is the one that happened to be in stock. 7 mm 6x6 gull-wing SMD tact switches from other makers are in good stock at about one tenth of that price, so the shell can keep TACT_H = 7.0.

| MPN | LCSC | Type | Stock | @100 | @1000 | Height | Force | Notes |
|---|---|---|---|---|---|---|---|---|
| **KH-6X6X7H-STM** (Kinghelm) | C2837533 | Ext | 214,784 | 0.0264 | 0.0164 | 7.0 | about 160 gf | Pad gap 6.5, outer 9.4 mm. Recommended: highest stock, lowest price. |
| TS-1002S-07026C (Xunpu) | C455114 | Ext | 28,588 | 0.0375 | 0.0278 | 7.0 | 260 gf | Land pattern 6.5 gap, 9.5 outer, 3.4 gap, 5.6 outer, which gives pad centres of +/-3.975 x +/-2.25. This is the PTS645 pattern, so it is the zero-footprint-change alternative. |
| K2-6639SP-G4SC-04 (Hroparts) | C129462 | Ext | 9,594 | 0.0425 | 0.036 | 7.0 | 250 gf | Land pattern L1 7.2 x 3.9 per drawing. |
| TS-1102S-C-G-B (XKB) | C381044 | Ext | 9,966 | 0.0424 | 0.0288 | 7.0 | 260 gf | Same maker as the TS-1187A already in the repo. |
| SH-6X6X7H-TP (Shou Han) | C42416257 | Ext | 2,976 | 0.029 | 0.0192 | 7.0 | 250 gf | Lower stock. |

Recommendation: **KH-6X6X7H-STM**. Eight buttons per remote cost under $0.15, so choose on stock and robustness. Footprint caveat: all of these have 6x6 bodies, 4 gull-wing leads, and pad centres within about 0.1 to 0.2 mm of the PTS645 pattern. Overlay the chosen datasheet land pattern on the KiCad PTS645Sx43SMTR92 pads before ordering (I read the numbers off the drawings but did not overlay them in KiCad).

Also noted: ZX-QC66-7.5TP (C7470157, 7.5 mm, 229k stock, $0.0267 @100) and KH-6X6X5H-STM (C2837531, 5 mm, 907k stock, $0.0185 @100) if the cap height ever changes.

## 4. Second source for the 2xAAA holder

From 2026-12-24 to 2026-12-28 the remote used the MPD BC2AAAPC 2xAAA holder (DigiKey BC2AAAPC-ND), hand-soldered and not in the JLC BOM (changed 2026-12-24, so every cell in the kit is AAA). No LCSC listing was found for it. The rows below are the earlier 2xAA holder research, kept for reference: LCSC carried only 123 Keystone 2462 (C3029547, $0.997), and the MYOUNG BH-AA-xxx parts at LCSC are **single-cell** holders.

| Option | Source | Stock | Price | Size / footprint | Notes |
|---|---|---|---|---|---|
| **Keystone 2462** (earlier 2xAA holder) | DigiKey 36-2462-ND | 50,863 (plus 33,500 at factory) | $1.27 @1, $1.03 @25, $0.726 @1000, $0.637 @5000 | 59.5 x 32.9 x 16.0, PC pins 27.10 mm apart | Same part, so zero footprint change. Not stocked at JLC, so hand-assembly (or buy and ship separately). Recommended second source. |
| MPD BH2AAPC (Memory Protection Devices) | DigiKey BH2AA-PC-ND; Master Electronics | 2,229 DigiKey, 601 Master | $3.45 @1, about $1.73 at the top break | PCB through-hole, PC pin | Near drop-in per the description, but I did not get a drawing, so confirm pin spacing before relying on it. Also BH2AAPC-4 (DigiKey 8,760 in stock, $3.33 @1). |
| 2 x BH-AA-A1AJ020 (MYOUNG) single-cell | LCSC C5290181 | 2,255 | 0.268 @100 / 0.232 @1000 each | 56.3 x 13.8 x 16.75 each; pins 51.55 apart; 2.5 mm holes | Needs a new layout (two holders side by side, cells wired in series). Only enough stock for about 1,000 remotes. |

Choice until 2026-12-28 (see the decisions below): MPD BC2AAAPC (DigiKey BC2AAAPC-ND), 51.3 x 24.5 x 12.8 mm, PC pins. Fallback: Keystone 2468 (DigiKey 36-2468-ND), a 2xAAA holder that needs its own footprint. Check DigiKey stock before buying. Mark the holder as a non-JLC (manually fitted) part. The earlier recommendation was to keep the Keystone 2462 and add DigiKey 36-2462-ND as its second source.

## Unverified items

- GPIO drop and per-pin current limit of the nRF54L05 module at 2 to 3 mA (assumed 0.1 V, standard drive).
- LED Vf at 2 mA is read off a datasheet graph, not a guaranteed value.
- Button pad geometry vs KiCad PTS645 footprint: read off drawings, not overlaid.
- SS-12D00-G3 knob height: 6.5 mm per the drawing (3.5 + 3.0) against 7.2 in the datasheet header. Measure a sample.
- MSS12C02LS-BB2.0 total height (3.4 per LCSC) and C&K OS102011 pin length not checked on a sample.
- MPD BH2AAPC footprint not checked.
- JLC stock figures move daily.

## Decisions for Will

1. Switch: accept the lower SS-12D00-G3 knob (6.5 mm) and move SW1 clear of the holder (recommended), or go SMD with MSS12C02LS-BB2.0 and a shorter knob?
2. LED colours: AlInGaP yellow-green plus amber (works down the whole battery range) or true emerald green (dark on a low pack)?
3. Resistor: 470 ohm (brighter than 1 k, 2.5 mA fresh) or 330 ohm if the pin is set to high drive.
4. Holder: decided 2026-12-28. MYOUNG BH-AAA-B5AA001 2xAAA (C964881), SMD on the back, placed by JLCPCB. It replaces the MPD BC2AAAPC chosen on 2026-12-24.
5. Switch: decided 2026-12-28. MSK12C02 (C431540) on the back, reached from the side. It replaces the MSS12C02LS-BB2.0, so only buttons and lights are on the front.
