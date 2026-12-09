"""Post-flight verification of simulation clock evidence."""

import bisect
import json
import statistics
from pathlib import Path

from ..sim.clock_reference import (
    ClockContinuity,
    expected_vehicle_time
)


def assess_clock(flight_dir, clock, segments, tolerance_ms,
                 expected_session_id=None, *, local_only=False, expected_flight_id=None):

    def result(state, reason, **extra):
        return dict(state=state, reason=reason, **extra)

    root = Path(flight_dir) / "raw"
    result_field, accepted = ("local_result", "LOCAL_VERIFIED") if local_only else ("result", "VERIFIED")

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
        return result("Unknown", "No locally committed clock evidence" if local_only else "No anchored clock evidence")

    continuity = ClockContinuity()
    refs = []

    for sid, entry in sorted(entries.items()):

        if entry.get(result_field) != accepted:
            return result(
                "Failed",
                "Clock segment integrity failed",
                segment=sid
            )

        if not local_only and entry["anchoring"] != "on_time":
            return result(
                "Unknown",
                "Clock segment not anchored on time",
                segment=sid
            )

        try:
            lines = (root / sid).read_text().splitlines()

            for line in lines:
                r = json.loads(line)

                if expected_session_id is not None:
                    if (
                        r.get("flight_id") != (expected_flight_id or Path(flight_dir).name)
                        or r.get("session_id") != expected_session_id
                    ):
                        return result(
                            "Failed",
                            "Clock evidence session mismatch",
                            segment=sid
                        )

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
    matched_times = []
    lags = []
    missing = 0
    total = 0

    for entry in segments:

        if entry["source"] != "telemetry":
            continue

        if entry.get(result_field) != accepted:
            continue

        if not local_only and entry["anchoring"] != "on_time":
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
                matched_times.append(t)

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
        "matched_times": matched_times,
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


def assess_armed_coverage(
    matched_times,
    arm_rx_ms,
    disarm_rx_ms,
    max_gap_ms=3000
):
    """Require continuous matched timing evidence across arming."""

    def unknown(reason):
        return {
            "state": "Unknown",
            "reason": reason
        }

    if type(arm_rx_ms) is not int:
        return unknown("Arm receive time missing")

    if type(disarm_rx_ms) is not int:
        return unknown("Disarm receive time missing")

    if disarm_rx_ms <= arm_rx_ms:
        return unknown("Invalid armed interval")

    times = sorted(set(matched_times))

    if not times:
        return unknown("No matched clock evidence")

    before = [t for t in times if t <= arm_rx_ms]
    after = [t for t in times if t >= disarm_rx_ms]

    if not before or not after:
        return unknown("Clock evidence does not bound armed interval")

    points = [before[-1]]
    points.extend(
        t for t in times
        if arm_rx_ms < t < disarm_rx_ms
    )
    points.append(after[0])

    gaps = [
        b - a
        for a, b in zip(points, points[1:])
    ]

    largest_gap = max(gaps, default=0)

    if largest_gap > max_gap_ms:
        return {
            "state": "Unknown",
            "reason": "Timing evidence coverage gap",
            "max_gap_ms": largest_gap
        }

    return {
        "state": "Satisfied",
        "reason": "Matched timing evidence covers armed interval",
        "max_gap_ms": largest_gap,
        "matched_points": len(points),
        "armed_duration_ms": disarm_rx_ms - arm_rx_ms
    }
