# ESP32 firmware

The firmware reads the INA219 over I²C without a third-party driver. It decodes the signed 10 µV shunt register and 4 mV bus-voltage register, calculates load-side power, and integrates signed energy using the trapezoidal rule and elapsed milliseconds. Measurements are emitted as serial CSV every second.

## Build and flash

Install the PlatformIO IDE extension for VS Code or install PlatformIO Core, then connect a classic ESP32 DevKitC over USB. In the `firmware` directory run:

```bash
pio run
pio run -t upload
pio device monitor -b 115200
```

Specify `--upload-port COM5` if automatic detection fails (replace COM5 with the correct port). To exit PlatformIO's monitor use Ctrl+C. The code uses GPIO21 (SDA) and GPIO22 (SCL) at 100 kHz. Logic must be 3.3 V. ESP32 development boards with different pin assignments need corresponding configuration changes.

With a valid sample the output format is the following example, illustrating 5 V and 0.5 A. These are sample values for demonstration.

```csv
uptime_ms,voltage_v,current_a,power_w,energy_wh,status
2000,5.000,0.5000,2.5000,0.000000,ok
3000,5.000,0.5000,2.5000,0.000694,ok
```

The status field is `ok`, `i2c_error`, or `range_or_conversion`. Failed samples are excluded from the integral. If the connection returns after a fault, the next valid sample starts a new integration interval. Long reporting gaps over 3 seconds are also excluded. Energy resets at device restart and accumulates net Wh within each run. Range flags are software diagnostics, with no electrical disconnection mechanism.

## Calibration

Edit `CURRENT_OFFSET_A`, `CURRENT_GAIN`, `VOLTAGE_GAIN` and `SHUNT_OHMS` in `src/main.cpp` only after measuring the actual prototype. Follow the [commissioning guide](../docs/build-guide.md) and record the reference readings and firmware revision.

## Firmware verification

Build tested with PlatformIO's Espressif32 platform 6.12.0, Arduino ESP32 2.0.17, and ESP32 Dev Module target. Use `g++` or another C++17 compiler to run the hardware-independent assertions from the repository root:

```bash
g++ -std=c++17 tests/test_energy_math.cpp -o test_energy_math
./test_energy_math
```

The host tests cover conversion of voltage and signed current, power, offset/gain, trapezoidal integration, interruption, elapsed-time limits, and millisecond rollover. A successful compilation and numerical tests do not establish sensor accuracy on the physical board.
