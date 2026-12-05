"""Simulation clock reference validation."""

from __future__ import annotations


MAX_REFERENCE_AGE_MS = 1000


def expected_vehicle_time(
    reference: dict | None,
    authorised_start_ms: int,
    sample_mono_ms: int,
    max_age_ms: int = MAX_REFERENCE_AGE_MS
) -> dict:

    def unknown(reason):
        return {
            "status": "unknown",
            "expected_utc_ms": None,
            "reason": reason
        }

    if not isinstance(reference, dict):
        return unknown("clock reference missing")

    if reference.get("source") != "gazebo_clock":
        return unknown("invalid clock source")

    if reference.get("topic") != "/world/iris_runway/clock":
        return unknown("unexpected clock topic")

    required = (
        "sim_ns",
        "real_ns",
        "rx_mono_ns",
        "system_ns",
        "rx_utc_ns",
        "seq"
    )

    if any(
        type(reference.get(k)) is not int
        or reference[k] < 0
        for k in required
    ):
        return unknown("invalid clock sample")

    if type(authorised_start_ms) is not int:
        return unknown("invalid authorised start")

    if authorised_start_ms <= 0:
        return unknown("invalid authorised start")

    reference_mono_ms = reference["rx_mono_ns"] // 1000000
    age_ms = sample_mono_ms - reference_mono_ms

    if age_ms < 0:
        return unknown("reference received after telemetry")

    if age_ms > max_age_ms:
        return unknown("stale clock reference")

    sim_ms = reference["sim_ns"] // 1000000
    real_ms = reference["real_ns"] // 1000000

    return {
        "status": "available",
        "expected_utc_ms": authorised_start_ms + sim_ms,
        "reference_age_ms": age_ms,
        "simulation_elapsed_ms": sim_ms,
        "simulation_lag_ms": real_ms - sim_ms,
        "reference_seq": reference["seq"]
    }


class ClockContinuity:
    """Validate clock progression within one recording session."""

    def __init__(self):
        self.previous = None
        self.accepted = 0
        self.rejected = 0
        self.failed = False

    def update(self, sample):

        def reject(reason):
            self.rejected += 1
            self.failed = True
            return False, reason

        if self.failed:
            return reject("reference continuity already failed")

        if not isinstance(sample, dict):
            return reject("invalid sample")

        required = (
            "seq", "sim_ns", "real_ns",
            "rx_mono_ns", "system_ns", "rx_utc_ns"
        )

        if any(
            type(sample.get(k)) is not int
            or sample[k] < 0
            for k in required
        ):
            return reject("invalid clock fields")

        if sample.get("source") != "gazebo_clock":
            return reject("invalid source")

        if sample.get("topic") != "/world/iris_runway/clock":
            return reject("invalid topic")

        prev = self.previous

        if prev is not None:

            if sample["seq"] <= prev["seq"]:
                return reject("duplicate or replayed sequence")

            if sample["rx_mono_ns"] <= prev["rx_mono_ns"]:
                return reject("non-increasing receive time")

            if sample["sim_ns"] < prev["sim_ns"]:
                return reject("simulation clock moved backwards")

            if sample["real_ns"] < prev["real_ns"]:
                return reject("real clock moved backwards")

            if sample["system_ns"] < prev["system_ns"]:
                return reject("system clock moved backwards")

        self.previous = dict(sample)
        self.accepted += 1

        return True, None
