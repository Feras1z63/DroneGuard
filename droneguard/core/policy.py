"""Mission rules (signed policy) and run authorisation.

The three rules are experimental project policy, not aviation regulation.
All thresholds below are PROVISIONAL starting values from the A4 Evaluation Protocol
(Table F5) and stay provisional until the team's 9 Dec freeze.
"""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from .canonical import digest

SCHEMA = "droneguard.mission_rules/0.4.0-a5"


def default_policy(mission_id: str = "SIM-A5") -> dict:
    return {
        "schema": SCHEMA,
        "mission_id": mission_id,
        "status": "provisional-until-freeze",
        "rules": {
            # R1: relative altitude above Home, not MSL.
            "altitude": {"limit_mm": 120_000, "margin_mm": 1_000, "reference": "relative_to_home"},
            # R2: great-circle (haversine) distance from the mission Home. Margin = FENCE_MARGIN (2 m).
            "geofence": {"radius_mm": 150_000, "margin_mm": 2_000, "center": "home"},
            # R3: whole armed interval inside [18:00, 21:00) Asia/Riyadh; minute precision.
            "operating_time": {"tz": "Asia/Riyadh", "start_local": "18:00", "end_local": "21:00",
                               "start_inclusive": True, "end_inclusive": False, "precision_s": 60},
        },
        "thresholds": {
            "breach_min_consecutive_samples": 2,
            "c5_max_position_gap_ms": 750,          # A4-11-MJ: 3 periods at 4 Hz
            "c5_max_status_age_ms": 3_000,          # GPS / EKF status freshness
            "c5_min_gps_fix_type": 3,
            "c5_max_horizontal_speed_mmps": 22_500,  # 1.5 x 15 m/s mission maximum (plausibility)
            "c5_max_vertical_speed_mmps": 9_000,     # 1.5 x 6 m/s
            "c5_min_coverage_permille": 980,
            "c5_clock_offset_tolerance_ms": 5_000,
            "c6_alignment_tolerance_ms": 150,
            "c6_altitude_discrepancy_mm": 3_000,
            "c6_position_discrepancy_mm": 5_000,
            "c6_gps_baro_discrepancy_mm": 10_000,
            "c6_material_fraction_permille": 20,     # share of aligned pairs beyond tolerance that is material
            "anchoring_grace_ms": 15_000,
        },
    }


def policy_hash(policy: dict) -> str:
    return digest(policy)


def run_authorisation(custodian, *, flight_id: str, policy: dict, collector_key_id: str,
                      clock_mode: str, declared_offset_s: int, now_ms: int,
                      simulation_start_utc_ms: int | None = None,
                      clock_reference: str | None = None,
                      mavlink_signing_required: bool | None = None,
                      software: dict | None = None,
                      home: dict | None = None) -> dict:
    """Custodian-signed binding of a run to its policy, collector key and clock declaration.

    mavlink_signing_required (P4): whether telemetry frames must carry a valid MAVLink signature to
    be eligible. It is part of this signed document so that the requirement cannot be changed by
    editing unsigned metadata. None leaves the field out (authorisations issued before P4 look
    like that); the decision engine then treats signing as required.

    home (P5): the authorised Home of this run, from authorised_home(). R1 ("altitude above Home") and
    R2 ("distance from Home") refer to this signed position, not to the Home the evidence reports.

    software: the build identity of the recording software (core.build.build_identity), signed here so
    that the flight stays attributable to a repository commit and tree. A self-declaration, not an
    attestation.

    clock_mode "simulation" declares that the simulated vehicle clock is shifted by
    declared_offset_s from real time. The operator cannot choose the offset alone: it is
    part of this signed document, and C5 checks the observed offset against it.
    """
    if clock_mode not in ("real", "simulation"):
        raise ValueError("clock_mode must be 'real' or 'simulation'")
    if clock_mode == "real" and declared_offset_s != 0:
        raise ValueError("real clock runs must declare a zero offset")
    clock = {
        "mode": clock_mode,
        "declared_offset_s": int(declared_offset_s)
    }

    if clock_reference is not None:
        if clock_reference != "gazebo" or clock_mode != "simulation":
            raise ValueError("invalid clock reference")

        if type(simulation_start_utc_ms) is not int or simulation_start_utc_ms <= 0:
            raise ValueError("simulation start time required")

        clock["reference"] = clock_reference
        clock["simulation_start_utc_ms"] = simulation_start_utc_ms

    payload = {"type": "run_authorisation", "flight_id": flight_id,
               "mission_id": policy["mission_id"], "policy_hash": policy_hash(policy),
               "collector_key_id": collector_key_id,
               "clock": clock,
               "issued_utc_ms": now_ms}
    if mavlink_signing_required is not None:
        payload["evidence_link"] = {"mavlink_signing": "required" if mavlink_signing_required else "not_required"}
    if home is not None:
        payload["home"] = check_home(home)
    if software is not None:
        payload["software"] = {k: software.get(k) for k in ("droneguard_version", "git_commit", "git_tree",
                                                            "git_dirty", "source")}
    return custodian.sign(payload)


# P5. Tolerances for comparing the Home reported by a source with the authorised Home. They travel inside
# the signed run authorisation, next to the Home they apply to. Values and their justification from
# development data: docs/HOME_REFERENCE_TOLERANCES.md. Half of the rule margin on each axis
# (geofence margin 2000 mm, altitude margin 1000 mm), so that a tolerated error can never cover the
# distance between "inside the limit" and "beyond limit plus margin".
HOME_TOLERANCE = {"horizontal_tolerance_mm": 1000, "vertical_tolerance_mm": 500}
HOME_KEYS = ("lat_e7", "lon_e7", "alt_msl_mm", "horizontal_tolerance_mm", "vertical_tolerance_mm")


def check_home(home) -> dict:
    """The five integer fields of an authorised Home, or ValueError."""
    if not isinstance(home, dict) or any(type(home.get(k)) is not int for k in HOME_KEYS):
        raise ValueError("authorised Home needs integer " + ", ".join(HOME_KEYS))
    if not (-900_000_000 <= home["lat_e7"] <= 900_000_000 and -1_800_000_000 <= home["lon_e7"] <= 1_800_000_000):
        raise ValueError("authorised Home coordinates out of range")
    if home["horizontal_tolerance_mm"] <= 0 or home["vertical_tolerance_mm"] <= 0:
        raise ValueError("authorised Home tolerances must be positive")
    return {k: home[k] for k in HOME_KEYS}


def authorised_home(home_location: str, tolerance: dict | None = None) -> dict:
    """Authorised Home from the configured launch point "lat,lon,alt_m[,heading]" (the value SITL gets as --home)."""
    try:
        lat, lon, alt = (float(x) for x in str(home_location).split(",")[:3])
    except ValueError as error:
        raise ValueError(f"home_location must be 'lat,lon,alt_m[,heading]': {home_location!r}") from error
    return check_home({"lat_e7": int(round(lat * 1e7)), "lon_e7": int(round(lon * 1e7)),
                       "alt_msl_mm": int(round(alt * 1000)), **(tolerance or HOME_TOLERANCE)})


def signing_requirement(evidence_link) -> dict:
    """What the signed run authorisation says about MAVLink signing (P4).

    `evidence_link` is verification.policy.evidence_link, i.e. the object C4 took from an authorisation
    whose signature and binding it verified, or None. Anything other than an explicit, signed
    "not_required" means required.
    """
    value = (evidence_link or {}).get("mavlink_signing") if isinstance(evidence_link, dict) else None
    if value == "not_required":
        return {"required": False, "source": "run_authorisation"}
    if value == "required":
        return {"required": True, "source": "run_authorisation"}
    return {"required": True, "source": "default_required"}


def window_check(policy: dict, start_utc_ms: int, end_utc_ms: int) -> dict:
    """Is the whole interval [start, end] inside the permitted local window on its start date?"""
    rule = policy["rules"]["operating_time"]
    tz = ZoneInfo(rule["tz"])
    start = dt.datetime.fromtimestamp(start_utc_ms / 1000, tz)
    end = dt.datetime.fromtimestamp(end_utc_ms / 1000, tz)
    h1, m1 = map(int, rule["start_local"].split(":"))
    h2, m2 = map(int, rule["end_local"].split(":"))
    w_start = start.replace(hour=h1, minute=m1, second=0, microsecond=0)
    w_end = start.replace(hour=h2, minute=m2, second=0, microsecond=0)
    inside = (start >= w_start) and (end < w_end)
    before_ms = max(0, int((w_start - start).total_seconds() * 1000))
    after_ms = max(0, int((end - w_end).total_seconds() * 1000) + 1) if end >= w_end else 0
    return {"inside": inside, "outside_by_ms": max(before_ms, after_ms),
            "start_local": start.isoformat(timespec="seconds"), "end_local": end.isoformat(timespec="seconds"),
            "window_local": f"{rule['start_local']}-{rule['end_local']} {rule['tz']}"}


def haversine_mm(lat1_e7: int, lon1_e7: int, lat2_e7: int, lon2_e7: int) -> int:
    """Great-circle distance in millimetres (mean Earth radius 6,371,008.8 m)."""
    import math
    lat1, lon1, lat2, lon2 = (math.radians(v / 1e7) for v in (lat1_e7, lon1_e7, lat2_e7, lon2_e7))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return int(round(6_371_008.8 * 2 * math.asin(min(1.0, math.sqrt(a))) * 1000))
