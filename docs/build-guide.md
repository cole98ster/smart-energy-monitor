# Build and commission Rev A

Use the [BOM](../hardware/bom.csv), [schematic](../hardware/schematic.pdf) and [PCB rendering](../hardware/pcb-render.png) together. Rev A is a first prototype designed for a current-limited bench supply. CAD checks are complete, and physical verification is pending.

## 1. Fabricate

Open `hardware/energy_monitor.kicad_pro` in KiCad 10. Inspect the board and schematic, run ERC and DRC with schematic parity, and open `hardware/fabrication.zip` in the Gerber viewer or your fabricator's preview. Check that the outline measures 51 × 44 mm, drill holes are present, and copper and silkscreen line up.

Order a standard two-layer 1.6 mm FR-4 board with 1 oz copper, solder mask on both sides and top silkscreen. The fabrication archive includes an optional front paste layer for stencil assembly. This BOM is intended for hand assembly and the chosen land patterns have extra soldering area where possible.

Verify the exact SOIC-8 pinout of your INA219BID part, that the shunt is a 2512 metal-element resistor of 0.100 Ω, and that the terminal blocks have 5.08 mm pin spacing with the wire opening aligned with the silkscreen. Do not substitute the SOT-23 INA219 variant as its pinout and package are different.

## 2. Assemble

With every power source disconnected:

1. Place and solder U1. Align the IC pin-1 dot or notch with the PCB's pin-1 marker. Inspect for solder bridges between all eight pins.
2. Solder C1, R2, R3, R4 and R5. These parts are nonpolar. Confirm resistor values before placement.
3. Solder R1 across the large shunt pads. Confirm it is 0.100 Ω rather than 100 Ω.
4. Solder J1 and J2 screw terminals and J3 pin header. Inspect through-hole joints from the bottom.
5. Clean flux, inspect under magnification, and secure the PCB to an insulating tray with ventilated clearance. No metal should contact the bottom copper or pads.

## 3. Connect

Use short logic wiring. Power the ESP32 over USB first. Do not connect the bench supply until you complete the unpowered checks below.

| Monitor J3 position | ESP32-DevKitC pin |
| --- | --- |
| 1 — 3V3 | 3V3 |
| 2 — GND | GND |
| 3 — SDA | GPIO21 |
| 4 — SCL | GPIO22 |

| Terminal | Connection |
| --- | --- |
| J1 pin 1 (+ IN) | Positive isolated bench supply via 1 A inline DC fuse |
| J1 pin 2 (− IN) | Supply negative |
| J2 pin 1 (+ LOAD) | Positive terminal of the resistor/load |
| J2 pin 2 (− LOAD) | Load negative |

The supply and load negatives are common through the PCB ground plane. Only connect an isolated current-limited low-voltage supply, as USB connects the controller ground to the computer. Ensure the inline fuse is rated for DC operation. Switch off both power sources before altering wires. Use insulated wire of suitable gauge, secure terminal screws, and keep loose strands away from neighboring terminals. Avoid shorting terminals with meter probes.

## 4. Unpowered inspection

Use a multimeter on continuity or resistance with both the USB cable and bench supply unplugged.

| Check | Expected result |
| --- | --- |
| J1− to J2− to J3 GND | Continuity |
| J1+ to J2+ | Very low resistance through R1; a two-wire multimeter cannot reliably resolve 0.1 Ω |
| J1+ to GND | No short (do not rely on exact reading through IC paths) |
| J3 3V3 to GND | No short |
| SDA to 3V3 and SCL to 3V3 | Approximately 4.7 kΩ with ESP32 unplugged, allowing for IC protection paths |

If a short is present, resolve it before applying power. Use a current-limited supply for all subsequent tests.

## 5. First power-up and acceptance

Begin with the load supply disconnected. Connect J3 to the ESP32, flash the firmware, connect USB, and verify a 3.3 V sensor supply. The serial output should show a row every second with near-zero load voltage and current. An I²C error indicates a missing ACK, incorrect pinout or defective connection. Verify address pins and continuity before proceeding.

Switch off USB and the bench supply before wiring J1 and J2. Start at 5 V with a current limit of 150 mA and install the external fuse. Start with the 47 Ω load. Turn on USB followed by the current-limited DC supply. Compare monitor values to a DMM across J2 and, if needed, a second meter in series with the load (use its fused current input and return the lead to the voltage jack after measuring). Never connect a meter in current mode across the supply.

The following predictions assume the indicated resistor and supply voltage are exact and ignore lead/connector losses. Actual acceptance is based on your DMM reference.

| Step | Supply | Load / minimum resistor rating | Predicted load current | Predicted load voltage | Predicted load power | Supply limit |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 5 V | 47 Ω / 5 W | 0.106 A | 4.989 V | 0.529 W | 0.15 A |
| 2 | 5 V | 22 Ω / 10 W | 0.226 A | 4.977 V | 1.126 W | 0.30 A |
| 3 | 5 V | 10 Ω / 10 W | 0.495 A | 4.950 V | 2.451 W | 0.60 A |
| 4 | 12 V | 15 Ω / 25 W | 0.795 A | 11.921 V | 9.473 W | 1.00 A |

Proceed only after the previous step passes. Power resistors can become hot even at their rated dissipation. Keep them on a nonflammable surface away from cables and the PCB, allow cooling before handling, and end the test if any component heats unexpectedly, supply current exceeds expectation, or readings are unstable. Firmware is monitoring only. The upstream supply and fuse provide fault-current limitation.

Suggested prototype acceptance targets, to be evaluated with an appropriately accurate DMM: load voltage error within ±1% of the reference plus 10 mV, and current error within ±2% of the reference plus 5 mA after calibration. These are targets awaiting measurement.

## 6. Calibrate

Record 30 consecutive readings at each operating point after settling. Calculate the arithmetic mean, reference error and sample standard deviation. Keep actual voltage and current measurements instead of replacing them with theoretical values.

1. With the load supply at zero and no load, record the average current reading as `CURRENT_OFFSET_A` in the firmware.
2. With a stable load, compute `CURRENT_GAIN = reference_current / (uncalibrated_current - current_offset)`.
3. Compute `VOLTAGE_GAIN = reference_load_voltage / uncalibrated_voltage`.
4. Rebuild and flash. Validate the calibration at a different load point, avoiding one-point calibration claims across the full range.
5. For energy validation, apply a stable load for 600 seconds. Compare measured Wh with `reference_power_w * 600 / 3600`. Because firmware integrates from the first valid sample, compare the same elapsed interval using timestamps.

## 7. Record and extend

Capture the actual serial output to a new CSV for your report. Close PlatformIO's serial monitor first so it does not occupy the serial port. Run these commands from the repository root, substituting your ESP32 port:

```bash
python -m pip install -r tools/requirements.txt
python tools/log_serial.py COM5 measurements.csv
```

Stop with Ctrl+C. The logger adds a UTC receive time, saves normal and fault rows, and refuses to overwrite an existing file. Use the included [test record template](test-record-template.csv) for the measurements and acceptance results. Preserve the raw serial CSV separately.

Photograph the assembled board, record the PCB revision, component lot or part, supply setup, test loads, firmware commit SHA, meter model, ambient temperature and each acceptance result. Include failures and the corrective change in the record.

Initial firmware energy is accumulated in RAM after startup and is lost on reset. It calculates net energy with signed current. Future revisions can add data persistence, Wi-Fi/MQTT, a display, protection and formal thermal characterization.
