"""Synthetic flight evidence for decision-level unit tests (no simulator, temporary folders only).

`flight()` writes one telemetry segment in the recorder's JSONL format and returns the folder and
the C4 document that the decision engine receives. The telemetry is parsed by the real loader
(droneguard.trust.sources.load_telemetry). The onboard log cannot be synthesised as a .BIN file,
so `second_source()` builds a second source through the same loader from its own telemetry-shaped
file, to be supplied in place of the parsed onboard log (monkeypatch of sources.load_bin).

All values are test fixtures. Nothing here is flight evidence.
"""
import datetime as dt
import json
import math
from pathlib import Path
from zoneinfo import ZoneInfo

from droneguard.core import policy as P
from droneguard.trust import sources as S

RIYADH = ZoneInfo("Asia/Riyadh")
HOME = {"lat_e7": -353632610, "lon_e7": 1491652300, "alt_msl_mm": 584000}      # the configured SITL Home
EKF_GOOD = S.EKF_VERT | S.EKF_HORIZ
M_PER_DEG = 111_194.9


def local_ms(hour, minute, day=5):
    return int(dt.datetime(2026, 12, day, hour, minute, tzinfo=RIYADH).timestamp() * 1000)


def shifted(home, north_mm=0, east_mm=0, up_mm=0):
    """A Home displaced by the given distances (for reported-Home experiments)."""
    lat = home["lat_e7"] + int(round(north_mm / 1000 / M_PER_DEG * 1e7))
    lon = home["lon_e7"] + int(round(east_mm / 1000 / (M_PER_DEG * math.cos(math.radians(home["lat_e7"] / 1e7))) * 1e7))
    return {"lat_e7": lat, "lon_e7": lon, "alt_msl_mm": home["alt_msl_mm"] + up_mm}


def records(*, start_ms, seconds=70, arm_at=5, disarm_at=65, alt_mm=30_000, east_mm=20_000, reported_home=HOME,
            home_message=True, signed=lambda n: True, drop=(), vehicle_clock_error_ms=0, altitude_bias_mm=0):
    """Telemetry records, four position fixes per second.

    `alt_mm` and `east_mm` are targets (numbers or functions of the second); the vehicle moves towards
    them at 8 m/s vertically and 20 m/s horizontally, inside the plausibility limits of the policy.
    `reported_home` is what the HOME_POSITION message claims; the relative altitude the vehicle reports
    follows that Home's altitude, as it does on a real controller. `signed(n)` says whether the frames of
    the n-th position fix carry a valid MAVLink signature; `drop` removes position fixes for whole seconds.
    """
    rows, mono0, n = [], 500_000, 0
    target = lambda v, i: v(i) if callable(v) else v                     # noqa: E731
    height = east = 0.0
    for i in range(seconds):
        for q in range(4):
            boot = 60_000 + i * 1000 + q * 250
            rx = start_ms + i * 1000 + q * 250
            base = {"rx_utc_ms": rx, "rx_mono_ms": mono0 + i * 1000 + q * 250,
                    "sig": "valid" if signed(n) else "unsigned"}
            armed = arm_at <= i < disarm_at
            if armed:
                height += max(-2000.0, min(2000.0, target(alt_mm, i) - height))       # 8 m/s in 250 ms steps
                east += max(-5000.0, min(5000.0, target(east_mm, i) - east))          # 20 m/s
            if q == 0:
                rows.append({**base, "msg": "SYSTEM_TIME",
                             "d": {"time_unix_usec": (rx + vehicle_clock_error_ms) * 1000, "time_boot_ms": boot}})
                rows.append({**base, "msg": "GPS_RAW_INT", "d": {"fix_type": 3, "satellites_visible": 10}})
                rows.append({**base, "msg": "EKF_STATUS_REPORT", "d": {"flags": EKF_GOOD}})
                if home_message:
                    rows.append({**base, "msg": "HOME_POSITION",
                                 "d": {"latitude": reported_home["lat_e7"], "longitude": reported_home["lon_e7"],
                                       "altitude": reported_home["alt_msl_mm"]}})
                rows.append({**base, "msg": "HEARTBEAT", "d": {"type": 2, "base_mode": 128 if armed else 0}})
            n += 1
            if i in drop:
                continue
            position = shifted(HOME, east_mm=east)
            msl = HOME["alt_msl_mm"] + int(height)
            rows.append({**base, "msg": "GLOBAL_POSITION_INT",
                         "d": {"time_boot_ms": boot, "relative_alt": msl - reported_home["alt_msl_mm"] + altitude_bias_mm,
                               "alt": msl, "lat": position["lat_e7"], "lon": position["lon_e7"]}})
    return rows


def write_segment(flight_dir, rows, source="telemetry"):
    path = Path(flight_dir) / "raw" / source / "seg_000001.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return f"{source}/seg_000001.jsonl"


ONBOARD = "onboard/flight.BIN"


def verification(segment_ids, *, home=HOME, tolerance=True, evidence_link="required", complete=True, clock=None,
                 anchoring="on_time", results=None, onboard=False):
    """The C4 document as C7 receives it. `home=None` and `evidence_link=None` model authorisations
    issued before P5 / P4. `onboard=True` lists an anchored onboard log (see second_source)."""
    policy = {"bound_to_run": True, "clock": clock or {"mode": "real", "declared_offset_s": 0}}
    if evidence_link is not None:
        policy["evidence_link"] = {"mavlink_signing": evidence_link}
    if home is not None:
        policy["home"] = dict(home, **(P.HOME_TOLERANCE if tolerance and hasattr(P, "HOME_TOLERANCE") else {}))
    segments = [{"segment_id": sid, "source": sid.split("/")[0], "anchoring": anchoring,
                 "result": (results or {}).get(sid, "VERIFIED")} for sid in segment_ids]
    if onboard:
        segments.append({"segment_id": ONBOARD, "source": "onboard_bin", "anchoring": anchoring,
                         "result": (results or {}).get(ONBOARD, "VERIFIED")})
    return {"policy": policy, "session": {"complete": complete, "session_id": "session-1"},
            "segments": segments, "findings": []}


def flight(root, name="F-TEST-SYN1", *, start_local=(19, 0), **kw):
    """(flight folder, list of segment ids) with one telemetry segment."""
    d = Path(root) / name
    sid = write_segment(d, records(start_ms=local_ms(*start_local), **kw))
    return d, [sid]


def second_source(root, thresholds, name="F-TEST-SYN1-ONBOARD", *, start_local=(19, 0), **kw):
    """A parsed source to stand in for the onboard log (same loader, own records)."""
    d = Path(root) / name
    write_segment(d, records(start_ms=local_ms(*start_local), **kw))
    src = S.load_telemetry(d, thresholds)
    for key in ("arm", "disarm"):
        if src[key]:
            src[key]["how"] = "synthetic stand-in for the onboard log"
    return src
