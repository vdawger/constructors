# Firmware

Zephyr / nRF Connect SDK firmware for the vehicle and remote.

No firmware sources were recovered onto this Mac. The v0.3 architecture called for a Zephyr skeleton next (BLE non-connectable advertising with the channel ID in manufacturer data; vehicle observer; 300 ms failsafe). The remote firmware must select the RC low-frequency clock because its NORA-B206 module has no 32 kHz crystal.

**Remote transmit power:** never above -4 dBm. The reason is in [`../pcb/README.md`](../pcb/README.md#remote-transmit-power-and-the-fcc-condition).

## Motor protection (vehicle)

Each motor driver channel has its own current reading: left drive, right drive and add-on motor. Pins are in [`../pcb/gen.py`](../pcb/gen.py). The add-on motor also has a slip clutch, so its rules save the battery and the clutch; they are not what keeps parts from breaking. All thresholds below come from a motor model, not a bench test. Measure them on the first board and keep them in one config table.

**Reading the current**

- Drive the bridges in slow decay (brake in the PWM off-time). The filters average over the PWM cycle, so motor current = reading ÷ (sense resistor × duty).
- Skip readings below 30 % duty. The signal is too small there to divide.
- Sample at 1 kHz and use a 50 ms average.
- A 4WD board has two motors on each drive channel and a smaller sense resistor. The reading is per side, and both the resistor value and the limits belong in the config table.

**Add-on motor**

1. Run it at full duty whenever the remote commands it. There is no add-on detection.
2. Ignore the first 0.3 s after each start or change of direction.
3. Stop when the current stays above 0.17 A for 0.2 s. The model gives 0.08 A lifting the loader, 0.14 A lifting the dump, and 0.19–0.32 A while the clutch slips.
4. After a stop, ignore that direction until the opposite direction has been commanded. The other direction works at once.
5. Stop anyway after 1.5 × the longest stroke time, in case the current never reaches the limit.

**Drive motors**

1. If a side stays above 80 % of its chip limit for 1 s, it is stalled: stop that side. Ignore it until the remote returns to neutral.
2. If the battery reading drops below 3.0 V, scale all three motors down together until it recovers, so the radio never browns out.
3. A stopped side never stops the other side or the add-on motor.

**Always**

- The driver chip's own current limit works without firmware and is the last backstop.
- If `MOT_FAULT` goes low, turn all motors off, wait 0.5 s and try once. If it goes low again, stay off until the remote returns to neutral.
- Count stops and their peak current and send them in telemetry, so real thresholds can be set from real cars.

This directory is licensed under MIT (see `../LICENSE`).
