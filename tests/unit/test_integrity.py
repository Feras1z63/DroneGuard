"""Unit tests for canonical form, keys, continuous commitment, C2 checkpoints, the server and C4.

These run the real code paths (real SHA-256, real Ed25519, real SQLite, real HTTP handlers through
the ASGI test client). Only the network socket is replaced.
"""
import json
import shutil
import time

import pytest
from fastapi.testclient import TestClient

from droneguard.collection.commit import EvidenceMonitor, Journal, Segment, SegmentWriter
from droneguard.config import Config, Materials, provision
from droneguard.core import keys as K
from droneguard.core import policy as P
from droneguard.core.canonical import canon, digest, sha256_hex
from droneguard.core.events import EventBus
from droneguard.integrity.checkpoint import Checkpointer, ServerClient
from droneguard.integrity.verify import verify_flight
from droneguard.server.app import create_app


class Clock:
    def __init__(self):
        self.offset = 0

    def __call__(self):
        return time.time_ns() // 1_000_000 + self.offset


class LocalClient(ServerClient):
    def __init__(self, tc):
        super().__init__("http://test")
        self.tc = tc

    def call(self, method, path, body=None):
        if self.fault == "drop":
            raise ConnectionError("injected")
        r = self.tc.request(method, path, json=body)
        return r.status_code, r.json()


class Rig:
    def __init__(self, tmp, flight="F-TEST-0001", session="s" * 32, interval_s=60):
        self.cfg = Config(home=str(tmp / "data"), server_home=str(tmp / "server"))
        provision(self.cfg)
        self.m = Materials(self.cfg)
        self.clock = Clock()
        self.tc = TestClient(create_app(self.cfg.server_path, clock=self.clock, grace_ms=15_000))
        self.client = LocalClient(self.tc)
        self.bus = EventBus()
        self.events = []
        self.bus.subscribe(self.events.append)
        self.flight, self.session = flight, session
        self.dir = self.cfg.flight_dir(flight)
        (self.dir / "metadata").mkdir(parents=True)
        shutil.copy(self.cfg.home_path / "trust" / "mission_rules.signed.json", self.dir / "metadata")
        shutil.copy(self.cfg.home_path / "trust" / "collector_enrolment.json", self.dir / "metadata")
        self.auth = P.run_authorisation(self.m.custodian, flight_id=flight, policy=self.m.policy,
                                        collector_key_id=self.m.collector.key_id, clock_mode="real",
                                        declared_offset_s=0, now_ms=self.clock())
        self.cp = Checkpointer(flight_id=flight, session_id=session, flight_dir=self.dir, materials=self.m,
                               client=self.client, bus=self.bus, interval_s=interval_s, run_auth=self.auth)
        self.journal = Journal(self.cfg.state_dir(flight) / "commit_journal.jsonl")
        self.n = 0

    def segment(self, records=20):
        self.n += 1
        seg = Segment("telemetry", self.n, self.dir / "raw" / "telemetry" / f"seg_{self.n:06d}.jsonl")
        w = SegmentWriter(seg, self.journal, block_interval_ms=0)
        for i in range(records):
            w.write(json.dumps({"i": i, "seg": self.n, "v": "x" * 40}).encode() + b"\n", i)
        return seg, w

    def anchored(self, count=3):
        self.cp.open_session()
        segs = []
        for _ in range(count):
            seg, w = self.segment()
            w.finalize()
            self.cp.checkpoint([seg], start_utc_ms=1, end_utc_ms=2, final=(len(segs) == count - 1))
            segs.append(seg)
            self.wait()
        return segs

    def wait(self, timeout=5.0):
        end = time.time() + timeout
        while time.time() < end and any(r["transmission"].startswith("pending") for r in self.cp.records.values()):
            time.sleep(0.02)

    def export(self):
        return self.tc.get(f"/sessions/{self.session}/receipts").json()

    def verify(self, trust=None, export="server"):
        return verify_flight(self.dir, trust or self.m.verifier_trust, self.export() if export == "server" else export,
                             self.clock())

    def alerts(self):
        return [e["data"]["alert"] for e in self.events if e["kind"] == "security_alert"]


@pytest.fixture
def rig(tmp_path):
    return Rig(tmp_path)


# ---------------------------------------------------------------- canonical form and keys
def test_canonical_is_deterministic_and_rejects_floats():
    assert canon({"b": 1, "a": [True, None, "ي"]}) == '{"a":[true,null,"ي"],"b":1}'.encode()
    assert digest({"a": 1, "b": 2}) == digest({"b": 2, "a": 1}) == sha256_hex(b'{"a":1,"b":2}')
    with pytest.raises(TypeError):
        canon({"alt": 1.5})


def test_signature_and_trusted_key_selection():
    key, other = K.SigningKey.generate(), K.SigningKey.generate()
    env = key.sign({"x": 1})
    assert K.verify_envelope(env, key.public_b64)
    assert not K.verify_envelope(env, other.public_b64)                       # wrong verification key
    assert not K.verify_envelope({**env, "payload": {"x": 2}}, key.public_b64)  # modified payload
    trust = K.TrustStore()
    assert trust.check(env, "collector") == "UNKNOWN_SIGNER"                  # key supplied only by the evidence
    kid = trust.pin("server", key)
    assert trust.check(env, "server") == "VALID" and trust.check(env, "custodian") == "WRONG_ROLE"
    trust.revoke(kid)
    assert trust.check(env, "server") == "REVOKED_KEY"


def test_operating_window_boundaries():
    pol = P.default_policy()
    import datetime as dt
    from zoneinfo import ZoneInfo
    ms = lambda h, m, s=0: int(dt.datetime(2026, 12, 5, h, m, s, tzinfo=ZoneInfo("Asia/Riyadh")).timestamp() * 1000)
    assert P.window_check(pol, ms(18, 0), ms(20, 59, 59))["inside"]           # 18:00 inclusive
    assert not P.window_check(pol, ms(17, 59, 59), ms(18, 5))["inside"]
    assert not P.window_check(pol, ms(20, 58), ms(21, 0))["inside"]           # 21:00 exclusive
    assert P.haversine_mm(-353632610, 1491652300, -353632610, 1491652300) == 0


# ---------------------------------------------------------------- continuous commitment
def test_modification_of_committed_bytes_is_detected_before_any_checkpoint(rig):
    seg, w = rig.segment()
    found = []
    mon = EvidenceMonitor(1000, lambda s, f: found.append(f))
    mon.watch(seg)
    mon.check_once()
    assert found == [] and seg.last_ok_ms
    data = bytearray(seg.path.read_bytes())
    data[150] ^= 0x01                                                         # flip one bit in a committed block
    seg.path.write_bytes(bytes(data))
    mon.check_once()
    assert found[0]["alert"] == "EVIDENCE_MODIFICATION_DETECTED" and found[0]["phase"] == "before_checkpoint_submission"
    assert found[0]["byte_range"][0] <= 150 < found[0]["byte_range"][1]
    mon.check_once()
    assert len(found) == 1                                                    # reported once, not per cycle


def test_truncation_and_deletion_are_distinguished(rig):
    seg, w = rig.segment()
    found = []
    mon = EvidenceMonitor(1000, lambda s, f: found.append(f["alert"]))
    mon.watch(seg)
    with open(seg.path, "r+b") as handle:
        handle.truncate(100)
    mon.check_once()
    seg.path.unlink()
    mon.check_once()
    assert found == ["RECORDING_TRUNCATED", "EVIDENCE_SEGMENT_MISSING"]


# ---------------------------------------------------------------- checkpoints, receipts, C4
def test_clean_chain_verifies_end_to_end(rig):
    rig.anchored(3)
    assert rig.cp.close("test") is not None
    for seq, rec in rig.cp.records.items():
        assert rec["receipt"]["anchoring_status"] == "on_time" and rec["anchor_link"] == "receipt"
    v = rig.verify()
    assert [s["result"] for s in v["segments"]] == ["VERIFIED"] * 3
    assert all(s["hash_comparison"] == "MATCH" and s["recomputed_sha256"] == s["expected_sha256"] for s in v["segments"])
    assert v["summary"]["evidence_integrity"] == "VERIFIED" and v["session"]["complete"] and v["policy"]["bound_to_run"]


def test_modification_and_deletion_after_anchoring(rig):
    segs = rig.anchored(3)
    rig.cp.close("test")
    segs[0].path.write_bytes(segs[0].path.read_bytes().replace(b'"i": 3', b'"i": 9'))
    segs[1].path.unlink()
    v = rig.verify()
    assert [s["result"] for s in v["segments"]] == ["HASH_MISMATCH", "MISSING_EVIDENCE", "VERIFIED"]
    assert v["segments"][0]["hash_comparison"] == "MISMATCH" and v["segments"][0]["signature"] == "VALID"
    assert v["summary"]["evidence_integrity"] == "FAILED"


def test_segment_altered_before_submission_is_never_presented_as_sound(rig):
    rig.cp.open_session()
    seg, w = rig.segment()
    w.finalize()
    seg.path.write_bytes(seg.path.read_bytes()[:-30] + b"X" * 30)             # change after finalize, before checkpoint
    rec = rig.cp.checkpoint([seg], start_utc_ms=1, end_utc_ms=2, final=True)
    rig.wait()
    rig.cp.close("test")
    assert rec["pre_submission_failed"] == [seg.segment_id] and "HASH_MISMATCH" in rig.alerts()
    assert (rig.dir / "quarantine" / seg.path.name).is_file()
    time.sleep(0.3)
    assert len(rig.export()["incidents"]) == 1
    assert rig.verify()["segments"][0]["result"] == "FAILED_BEFORE_SUBMISSION"


def test_server_rejects_duplicates_conflicts_gaps_replays_and_bad_signatures(rig):
    rig.anchored(2)
    cp1 = json.loads((rig.dir / "checkpoints" / "cp_000001.json").read_text())
    post = lambda env, sid=None: rig.tc.post(f"/sessions/{sid or rig.session}/checkpoints", json=env)
    dup = post(cp1).json()
    assert dup["duplicate"] is True and dup["receipt"]["payload"]["seq"] == 1          # same receipt, no new anchor
    conflicting = rig.m.collector.sign({**cp1["payload"], "created_utc_ms": 5})
    assert post(conflicting).json()["error"] == "CONFLICTING_CHECKPOINT"
    gap = rig.m.collector.sign({**cp1["payload"], "seq": 9})
    assert post(gap).json()["error"] == "SEQUENCE_GAP"
    forged = {"payload": {**cp1["payload"], "seq": 3}, "signature": cp1["signature"]}
    assert post(forged).json()["error"] == "INVALID_SIGNATURE"
    intruder = K.SigningKey.generate()
    assert post(intruder.sign({**cp1["payload"], "seq": 3})).json()["error"] == "INVALID_SIGNATURE"
    # replay: reuse of the session identifier, and a checkpoint of this session sent to another one
    other = Rig(rig.cfg.home_path.parent / "other", flight="F-TEST-0002", session="t" * 32)
    reopen = rig.m.collector.sign({"type": "session_open", "flight_id": rig.flight, "session_id": rig.session,
                                   "policy_hash": rig.cp.policy_hash, "interval_s": 60, "created_utc_ms": 1})
    r = rig.tc.post("/sessions", json={"request": reopen, "enrolment": rig.m.enrolment, "run_authorisation": rig.auth})
    assert r.json()["error"] == "REPLAY_DETECTED"
    codes = [x["code"] for x in rig.export()["rejections"]]
    assert {"CONFLICTING_CHECKPOINT", "SEQUENCE_GAP", "INVALID_SIGNATURE", "REPLAY_DETECTED"} <= set(codes)
    assert other.tc.post("/sessions", json={"request": reopen, "enrolment": rig.m.enrolment,
                                            "run_authorisation": rig.auth}).json()["error"] == "COLLECTOR_NOT_TRUSTED"


def test_outage_queues_checkpoints_and_reconnect_is_labelled(rig):
    rig.cp.open_session()
    seg1, w1 = rig.segment(); w1.finalize()
    rig.cp.checkpoint([seg1], start_utc_ms=1, end_utc_ms=2)
    rig.wait()
    rig.client.fault = "drop"                                                # network interruption
    seg2, w2 = rig.segment(); w2.finalize()
    rig.cp.checkpoint([seg2], start_utc_ms=2, end_utc_ms=3)
    time.sleep(1.3)
    seg3, w3 = rig.segment(); w3.finalize()
    rig.cp.checkpoint([seg3], start_utc_ms=3, end_utc_ms=4, final=True)       # built without a receipt
    assert rig.cp.records[2]["receipt"] is None and "CHECKPOINT_SERVER_DISCONNECTED" in rig.alerts()
    rig.client.fault = None
    rig.wait(10)
    rig.cp.close("test")
    status = {s: r["receipt"]["anchoring_status"] for s, r in rig.cp.records.items()}
    assert status == {1: "on_time", 2: "on_time", 3: "after_reconnect"}
    assert rig.cp.records[3]["anchor_link"] == "none"
    v = rig.verify()
    assert [s["result"] for s in v["segments"]] == ["VERIFIED"] * 3 and v["chain"]["3"]["anchoring"] == "after_reconnect"


def test_late_receipt_is_not_presented_as_on_time(rig):
    rig.cp.open_session()
    seg, w = rig.segment(); w.finalize()
    rig.clock.offset += 200_000                                              # receipt arrives 200 s later
    rig.cp.checkpoint([seg], start_utc_ms=1, end_utc_ms=2, final=True)
    rig.wait()
    assert rig.cp.records[1]["receipt"]["anchoring_status"] == "late"


def test_wrong_verification_key_and_missing_receipts(rig):
    segs = rig.anchored(2)
    rig.cp.close("test")
    stranger = K.TrustStore()
    stranger.pin("custodian", K.SigningKey.generate())
    stranger.pin("server", K.SigningKey.generate())
    v = rig.verify(trust=stranger)
    assert v["policy"]["bound_to_run"] is False and all(s["result"] != "VERIFIED" for s in v["segments"])
    v = rig.verify(export=None)                                              # server export unavailable
    assert all(s["result"] == "MISSING_RECEIPT" for s in v["segments"]) and v["summary"]["evidence_integrity"] != "VERIFIED"
    export = rig.export()
    export["checkpoints"][1]["receipt"]["payload"]["server_received_utc_ms"] += 1   # tampered receipt
    v = rig.verify(export=export)
    assert v["segments"][1]["result"] == "INVALID_RECEIPT" and v["segments"][0]["result"] == "VERIFIED"


def test_collector_rejects_receipt_signed_by_unpinned_server_key(rig):
    fake = K.TrustStore()
    fake.pin("custodian", rig.m.custodian)
    fake.pin("server", K.SigningKey.generate())
    rig.m.verifier_trust = fake
    with pytest.raises(RuntimeError):
        rig.cp.open_session()


def test_monitor_never_reports_a_recording_that_is_only_growing(rig):
    """Regression: the monitor raced the writer once and reported a truncation that had not happened."""
    import threading
    seg = Segment("telemetry", 99, rig.dir / "raw" / "telemetry" / "seg_000099.jsonl")
    w = SegmentWriter(seg, rig.journal, block_interval_ms=0)
    found, stop = [], threading.Event()
    mon = EvidenceMonitor(1000, lambda s, f: found.append(f))
    mon.watch(seg)

    def write():
        i = 0
        while not stop.is_set():
            w.write(b'{"i":%d,"pad":"%s"}\n' % (i, b"x" * 200), i)
            i += 1
    t = threading.Thread(target=write)
    t.start()
    end = time.time() + 2.0
    while time.time() < end:
        mon.check_once()
    stop.set()
    t.join()
    assert found == [] and mon.cycles > 20 and seg.records > 1000


def test_server_outage_is_noticed_between_checkpoints(rig):
    rig.cp.health_interval_s = 0.2
    rig.cp.open_session()
    rig.client.fault = "drop"
    end = time.time() + 3
    while time.time() < end and "CHECKPOINT_SERVER_DISCONNECTED" not in rig.alerts():
        time.sleep(0.05)
    assert "CHECKPOINT_SERVER_DISCONNECTED" in rig.alerts()
    rig.client.fault = None
    time.sleep(0.6)
    assert [e["data"]["status"] for e in rig.events if e["kind"] == "security_alert"][-1] == "resolved"
    rig.cp.close("test")
