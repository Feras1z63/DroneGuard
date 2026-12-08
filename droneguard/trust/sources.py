"""Evidence parsers for the post-flight engines (C5, C6, C7 and the baselines).

Units after parsing: time in milliseconds, altitude and distance in millimetres, coordinates
in 1e-7 degrees. Relative altitude is always "above Home"; MSL altitude is kept separately
and never compared with it directly.

Reference-truth isolation: the onboard log also contains simulator truth (SIM, SIM2 ...).
Only the message types in BIN_ALLOW are ever decoded here, and the telemetry recorder never
stores SIM_STATE / SIMSTATE. Simulator truth is read only by droneguard.evaluation.
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

from ..core.policy import HOME_KEYS, haversine_mm

BIN_ALLOW = ["POS", "GPS", "BARO", "EV", "ORGN", "XKF4"]
GPS_EPOCH_UNIX_MS = 315_964_800_000      # 1980-01-06T00:00:00Z
GPS_UTC_LEAP_MS = 18_000                 # GPS time is ahead of UTC by 18 s (since 2017)
WEEK_MS = 604_800_000
EKF_VERT, EKF_HORIZ = 0x20, 0x10


def gps_to_utc_ms(week: int, ms_of_week: int) -> int:
    """GPS week + millisecond-of-week to UTC milliseconds."""
    return GPS_EPOCH_UNIX_MS + week * WEEK_MS + ms_of_week - GPS_UTC_LEAP_MS


def _source(name: str) -> dict:
    return {"name": name, "present": False, "samples": [], "home": None, "home_alt_msl_mm": None, "arm": None,
            "disarm": None, "clock_offsets": [], "clock_offset_ms": None, "counts": {}, "notes": [], "aux": {}}


def _finish(src: dict, thresholds: dict) -> dict:
    """Derive distance from Home, the clock mapping and per-sample plausibility (C5 physical checks)."""
    if src["clock_offsets"]:
        src["clock_offset_ms"] = int(statistics.median(src["clock_offsets"]))
        src["clock_offset_spread_ms"] = max(src["clock_offsets"]) - min(src["clock_offsets"])
    off, home, anchor, implausible = src["clock_offset_ms"], src["home"], None, 0
    max_h, max_v = thresholds["c5_max_horizontal_speed_mmps"], thresholds["c5_max_vertical_speed_mmps"]
    reanchor_ms = thresholds.get("c5_reanchor_ms", 3000)

    def reachable(a, b) -> bool:
        dt = (b["t"] - a["t"]) / 1000
        return dt > 0 and haversine_mm(a["lat"], a["lon"], b["lat"], b["lon"]) / dt <= max_h \
            and abs(b["alt"] - a["alt"]) / dt <= max_v

    # Reachability from the last plausible sample (the anchor), not from the previous raw sample: a value that
    # jumps away stays implausible while the vehicle could not physically have got there, so a step lasting
    # several samples is rejected as a whole and not only at its two edges. If the new track then stays
    # self-consistent for `c5_reanchor_ms`, it is accepted as the new anchor (the anchor itself may have been
    # the bad sample, e.g. a position reported before the first GPS fix); a sustained disagreement with another
    # source is the business of the C6 consistency check, not of this one.
    run_first = run_prev = None
    for s in src["samples"]:
        s["utc"] = s["t"] + off if off is not None else None
        s["dist"] = haversine_mm(home[0], home[1], s["lat"], s["lon"]) if home else None
        s["plausible"] = True
        if anchor is not None and s["t"] > anchor["t"] and not reachable(anchor, s):
            if run_prev is None or not reachable(run_prev, s):
                run_first = s                                   # a new run of unreachable samples starts here
            run_prev = s
            if s["t"] - run_first["t"] < reanchor_ms:
                s["plausible"] = False
                implausible += 1
                continue
        anchor, run_first, run_prev = s, None, None
    src["counts"]["implausible"] = implausible
    for key in ("arm", "disarm"):
        if src[key] and off is not None and src[key].get("t") is not None:
            src[key]["utc"] = src[key]["t"] + off
    return src


def load_telemetry(flight_dir, thresholds: dict, verified: set[str] | None = None,
                   require_valid_signature: bool = False) -> dict:
    """Live telemetry segments. `verified` limits parsing to segments C4 verified (integrity gate)."""
    src = _source("telemetry")
    files = sorted((Path(flight_dir) / "raw" / "telemetry").glob("seg_*.jsonl"))
    fix = ekf = None
    fix_rx = ekf_rx = -10**12
    last_t, armed, counts = None, None, {"records": 0, "excluded_segment": 0, "excluded_signature": 0, "unparsable": 0}
    max_age = thresholds["c5_max_status_age_ms"]
    for path in files:
        seg_id = f"telemetry/{path.name}"
        if verified is not None and seg_id not in verified:
            counts["excluded_segment"] += 1
            continue
        src["present"] = True
        try:
            lines = path.read_bytes().splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                r = json.loads(line)
            except ValueError:
                counts["unparsable"] += 1
                continue
            counts["records"] += 1
            if require_valid_signature and r.get("sig") != "valid":
                counts["excluded_signature"] += 1
                continue
            d, name, rx = r.get("d"), r.get("msg"), r["rx_utc_ms"]
            if not d:
                continue
            if name == "GLOBAL_POSITION_INT":
                last_t = d["time_boot_ms"]
                fresh_fix = fix is not None and rx - fix_rx <= max_age
                fresh_ekf = ekf is not None and rx - ekf_rx <= max_age
                src["samples"].append({"t": last_t, "rx": rx, "alt": d["relative_alt"], "msl": d["alt"],
                                       "lat": d["lat"], "lon": d["lon"], "seg": seg_id,
                                       "q_alt": bool(fresh_ekf and ekf & EKF_VERT),
                                       "q_pos": bool(fresh_ekf and ekf & EKF_HORIZ and fresh_fix
                                                     and fix >= thresholds["c5_min_gps_fix_type"])})
            elif name == "GPS_RAW_INT":
                fix, fix_rx = d["fix_type"], rx
            elif name == "EKF_STATUS_REPORT":
                ekf, ekf_rx = d["flags"], rx
            elif name == "SYSTEM_TIME" and d["time_unix_usec"] > 0:
                src["clock_offsets"].append(d["time_unix_usec"] // 1000 - d["time_boot_ms"])
                src["aux"].setdefault("rx_minus_vehicle_ms", []).append(rx - d["time_unix_usec"] // 1000)
            elif name == "HOME_POSITION":
                src["home"], src["home_alt_msl_mm"] = (d["latitude"], d["longitude"]), d["altitude"]
            elif name == "HEARTBEAT" and d["type"] != 6:
                now_armed = bool(d["base_mode"] & 128)
                if armed is not None and now_armed != armed and last_t is not None:
                    key = "arm" if now_armed else "disarm"
                    if key == "arm" and src["arm"] is None or key == "disarm":
                        src[key] = {"t": last_t, "rx": rx, "rx_mono_ms": r.get("rx_mono_ms"),
                                "seg": seg_id, "how": "HEARTBEAT armed flag"}
                    if key == "arm" and src["home"] is None and src["samples"]:
                        src["home"] = (src["samples"][-1]["lat"], src["samples"][-1]["lon"])
                        src["notes"].append("Home taken from the position at arming (no HOME_POSITION message)")
                armed = now_armed
    src["counts"].update(counts)
    return _finish(src, thresholds)


def load_bin(path, thresholds: dict) -> dict:
    """Onboard DataFlash log (single file). Decodes only BIN_ALLOW message types."""
    from pymavlink import DFReader
    src = _source("onboard_bin")
    path = Path(path) if path else None
    if path is None or not path.is_file():
        return src
    try:
        log = DFReader.DFReader_binary(str(path))
    except Exception as error:
        src["notes"].append(f"unparsable onboard log: {error}")
        return src
    src["present"] = True
    ekf, first_t, baro, gps_alt, origin_alt = None, None, [], [], []
    while True:
        try:
            m = log.recv_match(type=BIN_ALLOW)
        except Exception as error:
            src["notes"].append(f"log parsing stopped early: {error}")
            break
        if m is None:
            break
        kind, t = m.get_type(), int(m.TimeUS // 1000)
        first_t = t if first_t is None else first_t
        if kind == "POS":
            src["samples"].append({"t": t, "alt": int(round(m.RelHomeAlt * 1000)), "msl": int(round(m.Alt * 1000)),
                                   "lat": int(round(m.Lat * 1e7)), "lon": int(round(m.Lng * 1e7)), "seg": "onboard",
                                   "q_alt": ekf is None or bool(ekf & EKF_VERT),
                                   "q_pos": ekf is None or bool(ekf & EKF_HORIZ)})
            origin_alt.append((t, int(round(m.RelOriginAlt * 1000))))
        elif kind == "GPS":
            if m.Status >= 3 and m.GWk:
                src["clock_offsets"].append(gps_to_utc_ms(int(m.GWk), int(m.GMS)) - t)
                gps_alt.append((t, int(round(m.Alt * 1000))))
        elif kind == "BARO":
            if getattr(m, "I", 0) == 0:
                baro.append((t, int(round(m.Alt * 1000))))
        elif kind == "XKF4":
            if getattr(m, "C", 0) == 0:
                ekf = int(m.SS)
        elif kind == "ORGN":
            if m.Type == 1:
                src["home"], src["home_alt_msl_mm"] = (int(round(m.Lat * 1e7)), int(round(m.Lng * 1e7))), int(round(m.Alt * 1000))
        elif kind == "EV":
            if int(m.Id) == 10 and src["arm"] is None:
                src["arm"] = {"t": t, "how": "EV ARMED"}
            elif int(m.Id) == 11:
                src["disarm"] = {"t": t, "how": "EV DISARMED"}
    if src["arm"] is None and first_t is not None:
        src["arm"] = {"t": first_t, "how": "log start (LOG_DISARMED=0: logging begins at arming)"}
        src["notes"].append("arm time inferred from the first log record")
    src["aux"].update(baro=baro, gps_alt=gps_alt, origin_alt=origin_alt)
    return _finish(src, thresholds)


# ---------------------------------------------------------------- P5: authorised Home
def valid_home(home) -> dict | None:
    """The authorised Home as C4 exposed it (signed, bound to the run), or None if absent or malformed."""
    if isinstance(home, dict) and all(type(home.get(k)) is int for k in HOME_KEYS):
        return home
    return None


def apply_authorised_home(src: dict, home: dict) -> None:
    """Measure every sample's distance from the authorised Home instead of the Home this source reports."""
    for s in src["samples"]:
        s["dist"] = haversine_mm(home["lat_e7"], home["lon_e7"], s["lat"], s["lon"])
    src["distance_reference"] = "run_authorisation"


def judge_home(horizontal_error_mm, vertical_error_mm, horizontal_tolerance_mm: int, vertical_tolerance_mm: int):
    """(horizontal_ok, vertical_ok): True within tolerance (inclusive), False beyond, None if not measurable."""
    h = None if horizontal_error_mm is None else horizontal_error_mm <= horizontal_tolerance_mm
    v = None if vertical_error_mm is None else abs(vertical_error_mm) <= vertical_tolerance_mm
    return h, v


def home_reference(src: dict, home: dict | None) -> dict:
    """Trust dimension: does the Home this source reports agree with the authorised Home?

    Satisfied  both axes within tolerance
    Failed     an axis beyond its tolerance
    Unknown    no authorised Home (run authorised before P5), or the source reports no Home / no Home altitude
    `horizontal_ok` gates the geofence rule, `vertical_ok` the altitude rule (relative altitude is measured
    from the source's own Home altitude). Unknown counts as not satisfied.
    """
    if home is None:
        return {"state": "Unknown", "reason": "the run authorisation names no Home (issued before P5)",
                "horizontal_ok": None, "vertical_ok": None}
    seen, seen_alt = src.get("home"), src.get("home_alt_msl_mm")
    h_err = haversine_mm(home["lat_e7"], home["lon_e7"], seen[0], seen[1]) if seen else None
    v_err = seen_alt - home["alt_msl_mm"] if seen_alt is not None else None
    h_ok, v_ok = judge_home(h_err, v_err, home["horizontal_tolerance_mm"], home["vertical_tolerance_mm"])
    out = {"horizontal_error_mm": h_err, "vertical_error_mm": v_err,
           "horizontal_tolerance_mm": home["horizontal_tolerance_mm"],
           "vertical_tolerance_mm": home["vertical_tolerance_mm"], "horizontal_ok": h_ok, "vertical_ok": v_ok}
    if h_ok is False or v_ok is False:
        parts = ([f"{h_err / 1000:.2f} m horizontally (tolerance {home['horizontal_tolerance_mm'] / 1000:.2f} m)"]
                 if h_ok is False else []) + \
                ([f"{v_err / 1000:+.2f} m vertically (tolerance {home['vertical_tolerance_mm'] / 1000:.2f} m)"]
                 if v_ok is False else [])
        return dict(out, state="Failed", reason="reported Home differs from the authorised Home by " + " and ".join(parts))
    if h_ok is None or v_ok is None:
        missing = "no Home recorded in this source" if h_ok is None else "no Home altitude recorded in this source"
        return dict(out, state="Unknown", reason=missing + ": it cannot be compared with the authorised Home")
    return dict(out, state="Satisfied", reason="reported Home agrees with the authorised Home within tolerance")


def armed_samples(src: dict) -> list[dict]:
    """Samples inside the armed period [arm, disarm] of this source."""
    if not src["arm"] or not src["disarm"]:
        return []
    a, b = src["arm"]["t"], src["disarm"]["t"]
    return [s for s in src["samples"] if a <= s["t"] <= b]


def breach_samples(src: dict) -> list[dict]:
    """Samples usable to establish a breach: the armed period when both events exist, otherwise everything
    after arming (a truncated recording can still show a breach, but can never show compliance)."""
    if src["arm"] and src["disarm"]:
        return armed_samples(src)
    if src["arm"]:
        return [s for s in src["samples"] if s["t"] >= src["arm"]["t"]]
    return list(src["samples"])
