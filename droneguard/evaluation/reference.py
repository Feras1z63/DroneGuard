"""Simulation reference truth - EVALUATION ONLY (C10).

Nothing in collection/, integrity/, trust/, decisions/ or baselines/ may import this module;
tests/unit/test_isolation.py enforces that. The reference is taken from the simulator's own
state records (SIM) in the ORIGINAL onboard log at finalization and stored outside the
evidence tree. Derived (tampered) cases always use their parent's reference.
The clock mapping comes from the run configuration (--start-time), not from GPS records.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..core.policy import haversine_mm, window_check


def extract_reference(bin_path, policy: dict, sim_start_utc_ms: int, clock_mode: str) -> dict:
    from pymavlink import DFReader
    log = DFReader.DFReader_binary(str(bin_path))
    home = home_alt = first = disarm = None
    max_alt = max_dist = -10**9
    cross = {"altitude": None, "geofence": None}
    n = 0
    lim_a, lim_g = policy["rules"]["altitude"]["limit_mm"], policy["rules"]["geofence"]["radius_mm"]
    while True:
        m = log.recv_match(type=["SIM", "ORGN", "EV"])
        if m is None:
            break
        t = int(m.TimeUS // 1000)
        first = t if first is None else first
        kind = m.get_type()
        if kind == "ORGN" and m.Type == 1:
            home, home_alt = (int(round(m.Lat * 1e7)), int(round(m.Lng * 1e7))), int(round(m.Alt * 1000))
        elif kind == "EV" and int(m.Id) == 11:
            disarm = t
        elif kind == "SIM" and home is not None:
            n += 1
            alt = int(round(m.Alt * 1000)) - home_alt
            dist = haversine_mm(home[0], home[1], int(round(m.Lat * 1e7)), int(round(m.Lng * 1e7)))
            max_alt, max_dist = max(max_alt, alt), max(max_dist, dist)
            if alt > lim_a and cross["altitude"] is None:
                cross["altitude"] = t
            if dist > lim_g and cross["geofence"] is None:
                cross["geofence"] = t
    ref = {"schema": "droneguard.reference_truth/0.4.0-a5", "source": "SIM records of the original onboard log",
           "kind": "simulator state recorded by the controller process (not an independent sensor)",
           "sim_samples": n, "home": home, "max_altitude_above_home_mm": max_alt, "max_distance_from_home_mm": max_dist,
           "first_crossing_boot_ms": cross, "armed_boot_ms": [first, disarm], "clock_mode": clock_mode,
           "sim_start_utc_ms": sim_start_utc_ms}
    truth = {"altitude": max_alt > lim_a, "geofence": max_dist > lim_g, "operating_time": None}
    if first is not None and disarm is not None:
        w = window_check(policy, sim_start_utc_ms + first, sim_start_utc_ms + disarm)
        ref["armed_interval"] = w
        truth["operating_time"] = not w["inside"]
        ref["first_crossing_utc_ms"] = {k: (sim_start_utc_ms + v if v is not None else None) for k, v in cross.items()}
    ref["rule_breached"] = truth
    return ref


def save_reference(ref: dict, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "reference_truth.json"
    path.write_text(json.dumps(ref, indent=1))
    return path


def load_reference(directory: Path) -> dict | None:
    try:
        return json.loads((Path(directory) / "reference_truth.json").read_text())
    except (OSError, ValueError):
        return None
