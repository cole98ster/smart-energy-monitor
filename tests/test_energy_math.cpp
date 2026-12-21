#include "../firmware/src/energy_math.h"
#include <cassert>
#include <cmath>

int main() {
    auto r = decodeReading((1250 << 3) | 2, 5000, 0.1);
    assert(std::abs(r.voltage - 5.0) < 1e-9);
    assert(std::abs(r.current - 0.5) < 1e-9);
    assert(std::abs(r.watts - 2.5) < 1e-9);
    assert(decodeReading(1250 << 3, -5000, 0.1).current < 0);
    auto adjusted = decodeReading(1250 << 3, 5000, 0.1, .01, 2, 1.01);
    assert(std::abs(adjusted.current - .98) < 1e-9);
    assert(std::abs(adjusted.voltage - 5.05) < 1e-9);
    EnergyIntegrator energy;
    energy.add(1000, 1.0);
    energy.add(2000, 3.0);
    assert(std::abs(energy.wattHours - 2.0 / 3600) < 1e-12);
    energy.gap();
    energy.add(3000, 3.0);
    energy.add(7000, 3.0);
    assert(std::abs(energy.wattHours - 2.0 / 3600) < 1e-12);
    EnergyIntegrator rollover;
    rollover.add(UINT32_MAX - 999, 3.6);
    rollover.add(0, 3.6);
    assert(std::abs(rollover.wattHours - .001) < 1e-12);
}
