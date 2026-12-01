
from pymavlink import DFReader
from math import radians, sin, cos, sqrt, atan2
import argparse
import csv
import os

# =====================================
# DRONEGUARD - A3-13-AH
# Single-Log Rule Check
# =====================================

MAX_ALTITUDE = 120.0
FENCE_RADIUS = 150.0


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
        raise FileNotFoundError(filename)

    log = DFReader.DFReader_binary(filename)

    max_altitude = None
    positions = []
    home_position = None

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
        "geofence_result": geofence_result
    }


def save_result(result, csv_file):

    file_exists = os.path.isfile(csv_file)

    with open(csv_file, "a", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "file",
                "home_lat",
                "home_lon",
                "max_altitude_m",
                "altitude_result",
                "geofence_result"
            ]
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow(result)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Single-log rule check"
    )

    parser.add_argument("bin_file", help="Input BIN file")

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

        save_result(result, args.csv)

        print("\nResults saved to:", args.csv)

    except Exception as error:
        print("Error:", error)
