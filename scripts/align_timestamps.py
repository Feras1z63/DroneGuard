import argparse
import bisect
import csv
import json
import statistics
from pathlib import Path
from pymavlink import mavutil

parser = argparse.ArgumentParser()
parser.add_argument("telemetry")
parser.add_argument("binlog")
parser.add_argument("output")
parser.add_argument("--tolerance-ms", type=float, default=150)
args = parser.parse_args()

output = Path(args.output)
output.mkdir(parents=True, exist_ok=True)

# Read MAVLink position records.
telemetry = []

with open(args.telemetry, encoding="utf-8") as f:
    for line in f:
        row = json.loads(line)
        if (
            row.get("kind") == "GLOBAL_POSITION_INT"
            and row.get("sysid") == 1
            and row.get("compid") == 1
        ):
            telemetry.append(row)

# Read estimated position from the onboard BIN.
positions = []
log = mavutil.mavlink_connection(args.binlog)

try:
    while True:
        msg = log.recv_match(type="POS")
        if msg is None:
            break

        positions.append({
            "time_ms": msg.TimeUS / 1000.0,
            "alt_msl_m": float(msg.Alt),
            "rel_home_m": float(msg.RelHomeAlt)
        })
finally:
    log.close()

if not telemetry or not positions:
    raise SystemExit("Missing position records.")

positions.sort(key=lambda p: p["time_ms"])
times = [p["time_ms"] for p in positions]

matched = []
nearest_differences = []
outside_overlap = 0
unmatched = 0

for row in telemetry:
    t = row["boot_ms"]

    if t < times[0] or t > times[-1]:
        outside_overlap += 1
        continue

    i = bisect.bisect_left(times, t)

    candidates = [
        j for j in (i - 1, i)
        if 0 <= j < len(times)
    ]

    j = min(candidates, key=lambda j: abs(times[j] - t))
    p = positions[j]
    delta = abs(t - p["time_ms"])
    nearest_differences.append(delta)

    if delta > args.tolerance_ms:
        unmatched += 1
        continue

    matched.append({
        "mavlink_boot_ms": t,
        "bin_time_ms": p["time_ms"],
        "time_difference_ms": round(delta, 3),
        "mavlink_alt_msl_m": row["alt_msl_m"],
        "bin_alt_msl_m": p["alt_msl_m"],
        "msl_difference_m": abs(
            row["alt_msl_m"] - p["alt_msl_m"]
        ),
        "mavlink_rel_home_m": row["rel_home_m"],
        "bin_rel_home_m": p["rel_home_m"],
        "relative_alt_difference_m": abs(
            row["rel_home_m"] - p["rel_home_m"]
        )
    })

differences = [r["time_difference_ms"] for r in matched]
alt_differences = [r["msl_difference_m"] for r in matched]

overlap = len(telemetry) - outside_overlap

summary = {
    "test_id": "A3-FZ-001",
    "ardupilot_version": "4.6.3",
    "test_status": "preliminary",
    "bin_message_type": "POS",
    "tolerance_ms": args.tolerance_ms,
    "telemetry_records": len(telemetry),
    "bin_position_records": len(positions),
    "telemetry_start_ms": telemetry[0]["boot_ms"],
    "telemetry_end_ms": telemetry[-1]["boot_ms"],
    "bin_start_ms": times[0],
    "bin_end_ms": times[-1],
    "outside_overlap": outside_overlap,
    "overlapping_records": overlap,
    "matched_records": len(matched),
    "unmatched_within_overlap": unmatched,
    "overlap_match_rate_percent": round(
        100 * len(matched) / overlap, 3
    ) if overlap else None,
    "overall_match_rate_percent": round(
        100 * len(matched) / len(telemetry), 3
    ),
    "mean_time_difference_ms": (
        round(statistics.mean(differences), 3)
        if differences else None
    ),
    "max_matched_time_difference_ms": (
        max(differences) if differences else None
    ),
    "max_nearest_time_difference_ms": (
        round(max(nearest_differences), 3)
        if nearest_differences else None
    ),
    "mean_msl_difference_m": (
        round(statistics.mean(alt_differences), 6)
        if alt_differences else None
    ),
    "max_msl_difference_m": (
        round(max(alt_differences), 6)
        if alt_differences else None
    ),
    "clock_offset_applied_ms": 0,
    "clock_assumption": (
        "Both timestamps are provisionally treated "
        "as flight-controller boot-relative clocks."
    ),
    "limitation": (
        "Nearest timestamp agreement does not prove "
        "clock synchronization or physical accuracy. "
        "Both records originate from the same controller."
    )
}

with open(output / "alignment_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

with open(output / "matched_positions.csv", "w", newline="") as f:
    fields = [
        "mavlink_boot_ms", "bin_time_ms",
        "time_difference_ms", "mavlink_alt_msl_m",
        "bin_alt_msl_m", "msl_difference_m",
        "mavlink_rel_home_m", "bin_rel_home_m",
        "relative_alt_difference_m"
    ]
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(matched)

print(json.dumps(summary, indent=2))
