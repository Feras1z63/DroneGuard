
from pymavlink import DFReader
from math import radians, sin, cos, sqrt, atan2
import argparse
import csv
import os
import sys

# =====================================
# DRONEGUARD - A3-13-AH
# Single-Log Rule Check
# =====================================

MAX_ALTITUDE = 120.0
FENCE_RADIUS = 150.0

RESULT_SOURCE = "single_log_check.py (BIN)"


def distance_m(lat1, lon1, lat2, lon2):
    earth_radius = 6371000.0

    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)

    a = (
        sin(dlat / 2) ** 2
        + cos(radians(lat1))
        * cos(radians(lat2))
        * sin(dlon / 2) ** 2
    )

    return 2 * earth_radius * atan2(
        sqrt(a), sqrt(1 - a)
    )


def normalize_coordinate(value, is_latitude):
    value = float(value)
    limit = 90 if is_latitude else 180

    if abs(value) > limit:
        value /= 1e7

    if abs(value) > limit:
        return None

    return value


def check_log(filename):

    if not os.path.isfile(filename):
        raise FileNotFoundError(
            f"Input BIN file not found: {filename}"
        )

    log = DFReader.DFReader_binary(filename)

    max_altitude = None
    positions = []
    home_position = None

    try:
        while True:
            msg = log.recv_msg()

            if msg is None:
                break

            msg_type = msg.get_type()

            # Read actual Home position from ORGN
            if msg_type == "ORGN":

                origin_type = getattr(msg, "Type", None)

                if origin_type == 1:
                    lat = normalize_coordinate(
                        msg.Lat, True
                    )
                    lon = normalize_coordinate(
                        msg.Lng, False
                    )

                    if lat is not None and lon is not None:
                        home_position = (lat, lon)

            # Relative altitude and position
            elif msg_type == "POS":

                altitude = getattr(msg, "RelHomeAlt", None)

                if altitude is not None:
                    altitude = float(altitude)

                    if max_altitude is None:
                        max_altitude = altitude
                    else:
                        max_altitude = max(
                            max_altitude, altitude
                        )

                lat = getattr(msg, "Lat", None)
                lon = getattr(msg, "Lng", None)

                if lat is not None and lon is not None:
                    lat = normalize_coordinate(lat, True)
                    lon = normalize_coordinate(lon, False)

                    if lat is not None and lon is not None:
                        positions.append((lat, lon))

            # GPS position fallback
            elif msg_type == "GPS":

                status = getattr(msg, "Status", 0)

                if status >= 3:
                    lat = getattr(msg, "Lat", None)
                    lon = getattr(msg, "Lng", None)

                    if lat is not None and lon is not None:
                        lat = normalize_coordinate(lat, True)
                        lon = normalize_coordinate(lon, False)

                        if lat is not None and lon is not None:
                            positions.append((lat, lon))

    finally:
        close_log = getattr(log, "close", None)
        if callable(close_log):
            close_log()

    # Altitude rule
    if max_altitude is None:
        altitude_result = "Insufficient data"
    elif max_altitude > MAX_ALTITUDE:
        altitude_result = "Violation"
    else:
        altitude_result = "Compliant"

    # Geofence rule using logged Home position
    if home_position is None or not positions:
        geofence_result = "Insufficient data"
    else:
        home_lat, home_lon = home_position
        outside = False

        for lat, lon in positions:
            distance = distance_m(
                home_lat, home_lon, lat, lon
            )

            if distance > FENCE_RADIUS:
                outside = True
                break

        geofence_result = (
            "Violation" if outside else "Compliant"
        )

    return {
        "file": os.path.basename(filename),
        "home_lat": home_position[0] if home_position else None,
        "home_lon": home_position[1] if home_position else None,
        "max_altitude_m": max_altitude,
        "altitude_result": altitude_result,
        "geofence_result": geofence_result,
        "result_source": RESULT_SOURCE
    }


def save_result(result, csv_file):

    fieldnames = [
        "file",
        "home_lat",
        "home_lon",
        "max_altitude_m",
        "altitude_result",
        "geofence_result",
        "result_source"
    ]

    file_exists = (
        os.path.isfile(csv_file)
        and os.path.getsize(csv_file) > 0
    )

    # Avoid appending new columns to an incompatible old CSV.
    if file_exists:
        with open(csv_file, "r", newline="") as existing_file:
            reader = csv.reader(existing_file)
            existing_header = next(reader, [])

        if existing_header != fieldnames:
            raise ValueError(
                f"Existing CSV has an incompatible header: {csv_file}. "
                "Use a new output CSV file."
            )

    with open(csv_file, "a", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow(result)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Single-log altitude and geofence rule check"
    )

    parser.add_argument(
        "bin_file",
        help="Input BIN file"
    )

    parser.add_argument(
        "--csv",
        default="results.csv",
        help="Output CSV file"
    )

    args = parser.parse_args()

    try:
        result = check_log(args.bin_file)

        print("\nSingle-Log Rule Check")
        print("---------------------")
        print("File:", result["file"])
        print("Home:", result["home_lat"], result["home_lon"])
        print("Maximum altitude:", result["max_altitude_m"])
        print("Altitude:", result["altitude_result"])
        print("Geofence:", result["geofence_result"])
        print("Result source:", result["result_source"])

        save_result(result, args.csv)

        print("\nResults saved to:", args.csv)

        sys.exit(0)

    except Exception as error:
        parser.exit(1, f"Error: {error}\n")
