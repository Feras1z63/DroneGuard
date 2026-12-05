"""MAVLink signature classification, live alert lifecycle and rule/coverage helpers."""
import time

from pymavlink.dialects.v20 import ardupilotmega as mavlink

from droneguard.collection.mavframe import EPOCH_2015, FrameReader
from droneguard.core import policy as P
from droneguard.decisions.engine import _breach, coverage, pair_consistency
from droneguard.live.monitor import RuleMonitor

KEY = bytes(range(32))


def frame(signed=True, ts=None, seq=0):
    mav = mavlink.MAVLink(None, srcSystem=1, srcComponent=1)
    mav.seq = seq
    if signed:
        mav.signing.secret_key, mav.signing.sign_outgoing, mav.signing.link_id = KEY, True, 1
        mav.signing.timestamp = ts or int((time.time() - EPOCH_2015) * 100_000)
    msg = mavlink.MAVLink_global_position_int_message(1000, -353632610, 1491652300, 600000, 30000, 0, 0, 0, 0)
    return bytes(msg.pack(mav))


def statuses(reader, data):
    return [s for _, s, _ in reader.feed(data)]


def test_signed_frames_valid_then_replay_bad_signature_and_unsigned():
    reader = FrameReader(KEY)
    f1 = frame()
    assert statuses(reader, f1) == ["valid"]
    assert statuses(reader, f1) == ["stale_timestamp"]                 # exact replay of an authentic frame
    old = frame(ts=int((time.time() - EPOCH_2015 - 600) * 100_000))
    assert statuses(reader, old) == ["stale_timestamp"]                # ten minutes old
    tampered = bytearray(frame())
    tampered[-1] ^= 0xFF
    assert statuses(reader, bytes(tampered)) == ["bad_signature"]
    assert statuses(reader, frame(signed=False)) == ["unsigned"]
    assert statuses(FrameReader(bytes(32)), frame()) == ["bad_signature"]   # receiver holds another secret
    assert statuses(FrameReader(None), frame()) == ["no_key"]
    msgs = list(FrameReader(KEY).feed(b"\x00\x01" + frame() + frame()[:7]))   # junk before, partial frame after
    assert len(msgs) == 1 and msgs[0][2].relative_alt == 30000


def test_alert_opens_once_tracks_peak_and_resolves():
    events = []
    mon = RuleMonitor(P.default_policy(), "F-T", {"mode": "simulation"}, lambda k, d: events.append(d))
    live = {"rel_alt_mm": 0, "dist_home_mm": 0, "armed": True, "vehicle_utc_ms": None}
    t = 1_000
    for alt in [100_000, 121_000, 125_000, 150_000, 140_000, 121_000, 118_500, 118_000, 100_000, 130_000, 131_000]:
        t += 100
        mon.update(dict(live, rel_alt_mm=alt), {"rx_utc_ms": t, "i": t, "sig": "valid"})
    opened = [e for e in events if e["status"] == "active"]
    assert len(opened) == 2 and len(mon.alerts) == 2                    # second breach = second alert
    first = mon.alerts[0]
    assert first["status"] == "resolved" and first["peak"] == 150_000 and first["exceeded_by"] == 30_000
    assert first["detection_latency_ms"] == 100 and first["provisional"] is True
    assert first["evidence_trust"].startswith("authenticated")


def test_geofence_and_time_alerts_are_reported_together():
    events = []
    pol = P.default_policy()
    mon = RuleMonitor(pol, "F-T", {"mode": "simulation"}, lambda k, d: events.append(d))
    import datetime as dt
    from zoneinfo import ZoneInfo
    late = int(dt.datetime(2026, 12, 5, 21, 30, tzinfo=ZoneInfo("Asia/Riyadh")).timestamp() * 1000)
    for i in range(3):
        mon.update({"rel_alt_mm": 130_000, "dist_home_mm": 160_000, "armed": True, "vehicle_utc_ms": late + i * 100},
                   {"rx_utc_ms": 5000 + i * 100, "i": i, "sig": "unsigned"})
    assert sorted(a["rule_id"] for a in mon.alerts) == ["R1", "R2", "R3"]
    assert mon.alerts[0]["evidence_trust"].startswith("unauthenticated")


def test_breach_needs_consecutive_samples_beyond_margin_and_coverage_finds_gaps():
    s = lambda t, alt: {"t": t, "alt": alt, "dist": 0, "lat": 0, "lon": 0}
    samples = [s(0, 100_000), s(100, 121_500), s(200, 100_000), s(300, 121_200), s(400, 121_300), s(500, 119_000)]
    assert _breach(samples[:3], "alt", 120_000, 1_000, 2) is None        # single sample beyond margin
    b = _breach(samples, "alt", 120_000, 1_000, 2)
    assert b["samples"] == 2 and b["peak"] == 121_300
    assert _breach([s(0, 120_500), s(100, 120_900)], "alt", 120_000, 1_000, 2) is None   # inside the margin band
    th = P.default_policy()["thresholds"]
    dense = [s(t, 10) for t in range(0, 60_001, 100)]
    assert coverage(dense, {"t": 0}, {"t": 60_000}, th)["state"] == "Satisfied"
    holed = [x for x in dense if not 20_000 < x["t"] < 50_000]
    c = coverage(holed, {"t": 0}, {"t": 60_000}, th)
    assert c["state"] == "Failed" and c["gap_count"] == 1 and c["coverage_permille"] < 520
    assert coverage(dense, {"t": 0}, None, th)["state"] == "Unknown"


def test_cross_source_conflict_is_material_only_beyond_tolerance():
    th = P.default_policy()["thresholds"]
    mk = lambda off: {"samples": [{"t": t, "alt": 30_000 + off, "lat": 1, "lon": 1} for t in range(0, 30_000, 100)],
                      "arm": {"t": 0}, "disarm": {"t": 30_000}}
    assert pair_consistency(mk(0), mk(500), th)["altitude"] == "Satisfied"
    assert pair_consistency(mk(0), mk(40_000), th)["altitude"] == "Failed"


def test_plausibility_rejects_a_whole_step_and_recovers_from_a_bad_first_sample():
    from droneguard.trust.sources import _finish, _source
    th = P.default_policy()["thresholds"]
    mk = lambda t, alt, lat=-353632610: {"t": t, "alt": alt, "lat": lat, "lon": 1491652300}
    # 0.5 s step of +100 m inside a steady track: all five stepped samples are implausible, nothing else is
    src = _source("telemetry")
    src["samples"] = [mk(i * 100, 30_000 + (100_000 if 50 <= i < 55 else 0)) for i in range(100)]
    _finish(src, th)
    assert [i for i, s in enumerate(src["samples"]) if not s["plausible"]] == [50, 51, 52, 53, 54]
    # a position of 0,0 before the first fix must not poison everything after it
    src = _source("telemetry")
    src["samples"] = [mk(0, 0, lat=0)] + [mk(100 + i * 100, 30_000) for i in range(100)]
    src["samples"][0]["lon"] = 0
    _finish(src, th)
    bad = [i for i, s in enumerate(src["samples"]) if not s["plausible"]]
    assert bad == list(range(1, 31))                       # only the first 3 s after the jump, then re-anchored
    # a step that persists is accepted after the re-anchor time (C6 then compares it with the other source)
    src = _source("telemetry")
    src["samples"] = [mk(i * 100, 30_000 + (100_000 if i >= 50 else 0)) for i in range(200)]
    _finish(src, th)
    assert sum(not s["plausible"] for s in src["samples"]) == 30
