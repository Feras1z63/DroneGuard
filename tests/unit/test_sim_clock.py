import pytest

from droneguard.sim.clock_reference import expected_vehicle_time


START = 1796486400000


def sample():
    return {
        "source": "gazebo_clock",
        "topic": "/world/iris_runway/clock",
        "sim_ns": 60_000_000_000,
        "real_ns": 68_000_000_000,
        "system_ns": 1796486468000000000,
        "rx_utc_ns": 1796486468000000000,
        "rx_mono_ns": 100_000_000_000,
        "seq": 300
    }


def test_valid_reference():
    result = expected_vehicle_time(sample(), START, 100100)
    assert result["status"] == "available"
    assert result["expected_utc_ms"] == START + 60000


def test_simulation_lag():
    result = expected_vehicle_time(sample(), START, 100100)
    assert result["simulation_lag_ms"] == 8000


def test_missing_reference():
    assert expected_vehicle_time(
        None, START, 100100
    )["status"] == "unknown"


def test_stale_reference():
    assert expected_vehicle_time(
        sample(), START, 102000
    )["status"] == "unknown"


def test_future_reference():
    assert expected_vehicle_time(
        sample(), START, 99000
    )["status"] == "unknown"


def test_wrong_source():
    s = sample()
    s["source"] = "unknown"
    assert expected_vehicle_time(
        s, START, 100100
    )["status"] == "unknown"


def test_wrong_topic():
    s = sample()
    s["topic"] = "/other/clock"
    assert expected_vehicle_time(
        s, START, 100100
    )["status"] == "unknown"


@pytest.mark.parametrize("value", [-1, None, "invalid", True])
def test_invalid_simulation_time(value):
    s = sample()
    s["sim_ns"] = value
    assert expected_vehicle_time(
        s, START, 100100
    )["status"] == "unknown"


def test_invalid_authorised_start():
    assert expected_vehicle_time(
        sample(), 0, 100100
    )["status"] == "unknown"


from droneguard.sim.clock_reference import ClockContinuity


def test_clock_continuity_normal():
    c = ClockContinuity()
    s = sample()

    assert c.update(s)[0]

    s["seq"] += 1
    s["sim_ns"] += 200_000_000
    s["real_ns"] += 200_000_000
    s["rx_mono_ns"] += 200_000_000
    s["system_ns"] += 200_000_000
    s["rx_utc_ns"] += 200_000_000

    assert c.update(s)[0]
    assert c.accepted == 2


def test_clock_duplicate():
    c = ClockContinuity()
    assert c.update(sample())[0]
    assert not c.update(sample())[0]


@pytest.mark.parametrize("field", [
    "sim_ns",
    "real_ns",
    "system_ns",
    "rx_mono_ns"
])
def test_clock_backwards(field):
    c = ClockContinuity()
    s = sample()

    assert c.update(s)[0]

    s["seq"] += 1
    s["rx_mono_ns"] += 200_000_000

    s[field] = 1

    assert not c.update(s)[0]


def test_clock_failure_latched():
    c = ClockContinuity()

    assert c.update(sample())[0]
    assert not c.update(sample())[0]

    s = sample()
    s["seq"] += 1
    s["rx_mono_ns"] += 200_000_000

    assert not c.update(s)[0]
    assert c.failed


def test_new_session_continuity():
    first = ClockContinuity()
    second = ClockContinuity()

    assert first.update(sample())[0]
    assert second.update(sample())[0]


from droneguard.live.monitor import ClockMonitor


def make_monitor(reference):
    events = []

    monitor = ClockMonitor(
        0,
        5000,
        lambda name, data: events.append((name, data)),
        clock={
            "mode": "simulation",
            "reference": "gazebo",
            "simulation_start_utc_ms": START
        },
        reference_provider=lambda: reference
    )

    return monitor, events


def feed_clock(monitor, vehicle_ms):
    for i in range(3):
        monitor.update(
            {"vehicle_utc_ms": vehicle_ms},
            {
                "rx_utc_ms": START + 68000 + i * 100,
                "rx_mono_ms": 100100 + i * 100,
                "i": i
            }
        )


def test_sim_lag_no_false_alarm():
    m, events = make_monitor(sample())

    feed_clock(m, START + 60000)

    assert m.active is None
    assert m.simulation_lag_ms == 8000
    assert not events


def test_vehicle_clock_mismatch_detected():
    m, events = make_monitor(sample())

    feed_clock(m, START + 80000)

    assert m.active is not None
    assert m.active["alert"] == "TIMESTAMP_INCONSISTENCY"
    assert m.active["difference_ms"] == 20000


def test_missing_reference_live_alert():
    m, events = make_monitor(None)

    feed_clock(m, START + 60000)

    assert m.reference_status == "unknown"
    assert m.active is None

    assert any(
        data["alert"] == "CLOCK_REFERENCE_UNAVAILABLE"
        for _, data in events
    )


def test_stale_reference_live_alert():
    s = sample()
    s["rx_mono_ns"] -= 5000000000

    m, events = make_monitor(s)

    feed_clock(m, START + 60000)

    assert m.reference_status == "unknown"
    assert m.reference_unknown


def test_legacy_clock_monitor_unchanged():
    events = []

    m = ClockMonitor(
        0, 5000,
        lambda name, data: events.append((name, data))
    )

    feed_clock(m, START + 60000)

    assert m.active is not None
    assert m.active["alert"] == "TIMESTAMP_INCONSISTENCY"


import json

from droneguard.trust.clock import assess_clock


def test_postflight_missing_clock(tmp_path):
    result = assess_clock(
        tmp_path,
        {
            "reference": "gazebo",
            "simulation_start_utc_ms": START
        },
        [],
        5000
    )

    assert result["state"] == "Unknown"


@pytest.mark.parametrize("status,expected", [
    ("HASH_MISMATCH", "Failed"),
    ("MISSING_EVIDENCE", "Failed"),
    ("INVALID_SIGNATURE", "Failed"),
    ("REPLAY_DETECTED", "Failed")
])
def test_postflight_invalid_clock(tmp_path, status, expected):
    result = assess_clock(
        tmp_path,
        {
            "reference": "gazebo",
            "simulation_start_utc_ms": START
        },
        [{
            "source": "clock",
            "segment_id": "clock/seg_000001.jsonl",
            "result": status,
            "anchoring": "on_time"
        }],
        5000
    )

    assert result["state"] == expected


def test_postflight_late_clock(tmp_path):
    result = assess_clock(
        tmp_path,
        {
            "reference": "gazebo",
            "simulation_start_utc_ms": START
        },
        [{
            "source": "clock",
            "segment_id": "clock/seg_000001.jsonl",
            "result": "VERIFIED",
            "anchoring": "late"
        }],
        5000
    )

    assert result["state"] == "Unknown"


from droneguard.trust.clock import assess_armed_coverage


def test_armed_clock_full_coverage():
    r = assess_armed_coverage(
        [900, 1900, 2900, 3900, 4900, 5900],
        1000, 5000
    )
    assert r["state"] == "Satisfied"


def test_armed_clock_missing_start():
    r = assess_armed_coverage(
        [2000, 3000, 4000, 5000],
        1000, 5000
    )
    assert r["state"] == "Unknown"


def test_armed_clock_missing_end():
    r = assess_armed_coverage(
        [0, 1000, 2000, 3000],
        1000, 5000
    )
    assert r["state"] == "Unknown"


def test_armed_clock_gap():
    r = assess_armed_coverage(
        [0, 1000, 9000, 10000],
        1000, 9000
    )
    assert r["state"] == "Unknown"


def test_armed_clock_invalid_interval():
    r = assess_armed_coverage(
        [0, 1000, 2000],
        2000, 1000
    )
    assert r["state"] == "Unknown"


def test_armed_clock_no_samples():
    r = assess_armed_coverage([], 1000, 5000)
    assert r["state"] == "Unknown"


def build_clock_evidence(tmp_path, offset_ms=0, wrong_session=False):
    clock_dir = tmp_path / "raw" / "clock"
    tel_dir = tmp_path / "raw" / "telemetry"

    clock_dir.mkdir(parents=True)
    tel_dir.mkdir(parents=True)

    refs = []
    telemetry = []

    for i in range(10):
        s = sample()

        for field in (
            "sim_ns", "real_ns", "rx_mono_ns",
            "rx_utc_ns", "system_ns"
        ):
            s[field] += i * 1000000000

        s["seq"] += i
        s["flight_id"] = tmp_path.name
        s["session_id"] = "old-session" if wrong_session else "session-1"

        refs.append(s)

        telemetry.append({
            "msg": "SYSTEM_TIME",
            "sig": "valid",
            "rx_mono_ms": s["rx_mono_ns"] // 1000000 + 100,
            "rx_utc_ms": s["rx_utc_ns"] // 1000000 + 100,
            "d": {
                "time_unix_usec": (
                    START + s["sim_ns"] // 1000000 + offset_ms
                ) * 1000
            }
        })

    entries = []

    for source, rows in (
        ("clock", refs),
        ("telemetry", telemetry)
    ):
        sid = f"{source}/seg_000001.jsonl"

        (tmp_path / "raw" / sid).write_text(
            "".join(json.dumps(r) + "\n" for r in rows)
        )

        entries.append({
            "source": source,
            "segment_id": sid,
            "result": "VERIFIED",
            "anchoring": "on_time"
        })

    return assess_clock(
        tmp_path,
        {
            "reference": "gazebo",
            "simulation_start_utc_ms": START
        },
        entries,
        5000,
        expected_session_id="session-1"
    )


def test_complete_clock_evidence(tmp_path):
    r = build_clock_evidence(tmp_path)
    assert r["state"] == "Satisfied"
    assert r["matched_samples"] == 10


def test_clock_evidence_time_tamper(tmp_path):
    r = build_clock_evidence(tmp_path, offset_ms=20000)
    assert r["state"] == "Failed"


def test_clock_evidence_wrong_session(tmp_path):
    r = build_clock_evidence(tmp_path, wrong_session=True)
    assert r["state"] == "Failed"
    assert "session mismatch" in r["reason"]


def test_clock_evidence_coverage_integration(tmp_path):
    r = build_clock_evidence(tmp_path)

    coverage = assess_armed_coverage(
        r["matched_times"],
        101000,
        108000
    )

    assert coverage["state"] == "Satisfied"
