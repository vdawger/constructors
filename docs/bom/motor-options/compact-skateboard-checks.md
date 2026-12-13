# Compact skateboard (branch cad/narrow-motor-overhang)

Skateboard only (2WD, tracked, 4WD). Add-ons (loader, dump, combo, forklift, grabber) are not regenerated or checked. Their Y parameters that follow V05_WIDEN (combo scoop sides, arms and rails) now sit inside the narrower body and need redoing.

| | f06cbb7 original | aebd43e widened | this branch |
|---|---|---|---|
| Wall inner Y | 31.0 | 33.5 | 27.25 |
| Body width | 68 | 73 | 60.5 |
| PCB (111.6 long) | 61.6 | 66.6 | 54.1 |
| Motor face Y / M1-M2 cap gap | 24.25 / 0.5 | 26.75 / 5.5 | 26.75 / 5.5 |
| Face to wall inner | 6.75 | 6.75 | 0.5 |
| Drive hub length | 9.75 | 9.75 | 3.5 |
| Wheel inner face Y (gap to wall outer) | 45.0 (11.0) | 47.5 (11.0) | 32.25 (2.0) |
| Wheel width / outer face Y | 10 / 55.0 | 10 / 57.5 | 10 / 42.25 |
| Width over wheels (2WD) | 110 | 115 | 84.5 |
| Width over tracked sprockets (20 wide) | 130 | 135 | 104.5 |
| Overall Y bbox incl. axle ends, 2WD / tracked | 118 / 138 | 123 / 143 | 92.5 / 112.5 |

Checks: run sk_checks.py in cad/solidcraft (about 65 s).

