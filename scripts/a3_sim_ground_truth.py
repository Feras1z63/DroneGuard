"""Summarize a simulated flight from DataFlash SIM samples without changing the log."""
import argparse
import json
import math
import struct
import warnings
from pathlib import Path

FIELDS = dict(zip("bBhHiIqQfd", "bBhHiIqQfd"))
FIELDS.update(n="4s", N="16s", Z="64s", c="h", C="H", e="i", E="I", L="i", M="B", a="64s")


def sim_samples(path):
    data = path.read_bytes()
    formats = {}
    offset = 0
    while offset < len(data):
        if len(data) - offset < 3 or data[offset:offset + 2] != b"\xa3\x95":
            raise ValueError(f"Invalid packet header at byte {offset}")
        kind = data[offset + 2]
        if kind == 128:
            length = 89
            if offset + length > len(data):
                raise ValueError("Truncated format record")
            ident, size, name, encoding, columns = struct.unpack_from("<BB4s16s64s", data, offset + 3)
            formats[ident] = (size, name.rstrip(b"\0"), encoding.rstrip(b"\0").decode(),
                              columns.rstrip(b"\0").decode().split(","))
        else:
            if kind not in formats:
                raise ValueError(f"Unknown packet type {kind} at byte {offset}")
            length, name, encoding, columns = formats[kind]
            if length < 3:
                raise ValueError(f"Invalid packet length at byte {offset}")
            if offset + length > len(data):
                warnings.warn(f'Truncated final packet at byte {offset}; results cover complete records only.')
                break
            if name == b"SIM":
                decoder = struct.Struct("<" + "".join(FIELDS[field] for field in encoding))
                if decoder.size != length - 3:
                    raise ValueError("Unexpected SIM packet size")
                sample = dict(zip(columns, decoder.unpack_from(data, offset + 3)))
                yield sample["TimeUS"], sample["Lat"] / 1e7, sample["Lng"] / 1e7, sample["Alt"]
        offset += length


def distance_m(lat, lon, home_lat, home_lon):
    lat, lon, home_lat, home_lon = map(math.radians, (lat, lon, home_lat, home_lon))
    a = math.sin((lat - home_lat) / 2)**2
    a += math.cos(lat) * math.cos(home_lat) * math.sin((lon - home_lon) / 2)**2
    return 6371008.8 * 2 * math.asin(min(1.0, math.sqrt(a)))


def report(args):
    samples = list(sim_samples(args.log))
    if not samples:
        raise ValueError("No SIM records found")
    if any(later[0] < earlier[0] for earlier, later in zip(samples, samples[1:])):
        raise ValueError("SIM timestamps go backwards")
    start = samples[0][0]
    heights = [alt - args.home[2] for _, _, _, alt in samples]
    distances = [distance_m(lat, lon, *args.home[:2]) for _, lat, lon, _ in samples]

    def check(values, limit):
        first = next((sample[0] for sample, value in zip(samples, values) if value > limit), None)
        return {"limit_m": limit, "breach_observed": first is not None,
                "first_breach_s_after_first_sim": (first - start) / 1e6 if first is not None else None,
                "first_breach_time_us": first}

    return {"log": args.log.name, "sim_samples": len(samples), "home_lat_lon_alt_msl": args.home,
            "max_altitude_above_home_m": round(max(heights), 3),
            "max_distance_from_home_m": round(max(distances), 3),
            "altitude": check(heights, args.altitude_limit),
            "geofence": check(distances, args.radius),
            "operating_time": "Requires independently recorded flight times and the approved window"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--home", type=float, nargs=3, required=True,
                        metavar=("LAT", "LON", "ALT_MSL"), help="Home verified for this specific flight")
    parser.add_argument("--altitude-limit", type=float, default=120)
    parser.add_argument("--radius", type=float, default=150)
    args = parser.parse_args()
    try:
        print(json.dumps(report(args), indent=2, allow_nan=False))
    except (ValueError, OSError, KeyError) as error:
        parser.exit(2, f"{error}\n")

