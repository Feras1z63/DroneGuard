"""P4 - the MAVLink signing requirement comes from the custodian-signed run authorisation.

Before P4 the decision engine read `signing_expected` from metadata/recording_session.json, an
unsigned file: deleting or editing it made unsigned telemetry frames eligible. These tests use
synthetic evidence in pytest's temporary directory and the real loader and engine.
"""
import json

import pytest

from droneguard.core import keys as K
from droneguard.core import policy as P
from droneguard.decisions.engine import decide
from droneguard.integrity.verify import verify_flight
from synthetic import flight, verification
from test_integrity import Rig

POLICY = P.default_policy()


def run(tmp_path, variant="B3", *, evidence_link="required", session_file=None, **kw):
    d, segs = flight(tmp_path, **kw)
    if session_file is not None:
        (d / "metadata").mkdir(exist_ok=True)
        (d / "metadata" / "recording_session.json").write_text(json.dumps(session_file))
    doc = decide(d, POLICY, verification(segs, evidence_link=evidence_link), variant)
    return doc, doc["trust_state"]["telemetry"]


def outcomes(doc):
    return {k: v["outcome"] for k, v in doc["rules"].items()}


ALL_COMPLIANT = {"altitude": "Compliant", "geofence": "Compliant", "operating_time": "Compliant"}


def test_t1_required_and_every_frame_signed(tmp_path):
    doc, t = run(tmp_path)
    assert t["signature_requirement"] == {"required": True, "source": "run_authorisation", "applied": True}
    assert t["counts"]["excluded_signature"] == 0 and outcomes(doc) == ALL_COMPLIANT


@pytest.mark.parametrize("session_file", [None, {"signing_expected": False}, {"signing_expected": True}, "not json"])
def test_t2_t3_the_unsigned_session_file_has_no_influence(tmp_path, session_file):
    """Deleted, edited either way, or unreadable: unsigned frames stay excluded, the decision stays the same."""
    doc, t = run(tmp_path, session_file=session_file, signed=lambda n: False)
    assert t["signature_requirement"]["source"] == "run_authorisation"
    assert t["counts"]["excluded_signature"] == t["counts"]["records"] > 0
    assert set(outcomes(doc).values()) == {"Inconclusive"}          # nothing eligible, nothing decided
    clean, _ = run(tmp_path / "clean", session_file=session_file)
    assert outcomes(clean) == ALL_COMPLIANT


def test_t4_unsigned_frames_are_excluded_and_counted(tmp_path):
    doc, t = run(tmp_path, signed=lambda n: not 100 <= n < 140)     # ten seconds of unsigned frames while armed
    assert t["counts"]["excluded_signature"] > 0
    assert doc["rules"]["altitude"]["outcome"] == "Inconclusive"    # the gap they leave is not covered
    assert doc["rules"]["altitude"]["reason_code"] == "COVERAGE_INSUFFICIENT"


def test_t4b_a_breach_in_signed_frames_is_still_a_violation(tmp_path):
    doc, t = run(tmp_path, alt_mm=lambda i: 150_000 if 10 <= i < 40 else 30_000,
                 signed=lambda n: n < 160)                          # frames after second 40 are unsigned
    assert t["counts"]["excluded_signature"] > 0
    assert doc["rules"]["altitude"]["outcome"] == "Violation"


def test_t5_a_signed_not_required_makes_unsigned_frames_eligible(tmp_path):
    doc, t = run(tmp_path, evidence_link="not_required", signed=lambda n: False)
    assert t["signature_requirement"] == {"required": False, "source": "run_authorisation", "applied": False}
    assert t["counts"]["excluded_signature"] == 0 and outcomes(doc) == ALL_COMPLIANT


def test_t7_authorisation_without_the_field_means_required(tmp_path):
    """Every authorisation issued before P4. The old code would have asked the unsigned file."""
    doc, t = run(tmp_path, evidence_link=None, session_file={"signing_expected": False}, signed=lambda n: False)
    assert t["signature_requirement"] == {"required": True, "source": "default_required", "applied": True}
    assert set(outcomes(doc).values()) == {"Inconclusive"}
    signed_flight, t = run(tmp_path / "signed", evidence_link=None)
    assert outcomes(signed_flight) == ALL_COMPLIANT and t["signature_requirement"]["source"] == "default_required"


@pytest.mark.parametrize("variant,applied", [("B1", True), ("B2", False), ("B3", True)])
def test_requirement_is_enforced_only_where_the_integrity_control_is_on(tmp_path, variant, applied):
    doc, t = run(tmp_path, variant, signed=lambda n: False)
    assert t["signature_requirement"]["required"] is True and t["signature_requirement"]["applied"] is applied
    assert (t["counts"]["excluded_signature"] > 0) is applied


@pytest.mark.parametrize("value", [{"mavlink_signing": "no"}, {"mavlink_signing": None}, {}, "not_required", 0, []])
def test_anything_but_an_explicit_signed_not_required_means_required(value):
    assert P.signing_requirement(value) == {"required": True, "source": "default_required"}


# ---------------------------------------------------------------- the signed document and C4
def issue(rig, **kw):
    return P.run_authorisation(rig.m.custodian, flight_id=rig.flight, policy=rig.m.policy,
                               collector_key_id=rig.m.collector.key_id, clock_mode="real", declared_offset_s=0,
                               now_ms=rig.clock(), **kw)


def test_run_authorisation_carries_the_requirement_and_c4_exposes_it_only_when_valid(tmp_path):
    rig = Rig(tmp_path)
    assert "evidence_link" not in issue(rig)["payload"]                      # callers from before P4 are unaffected
    assert issue(rig, mavlink_signing_required=False)["payload"]["evidence_link"] == {"mavlink_signing": "not_required"}
    auth = issue(rig, mavlink_signing_required=True)
    assert auth["payload"]["evidence_link"] == {"mavlink_signing": "required"}
    rig.anchored(1)
    path = rig.dir / "metadata" / "run_authorisation.json"
    path.write_text(json.dumps(auth))
    v = rig.verify()
    assert v["policy"]["bound_to_run"] is True and v["policy"]["evidence_link"] == {"mavlink_signing": "required"}

    # T6: the field edited in the stored authorisation -> signature invalid -> nothing is taken from it
    edited = json.loads(path.read_text())
    edited["payload"]["evidence_link"] = {"mavlink_signing": "not_required"}
    path.write_text(json.dumps(edited))
    v = rig.verify()
    assert v["policy"]["bound_to_run"] is False and v["policy"]["evidence_link"] is None
    assert "POLICY_NOT_TRUSTED" in {f["code"] for f in v["findings"]}
    doc = decide(rig.dir, rig.m.policy, v, "B3")
    assert {r["reason_code"] for r in doc["rules"].values()} == {"POLICY_NOT_TRUSTED"}

    # the same change re-signed by a key that is not the custodian's
    path.write_text(json.dumps(K.SigningKey.generate().sign(edited["payload"])))
    assert rig.verify()["policy"]["evidence_link"] is None


def test_engine_source_does_not_read_the_session_file_any_more():
    import inspect
    from droneguard.decisions import engine
    assert "read_text" not in inspect.getsource(engine.decide) and "json.loads" not in inspect.getsource(engine.decide)


def test_t8_a_run_that_requires_signing_does_not_start_without_a_secret(tmp_path):
    from droneguard.app.orchestrator import Orchestrator
    rig = Rig(tmp_path)
    orch = Orchestrator(rig.cfg)
    assert rig.cfg.mavlink_signing is True and orch._signing_secret() == orch.m.mavlink_secret
    orch.m.mavlink_secret = None
    with pytest.raises(RuntimeError, match="no signing secret"):
        orch._signing_secret()
    orch.cfg.mavlink_signing = False                     # explicitly configured off: authorisation says not_required
    assert orch._signing_secret() is None
