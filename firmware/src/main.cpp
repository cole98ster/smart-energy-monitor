#include <Arduino.h>
#include <Wire.h>
#include "energy_math.h"

constexpr uint8_t ADDRESS = 0x40;
constexpr uint16_t CONFIGURATION = 0x199F;  // 16 V bus, +/-320 mV shunt, 12-bit continuous
constexpr double SHUNT_OHMS = 0.100;
constexpr double CURRENT_OFFSET_A = 0.0;
constexpr double CURRENT_GAIN = 1.0;
constexpr double VOLTAGE_GAIN = 1.0;
constexpr uint32_t SAMPLE_MS = 1000;
EnergyIntegrator energy;
uint32_t lastSample = 0;
bool configured = false;

bool writeRegister(uint8_t reg, uint16_t value) {
    Wire.beginTransmission(ADDRESS);
    Wire.write(reg);
    Wire.write(static_cast<uint8_t>(value >> 8));
    Wire.write(static_cast<uint8_t>(value));
    return Wire.endTransmission() == 0;
}

bool readRegister(uint8_t reg, uint16_t &value) {
    Wire.beginTransmission(ADDRESS);
    Wire.write(reg);
    if (Wire.endTransmission(false) != 0 || Wire.requestFrom(ADDRESS, uint8_t(2)) != 2) {
        return false;
    }
    value = (uint16_t(Wire.read()) << 8) | uint16_t(Wire.read());
    return true;
}

void setup() {
    Serial.begin(115200);
    Wire.begin(21, 22, 100000);
    Wire.setTimeOut(50);
    Serial.println("uptime_ms,voltage_v,current_a,power_w,energy_wh,status");
}

void loop() {
    uint32_t now = millis();
    if (uint32_t(now - lastSample) < SAMPLE_MS) return;
    lastSample = now;
    if (!configured) {
        configured = writeRegister(0x00, CONFIGURATION);
        if (configured) return;  // allow conversion before reading
    }
    uint16_t bus = 0, shunt = 0;
    if (!configured || !readRegister(0x02, bus) || !readRegister(0x01, shunt)) {
        configured = false;
        energy.gap();
        Serial.printf("%lu,,,,,i2c_error\n", static_cast<unsigned long>(now));
        return;
    }
    Reading sample = decodeReading(bus, static_cast<int16_t>(shunt), SHUNT_OHMS,
                                    CURRENT_OFFSET_A, CURRENT_GAIN, VOLTAGE_GAIN);
    if (!(bus & 0x0002) || sample.voltage > 12.1 || fabs(sample.current) > 1.05) {
        energy.gap();
        Serial.printf("%lu,%.3f,%.4f,%.4f,%.6f,range_or_conversion\n", static_cast<unsigned long>(now),
                      sample.voltage, sample.current, sample.watts, energy.wattHours);
        return;
    }
    energy.add(now, sample.watts);
    Serial.printf("%lu,%.3f,%.4f,%.4f,%.6f,ok\n", static_cast<unsigned long>(now),
                  sample.voltage, sample.current, sample.watts, energy.wattHours);
}
