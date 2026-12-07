# Firmware

Zephyr / nRF Connect SDK firmware for the vehicle and remote.

No firmware sources were recovered onto this Mac. The v0.3 architecture called for a Zephyr skeleton next (BLE non-connectable advertising with the channel ID in manufacturer data; vehicle observer; 300 ms failsafe). The remote firmware must select the RC low-frequency clock because the Raytac AN54LQ-P05 has no 32 kHz crystal.

This directory is licensed under MIT (see `../LICENSE`).
