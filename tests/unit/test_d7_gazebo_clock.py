"""Regression tests for finding D7 (A5-02-FZ, 7 December): Gazebo simulation clock and R3.

Before the fix the Gazebo branch of the decision engine computed the armed-interval coverage and then
set the telemetry collection time to Unknown ("... verification pending") in every case, so R3 could
never be decided for a Gazebo simulation-clock flight. These tests call decide() itself on synthetic
evidence in pytest's temporary directory and check both directions: complete evidence gives a
decision (Compliant or Violation), and every existing clock requirement still blocks it.
"""
import datetime as dt
import json
from zoneinfo import ZoneInfo

import pytest

from droneguard.core import policy as P
from droneguard.decisions.engine import decide

RIYADH = ZoneInfo("Asia/Riyadh")


def local_ms(hour, minute):
    return int(dt.datetime(2026, 12, 5, hour, minute, tzinfo=RIYADH).timestamp() * 1000)


def gazebo_flight(root, *, start_local=(19, 0), seconds=30, arm_at=8, disarm_at=22, time_gap=(), clock_stop=None,
                  vehicle_error_ms=0, telemetry_anchoring="on_time", clock_anchoring="on_time", complete=True):
    """Evidence folder of a Gazebo simulation-clock flight plus the C4 document C7 receives.

    One clock reference and one SYSTEM_TIME per second. `time_gap` removes SYSTEM_TIME samples for the
    given seconds; `clock_stop` ends the clock evidence early.
    """
    d = root / "F-TEST-GZ01"
    start = local_ms(*start_local)
    clock, telemetry = [], []
    mono0, utc0 = 100_000, 1_796_486_468_000
    for i in range(seconds):
        if clock_stop is None or i < clock_stop:
            clock.append({"source": "gazebo_clock", "topic": "/world/iris_runway/clock", "seq": 300 + i,
                          "sim_ns": (60 + i) * 10**9, "real_ns": (68 + i) * 10**9,
                          "system_ns": (utc0 + i * 1000) * 10**6, "rx_utc_ns": (utc0 + i * 1000) * 10**6,
                          "rx_mono_ns": (mono0 + i * 1000) * 10**6, "flight_id": d.name, "session_id": "session-1"})
        rx_mono, rx_utc = mono0 + i * 1000 + 100, utc0 + i * 1000 + 100
        vehicle_ms, boot_ms = start + (60 + i) * 1000 + vehicle_error_ms, (60 + i) * 1000
        base = {"sig": "valid", "rx_utc_ms": rx_utc, "rx_mono_ms": rx_mono}
        if i not in time_gap:
            telemetry.append({**base, "msg": "SYSTEM_TIME", "d": {"time_unix_usec": vehicle_ms * 1000,
                                                                 "time_boot_ms": boot_ms}})
        telemetry.append({**base, "msg": "GLOBAL_POSITION_INT",
                          "d": {"time_boot_ms": boot_ms, "relative_alt": 20_000 if arm_at <= i < disarm_at else 0,
                                "alt": 604_000, "lat": -353632610, "lon": 1491652300}})
        telemetry.append({**base, "msg": "HEARTBEAT", "d": {"type": 2, "base_mode": 128 if arm_at <= i < disarm_at else 0}})
    segments = []
    for source, rows, anchoring in (("clock", clock, clock_anchoring), ("telemetry", telemetry, telemetry_anchoring)):
        sid = f"{source}/seg_000001.jsonl"
        (d / "raw" / source).mkdir(parents=True)
        (d / "raw" / sid).write_text("".join(json.dumps(r) + "\n" for r in rows))
        segments.append({"segment_id": sid, "source": source, "result": "VERIFIED", "anchoring": anchoring})
    verification = {"policy": {"bound_to_run": True,
                               "clock": {"mode": "simulation", "declared_offset_s": 0, "reference": "gazebo",
                                         "simulation_start_utc_ms": start}},
                    "session": {"complete": complete, "session_id": "session-1"}, "segments": segments, "findings": []}
    return d, verification


def r3(tmp_path, **kw):
    d, verification = gazebo_flight(tmp_path, **kw)
    doc = decide(d, P.default_policy(), verification, "B3")
    return doc["trust_state"]["telemetry"], doc["rules"]["operating_time"], doc


def test_gazebo_clock_with_full_coverage_lets_r3_be_decided(tmp_path):
    t, rule, doc = r3(tmp_path)
    assert doc["trust_state"]["clock"]["state"] == "Satisfied"
    assert t["clock_coverage"]["state"] == "Satisfied" and t["clock_coverage"]["max_gap_ms"] <= 3000
    assert t["collection_time"]["state"] == "Satisfied" and t["collection_time"]["coverage"] == t["clock_coverage"]
    assert "pending" not in t["collection_time"]["reason"]
    assert rule["outcome"] == "Compliant" and rule["sources_used"] == ["telemetry"]


def test_gazebo_clock_path_can_also_confirm_a_violation(tmp_path):
    """The fix does not force Compliant: the same evidence at 21:30 is outside the 18:00-21:00 window."""
    t, rule, _ = r3(tmp_path, start_local=(21, 30))
    assert t["collection_time"]["state"] == "Satisfied"
    assert rule["outcome"] == "Violation" and rule["reason_code"] == "RULE_BREACH_CONFIRMED"


def test_the_3000_ms_coverage_gap_is_still_enforced(tmp_path):
    t, rule, _ = r3(tmp_path, time_gap=range(12, 16))                 # 5 s without matched timing while armed
    assert t["clock_coverage"]["state"] == "Unknown" and t["clock_coverage"]["max_gap_ms"] == 5000
    assert t["collection_time"]["state"] == "Unknown" and "coverage gap" in t["collection_time"]["reason"]
    assert rule["outcome"] == "Inconclusive" and rule["reason_code"] == "INSUFFICIENT_EVIDENCE"


def test_a_gap_at_the_limit_is_accepted_and_one_sample_more_is_not(tmp_path):
    t, _, _ = r3(tmp_path / "a", time_gap=range(12, 14))              # 3000 ms: allowed (limit is inclusive)
    assert t["clock_coverage"]["max_gap_ms"] == 3000 and t["collection_time"]["state"] == "Satisfied"
    t, _, _ = r3(tmp_path / "b", time_gap=range(12, 15))              # 4000 ms: not allowed
    assert t["clock_coverage"]["max_gap_ms"] == 4000 and t["collection_time"]["state"] == "Unknown"


def test_clock_evidence_must_bound_the_armed_interval(tmp_path):
    t, rule, _ = r3(tmp_path, clock_stop=15)                          # clock evidence ends before disarm
    assert t["collection_time"]["state"] == "Unknown" and rule["outcome"] == "Inconclusive"


@pytest.mark.parametrize("kw,state", [
    ({"vehicle_error_ms": 20_000}, "Failed"),                         # vehicle clock differs from the Gazebo clock
    ({"clock_anchoring": "late"}, "Unknown"),                         # clock segment not anchored on time
    ({"telemetry_anchoring": "late"}, "Unknown"),                     # arm / disarm segment not anchored on time
    ({"complete": False}, "Unknown"),                                 # session chain incomplete (see P1)
])
def test_every_earlier_clock_requirement_still_blocks_r3(tmp_path, kw, state):
    t, rule, _ = r3(tmp_path, **kw)
    assert t["collection_time"]["state"] == state
    assert rule["outcome"] == "Inconclusive" and rule["sources_used"] == []


# AH 14cc259: operating-time verification precedence.
# Adapted to the integrated V5 B3 decision engine.

@pytest.mark.parametrize("kw, expected", [
    ({"vehicle_error_ms": 20000}, "Inconclusive"),
    ({"clock_stop": 0}, "Inconclusive"),
    ({}, "Violation"),
])
def test_ah_operating_time_verification_precedence(tmp_path, kw, expected):
    t, rule, _ = r3(tmp_path, start_local=(21, 30), **kw)
    assert rule["outcome"] == expected
    if expected == "Violation":
        assert t["collection_time"]["state"] == "Satisfied"
    else:
        assert rule["sources_used"] == []
