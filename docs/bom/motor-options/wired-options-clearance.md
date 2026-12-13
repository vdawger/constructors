# Wired N20 lead exit: clearance at the M1 / M2 end caps (2026-12-12)

Numbers come from `wired-options-video/clearance.py`, which reads `cad/params.py`. Rerun it after any CAD change.

## Update: base widened (`V05_WIDEN` = 2.5 mm per side)
Will asked to widen the base. `V05_WIDEN` moves M1, M2, M4, M5, the walls, the board edge, the deck, the wheels and the front axles outboard by 2.5 mm each side. The new end-cap gap is 5.5 mm. Face-to-wall gap (6.75 mm) and drive-hub length (9.75 mm) stay as before.
- 2.5 mm is the larger of two requirements, rounded up to 0.25 mm:
  - Leads turned sideways at the cap need 2.0 mm per motor.
  - Pogo lug contacts with 2.4 mm pads 1.1 mm behind the cap, keeping 0.5 mm copper to copper, need 2.3 mm per motor. See `contacts/render/render.py`.
- Rerun at 5.5 mm:
  - Leads sideways at the cap have +1.5 mm clearance.
  - Bare lugs have +2.3 mm.
  - Pogo pads are 0.9 mm apart.
  - Leads straight out the back are still 1.0 mm short.
  - Plug-in-line and DFRobot-style sockets are still far short.
- The tables below are the original analysis at the 0.5 mm CAD gap.

## Finding
In the v0.5 skateboard CAD the M1 and M2 drive motors sit tail to tail, and their end caps are **0.5 mm apart**. Each motor's face is at Y = ±24.25 and each motor is 9 + 15 = 24 mm long, so the caps sit at Y = ±0.25. The lugs of M1 and M2 are at the same X and Z, so they point straight at each other.

**Nothing fits in that gap, not even bare lugs.** Neither off-the-shelf wired option works without moving the motors.

## What the drawings give vs. what is assumed
| Item | Value | Source |
|---|---|---|
| Lug protrusion behind the end cap | 1.6 mm | Drawing: Pololu LP/MP/HP no-encoder drawing (`docs/micro-metal-gearmotor-dimensions.pdf`, p.4). Overall length 25.6 mm minus 9 mm gearbox minus 15 mm motor. Detail D shows lugs 1.5 mm wide, about 7 mm apart |
| Solder blob / heat-shrink past the lug tip | 0.4 mm, so a 2.0 mm blob envelope | Assumed (brief said 1.5–2 mm) |
| Lead OD | 1.0 mm | Assumed |
| Lead bend inner radius | 2.0 mm | Assumed (about 2× OD) |
| PH2.0 housing (plug) | 6.0 × 4.9 × 3.6 mm | Estimate (JST PHR-2 class) |
| Wire into the crimp before the plug | 2.0 mm | Assumed |
| DFRobot 3176 socket stack behind the cap | about 5.9 mm | Measured on the ruler photo `images/C2_dfrobot-n20-ph2.0-plug_dimensions.jpg`, ±0.5 mm. This part has a PH2.0 socket on a small board on the end cap, not flying leads |
| Assembly clearance between parts | 0.5 mm | Assumed |
| Aslong JGA12-N20 with lead wire | Leads soldered to the lugs under heat-shrink, then bent forward along the can | Photo `images/C_aslong-jga12-n20-with-lead-wire.jpg`. No drawing on file |

## Clearance (needed gap = 2 × per-motor protrusion + 0.5 mm)
| Exit | Per motor (mm) | Needed (mm) | CAD gap (mm) | Clearance at CAD gap (mm) | Short (mm) | Move each outboard (mm) | Face Y after | Face to wall (mm) | Fits? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Bare lugs (option A tabs, no lead) | 1.6 | 3.7 | 0.5 | −2.7 | 3.2 | 1.75 | 26.00 | 5.00 | yes |
| Option 1 leads straight out the back (bend starts at the lug) | 3.0 | 6.5 | 0.5 | −5.5 | 6.0 | 3.00 | 27.25 | 3.75 | yes |
| Option 1 leads straight out, lead leaves the blob before its bend | 5.0 | 10.5 | 0.5 | −9.5 | 10.0 | 5.00 | 29.25 | 1.75 | yes |
| Option 2 leads straight out the back, plug at a header elsewhere | 3.0 | 6.5 | 0.5 | −5.5 | 6.0 | 3.00 | 27.25 | 3.75 | yes |
| Option 2 plug in line right behind the cap | 10.0 | 20.5 | 0.5 | −19.5 | 20.0 | 10.00 | 34.25 | −3.25 | no |
| DFRobot 3176 style socket on the motor, plug mated | 9.9 | 20.3 | 0.5 | −19.3 | 19.8 | 10.00 | 34.25 | −3.25 | no |
| **Leads turned sideways right at the cap (both options)** | **2.0** | **4.5** | 0.5 | −3.5 | 4.0 | **2.00** | **26.25** | **4.75** | **yes** |

"Face to wall" is the gap from the gearbox face to the inner face of the side wall (Y = 31.0). Each motor can move at most 6.25 mm outboard before that gap drops below 0.5 mm.

## Fixes
- **(a) Move M1 / M2 apart in Y.** Use the shift in the table.
  - The side walls, the 111.6 × 61.6 mm board and the clips (Y 10–15, still over the can) don't change.
  - The D7 drive-hub cylinder between the motor face and the wheel hub gets shorter: from 9.75 mm to 7.75 mm for a 2.0 mm move, or 6.75 mm for 3.0 mm. Shaft engagement is unchanged because the bore follows the face.
  - Not checked: other v0.5 chassis features near the motor face, such as a pinch. The `skate.py` interference checks still need to be rerun with the new face Y.
- **(a′) Stagger M1 / M2 in X instead.** The tails only stop facing each other at an offset of at least 12.5 mm (motor width 12 + 0.5). Each motor drives its own rear wheel on the X_REAR axis, so this breaks the wheel alignment. Rejected.
- **(b) Turn the leads sideways right at the cap.** This means perpendicular to the motor axis: up, or toward the side.
  - Protrusion drops to the lug plus blob, 2.0 mm per motor. That still needs a 4.5 mm gap, so on its own it is **4.0 mm short**.
  - Beside the motor, the clip legs sit 0.05 mm from the can, so leads can't pass between the can and the clip. The leads have to reach their holes or header before Y = 10, where the clip starts, or else go over the clip. There is 5.6 mm of headroom from the clip top (Z 21.4) to the deck underside (Z 27.0), and a 1.0 mm lead needs about 1.3 mm.
- **(c) Put the through-holes or PH2.0 headers beside the motor, not behind it.**
  - Positions in the video (illustrative):
    - Option 1 holes: X −36.0, Y ±3.0 / ±5.54.
    - Option 2 headers: centre X −27.0, Y ±5.2, opening toward the motor.
  - In both cases the leads run in front of the clip.
  - This needs the (b) exit, so it still needs (a): 2.0 mm per motor.
- **M3 (aux) needs no change.** Its cap is at X = 31.0, and its leads are at Z 20.7–22.7, above the 20.2 mm top of a 4WD M4.
  - Free space behind it: 25 mm to the front end wall. If a lead dips toward the board, it has 6.5 mm to M4 in 4WD.
  - A DFRobot-style socket (9.9 mm) also fits there.
- **M4 / M5 (4WD front pads) have the same 0.5 mm tail-to-tail layout as M1 / M2**, and need the same fix.

## Recommendation
Use the smallest fix that works for both wired options:
1. Turn the leads sideways at the cap. For option 2, use Aslong leads with the plug at the far end, not a socket on the motor.
2. Put the holes or headers beside the motor, in front of the clip.
3. Move M1 and M2 **2.0 mm outboard each**. Set `V05_DRIVE_MOTOR_FACE_Y` to 26.25, which gives a 4.5 mm cap gap and 0.5 mm clearance.

Leads straight out the back would instead need 3.0 mm per motor (face Y 27.25). Plug-in-line and DFRobot-style motor sockets don't fit behind M1 / M2 at all. Option A's bare tabs also need at least 1.75 mm per motor.

The CAD change (`V05_DRIVE_MOTOR_FACE_Y`, hub length, interference checks) has not been made. The video draws the motors 2.0 mm outboard to show the fix.
