# Constructors architecture (v0.3, plus 2026-12-06 mechanical change)

This document is a written record of the v0.3 architecture Page
("Rokenbox-Style System: Core Architecture v0.3", dated 5 December 2026)
with a new mechanical direction recorded at the top. Cost figures are
estimates from that Page, not live quotes.

## Change 2026-12-08: v0.5 single layer, PTO gear

The skateboard is one layer: the PCB is the floor, captured by the
plywood wall ring, and all three N20s sit on it. Each side has one
drive N20 (50:1; the 2026-12-08 text said 150:1 with a pinion, LEGO gear
and belt, which v0.5 replaced with direct drive). The central aux N20 (the
same 50:1) turns the printed 30T PTO gear whose teeth stand about 6 mm above the deck.
The add-ons have no motor, port, ID resistor or limit switches. Each
carries a printed 16T on its M3 leadscrew that meshes with the PTO as
the add-on drops on. The pack is 3×AAA under an opening in the deck that
the add-on covers, and the controls moved to the rear end wall. This supersedes the add-on
interface, add-on motor and 4×AA rows below. The PTO gear is a slip
clutch, so running past an end of travel clicks instead of stalling. The
firmware also reads each motor channel's current and stops a jammed one
([rules](../firmware/README.md)). There is no add-on detection: the
remote just runs the aux motor either way (decided 2026-12-20). Details:
[`v0.5.md`](v0.5.md).

## Change 2026-12-07: v0.4.1 layout, SolidCraft

SolidCraft is now the CAD tool; the CadQuery pipeline is reference only.
The power switch, CH button, power LED and three channel LEDs moved
from the deck to the left side wall, on the main PCB's +y edge with
light pipes and printed actuators (no daughterboard), so neither add-on
covers them. The 4×AA pack is now a 2×2 stack in a printed cradle,
swapped from underneath through a screwed plywood battery door without
removing an add-on or the deck. Details, PCB requirements and checks:
[`v0.4.1-wood.md`](v0.4.1-wood.md).

## Change 2026-12-06: laser-cut wood

Skateboard frame, deck and all attachment bodies move to laser-cut 3 mm
birch plywood with tab-and-slot glued joints, each part fits a 300x300 mm
laser bed, cut files as SVG + DXF; 3D-printed parts remain for motor
mounts, GT2 pulleys, belt tensioner, wheel hubs; bent SendCutSend
aluminum becomes an optional upgrade. Electronics (NORA-B226 vehicle,
Raytac AN54LQ-P05 remote, DRV8833 x2, 6-pin JST-PH add-on port, channel
LEDs) unchanged.

The point of the change is lower weight, a distinctive wood look, and
accessibility: many potential users already have a small wood-capable
laser at home, and tab-and-slot plus glue is a build they can finish
without a metal brake or a SendCutSend order. Motor mounts, pulleys, the
swing-arm tensioner and wheel hubs stay printed because those spots
carry belt tension and motor torque, and plywood would crack or wear
there.

The wood default is now modeled as v0.4, together with the front loader
and dump bed add-ons: see [`v0.4-wood.md`](v0.4-wood.md). `cad/params.py`
holds both the v0.3 drivetrain values and the v0.4 wood values. The
STLs in `video/parts/` still show the v0.3 aluminum tray.

## What changed in v0.3

v0.3 (5 December 2026) moved the remote to the Raytac AN54LQ-P05 module
(FCC portable-use approved), kept the u-blox NORA-B226 in the vehicle,
added a per-side GT2 belt so all four wheels are driven, and finished
routing both PCBs (0 DRC violations, 0 unconnected pads). Estimated set
cost was about $54.83 at 10 and $38.60 at 100 (about $6.07 and $4.42
more than v0.2).

| Topic | v0.2 | v0.3 |
| --- | --- | --- |
| Remote module | Ebyte E73-2G4M54LP(05) in the BOM | Raytac AN54LQ-P05 (nRF54L05, 9.5 × 13.7 mm, 41 pads, FCC ID SH6AN54LQ, portable use approved 2026-08-13); DigiKey Marketplace EUR 4.13, 50 in stock, about 14 days; factory lead time 12–13 weeks |
| Vehicle module | NORA-B226 | NORA-B226 stays: no strong reason to unify, and Raytac stock is only 50 pcs |
| Drive | Rear axle driven, front wheels idle (scrubbing) | All four wheels driven: 20T GT2 pulley on each axle end, 200 mm / 100-tooth 6 mm belt per side at 1:1, printed swing-arm tensioner with a 623ZZ bearing; no sheet-metal change (at the time) |
| Track width, clearance | 110 mm outer, 4.2 mm | 130 mm outer (wheels moved outboard), 4.2 mm (belt lowest point 8.2 mm) |
| Chassis checks | Pass | SendCutSend bend rules still pass; interference check empty |
| PCBs | Placed, unrouted | Both routed: DRC with schematic parity 0 violations, 0 unconnected, 0 footprint errors; ERC 0 errors, 0 warnings |
| Set cost | $48.76 at 10, $34.18 at 100 | $54.83 at 10, $38.60 at 100 (estimates) |

The remote RF-exposure question is answered by the Raytac module's
portable-use approval, and front-wheel scrubbing is removed by the belt
link. Still to confirm: the grant conditions for the final label
("Contains FCC ID: SH6AN54LQ"), pulley material, and the 130 mm track
width. The remote firmware must select the RC low-frequency clock
because the module has no 32 kHz crystal. The module also needs a
4.7 µH inductor (L1) for its DC/DC converter.

## What changed in v0.2

v0.2 switched both devices from ESP32-C3 (Wi-Fi radio used as ESP-NOW)
to a Nordic nRF54L05 BLE module. The radio became BLE non-connectable
advertising from the remote with the channel ID in manufacturer data;
the vehicle is a scanner (observer). There is no connection and no
pairing. The remote runs 2×AAA straight into the module (1.7–3.6 V) and
drops the boost converter. Radio current falls to about 3.3–3.6 mA RX
and 5–8.3 mA TX (about 25× lower than the ESP32). The indicator became
one power LED plus three binary channel LEDs. Total reduction is
200–300:1: an N20 100:1 plus a printed 2:1–3:1 stage.

A BLE-only SoC module does the job at a fraction of the radio current
and runs straight from two AAA cells. It costs roughly $1.80 more per
module than an ESP32-C3 module, so the case is battery life and
simplicity, not price.

## Why this module

- **Pick:** one pre-certified nRF54L05 module family, but not the same
  part in both devices in v0.3: Raytac AN54LQ-P05 in the remote (FCC ID
  SH6AN54LQ, approved for handheld / portable use) and u-blox NORA-B226
  in the vehicle (FCC ID XPYNORAB2).
- **Why nRF54L05:** BLE-only Cortex-M33; the remote needs no regulator;
  the vehicle can scan at a few mA; enough GPIO and PWM for motors,
  LEDs, a button and an ID pin; also speaks Nordic proprietary 2.4 GHz
  (Enhanced ShockBurst) so a lower-latency private mode stays possible
  on the same hardware.
- **Bare chip:** not worth it at kit volume. Crystals, matching and
  antenna eat most of the saving, and chip-down certification adds
  about $8k–$20k+ versus about $2.5k–$5.5k of host testing for a
  certified module.
- **Toolchain:** Zephyr / nRF Connect SDK. Programming needs an SWD
  probe rather than a USB-serial bootloader.
- **Fallback:** if an nRF54L05 grant cannot be used as planned, an
  nRF52810 module (Raytac MDBT42Q-P192KV2, FCC ID SH6MDBT42Q, or
  Fanstel BM832A). Same Zephyr firmware with a different board target.

## Radio protocol and channel mapping

**Pick:** BLE advertising with the channel ID in the payload.
The remote broadcasts `ADV_NONCONN_IND` with manufacturer data
containing channel N. The vehicle scans continuously and acts only on
frames whose N equals its own. A proprietary Enhanced ShockBurst-style
mode remains a firmware option on the same hardware (lower and steadier
latency, separate RF channels, invisible to phones).

Application payload (fits easily in a 31-byte legacy advertising PDU):

| Field | Bytes | Purpose |
| --- | --- | --- |
| Company ID 0xFFFF (test) | 2 | Manufacturer-specific AD type 0xFF; replace before a real release |
| Magic + version | 1 | Reject other BLE traffic |
| Channel ID (0–7) | 1 | Which vehicle should obey |
| Remote UID | 2 | Random per power-up; lets the vehicle tell two remotes apart |
| Sequence | 1 | Drop duplicates and out-of-order frames |
| Inputs | 1 | Bits: up, down, left, right, actuator up, actuator down, AUX, spare |

The BLE link layer already carries a 24-bit CRC, so the earlier CRC-8
was dropped. Active remotes advertise every 25 ms, neutral remotes
every 50 ms, and the vehicle scans with window equal to interval.

**Failsafe**

- No valid frame from the owning remote for 300 ms: all motors stop.
- No frame for 1 s: owner lock is released.
- At boot, motors stay off until the first valid frame with neutral inputs.
- A remote that is out of range, dead or switched off always means stop.
- DRV8833 current limit plus a 0.4 s speed ramp keep stalls and alkaline sag from resetting the MCU.

**Two remotes on one channel**

- First active remote takes the vehicle (owner lock by UID).
- A second remote on the same channel is ignored while the owner had input in the last 1 s.
- After 1 s neutral or silent, the next remote with input takes over.
- The vehicle flashes its 3 channel LEDs for 1 s when it hears a competing remote.

Both devices restore the last-used channel from flash (written 3 s after
a change); a new device starts on channel 0. The CH button on each
device steps through channels in Gray-code order (one LED changes per
press). This is local, not a radio command. Security is a magic byte and
sequence only; fine for a toy. An optional HMAC tag is possible later.

iOS cannot advertise manufacturer data via CoreBluetooth, so a phone
remote on iOS would need a second, connectable GATT mode on the vehicle.

## Vehicle state machine

| State | Left track | Right track | Accessory | Trigger |
| --- | --- | --- | --- | --- |
| No movement | stop | stop | stop | Neutral inputs, failsafe, or boot |
| Spin one way | back | forward | — | D-pad right |
| Spin the other way | forward | back | — | D-pad left |
| Both forward | forward | forward | — | D-pad up |
| Both back | back | back | — | D-pad down |
| Accessory up | — | — | up | Button 1 (act-up) |
| Accessory down | — | — | down | Button 2 (act-down) |
| Change channel | — | — | — | Local CH button, not a radio command |
| On / off | — | — | — | Slide switch cuts the battery |

Inputs may combine (up plus left is an arc; drive plus accessory
together). Motion states ramp over 0.4 s. The remote's act-up and
act-down buttons drive whichever add-on is plugged in; no separate
controller is needed for v0.

## Indicator: power LED + 3 channel LEDs

Four LEDs on each device: one power LED that is on whenever the unit is
powered, plus three binary channel LEDs. Channel 0 is "power LED on,
channel LEDs off," which is clearly powered and clearly channel 0. Use
red, amber or green 0603 LEDs (about 2 V forward) rather than white:
2×AAA is only 1.8–2.4 V under load. Make the power LED a different color
from the channel LEDs (for example green versus amber) and keep it on a
separate corner of the shell. Event flashes use only the three channel
LEDs; the power LED stays steady.

## Gearing and motor current

Gear ratio does not change stall current. Stall stays about 0.55 A per
N20 at 6 V. Gearing multiplies torque and cuts speed. Three stalled
motors still draw about 1.65 A from the pack.

Recommended range: total reduction 200:1–300:1. v0.3 uses an N20 100:1
(120 rpm, 1.75 kg-cm stall) plus a printed 2:1 stage (module 1.0 mm,
10T:20T) for 200:1, about 9.5 cm/s on a 30.4 mm wheel, about 3.2 kg-cm
at the wheel (est., 92% per stage). Do not combine a 380:1 N20 with a
printed stage. Traction will usually limit first on a ~0.4 kg vehicle.

Stall protection: DRV8833 current limit on ISEN (about 0.2 V threshold,
so an ISEN resistor near 0.33 Ω for about 0.6 A; verify), plus a
firmware timeout of about 1.5 s of continuous maximum command, then
neutral before restart. Each add-on port is limited to about 0.6 A.
v0.4 add-ons use an N20 10:1 on a self-locking M3 leadscrew instead of
a worm-gear N20, with series limit switches and Schottky bypass diodes
at both ends of travel (peak 0.085 A loader, 0.164 A dump; see
`v0.4-wood.md`).

v0.3 belt drive: 20T printed GT2 pulleys, 200 mm / 100-tooth 6 mm belt
per side at 1:1, printed swing-arm tensioner on a 623ZZ bearing, so all
four wheels are driven. Outer track width 130 mm; ground clearance
stays 4.2 mm.

## Batteries and regulation

|  | Vehicle | Remote |
| --- | --- | --- |
| Cells | 4×AA alkaline (or NiMH) | 2×AAA alkaline (or NiMH) |
| Voltage | 6.0 V nominal, 6.4 V fresh, 4.0 V at 1.0 V/cell; NiMH 4.8 V | 3.0 V fresh, 1.8 V at 0.9 V/cell, inside the module's 1.7–3.6 V range |
| Motors | Direct from cells; DRV8833 takes 2.7–10.8 V; N20 6 V rated | n/a |
| MCU rail | 3.3 V LDO (v0.3 board: HT7533-1; earlier BOM listed ME6211C33) | None: module runs from the cells; 10 µF plus 100 nF decoupling and the slide switch only |
| Life (est.) | Idle 300+ h; play about 10–15 h with high gearing | 250+ h on 2×AAA (about half the capacity of 2×AA); a 5-minute auto-off is now optional |

Alkaline cells have high internal resistance. Three motors stalled is
1.65 A and can sag the 4-cell pack. Cap the DRV8833 current, ramp
speed, and add bulk capacitors (100 µF at the DRV8833s, 22 µF at the
LDO output). The vehicle power path also uses a pair of AO3401A
MOSFETs for reverse-polarity / power switching.

## Add-on interface

Each end flange has 4× M3 holes in a 32 × 8 mm pattern plus a 6-pin
JST-PH connector:

| Pin | Role |
| --- | --- |
| MOT_A, MOT_B | Add-on motor output from the second DRV8833 (U3) |
| GND, 3V3 | Power |
| ID | ID resistor to GND in the add-on, 10 kΩ pull-up on the vehicle (v0.4: loader 4.7 kΩ, dump 10 kΩ; table in `v0.4-wood.md`) |
| AUX | Spare signal for a limit switch, LED or servo |

U2 drives the wheels; U3 drives the front and rear add-on ports, each
limited to about 0.6 A.

## Remote and vehicle inputs

Vehicle controls (v0.4.1): power slide switch, CH button, power LED
and three channel LEDs sit on the PCB's +y edge and face out through
the left side wall (see `v0.4.1-wood.md` for positions and part
candidates).

Remote: 4 tact switches under a printed D-pad cap, plus 4 buttons
(actuator up, actuator down, CH, AUX), a slide power switch, and the
four LEDs. A thumbstick was rejected (ADC pins and calibration).
Vehicle: slide power switch, channel button, four LEDs, two drive
motors, and the two add-on ports.

GPIO budget: vehicle 12–14 of about 31 pins on the module; remote 12.

## Design v0.3 file status (as of 5 December 2026)

Those files were on the bot box at `/workspace/rokenbox`. They were not
copied to this Mac before that box froze, so only the assembly-video
STLs and `params.py` were recovered (see the root README).

- Vehicle module: u-blox NORA-B226-00B, FCC ID XPYNORAB2.
- Remote module: Raytac AN54LQ-P05, FCC ID SH6AN54LQ; 4.7 µH L1; RC
  low-frequency clock in firmware.
- Then-default chassis: SendCutSend 5052-H32 0.080 in, 4 bends, flat
  158.1 × 110.1 mm; all SCS bend rules passed; interference check empty.
  This is now an optional upgrade (see the laser-cut wood change above).
- Drive: N20 100:1 + printed m1.0 10T:20T = 200:1, then a 1:1 GT2 belt
  per side to the front wheels (4WD).
- Vehicle PCB: 40 × 56 mm, HT7533-1 LDO, 2× DRV8833 (0.33 Ω, about
  0.6 A), AO3401A pair; power nets 0.25 mm. Routed, 0 DRC / 0 unconnected.
- Remote PCB: 100 × 46 mm, 2×AAA direct, 8 tact switches, 4 LEDs,
  Tag-Connect SWD. Routed, 0 DRC / 0 unconnected.
- Routing was scripted (Freerouting + A* repair + GND stitching), with
  no signal-integrity review; check in KiCad before ordering.
- Printed GT2 pulleys, belt tension, and the 130 mm track were untested
  design intent. Some LCSC numbers, the ADC pin map, and antenna
  clearance over metal were not verified.

Nothing has been ordered, uploaded to a vendor, or pushed to GitHub.

## Cost per set (v0.3 estimates, aluminum chassis still in the vehicle total)

Superseded for v0.5 by [cost.md](cost.md).

- Set at 10: $54.83 (vehicle $44.83 + remote $10.00). The estimated
  aluminum chassis alone was 31% of the set at 10; the wood default
  should cut that, but is not re-costed here yet.
- Set at 100: $38.60 (vehicle $31.58 + remote $7.02).
- Change from v0.2: +$6.07 / +$4.42 at qty 10 / 100 (belt kit $4.36 /
  $2.77, modules and L1 the rest).
- Batteries, shipping and duties excluded. Add roughly $2.5k–$5.5k of
  one-time FCC host testing for a certified-module product, and an SWD
  programmer.

Remote BOM highlights: Raytac AN54LQ-P05, 4.7 µH L1, eight 6×6×4.5 tact
switches (LCSC C42416252), slide switch SS-12D00-G3 (LCSC C22355741),
four 0603 LEDs and resistors, 2×AAA holder, 2-layer PCB under
100 × 100 mm, printed enclosure.

Vehicle BOM highlights: NORA-B226, 2× DRV8833PWPR (LCSC C50506), 3.3 V
LDO, channel button and slide switch, three N20 6 V 100:1 gearmotors,
four LEGO 56145c02 wheels, 4×AA holder, 50 × 40 mm-class PCB (actual
board 40 × 56 mm), printed reduction parts, belt kit (two GT2 6 mm
200 mm belts, two 623ZZ, M3 hardware, four LEGO 7L axles, printed
pulleys and arms), and formerly the bent aluminum chassis.

## Roadmap

0. **Architecture (v0.2/v0.3 done; wood change recorded 2026-12-06).**
   v0.4 models the plywood skateboard plus the front loader and dump bed
   against the same auxiliary-motor interface (`v0.4-wood.md`). Next is a
   cut-and-print test of the base and one add-on before freezing it.
1. **Breadboard (1–2 weeks).** Two nRF54L-series dev boards plus
   DRV8833 breakouts; advertising, scanning, channel match, failsafe,
   two-remote lock; measure latency, current and alkaline sag.
2. **Skateboard base + vehicle PCB + remote PCB (3–5 weeks).** Laser-cut
   wood frame (aluminum remains an optional upgrade); printed motor
   mounts, pulleys, tensioner and hubs; PCB rev A with the real
   modules and SWD pads; printed or wood remote shell as decided.
3. **Add-ons.** Dump bed and front loader (modeled in v0.4: shared N20
   10:1 leadscrew actuator, series limit switches), then forklift or
   crane.
4. **Certification and release.** Confirm module FCC ID / host-label
   text, book host testing, pick a Bluetooth company ID, open-source
   release and kit pricing.

Open items include Raytac stock (50 pieces, 12–13 week factory lead
time), pulley process (printed vs resin or MJF), Bluetooth company ID
if the product ships as a Bluetooth device, ASTM F963 and CPSC toy
rules, and real range, latency and alkaline-sag measurements.

## Sources

Supplier and datasheet links collected on the v0.3 Page include Raytac
AN54LQ-P05, u-blox NORA-B226, Nordic nRF54L05, DRV8833, JLCPCB
assembly pricing, SendCutSend bending (now optional), BrickLink 56145c02,
and CPSC toy safety. Re-check live stock and part numbers before any
order. No orders or vendor uploads without Will's typed go.
