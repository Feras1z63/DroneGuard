"""Post-flight verification of simulation clock evidence."""

import bisect
import json
import statistics
from pathlib import Path

from ..sim.clock_reference import (
    ClockContinuity,
    expected_vehicle_time
)


def assess_clock(flight_dir, clock, segments, tolerance_ms):

    def result(state, reason, **extra):
        return dict(state=state, reason=reason, **extra)

    root = Path(flight_dir) / "raw"

    if clock.get("reference") != "gazebo":
        return result("Unknown", "Gazebo reference not authorised")

    start = clock.get("simulation_start_utc_ms")

    if type(start) is not int or start <= 0:
        return result("Unknown", "Invalid authorised epoch")

    entries = {
        s["segment_id"]: s
        for s in segments
        if s["source"] == "clock"
    }

    if not entries:
        return result("Unknown", "No anchored clock evidence")

    continuity = ClockContinuity()
    refs = []

    for sid, entry in sorted(entries.items()):

        if entry["result"] != "VERIFIED":
            return result(
                "Failed",
                "Clock segment integrity failed",
                segment=sid
            )

        if entry["anchoring"] != "on_time":
            return result(
                "Unknown",
                "Clock segment not anchored on time",
                segment=sid
            )

        try:
            lines = (root / sid).read_text().splitlines()

            for line in lines:
                r = json.loads(line)
                valid, reason = continuity.update(r)

                if not valid:
                    return result("Failed", reason)

                refs.append(r)

        except (OSError, ValueError, TypeError):
            return result("Unknown", "Unreadable clock evidence")

    if not refs:
        return result("Unknown", "No valid clock samples")

    times = [r["rx_mono_ns"] // 1000000 for r in refs]

    errors = []
    lags = []
    missing = 0
    total = 0

    for entry in segments:

        if entry["source"] != "telemetry":
            continue

        if entry["result"] != "VERIFIED":
            continue

        if entry["anchoring"] != "on_time":
            continue

        try:
            lines = (
                root / entry["segment_id"]
            ).read_text().splitlines()

            for line in lines:
                r = json.loads(line)

                if r.get("msg") != "SYSTEM_TIME":
                    continue

                if r.get("sig") != "valid":
                    continue

                d = r.get("d") or {}

                if d.get("time_unix_usec", 0) <= 0:
                    continue

                total += 1

                t = r.get("rx_mono_ms")

                if type(t) is not int:
                    missing += 1
                    continue

                i = bisect.bisect_right(times, t) - 1

                if i < 0:
                    missing += 1
                    continue

                expected = expected_vehicle_time(
                    refs[i], start, t
                )

                if expected["status"] != "available":
                    missing += 1
                    continue

                vehicle = d["time_unix_usec"] // 1000

                errors.append(
                    vehicle - expected["expected_utc_ms"]
                )

                lags.append(expected["simulation_lag_ms"])

        except (OSError, ValueError, TypeError, KeyError):
            return result(
                "Unknown",
                "Unreadable telemetry clock evidence"
            )

    if not errors:
        return result("Unknown", "No matched clock samples")

    stats = {
        "clock_samples": len(refs),
        "matched_samples": len(errors),
        "unmatched_samples": missing,
        "total_time_samples": total,
        "median_error_ms": int(statistics.median(errors)),
        "max_absolute_error_ms": max(map(abs, errors)),
        "median_simulation_lag_ms": int(
            statistics.median(lags)
        ),
        "tolerance_ms": tolerance_ms
    }

    if stats["max_absolute_error_ms"] > tolerance_ms:
        return result(
            "Failed",
            "Vehicle clock differs from authorised Gazebo clock",
            **stats
        )

    if missing or len(errors) < 3:
        return result(
            "Unknown",
            "Insufficient matched timing evidence",
            **stats
        )

    return result(
        "Satisfied",
        "Matched samples agree with authorised Gazebo clock",
        **stats
    )
