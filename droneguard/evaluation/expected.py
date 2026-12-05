"""Scenario objectives - EVALUATION ONLY (C10).

A scenario's name is not evidence that it did what it was meant to do. Each automated scenario
has a declared objective per rule (breach intended / no breach intended). After the flight the
objective is compared with the simulation reference truth. A run whose objective was not
achieved is reported as such and must not be counted as a successful test of that violation;
its decisions are still scored against what the reference truth says actually happened.

This module belongs to the evaluation layer: nothing in collection/, integrity/, trust/,
decisions/ or baselines/ may import it.
"""
from __future__ import annotations

OBJECTIVES = {
    "normal": {"altitude": False, "geofence": False, "operating_time": False},
    "altitude_violation": {"altitude": True, "geofence": False, "operating_time": False},
    "geofence_violation": {"altitude": False, "geofence": True, "operating_time": False},
    "time_violation": {"altitude": False, "geofence": False, "operating_time": True},
    "multiple_violations": {"altitude": True, "geofence": True, "operating_time": True},
}


def check_objective(scenario: str | None, reference: dict | None, clock_mode: str = "simulation") -> dict:
    """Compare a scenario's declared objective with the reference truth of the flight that was flown."""
    if scenario not in OBJECTIVES:
        return {"scenario": scenario, "status": "NO_OBJECTIVE", "detail": "manual flight or unknown scenario"}
    truth = (reference or {}).get("rule_breached")
    if not truth:
        return {"scenario": scenario, "status": "NOT_VERIFIABLE", "detail": "no reference truth for this flight"}
    rows, ok = {}, True
    for rule, intended in OBJECTIVES[scenario].items():
        actual = truth.get(rule)
        if rule == "operating_time" and clock_mode != "simulation":
            rows[rule] = {"intended_breach": None, "reference_breach": actual,
                          "result": "not controlled (real clock: depends on when the run was made)"}
            continue
        match = actual is not None and bool(actual) == intended
        ok = ok and match
        rows[rule] = {"intended_breach": intended, "reference_breach": actual,
                      "result": "as intended" if match else
                      ("intended breach did NOT happen" if intended else "unintended breach happened")}
    out = {"scenario": scenario, "status": "ACHIEVED" if ok else "NOT_ACHIEVED", "rules": rows}
    if reference:
        out["reference_peaks"] = {"max_altitude_above_home_mm": reference.get("max_altitude_above_home_mm"),
                                  "max_distance_from_home_mm": reference.get("max_distance_from_home_mm")}
    return out
