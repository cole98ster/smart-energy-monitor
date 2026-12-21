#pragma once

#include <stdint.h>

struct Reading {
    double voltage;
    double current;
    double watts;
};

inline Reading decodeReading(uint16_t busRaw, int16_t shuntRaw,
                             double shuntOhms, double currentOffsetA = 0.0,
                             double currentGain = 1.0, double voltageGain = 1.0) {
    // INA219 bus register: bits 15:3, 4 mV per step. Shunt: signed 10 uV per step.
    double voltage = (busRaw >> 3) * 0.004 * voltageGain;
    double current = (shuntRaw * 0.00001 / shuntOhms - currentOffsetA) * currentGain;
    return {voltage, current, voltage * current};
}

class EnergyIntegrator {
public:
    double wattHours = 0.0;
    void add(uint32_t nowMs, double watts) {
        if (valid) {
            uint32_t elapsed = nowMs - lastMs;
            if (elapsed <= 3000) {
                wattHours += (lastWatts + watts) * 0.5 * elapsed / 3600000.0;
            }
        }
        lastWatts = watts;
        lastMs = nowMs;
        valid = true;
    }
    void gap() { valid = false; }

private:
    double lastWatts = 0.0;
    uint32_t lastMs = 0;
    bool valid = false;
};
