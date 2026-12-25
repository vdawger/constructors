# PCB component library: datasheets, STEP models, DigiKey cross-reference

Every component on the v0.5 **vehicle** (controllable base) and **remote** boards, taken from the `MPN`/`LCSC` fields in `pcb/vehicle/vehicle.kicad_pcb` and `pcb/remote/remote.kicad_pcb` on `main` (2026-12-24). JLCPCB stays the primary assembler; the DigiKey column is a second source for each part.

- `digikey-crossref.csv`: the same table, machine-readable, with notes.
- `datasheets/`: maker datasheet of the part on the board (LCSC-hosted copies, plus u-blox, Raytac and MPD documents). Series datasheets are shared by several parts.
- `datasheets/digikey-equivalents/`: datasheets of DigiKey equivalents that are a different part.
- `step/`: one STEP model per part, linked from the footprints in `../lib/rokenbox.pretty`; identical package models are shared (for example `C0603_chip.step`).
- `step/kicad-generic/`: KiCad 10.0.9 library models. The U2/U3 footprint uses the HTSSOP one, because KiCad ships none for TI's land pattern.

Not listed because they are not parts: M3 mounting holes (remote H1-H4), the PEG1-PEG8 board features, the bare test pads (TP1) and the Tag-Connect TC2030 SWD pads (J1 / J6). The motors clip onto the pogo contacts and are not soldered to the board.

Match types: **exact** = same MPN on DigiKey; **drop-in** = same value and package from another maker; **footprint-change** = closest DigiKey part needs a new footprint; **none** = no suitable DigiKey part found.

| Part | Boards | Vehicle refs (qty) | Remote refs (qty) | LCSC | DigiKey P/N | DigiKey MPN | Match | Datasheet | STEP |
|---|---|---|---|---|---|---|---|---|---|
| MY-AAA-19-J (AAA negative (spring) clip) | vehicle | BT1, BT3, BT5 (3) |  | C6937104 | [36-5330-ND (candidate)](https://www.digikey.com/en/products/detail/keystone-electronics/5330) | 5330 | footprint-change | [MY-AAA-19-J.pdf](datasheets/MY-AAA-19-J.pdf) | [MY-AAA-19-J.step](step/MY-AAA-19-J.step) |
| MY-AAA-20-J (AAA positive clip) | vehicle | BT2, BT4, BT6 (3) |  | C6937107 | - | - | none | [MY-AAA-20-J.pdf](datasheets/MY-AAA-20-J.pdf) | [MY-AAA-20-J.step](step/MY-AAA-20-J.step) |
| BC2AAAPC (2xAAA holder) | remote |  | BT1 (hand-soldered, not in JLC BOM) (1) | - | [BC2AAAPC-ND](https://www.digikey.com/en/products/detail/mpd-memory-protection-devices/BC2AAAPC/2439242) | BC2AAAPC | exact | [BC2AAAPC.pdf](datasheets/BC2AAAPC.pdf) | [BC2AAAPC.step](step/BC2AAAPC.step) |
| RVT1A221M0605 (220uF 10V electrolytic) | vehicle | C1, C2, C5 (3) |  | C72494 | [P15084CT-ND](https://www.digikey.com/en/products/detail/panasonic-industry/EEE-FT1A221AP/2796895) | EEE-FT1A221AP | drop-in | [RVT1A221M0605.pdf](datasheets/RVT1A221M0605.pdf) | [RVT1A221M0605_KiCad-CP_Elec_6.3x5.4.step](step/RVT1A221M0605_KiCad-CP_Elec_6.3x5.4.step) |
| CL21A106KAYNNNE (10uF 25V X5R 0805) | vehicle, remote | C6, C7, C9, C25, C26 (5) | C1 (1) | C15850 | [1276-CL21A106KAYNNNECT-ND](https://www.digikey.com/en/products/detail/samsung-electro-mechanics/CL21A106KAYNNNE/3888549) | CL21A106KAYNNNE | exact | [Samsung_CL_MLCC_series.pdf](datasheets/Samsung_CL_MLCC_series.pdf) | [C0805_chip.step](step/C0805_chip.step) |
| CC0603KRX7R9BB104 (100nF 50V X7R 0603) | vehicle, remote | C8, C10, C13, C16-C20, C22, C27 (fitted); C23, C24 (DNP, 4WD only) (10) | C2 (1) | C14663 | [311-1344-1-ND](https://www.digikey.com/en/products/detail/yageo/CC0603KRX7R9BB104/2103082) | CC0603KRX7R9BB104 | exact | [Yageo_CC_MLCC_series.pdf](datasheets/Yageo_CC_MLCC_series.pdf) | [C0603_chip.step](step/C0603_chip.step) |
| 0603B103K500NT (10nF 50V X7R 0603) | vehicle | C11, C14, C21 (3) |  | C57112 | [311-1085-1-ND](https://www.digikey.com/en/products/detail/yageo/CC0603KRX7R9BB103/302819) | CC0603KRX7R9BB103 | drop-in | [FH_0603B103K500NT.pdf](datasheets/FH_0603B103K500NT.pdf) | [C0603_chip.step](step/C0603_chip.step) |
| CL10A225KO8NNNC (2.2uF 16V X5R 0603) | vehicle | C12, C15 (2) |  | C23630 | [1276-1040-1-ND](https://www.digikey.com/en/products/detail/samsung-electro-mechanics/CL10A225KO8NNNC/3886698) | CL10A225KO8NNNC | exact | [Samsung_CL_MLCC_series.pdf](datasheets/Samsung_CL_MLCC_series.pdf) | [C0603_chip.step](step/C0603_chip.step) |
| CL21A226MAQNNNE (22uF 25V X5R 0805) | vehicle | C3, C4 (2) |  | C45783 | [1276-2908-2-ND (tape & reel)](https://www.digikey.com/en/products/detail/samsung-electro-mechanics/CL21A226MAQNNNE/3888566) | CL21A226MAQNNNE | exact | [Samsung_CL_MLCC_series.pdf](datasheets/Samsung_CL_MLCC_series.pdf) | [C0805_chip.step](step/C0805_chip.step) |
| B5819W SL (Schottky 40V 1A) | vehicle | D1 (1) |  | C8598 | [B5819W-TPMSCT-ND](https://www.digikey.com/en/products/detail/mcc-micro-commercial-components/B5819W-TP/3774959) | B5819W-TP | drop-in | [B5819W.pdf](datasheets/B5819W.pdf) | [B5819W.step](step/B5819W.step) |
| XL-1608SYGC-06 (green 0603 LED) | remote |  | D1 (1) | C965805 | [5962-XL-1608SYGC-06TR-ND](https://www.digikey.com/en/products/detail/xinglight/XL-1608SYGC-06/25673372) | XL-1608SYGC-06 | exact | [XL-1608SYGC-06.pdf](datasheets/XL-1608SYGC-06.pdf) | [XL-1608SYGC-06.step](step/XL-1608SYGC-06.step) |
| LTST-S270KGKT (green side-looker LED) | vehicle | D2 (1) |  | C125113 | [160-1478-1-ND](https://www.digikey.com/en/products/detail/liteon/LTST-S270KGKT/386893) | LTST-S270KGKT | exact | [LTST-S270KGKT.pdf](datasheets/LTST-S270KGKT.pdf) | [LTST-S270_side-looker.step](step/LTST-S270_side-looker.step) |
| XL-1608UYC-06 (amber 0603 LED) | remote |  | D2, D3, D4 (3) | C965802 | [5962-XL-1608UYC-06TR-ND](https://www.digikey.com/en/products/detail/xinglight/XL-1608UYC-06/25672922) | XL-1608UYC-06 | exact | [XL-1608UYC-06.pdf](datasheets/XL-1608UYC-06.pdf) | [XL-1608UYC-06.step](step/XL-1608UYC-06.step) |
| LTST-S270KSKT (amber side-looker LED) | vehicle | D3, D4, D5 (3) |  | C133119 | [160-1480-1-ND](https://www.digikey.com/en/products/detail/liteon/LTST-S270KSKT/386897) | LTST-S270KSKT | exact | [LTST-S270KSKT.pdf](datasheets/LTST-S270KSKT.pdf) | [LTST-S270_side-looker.step](step/LTST-S270_side-looker.step) |
| BWCD-L5.0W2.0H2.5 (drive motor pogo contact, 5.0 mm) | vehicle | PG1-PG4 (fitted); PG7-PG10 (DNP, 4WD only) (4) |  | C2826549 | - | - | none | [BWCD-L5.0W2.0H2.5.pdf](datasheets/BWCD-L5.0W2.0H2.5.pdf) | [BWCD-L5.0W2.0H2.5.step](step/BWCD-L5.0W2.0H2.5.step) |
| YTC1P-8535-01 (aux motor pogo contact, 12 mm) | vehicle | PG5, PG6 (2) |  | C5221289 | - | - | none | [YIYUAN_YTC1P_series.pdf](datasheets/YIYUAN_YTC1P_series.pdf) | [YTC1P-8535-01.step](step/YTC1P-8535-01.step) |
| AO3401A (P-MOSFET 30V) | vehicle | Q1, Q2 (2) |  | C15127 | [785-1001-1-ND](https://www.digikey.com/en/products/detail/alpha-omega-semiconductor-inc/AO3401A/1855773) | AO3401A | exact | [AO3401A.pdf](datasheets/AO3401A.pdf) | [AO3401A.step](step/AO3401A.step) |
| AO3415A (P-MOSFET 20V) | remote |  | Q1 (1) | C133233 | [785-1193-1-ND](https://www.digikey.com/en/products/detail/alpha-omega-semiconductor-inc/AO3415A/2353858) | AO3415A | exact | [AO3415A.pdf](datasheets/AO3415A.pdf) | [SOT-23_3L.step](step/SOT-23_3L.step) |
| 0603WAF1003T5E (100k 1% 0603) | vehicle | R1 (1) |  | C25803 | [311-100KHRCT-ND](https://www.digikey.com/en/products/detail/yageo/RC0603FR-07100KL/726889) | RC0603FR-07100KL | drop-in | [UNI-ROYAL_0603WAF_series.pdf](datasheets/UNI-ROYAL_0603WAF_series.pdf) | [UNI-ROYAL_0603WAF_0603.step](step/UNI-ROYAL_0603WAF_0603.step) |
| 0603WAF4700T5E (470R 1% 0603) | vehicle, remote | R9-R12 (4) | R1-R4 (4) | C23179 | [311-470HRCT-ND](https://www.digikey.com/en/products/detail/yageo/RC0603FR-07470RL/727256) | RC0603FR-07470RL | drop-in | [UNI-ROYAL_0603WAF_series.pdf](datasheets/UNI-ROYAL_0603WAF_series.pdf) | [UNI-ROYAL_0603WAF_0603.step](step/UNI-ROYAL_0603WAF_0603.step) |
| 0603WAF1002T5E (10k 1% 0603) | vehicle | R5, R6, R13, R14 (4) |  | C25804 | [311-10.0KHRCT-ND](https://www.digikey.com/en/products/detail/yageo/RC0603FR-0710KL/726880) | RC0603FR-0710KL | drop-in | [UNI-ROYAL_0603WAF_series.pdf](datasheets/UNI-ROYAL_0603WAF_series.pdf) | [UNI-ROYAL_0603WAF_0603.step](step/UNI-ROYAL_0603WAF_0603.step) |
| RL1206FR-070R47L (0R47 1% 1206 sense) | vehicle | R2, R3, R4 (3) |  | C327076 | [311-.47LWCT-ND](https://www.digikey.com/en/products/detail/yageo/RL1206FR-070R47L/3886052) | RL1206FR-070R47L | exact | [RL1206FR-070R47L.pdf](datasheets/RL1206FR-070R47L.pdf) | [RL1206FR-070R47L.step](step/RL1206FR-070R47L.step) |
| 0603WAF1004T5E (1M 1% 0603) | vehicle | R7 (1) |  | C22935 | [311-1.00MHRCT-ND](https://www.digikey.com/en/products/detail/yageo/RC0603FR-071ML/726844) | RC0603FR-071ML | drop-in | [UNI-ROYAL_0603WAF_series.pdf](datasheets/UNI-ROYAL_0603WAF_series.pdf) | [UNI-ROYAL_0603WAF_0603.step](step/UNI-ROYAL_0603WAF_0603.step) |
| 0603WAF3303T5E (330k 1% 0603) | vehicle | R8 (1) |  | C23137 | [311-330KHRCT-ND](https://www.digikey.com/en/products/detail/yageo/RC0603FR-07330KL/727163) | RC0603FR-07330KL | drop-in | [UNI-ROYAL_0603WAF_series.pdf](datasheets/UNI-ROYAL_0603WAF_series.pdf) | [UNI-ROYAL_0603WAF_0603.step](step/UNI-ROYAL_0603WAF_0603.step) |
| MSK12C02 (power slide switch, side actuated) | vehicle | SW1 (1) |  | C431540 | [401-1999-1-ND (candidate)](https://www.digikey.com/en/products/detail/c-k/JS102011SAQN/1640095) | JS102011SAQN | footprint-change | [MSK12C02.pdf](datasheets/MSK12C02.pdf) | [MSK12C02.step](step/MSK12C02.step) |
| MSS12C02LS-BB2.0 (power slide switch, top knob) | remote |  | SW1 (1) | C3008585 | - | - | none | [MSS12C02LS-BB2.0.pdf](datasheets/MSS12C02LS-BB2.0.pdf) | [MSS12C02LS-BB2.0.step](step/MSS12C02LS-BB2.0.step) |
| EVQP7C01P (CH side-push button) | vehicle | SW2 (1) |  | C388883 | [P16765CT-ND](https://www.digikey.com/en/products/detail/panasonic-electronic-components/EVQ-P7C01P/4429449) | EVQ-P7C01P | exact | [EVQP7C01P.pdf](datasheets/EVQP7C01P.pdf) | [EVQP7C01P.step](step/EVQP7C01P.step) |
| KH-6X6X7H-STM (7 mm tactile button) | remote |  | SW2-SW9 (8) | C2837533 | [108-PTS645SM70SMTR92LFS-ND](https://www.digikey.com/en/products/detail/c-k/PTS645SM70SMTR92-LFS/21396967) | PTS645SM70SMTR92 LFS | drop-in | [KH-6X6X7H-STM.pdf](datasheets/KH-6X6X7H-STM.pdf) | [KH-6X6X7H-STM.step](step/KH-6X6X7H-STM.step) |
| TPS7A2030PDBVR (3.0V LDO) | vehicle | U1 (1) |  | C963429 | [296-TPS7A2030PDBVRCT-ND](https://www.digikey.com/en/products/detail/texas-instruments/TPS7A2030PDBVR/13566871) | TPS7A2030PDBVR | exact | [TPS7A2030PDBVR.pdf](datasheets/TPS7A2030PDBVR.pdf) | [SOT-23-5.step](step/kicad-generic/SOT-23-5.step) |
| DRV8833PWPR (dual H-bridge) | vehicle | U2, U3 (2) |  | C50506 | [296-29434-1-ND](https://www.digikey.com/en/products/detail/texas-instruments/DRV8833PWPR/2743167) | DRV8833PWPR | exact | [DRV8833PWPR.pdf](datasheets/DRV8833PWPR.pdf) | [DRV8833PWPR.step](step/DRV8833PWPR.step) |
| NORA-B226-00B (BLE module) | vehicle | U4 (1) |  | C48581114 | [672-NORA-B226-00BCT-ND](https://www.digikey.com/en/products/detail/u-blox/NORA-B226-00B/26581505) | NORA-B226-00B | exact | [NORA-B2_DataSheet.pdf](datasheets/NORA-B2_DataSheet.pdf) | [NORA-B226-00B.step](step/NORA-B226-00B.step) |
| AN54LQ-P05 (BLE module) | remote |  | U4 (1) | C53023852 (JLC listing) | [3271-AN54LQ-P05-ND](https://www.digikey.com/en/products/detail/raytac/AN54LQ-P05/27793691) | AN54LQ-P05 | exact | [AN54LQ-P15_P10_P05_spec.pdf](datasheets/AN54LQ-P15_P10_P05_spec.pdf) | [AN54LQ-P05_Raytac-AN54LQ-P15-model.step](step/AN54LQ-P05_Raytac-AN54LQ-P15-model.step) |
| LQM18PN4R7MFRL (4.7uH 0603) | remote |  | L1 (1) | C114862 | [490-12065-1-ND](https://www.digikey.com/en/products/detail/murata-electronics/LQM18PN4R7MFRL/4359186) | LQM18PN4R7MFRL | exact | [LQM18PN4R7MFRL.pdf](datasheets/LQM18PN4R7MFRL.pdf) | [LQM18PN4R7MFRL.step](step/LQM18PN4R7MFRL.step) |

## Footprint and fit notes

- **MY-AAA-19-J** (footprint-change): SMT AAA cradle clip, 10.46 mm tall, base 10x5 mm. No SMT AAA cradle clip found on DigiKey. Closest SMT is Keystone 5330 (leaf spring, 9.86 mm above board, different shape); Keystone 5203 is a coil spring for custom mounting. Either needs a new footprint and a CAD check of cell seating.
- **MY-AAA-20-J** (none): SMT AAA positive (flat) contact. No DigiKey SMT AAA positive contact found; Keystone 5330 is a spring (negative) style. Needs a footprint change and CAD check if replaced.
- **BC2AAAPC** (exact): chosen over Keystone 2468 because MPD's own drawing and model could be checked. LCSC: no listing found. DigiKey stock was only seen in search results, which disagree (1,650 and about 61,800), so check before buying. Fallback: Keystone 2468 (36-2468-ND), which needs its own footprint.
- **RVT1A221M0605** (drop-in): Same 6.3 mm can and 6.6x6.6 mm base. Panasonic is 5.8 +/-0.3 mm tall vs 5.4 +/-0.5 mm, so check vertical clearance. The LCSC 3D model for C72494 is the 7.7 mm tall can, so the KiCad 6.3x5.4 model is used instead. DigiKey equivalent datasheet: datasheets/digikey-equivalents/Panasonic_EEE-FT_series.pdf
- **0603B103K500NT** (drop-in): Same 10nF 50V X7R 0603. DigiKey lists 0603B103K500NT under Knowles Novacap (1763-0603B103K500NTCT-ND), a different maker with the same MPN, so the Yageo part is listed instead.
- **CL21A226MAQNNNE** (exact): DigiKey page listed only the tape & reel number.
- **B5819W SL** (drop-in): Same B5819W die type, SOD-123, 40V 1A. Also Good-Ark B5819W (4786-B5819WCT-ND).
- **XL-1608SYGC-06** (exact): DigiKey Marketplace listing.
- **XL-1608UYC-06** (exact): DigiKey Marketplace listing.
- **BWCD-L5.0W2.0H2.5** (none): PG7-PG10 are DNP on the 2WD build and fitted for 4WD (4 more). No DigiKey SMT pogo found that matches the 2.0 mm body, 5.0 mm height and single-pad footprint; DigiKey SMT pogos (Same Sky CPG, Mill-Max) differ in size and pad. Keep buying from LCSC/JLC, or consign.
- **YTC1P-8535-01** (none): No DigiKey SMT pogo found at 12 mm free height on a 2 mm SMD flange. Keep buying from LCSC/JLC.
- **0603WAF1003T5E** (drop-in): UNI-ROYAL 0603WAF not found on DigiKey. Yageo RC0603FR-07: 100k 1% 0603, 100 mW.
- **0603WAF4700T5E** (drop-in): Yageo 470 ohm 1% 0603.
- **0603WAF1002T5E** (drop-in): Yageo 10k 1% 0603.
- **RL1206FR-070R47L** (exact): A 4WD build changes R2/R3 to 0R22 (not on the current board).
- **0603WAF1004T5E** (drop-in): Yageo 1M 1% 0603.
- **0603WAF3303T5E** (drop-in): Yageo 330k 1% 0603.
- **MSK12C02** (footprint-change): Right-angle SMD SPDT, side actuator, at the rear edge. Closest DigiKey part: C&K JS102011SAQN (SMD right angle SPDT, 2 mm actuator, 300 mA). Pad layout differs, so the footprint must change. C&K PCM12SMTR is obsolete.
- **MSS12C02LS-BB2.0** (none): SMD slide switch with a vertical (top) knob. No DigiKey SMD slide switch with a vertical knob confirmed; DigiKey SMD slide switches found are right-angle. Needs a search on the DigiKey parametric filter or a shell change.
- **EVQP7C01P** (exact): DigiKey writes the MPN as EVQ-P7C01P.
- **KH-6X6X7H-STM** (drop-in): 6x6 mm gull-wing SMD, 7.0 mm actuator, top actuated. The board already uses the PTS645 footprint. DigiKey showed 0 in stock, 700 expected 28 Dec 2026. DigiKey equivalent datasheet: datasheets/digikey-equivalents/CK_PTS645_series.pdf
- **TPS7A2030PDBVR** (exact): LCSC page showed 29,270 in stock on 2026-12-24; JLCPCB lists it as Extended without a count. DigiKey stock was only seen in search results. TI's TLV75530PDBVR (LCSC C507268) has the same pins and is the fallback. The STEP is KiCad's generic SOT-23-5.
- **NORA-B226-00B** (exact): Supplied to JLC separately. STEP is u-blox official NORA-B2x6 model.
- **AN54LQ-P05** (exact): DigiKey Marketplace. STEP is Raytac official AN54LQ-P15 model from its footprint & design guide; the datasheet gives P15/P10/P05 the same 13.7 x 9.5 x 1.8 mm PCB.

## Sources

- Datasheets: LCSC datasheet links for each LCSC number (downloaded 2026-12-24); u-blox NORA-B2 datasheet from content.u-blox.com; Raytac AN54LQ-P15/P10/P05 datasheet v1.3; MPD BC2AAAPC drawing rev L.
- STEP: LCSC/EasyEDA 3D models through easyeda2kicad for LCSC parts; u-blox official NORA-B2x6 from github.com/u-blox/3D-Step-Models-Library; MPD official BC2AAAPC model; Raytac official AN54LQ-P15 model from the AN54LQ footprint & design guide (raytac.com Support); KiCad kicad-packages3D 10.0.9 for the generic models.
- DigiKey part numbers were read from DigiKey product pages on 2026-12-24. Stock and price change, so recheck before buying.

## Repo note

On 2026-12-12 the repo stopped tracking vendor datasheet PDFs (`docs/datasheets/**/*.pdf` is in `.gitignore`, because they are the makers' documents and made up most of the repo size). The PDFs here are not ignored, but committing them goes against that decision. An alternative is to commit this index, the CSV and a fetch script, and keep the PDFs out of git.
