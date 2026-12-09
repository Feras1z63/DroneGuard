"""Real Ed25519 and SHA-256 on synthetic, receipt-free evidence (no server needed)."""
import json
from pathlib import Path

import pytest

from droneguard.core import keys as K, policy as P
from droneguard.core.canonical import digest, file_sha256
from droneguard.integrity.rev7_local import verify_local, LOCAL_OK

NOW = 1796850000000
SID = "s" * 32


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))


class LocalRig:
    def __init__(self, d, *, clock=None):
        self.d = d
        self.policy = P.default_policy()
        self.custodian, self.collector, self.server = [K.SigningKey.generate() for _ in range(3)]
        self.trust = K.TrustStore()
        self.trust.pin("custodian", self.custodian)
        self.trust.pin("server", self.server)
        self.auth = P.run_authorisation(self.custodian, flight_id=d.name, policy=self.policy,
                                        collector_key_id=self.collector.key_id,
                                        clock_mode="real", declared_offset_s=0, now_ms=NOW,
                                        mavlink_signing_required=True)
        if clock is not None:
            self.auth = self.custodian.sign(dict(self.auth["payload"], clock=clock))
        self.meta("mission_rules.signed.json", self.custodian.sign(self.policy))
        self.meta("run_authorisation.json", self.auth)
        self.meta("collector_enrolment.json", K.enrolment(self.custodian, self.collector, NOW))
        req = self.collector.sign({"type": "session_open", "flight_id": d.name, "session_id": SID,
                                   "policy_hash": digest(self.policy), "interval_s": 60, "created_utc_ms": NOW})
        self.meta("session_request.json", req)
        grant = self.server.sign({"type": "session_grant", "session_id": SID, "flight_id": d.name,
                                  "request_digest": digest(req["payload"]), "nonce": "synthetic"})
        self.meta("session_grant.json", grant)
        self.prev = digest(grant["payload"])
        self.n = 0

    def meta(self, name, obj):
        write(self.d / "metadata" / name, obj)

    def entry(self, name="telemetry/seg_000001.jsonl", source="telemetry", content=b"{}\n"):
        path = self.d / "raw" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        sha, size = file_sha256(path)
        return dict(segment_id=name, source_id=source, status="ok", sha256=sha, size=size)

    def checkpoint(self, entries, *, final=True, **changes):
        self.n += 1
        cp = dict(type="checkpoint", seq=self.n, flight_id=self.d.name, session_id=SID,
                  mission_id=self.policy["mission_id"], policy_hash=digest(self.policy),
                  signing_key_id=self.collector.key_id, prev_checkpoint_digest=self.prev,
                  segments=entries, final=final)
        cp.update(changes)
        self.prev = digest(cp)
        p = self.d / "checkpoints" / f"cp_{self.n:06d}.json"
        write(p, self.collector.sign(cp))
        return p

    def verify(self, **kw):
        return verify_local(self.d, self.trust, NOW, **kw)


@pytest.fixture
def rig(tmp_path):
    return LocalRig(tmp_path / "F-TEST-LOCAL")


def test_receipts_do_not_enter_the_local_verifier(rig):
    rig.checkpoint([rig.entry()])
    a = rig.verify()
    write(rig.d / "receipts/rc_000001.json", {"corrupt": True})
    write(rig.d / "receipts/session_end.json", {"corrupt": True})
    assert rig.verify() == a
    assert a["segments"][0]["local_result"] == LOCAL_OK
    assert a["session"]["local_final"] and not a["session"]["complete"]
    assert "anchoring" not in a["segments"][0] and "result" not in a["segments"][0]


@pytest.mark.parametrize("case,expected", [("tamper", "HASH_MISMATCH"), ("delete", "MISSING_EVIDENCE"),
                                            ("size", "HASH_MISMATCH"), ("pre_submission", "FAILED_BEFORE_SUBMISSION")])
def test_bad_segment_is_not_locally_verified(rig, case, expected):
    e = rig.entry()
    path = rig.d / "raw" / e["segment_id"]
    if case == "tamper": path.write_bytes(b"modified")
    if case == "delete": path.unlink()
    if case == "size": e["size"] += 1
    if case == "pre_submission": e["status"] = "failed_before_submission"
    rig.checkpoint([e])
    assert rig.verify()["segments"][0]["local_result"] == expected


@pytest.mark.parametrize("change", [dict(session_id="foreign"), dict(prev_checkpoint_digest="x"),
                                     dict(policy_hash="x"), dict(flight_id="foreign"), dict(seq=9)])
def test_re_signed_but_wrong_checkpoint_binding_is_rejected(rig, change):
    rig.checkpoint([rig.entry()], **change)
    out = rig.verify()
    assert not out["segments"] and not out["session"]["local_final"]


def test_invalid_checkpoint_signature(rig):
    path = rig.checkpoint([rig.entry()])
    env = json.loads(path.read_text()); env["payload"]["final"] = False
    write(path, env)
    assert not rig.verify()["segments"]


def test_missing_grant_does_not_create_local_trust(rig):
    rig.checkpoint([rig.entry()])
    (rig.d / "metadata/session_grant.json").unlink()
    v = rig.verify()
    assert v["policy"]["bound_to_run"] and not v["segments"]
    assert not v["session"]["local_final"]


def test_wrong_grant_request_binding(rig):
    p = rig.d / "metadata/session_grant.json"
    g = json.loads(p.read_text())["payload"]; g["request_digest"] = "other"
    write(p, rig.server.sign(g))
    rig.checkpoint([rig.entry()])
    assert not rig.verify()["segments"]


def test_duplicate_segment_rejected(rig):
    e = rig.entry()
    rig.checkpoint([e, e])
    assert {s["local_result"] for s in rig.verify()["segments"]} == {"DUPLICATE_SEGMENT"}


def test_missing_tail_and_gap(rig):
    rig.checkpoint([rig.entry()], final=False)
    assert not rig.verify()["session"]["local_final"]
    second = rig.checkpoint([rig.entry("telemetry/seg_000002.jsonl")], final=False)
    rig.checkpoint([rig.entry("telemetry/seg_000003.jsonl")])
    second.unlink()
    v = rig.verify()
    assert len(v["segments"]) == 1 and not v["session"]["local_final"]


def test_wrong_policy_signature(rig):
    p = rig.d / "metadata/mission_rules.signed.json"
    write(p, K.SigningKey.generate().sign(rig.policy))
    assert not rig.verify()["policy"]["bound_to_run"]


def test_wrong_enrolled_collector(rig):
    rig.meta("collector_enrolment.json", K.enrolment(rig.custodian, K.SigningKey.generate(), NOW))
    rig.checkpoint([rig.entry()])
    assert not rig.verify()["segments"]


def test_source_path_mismatch(rig):
    rig.checkpoint([rig.entry(source="clock")])
    assert rig.verify()["segments"][0]["local_result"] == "ERROR"


def test_derived_folder_requires_explicit_signed_parent(rig):
    rig.checkpoint([rig.entry()])
    parent = rig.d.name
    renamed = rig.d.with_name("derived")
    rig.d.rename(renamed)
    assert not verify_local(renamed, rig.trust, NOW)["policy"]["bound_to_run"]
    assert verify_local(renamed, rig.trust, NOW, flight_id=parent)["segments"][0]["local_result"] == LOCAL_OK


def test_local_metadata_symlink_is_not_trusted(rig):
    p = rig.d / "metadata/session_grant.json"
    target = rig.d / "other_grant.json"
    p.rename(target); p.symlink_to(target)
    rig.checkpoint([rig.entry()])
    assert not rig.verify()["segments"]


def test_unsafe_raw_path_cannot_be_locally_verified(rig):
    e = rig.entry()
    p = rig.d / "raw" / e["segment_id"]
    target = rig.d / "outside.jsonl"
    p.rename(target); p.symlink_to(target)
    rig.checkpoint([e])
    assert rig.verify()["segments"][0]["local_result"] == "ERROR"
