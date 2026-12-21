"""Capture valid ESP32 CSV telemetry to a local CSV file."""

import argparse
import csv
from datetime import datetime, timezone
import math
from pathlib import Path

FIELDS = ["uptime_ms", "voltage_v", "current_a", "power_w", "energy_wh", "status"]
STATUS = {"ok", "i2c_error", "range_or_conversion"}


def parse(line):
    values = line.strip().split(",")
    if len(values) != len(FIELDS) or values[-1] not in STATUS:
        return None
    try:
        uptime = int(values[0])
        if not 0 <= uptime <= 2**32 - 1:
            return None
        if values[-1] == "i2c_error":
            if any(values[1:5]):
                return None
        elif not all(math.isfinite(float(value)) for value in values[1:5]):
            return None
    except ValueError:
        return None
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="Serial port, for example COM5 or /dev/ttyUSB0")
    parser.add_argument("output", type=Path, help="New CSV file path")
    args = parser.parse_args()
    import serial

    with serial.Serial(args.port, 115200, timeout=1) as connection, args.output.open(
        "x", encoding="utf-8", newline=""
    ) as output:
        writer = csv.writer(output)
        writer.writerow(["received_utc", *FIELDS])
        print("Logging; press Ctrl+C to stop")
        try:
            while True:
                row = parse(connection.readline().decode("ascii", errors="replace"))
                if row is not None:
                    writer.writerow([datetime.now(timezone.utc).isoformat(), *row])
                    output.flush()
                    print(",".join(row))
        except KeyboardInterrupt:
            print("Capture closed")


if __name__ == "__main__":
    main()
