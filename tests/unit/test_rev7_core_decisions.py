"""Receipt-off evaluation candidate with real V5 parser, clock and decision engine."""
import json
import pytest

from droneguard.core import policy as P
from droneguard.decisions.engine import decide
from droneguard.integrity.rev7_local import PROFILE, LOCAL_OK
from synthetic import flight, HOME
from test_rev7_local_integrity import LocalRig, NOW, SID
from test_d7_gazebo_clock import gazebo_flight


def test_core_local_integrity_differs_from_operational(tmp_path):
    from test_integrity import Rig
    rig = Rig(tmp_path)
    rig.anchored(1)
    try:
        from droneguard.integrity.rev7_local import verify_local
        local = verify_local(rig.dir, rig.m.verifier_trust, rig.clock())
        operational = rig.verify(export=None)
        assert local["segments"][0]["local_result"] == LOCAL_OK
        assert operational["segments"][0]["result"] == "MISSING_RECEIPT"
        assert local["session"]["local_final"] and not local["session"]["complete"]
    finally:
        rig.cp.close("test")


def local_flight(tmp_path, **kw):
    d, ids = flight(tmp_path, **kw)
    rig = LocalRig(d)
    rig.auth = rig.custodian.sign(dict(rig.auth["payload"], home=dict(HOME, **P.HOME_TOLERANCE)))
    rig.meta("run_authorisation.json", rig.auth)
    raw = d / "raw" / ids[0]
    rig.checkpoint([rig.entry(ids[0], content=raw.read_bytes())])
    return rig


def run(rig, variant):
    return decide(rig.d, rig.policy, rig.verify(), variant, evaluation_profile=PROFILE)


def test_b1_and_b3_can_use_local_integrity_without_receipts(tmp_path):
    rig = local_flight(tmp_path)
    for variant in ("B0", "B1", "B2", "B3"):
        doc = run(rig, variant)
        assert doc["remote_receipt_eligibility"] is False
        assert doc["rules"]["altitude"]["outcome"] == "Compliant"
        assert doc["rules"]["altitude"]["sources_used"] == ["telemetry"]
    assert run(rig, "B3")["rules"]["operating_time"]["outcome"] == "Inconclusive"


def test_tampered_telemetry_is_only_excluded_by_integrity_variants(tmp_path):
    rig = local_flight(tmp_path)
    path = rig.d / "raw/telemetry/seg_000001.jsonl"
    path.write_bytes(path.read_bytes() + b"\n")
    for v in ("B0", "B2"):
        assert run(rig, v)["rules"]["altitude"]["outcome"] == "Compliant"
    for v in ("B1", "B3"):
        assert run(rig, v)["rules"]["altitude"]["outcome"] == "Inconclusive"
        assert not run(rig, v)["rules"]["altitude"]["sources_used"]


def test_unsigned_frames_are_not_eligible_in_core_b1_b3(tmp_path):
    rig = local_flight(tmp_path, signed=lambda n: False)
    for v in ("B1", "B3"):
        assert run(rig, v)["rules"]["altitude"]["outcome"] == "Inconclusive"
        assert run(rig, v)["trust_state"]["telemetry"]["counts"]["excluded_signature"] > 0


@pytest.mark.parametrize("start,err,clock_stop,outcome", [((19,0),0,None,"Compliant"), ((21,30),0,None,"Violation"),
                                                            ((21,30),20000,None,"Inconclusive"), ((21,30),0,0,"Inconclusive")])
def test_gazebo_local_reference_not_receipt_timing(tmp_path, start, err, clock_stop, outcome):
    d, synthetic_ver = gazebo_flight(tmp_path, start_local=start, vehicle_error_ms=err, clock_stop=clock_stop)
    rig = LocalRig(d, clock=synthetic_ver["policy"]["clock"])
    entries = []
    for seg in synthetic_ver["segments"]:
        sid = seg["segment_id"]
        raw = d / "raw" / sid
        data = raw.read_bytes()
        if seg["source"] == "clock":
            data = "".join(json.dumps(dict(json.loads(line), session_id=SID)) + "\n"
                           for line in data.decode().splitlines()).encode()
        entries.append(rig.entry(sid, seg["source"], content=data))
    rig.checkpoint(entries)
    doc = run(rig, "B3")
    assert doc["rules"]["operating_time"]["outcome"] == outcome


def test_profile_mismatch_is_not_silent(tmp_path):
    rig = local_flight(tmp_path)
    with pytest.raises(ValueError, match="profile mismatch"):
        decide(rig.d, rig.policy, rig.verify(), "B3")


def test_real_clock_outside_window_does_not_bypass_b3_time_gate(tmp_path):
    rig = local_flight(tmp_path, start_local=(21, 30))
    assert run(rig, "B1")["rules"]["operating_time"]["outcome"] == "Violation"
    doc = run(rig, "B3")
    assert doc["trust_state"]["telemetry"]["collection_time"]["state"] == "Unknown"
    assert doc["rules"]["operating_time"]["outcome"] == "Inconclusive"


def test_missing_local_tail_cannot_establish_b3_compliance(tmp_path):
    rig = local_flight(tmp_path)
    p = rig.d / "checkpoints/cp_000001.json"
    cp = json.loads(p.read_text())["payload"]
    cp["final"] = False
    p.write_text(json.dumps(rig.collector.sign(cp)))
    assert run(rig, "B3")["rules"]["altitude"]["outcome"] == "Inconclusive"


def test_exact_bin_binding_no_unlisted_bin_in_b1_b3(tmp_path, monkeypatch):
    from droneguard.trust import sources as S
    rig = local_flight(tmp_path)
    path = rig.d / "raw/onboard/extra.BIN"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"not a committed BIN")
    parsed = []
    def load(path, th):
        parsed.append(path)
        return S._source("onboard_bin")
    monkeypatch.setattr(S, "load_bin", load)
    for v in ("B1", "B3"):
        run(rig, v)
        assert parsed[-1] is None
    run(rig, "B0")
    assert parsed[-1] == path


def test_core_report_is_distinct_and_receipt_invariant(tmp_path):
    from tools.rev7_scorer.capture_core_report import analyse_core
    rig = local_flight(tmp_path)
    a = analyse_core(rig.d, rig.trust, now_ms=NOW)
    p = rig.d / "receipts/rc_000001.json"
    p.parent.mkdir(); p.write_text("invalid receipt")
    b = analyse_core(rig.d, rig.trust, now_ms=NOW)
    assert a["schema"] == "droneguard.rev7.core_report/1"
    assert a["decisions"] == b["decisions"] and a["verification"] == b["verification"]
    assert a["verification"]["session"]["complete"] is False
    assert not (rig.d / "reports").exists()
