# Smart DC Energy Monitor

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white) ![ESP32](https://img.shields.io/badge/ESP32-Firmware-E7352C?logo=espressif&logoColor=white) ![C++](https://img.shields.io/badge/C%2B%2B-Embedded-00599C?logo=cplusplus&logoColor=white)

A low-voltage energy metering prototype with a custom two-layer PCB, INA219 high-side current measurement, and ESP32 data acquisition. The board measures load voltage and current while leaving the ESP32 independently USB-powered.

![KiCad 3D render of the Rev A energy monitor PCB](hardware/pcb-render.png)

## Design targets

| Parameter | Rev A target |
| --- | --- |
| Load supply | 0–12 V DC, isolated and current-limited |
| Maximum measured current | 1 A, forward direction |
| Shunt | 0.100 Ω, 1%, 1 W |
| Monitoring IC | INA219B, 3.3 V, fixed I²C address 0x40 |
| Controller | USB-powered classic ESP32 DevKitC |
| PCB | 51 × 44 mm, 2-layer FR-4, 1.6 mm, 1 oz copper design target |
| Data | Voltage, current, power, accumulated net energy and status |

At 1 A the shunt drops 100 mV and dissipates 100 mW. The sensor's raw shunt register resolution corresponds to 100 µA with this nominal resistance. Actual accuracy depends on shunt tolerance, offset, temperature, wiring and calibration.

## Hardware package

| File | Purpose |
| --- | --- |
| [KiCad project](hardware/energy_monitor.kicad_pro) | Open the project in KiCad 10 |
| [Schematic PDF](hardware/schematic.pdf) | Read the schematic without CAD software |
| [Schematic](hardware/energy_monitor.kicad_sch) | Editable design |
| [PCB layout](hardware/energy_monitor.kicad_pcb) | Editable routed board |
| [Fabrication ZIP](hardware/fabrication.zip) | Gerber layers and Excellon drill file |
| [BOM / components](hardware/bom.csv) | Part values, quantities and example orderable parts |
| [Build and commissioning guide](docs/build-guide.md) | Assembly, connections, testing and calibration |
| [Design checks](hardware/drc.txt), [ERC](hardware/erc.txt) | KiCad design verification |

## Circuit architecture

```mermaid
flowchart LR
    A[Isolated 0–12 V supply] --> B[External 1 A fuse]
    B --> C[0.1 ohm shunt]
    C --> D[DC resistive load]
    B -. sense plus .-> E[INA219]
    C -. sense minus .-> E
    E <-->|I2C 3.3 V| F[ESP32 DevKitC]
    F <-->|USB power and serial| G[Computer]
```

R1 is in series with the positive load rail. R2 and R3 bring the shunt-terminal voltages to the INA219. R4/R5 pull the I²C bus up to 3.3 V, C1 decouples the sensor supply, and both address pins are grounded to select 0x40. The ground return is shared among the load, sensor and controller.

The board uses 1.5 mm top-layer traces on the positive current path, separate sense taps from the shunt pads, and a bottom copper ground plane. The USB connection supplies logic power only.

## Firmware

[Build and flash the PlatformIO firmware](firmware/README.md). It streams calibrated voltage, current, load power and integrated energy over USB serial at a one-second interval, handles I²C faults, and excludes missing intervals from accumulated energy. The firmware compiles for a classic ESP32 DevKitC, and host-side C++ tests verify register conversion and integration logic.

### Data logging

Capture measurements to a local CSV using the [Python serial logger](tools/log_serial.py). It validates telemetry rows, records UTC receive time, includes error status, and avoids overwriting existing test captures.

```bash
python -m pip install -r tools/requirements.txt
python tools/log_serial.py COM5 measurements.csv
python -m unittest discover -s tests -p 'test_*.py' -v
```

Use your actual USB serial port and close other serial monitors first. The [test record template](docs/test-record-template.csv) provides a repeatable format for recording DMM reference measurements, averaged readings and acceptance results across the four proposed bench tests.

## Validation and status

The Rev A schematic and PCB were developed with AI assistance and checked in KiCad 10.0.7. The schematic has zero ERC violations. Board DRC has zero violations, zero unconnected pads and zero schematic-parity issues. The render is generated from CAD. The design has yet to be fabricated, assembled or characterized on a bench.

Fabrication files are provided for prototype review. Before ordering, follow the build guide, inspect the Gerbers in a board-fabrication viewer and verify each selected part against its footprint. Physical test results should be recorded after assembly.

## Scope and safety

Use this prototype only for isolated, current-limited 0–12 V DC bench experiments at up to 1 A, with an upstream fuse. There is a shared ground with the computer, so use an isolated load supply and avoid any mains-referenced circuit, automotive supply, batteries capable of high fault current, inductive load or reverse-polarity condition. The board does not contain a regulator, isolation barrier, surge clamp, automatic overcurrent disconnect or mains protection. Software flags report conditions and cannot interrupt the load current.

## References

- [Texas Instruments INA219 datasheet](https://www.ti.com/lit/ds/symlink/ina219.pdf) — pin assignment, registers and circuit guidelines.
- [Espressif ESP32-DevKitC V4 guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/hw-reference/esp32/get-started-devkitc.html) — controller power and GPIO mapping.
- [Vishay WSL2512R1000FEA component listing](https://www.digikey.com/en/products/detail/vishay-dale/WSL2512R1000FEA/713505) — example shunt.
- [Phoenix Contact 1715721 terminal block](https://www.phoenixcontact.com/us/products/1715721) — example through-hole connector.
