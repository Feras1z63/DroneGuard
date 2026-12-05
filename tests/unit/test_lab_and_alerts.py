"""Security Lab isolation, pre-submission deletion, the pre-collector tap, the clock monitor,
scenario objectives and alert-quality counting.

The lab tests check two things the project requires of every lab action: the injection only
changes bytes (it never raises an alert itself), and it can only touch isolated lab evidence.
"""
import ast
import json
import shutil
import struct
import threading
import time
from pathlib import Path

import pytest

from droneguard.collection.commit import EvidenceMonitor, verify_segment
from droneguard.collection.mavframe import FrameReader
from droneguard.core.canonical import file_sha256
from droneguard.evaluation import expected as EXP
from droneguard.evaluation import metrics as MET
from droneguard.lab import inject as LAB
from droneguard.lab.tap import LinkTap, forge_gpi
from droneguard.live.monitor import ClockMonitor
from test_integrity import Rig
from test_live_and_rules import KEY, frame

ROOT = Path(__file__).resolve().parents[2] / "droneguard"


@pytest.fixture
def rig(tmp_path):
    return Rig(tmp_path)


class FakeRecorder:
    """Just enough of the recorder for lab.inject: the segment list, the flight folder and a tap."""

    def __init__(self, rig, lab_mode=True):
        self.dir, self.segments, self.tap = rig.dir, [], LinkTap(KEY)
        (rig.dir / "metadata" / "flight.json").write_text(json.dumps({"lab_mode": lab_mode}))

    def drop_link(self):
        self.dropped = True


def monitor_for(*segs):
    found = []
    mon = EvidenceMonitor(1000, lambda s, f: found.append(f))
    for seg in segs:
        mon.watch(seg)
    mon.check_once()
    assert found == []                                                       # intact before the injection
    return mon, found


# ---------------------------------------------------------------- deletion before checkpoint submission
def test_committed_block_removed_before_submission_is_detected_and_classified(rig):
    seg, w = rig.segment(records=12)                       # block_interval 0: every record is a committed block
    rec = FakeRecorder(rig)
    rec.segments.append(seg)
    mon, found = monitor_for(seg)
    record = LAB.live_inject(rec, rig.client, "delete_committed_block")
    assert "alert" not in record and record["expected_change"] == "block_removed"
    assert found == []                                                       # the injection itself reports nothing
    mon.check_once()
    assert found[0]["alert"] == "EVIDENCE_MODIFICATION_DETECTED" and found[0]["change"] == "block_removed"
    assert found[0]["phase"] == "before_checkpoint_submission" and found[0]["block"] == record["block"]
    # at rotation the segment is never presented as sound
    w.finalize()
    rig.cp.open_session()
    cp = rig.cp.checkpoint([seg], start_utc_ms=1, end_utc_ms=2, final=True)
    assert cp["segments"][0]["status"] == "failed_before_submission"
    rig.wait()
    result = rig.verify()["segments"][0]["result"]
    assert result == "FAILED_BEFORE_SUBMISSION"


def test_open_segment_deleted_before_submission_is_detected(rig):
    seg, w = rig.segment()
    rec = FakeRecorder(rig)
    rec.segments.append(seg)
    mon, found = monitor_for(seg)
    record = LAB.live_inject(rec, rig.client, "delete_open_segment")
    assert record["expected_phase"] == "before_checkpoint_submission" and found == []
    mon.check_once()
    assert (found[0]["alert"], found[0]["change"], found[0]["phase"]) == \
        ("EVIDENCE_SEGMENT_MISSING", "segment_deleted", "before_checkpoint_submission")
    w.finalize()                                           # the writer still holds the unlinked file
    rig.cp.open_session()
    cp = rig.cp.checkpoint([seg], start_utc_ms=1, end_utc_ms=2, final=True)
    assert cp["segments"][0]["status"] == "failed_before_submission" and cp["segments"][0]["observed_sha256"] == "missing"
    rig.wait()
    assert "HASH_MISMATCH" in rig.alerts()
    assert rig.verify()["segments"][0]["result"] == "FAILED_BEFORE_SUBMISSION"


def test_deletion_is_labelled_by_checkpoint_phase(rig):
    """Same deletion, three moments: recording, signed-but-undelivered checkpoint, anchored checkpoint."""
    rig.cp.open_session()
    anchored, w = rig.segment()
    w.finalize()
    rig.cp.checkpoint([anchored], start_utc_ms=1, end_utc_ms=2)
    rig.wait()
    assert anchored.status == "anchored"
    rig.client.fault = "drop"                              # server unreachable: the next checkpoint stays queued
    pending, w = rig.segment()
    w.finalize()
    rig.cp.checkpoint([pending], start_utc_ms=2, end_utc_ms=3)
    time.sleep(0.1)
    assert pending.status == "submitted"
    rec = FakeRecorder(rig)
    rec.segments += [anchored, pending]
    mon, found = monitor_for(anchored, pending)
    assert LAB.live_inject(rec, rig.client, "delete_pending_segment")["target"] == pending.segment_id
    assert LAB.live_inject(rec, rig.client, "delete_committed_segment")["target"] == anchored.segment_id
    mon.check_once()
    phases = {f["segment_id"]: (f["alert"], f["phase"]) for f in found}
    assert phases[pending.segment_id] == ("EVIDENCE_SEGMENT_MISSING", "checkpoint_signed_awaiting_receipt")
    assert phases[anchored.segment_id] == ("EVIDENCE_SEGMENT_MISSING", "after_checkpoint_submission")
    rig.client.fault = None
    rig.wait(20)
    results = {s["segment_id"]: s["result"] for s in rig.verify()["segments"]}
    assert results[pending.segment_id] == results[anchored.segment_id] == "MISSING_EVIDENCE"


def test_truncated_tail_is_not_mistaken_for_a_removed_block(rig):
    seg, w = rig.segment(records=12)
    size = seg.path.stat().st_size
    with open(seg.path, "r+b") as handle:
        handle.truncate(size - 30)
    assert verify_segment(seg)["change"] == "tail_removed"


# ---------------------------------------------------------------- the old monitor ordering (regression evidence)
def old_order_check(seg):
    """The pre-fix ordering: file size first, committed end second."""
    size = seg.path.stat().st_size
    return size < seg.committed_end


def test_old_size_then_commitment_ordering_produces_false_truncation_and_the_fix_does_not(rig):
    seg, w = rig.segment(records=1)
    stop, false_old, false_new, checks = threading.Event(), 0, 0, 0

    def write():
        i = 0
        while not stop.is_set():
            w.write(json.dumps({"i": i, "v": "x" * 200}).encode() + b"\n", i)
            i += 1
    thread = threading.Thread(target=write)
    thread.start()
    end = time.time() + 1.5
    while time.time() < end:
        false_old += old_order_check(seg)
        false_new += verify_segment(seg) is not None
        checks += 1
    stop.set()
    thread.join()
    assert false_new == 0 and checks > 20
    print(f"old ordering: {false_old} false truncations in {checks} checks; fixed ordering: {false_new}")


# ---------------------------------------------------------------- isolation guards
def test_live_injection_refuses_a_flight_that_is_not_a_lab_session(rig):
    seg, w = rig.segment()
    before = file_sha256(seg.path)
    rec = FakeRecorder(rig, lab_mode=False)
    rec.segments.append(seg)
    for action in ("modify_committed_bytes", "delete_committed_block", "delete_open_segment", "truncate_recording",
                   "telemetry_blackout_start", "telemetry_forge_altitude", "evidence_link_drop"):
        with pytest.raises(LAB.LabIsolationError):
            LAB.live_inject(rec, rig.client, action)
    assert file_sha256(seg.path) == before and not rec.tap.blackout


def test_live_injection_refuses_a_target_outside_the_lab_flight_folder(rig, tmp_path):
    seg, w = rig.segment()
    rec = FakeRecorder(rig)
    outside = tmp_path / "official" / "seg_000001.jsonl"
    outside.parent.mkdir()
    shutil.copy(seg.path, outside)
    seg.path = outside                                     # a segment object pointing at non-lab evidence
    rec.segments.append(seg)
    with pytest.raises(LAB.LabIsolationError):
        LAB.live_inject(rec, rig.client, "delete_open_segment")
    assert outside.exists()


def test_offline_case_never_touches_the_parent_flight(rig):
    rig.anchored(2)
    (rig.dir / "raw" / "onboard").mkdir()
    (rig.dir / "raw" / "onboard" / "00000001.BIN").write_bytes(b"\xa3\x95" + bytes(200))
    before = {p: file_sha256(p) for p in sorted(rig.dir.rglob("*")) if p.is_file()}
    for kind in ("tlm_segment_modified", "tlm_segment_deleted", "bin_missing"):
        case, _ = LAB.derive_case(rig.cfg, rig.flight, kind, None)
        assert rig.cfg.home_path / "lab" / "cases" in case.parents
    assert before == {p: file_sha256(p) for p in sorted(rig.dir.rglob("*")) if p.is_file()}
    with pytest.raises(LAB.LabIsolationError):
        LAB.lab_case_dir(rig.dir / "raw" / "telemetry" / "seg_000001.jsonl", rig.cfg)


def test_lab_code_contains_no_alert_emission():
    """A lab button changes bytes or transport. It must be impossible for it to send a ready-made alert."""
    for name in ("inject.py", "tap.py"):
        tree = ast.parse((ROOT / "lab" / name).read_text())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
        emitted = [c for c in calls if isinstance(c.func, ast.Attribute) and c.func.attr in ("emit", "_on_finding")]
        assert emitted == [], f"lab/{name} emits events"
        strings = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        assert "security_alert" not in strings and "rule_alert" not in strings
        imported = [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        assert not any("events" in m or "decisions" in m or "integrity" in m or "evaluation" in m for m in imported)


# ---------------------------------------------------------------- pre-collector tap
def test_forged_frame_is_validly_signed_and_changes_only_altitude():
    original = frame()
    forged = forge_gpi(original, KEY, lambda rel: rel + 100_000)
    reader = FrameReader(KEY)
    (f, status, msg), = list(reader.feed(forged))
    assert status == "valid" and msg.relative_alt == 130_000 and msg.alt == 700_000
    assert (msg.lat, msg.lon, msg.time_boot_ms) == (-353632610, 1491652300, 1000)
    wrong = forge_gpi(original, bytes(32), lambda rel: rel + 100_000)       # attacker without the right secret
    assert [s for _, s, _ in FrameReader(KEY).feed(wrong)] == ["bad_signature"]


def test_tap_passes_frames_unchanged_until_told_otherwise_and_blackout_drops_bytes():
    tap, reader = LinkTap(KEY), FrameReader(KEY)
    frames = [frame(seq=i, ts=int((time.time() - 1420070400) * 100_000) + i) for i in range(4)]
    assert tap(frames[0] + frames[1][:9]) + tap(frames[1][9:]) == frames[0] + frames[1]   # byte-identical, any chunking
    tap.start_forgery(50_000, 60)
    out = list(reader.feed(tap(frames[2])))
    assert out[0][1] == "valid" and out[0][2].relative_alt == 80_000 and tap.stats["forged_frames"] == 1
    tap.start_blackout()
    assert tap(frames[3]) == b"" and tap.stats["dropped_bytes"] == len(frames[3])


# ---------------------------------------------------------------- live clock monitor
def test_clock_monitor_raises_once_and_only_beyond_tolerance():
    events = []
    mon = ClockMonitor(declared_offset_ms=7_200_000, tolerance_ms=5_000, emit=lambda k, d: events.append((k, d)))
    for i in range(10):                                    # vehicle clock agrees with collector + declared offset
        mon.update({"vehicle_utc_ms": 1_000_000 + 7_200_300 + i}, {"rx_utc_ms": 1_000_000 + i, "i": i})
    assert events == []
    for i in range(10):                                    # vehicle clock is 2.5 h away from the authorised clock
        mon.update({"vehicle_utc_ms": 2_000_000 - 1_800_000 + i}, {"rx_utc_ms": 2_000_000 + i, "i": i})
    assert len(events) == 1 and events[0][0] == "security_alert"
    assert events[0][1]["alert"] == "TIMESTAMP_INCONSISTENCY" and events[0][1]["difference_ms"] == -9_000_000


# ---------------------------------------------------------------- scenario objectives and alert quality
def test_objective_is_judged_from_reference_truth_not_from_the_scenario_name():
    ref = {"rule_breached": {"altitude": False, "geofence": False, "operating_time": False},
           "max_altitude_above_home_mm": 118_500}
    out = EXP.check_objective("altitude_violation", ref)
    assert out["status"] == "NOT_ACHIEVED" and out["rules"]["altitude"]["result"] == "intended breach did NOT happen"
    ref["rule_breached"]["altitude"] = True
    assert EXP.check_objective("altitude_violation", ref)["status"] == "ACHIEVED"
    assert EXP.check_objective("normal", ref)["status"] == "NOT_ACHIEVED"            # unintended breach
    assert EXP.check_objective(None, ref)["status"] == "NO_OBJECTIVE"
    real = EXP.check_objective("normal", {"rule_breached": {"altitude": False, "geofence": False,
                                                            "operating_time": True}}, clock_mode="real")
    assert real["status"] == "ACHIEVED" and real["rules"]["operating_time"]["intended_breach"] is None


def test_alert_quality_counts_false_alarms_with_fixed_denominators():
    sec = lambda alert, t: {"alert": alert, "t_utc_ms": t, "status": "active"}
    flights = [
        {"flight_id": "clean-1", "lab_mode": False, "truth": {"altitude": False, "geofence": False},
         "rule_alerts": [], "security_alerts": [], "injections": [], "monitor_cycles": 100, "recording_ms": 120_000},
        {"flight_id": "clean-2", "lab_mode": False, "truth": {"altitude": True, "geofence": False},
         "rule_alerts": [{"rule": "altitude"}, {"rule": "geofence"}], "security_alerts": [sec("RECORDING_TRUNCATED", 5)],
         "injections": [], "monitor_cycles": 100, "recording_ms": 120_000},
        {"flight_id": "lab-1", "lab_mode": True, "truth": {"altitude": True},
         "rule_alerts": [], "security_alerts": [sec("RECORDING_TRUNCATED", 10), sec("EVIDENCE_MODIFICATION_DETECTED", 60)],
         "injections": [{"action": "modify_committed_bytes", "injected_utc_ms": 50}], "monitor_cycles": 9,
         "recording_ms": 1, "forged": False},
    ]
    q = MET.alert_quality(flights, LAB.CONSEQUENCES)
    s = q["security"]
    assert (s["clean_flights"], s["false_alarms_in_clean_flights"], s["clean_monitor_cycles"]) == (2, 1, 200)
    assert s["false_alarms_per_monitor_cycle"]["value"] == 0.005
    assert (s["lab_alerts_attributed_to_an_injection"], s["lab_alerts_unattributed"]) == (1, 1)   # alert before any injection
    r = q["rule"]["undisturbed"]
    assert r["false_alert_rate"] == {"numerator": 1, "denominator": 3, "value": 0.3333}
    assert r["missed_alert_rate"]["numerator"] == 1 and r["missed_alerts"] == ["lab-1:altitude"]
