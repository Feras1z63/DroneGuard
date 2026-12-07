"""A5-02-FZ - negative regression tests for the cryptographic bindings of the checkpoint chain.

A valid signature must never be enough on its own. Each test builds a throw-away session with the
rig of test_integrity.py (real SHA-256, real Ed25519, real SQLite, real HTTP handlers) in pytest's
temporary directory, then either submits a crafted object to the server or hands the verifier (C4)
a changed copy of the server export. Where a forged object has to carry a *valid* signature, it is
signed with the temporary keys of that rig. No flight evidence, runtime key or repository file is
read or written.

  P1  session-end receipt: type, session, flight, last sequence, terminal checkpoint, end_digest
  P2  authorised policy hash at checkpoint submission and at post-flight verification
  P3  anchor link (previous receipt digest + nonce) recomputed at post-flight verification
"""
import copy
import json
import time

import pytest

from droneguard.core import keys as K
from droneguard.core import policy as P
from droneguard.core.canonical import digest
from droneguard.integrity.checkpoint import Checkpointer
from test_integrity import Rig


@pytest.fixture
def rig(tmp_path):
    return Rig(tmp_path)


def closed(rig, count=3):
    segs = rig.anchored(count)
    assert rig.cp.close("test") is not None
    return segs


def server_key(rig):
    """The temporary server key of this rig: lets a test forge objects whose signature is valid."""
    return K.SigningKey.load(rig.cfg.server_path / "keys" / "private.pem")


def codes(v):
    return {f["code"] for f in v["findings"]}


def results(v):
    return [s["result"] for s in v["segments"]]


def post_cp(rig, payload, session=None):
    return rig.tc.post(f"/sessions/{session or rig.session}/checkpoints", json=rig.m.collector.sign(payload))


def next_payload(rig, **changes):
    """A well-formed next checkpoint for the rig's open session (seq, chain and anchor link correct)."""
    export = rig.export()
    last = export["checkpoints"][-1]
    payload = copy.deepcopy(last["checkpoint"]["payload"])
    payload.update(seq=payload["seq"] + 1, prev_checkpoint_digest=digest(last["checkpoint"]["payload"]),
                   anchor_link={"type": "receipt", "digest": digest(last["receipt"]["payload"]),
                                "nonce": last["receipt"]["payload"]["next_nonce"]},
                   created_utc_ms=payload["created_utc_ms"] + 1, final=False)
    payload.update(changes)
    return payload


def reforge_last(rig, export, cp_changes=None, receipt_changes=None):
    """Replace the newest anchored checkpoint and its receipt by validly signed variants.

    Models an object that a faulty or compromised server accepted: both signatures verify and the
    receipt is bound to the changed checkpoint, so only the recomputed bindings can expose it.
    """
    e = copy.deepcopy(export)
    item = e["checkpoints"][-1]
    payload = {**item["checkpoint"]["payload"], **(cp_changes or {})}
    item["checkpoint"] = rig.m.collector.sign(payload)
    receipt = {**item["receipt"]["payload"], "checkpoint_digest": digest(payload), **(receipt_changes or {})}
    item["receipt"] = server_key(rig).sign(receipt)
    (rig.dir / "checkpoints" / f"cp_{payload['seq']:06d}.json").write_text(json.dumps(item["checkpoint"]))
    return e


# ---------------------------------------------------------------- positive controls
def test_closed_session_verifies_and_every_end_binding_is_recomputed(rig):
    closed(rig)
    export = rig.export()
    request = json.loads((rig.dir / "metadata" / "session_end_request.json").read_text())
    assert export["end_request"] == request and export["authorised_policy_hash"] == rig.cp.policy_hash
    end = export["end"]["payload"]
    assert end["type"] == "session_end_receipt" and end["end_digest"] == digest(request["payload"])
    assert end["last_checkpoint_digest"] == digest(export["checkpoints"][-1]["checkpoint"]["payload"])
    v = rig.verify()
    s = v["session"]
    assert v["summary"]["evidence_integrity"] == "VERIFIED" and s["complete"] is True and s["end"] == "VERIFIED"
    assert s["end_checks"] and all(value is True for value in s["end_checks"].values())
    assert {"server_signature", "type", "session_id", "flight_id", "last_seq", "receipt_terminal_digest",
            "end_digest", "request_signature", "request_binding"} <= set(s["end_checks"])
    assert results(v) == ["VERIFIED"] * 3 and not v["findings"]
    assert all(c["policy"] == "VERIFIED" and c["anchor_link"] == "VERIFIED" for c in v["chain"].values())


def test_end_request_kept_with_the_evidence_is_enough_when_the_export_lacks_it(rig):
    closed(rig)
    export = rig.export()
    export["end_request"] = None                  # e.g. an export taken from a server without A5-02-FZ
    v = rig.verify(export=export)
    assert v["session"]["end"] == "VERIFIED" and v["session"]["complete"] is True


# ---------------------------------------------------------------- P1: session-end receipt
def test_no_other_server_signed_object_is_accepted_as_the_session_end(rig):
    closed(rig)
    export = rig.export()
    other = Rig(rig.cfg.home_path.parent / "other", flight="F-TEST-0002", session="t" * 32)
    closed(other, 3)
    substitutes = {"checkpoint receipt": export["checkpoints"][-1]["receipt"],
                   "session grant": export["grant"],
                   "end receipt of another server": other.export()["end"],
                   "unsigned copy": {"payload": export["end"]["payload"], "signature": {}}}
    for name, obj in substitutes.items():
        e = copy.deepcopy(export)
        e["end"] = obj
        v = rig.verify(export=e)
        assert v["session"]["end"] == "INVALID", name
        assert v["session"]["complete"] is False and v["summary"]["evidence_integrity"] != "VERIFIED", name
        assert {"INVALID_SESSION_END", "CHAIN_INCOMPLETE"} <= codes(v), name


@pytest.mark.parametrize("field,value,failed", [
    ("type", "receipt", "type"),
    ("session_id", "x" * 32, "session_id"),
    ("flight_id", "F-TEST-9999", "flight_id"),
    ("last_seq", 2, "last_seq"),
    ("last_checkpoint_digest", "0" * 64, "receipt_terminal_digest"),
    ("end_digest", "0" * 64, "end_digest"),
])
def test_each_end_receipt_binding_is_enforced_even_with_a_valid_server_signature(rig, field, value, failed):
    closed(rig)
    export = rig.export()
    export["end"] = server_key(rig).sign({**export["end"]["payload"], field: value})
    v = rig.verify(export=export)
    assert v["session"]["end_checks"]["server_signature"] is True          # the signature is genuine
    assert v["session"]["end_checks"][failed] is False
    assert v["session"]["end"] == "INVALID" and v["session"]["complete"] is False
    assert v["summary"]["evidence_integrity"] == "INCOMPLETE" and "INVALID_SESSION_END" in codes(v)


def test_end_receipt_of_an_earlier_point_in_the_chain_does_not_close_the_session(rig):
    """Truncation: the genuine end of a 2-checkpoint session presented for a chain that has 3."""
    rig.cp.open_session()
    for i in range(2):
        seg, w = rig.segment(); w.finalize()
        rig.cp.checkpoint([seg], start_utc_ms=i, end_utc_ms=i + 1, final=(i == 1))
        rig.wait()
    cp2 = rig.export()["checkpoints"][-1]["checkpoint"]["payload"]
    request = rig.m.collector.sign({"type": "session_end", "session_id": rig.session, "flight_id": rig.flight,
                                    "last_seq": 2, "last_checkpoint_digest": digest(cp2), "end_reason": "early",
                                    "created_utc_ms": 1})
    early_end = server_key(rig).sign({"type": "session_end_receipt", "session_id": rig.session,
                                      "flight_id": rig.flight, "last_seq": 2,
                                      "last_checkpoint_digest": digest(cp2), "end_digest": digest(request["payload"]),
                                      "server_received_utc_ms": 2, "server_key_id": server_key(rig).key_id})
    seg, w = rig.segment(); w.finalize()
    rig.cp.checkpoint([seg], start_utc_ms=2, end_utc_ms=3, final=True)
    rig.wait()
    export = rig.export()
    export["end"], export["end_request"] = early_end, request
    v = rig.verify(export=export)
    assert v["session"]["end"] == "INVALID" and v["session"]["end_checks"]["last_seq"] is False
    assert v["session"]["complete"] is False


def test_end_digest_must_match_the_collectors_signed_end_request(rig):
    closed(rig)
    export = rig.export()
    genuine = export["end_request"]
    (rig.dir / "metadata" / "session_end_request.json").unlink()
    # (a) another validly signed request for the same session: its digest is not the anchored one
    export["end_request"] = rig.m.collector.sign({**genuine["payload"], "end_reason": "substituted"})
    v = rig.verify(export=export)
    assert v["session"]["end"] == "INVALID" and v["session"]["end_checks"]["end_digest"] is False
    # (b) no request anywhere (a session closed before A5-02-FZ): the binding cannot be recomputed
    export["end_request"] = None
    v = rig.verify(export=export)
    assert v["session"]["end"] == "UNBOUND" and v["session"]["end_checks"]["end_digest"] is None
    assert v["session"]["complete"] is False and v["summary"]["evidence_integrity"] == "INCOMPLETE"
    assert {"SESSION_END_UNBOUND", "CHAIN_INCOMPLETE"} <= codes(v)
    # (c) the genuine request restored: verified again
    export["end_request"] = genuine
    assert rig.verify(export=export)["session"]["end"] == "VERIFIED"


def test_end_request_must_be_signed_by_the_enrolled_collector(rig):
    closed(rig)
    export = rig.export()
    (rig.dir / "metadata" / "session_end_request.json").unlink()
    intruder = K.SigningKey.generate()
    forged_request = intruder.sign(export["end_request"]["payload"])          # same payload, so same end_digest
    export["end_request"] = forged_request
    v = rig.verify(export=export)
    assert v["session"]["end_checks"]["end_digest"] is True
    assert v["session"]["end_checks"]["request_signature"] is False and v["session"]["end"] == "INVALID"


def test_session_without_a_final_checkpoint_is_not_complete_even_with_a_valid_end(rig):
    rig.cp.open_session()
    seg, w = rig.segment(); w.finalize()
    rig.cp.checkpoint([seg], start_utc_ms=1, end_utc_ms=2, final=False)
    rig.wait()
    assert rig.cp.close("aborted") is not None
    v = rig.verify()
    assert v["session"]["end"] == "VERIFIED" and v["session"]["terminal_checkpoint"]["final"] is False
    assert v["session"]["complete"] is False and v["summary"]["evidence_integrity"] == "INCOMPLETE"
    assert "CHAIN_INCOMPLETE" in codes(v)


def test_server_refuses_an_end_that_does_not_match_the_anchored_chain(rig):
    rig.anchored(2)
    last = rig.export()["checkpoints"][-1]["checkpoint"]["payload"]
    good = {"type": "session_end", "session_id": rig.session, "flight_id": rig.flight, "last_seq": 2,
            "last_checkpoint_digest": digest(last), "end_reason": "test", "created_utc_ms": 1}
    end = lambda payload, key=None: rig.tc.post(f"/sessions/{rig.session}/end",      # noqa: E731
                                                json=(key or rig.m.collector).sign(payload))
    assert end({**good, "last_seq": 1}).json()["error"] == "END_MISMATCH"
    assert end({**good, "last_checkpoint_digest": "0" * 64}).json()["error"] == "END_MISMATCH"
    assert end({**good, "type": "checkpoint"}).json()["error"] == "END_MISMATCH"
    assert end({**good, "flight_id": "F-TEST-9999"}).json()["error"] == "END_MISMATCH"
    assert end(good, K.SigningKey.generate()).json()["error"] == "INVALID_SIGNATURE"
    assert rig.export()["end"] is None                                         # nothing above closed the session
    first = end(good).json()
    assert first["payload"]["end_digest"] == digest(good) and first["payload"]["last_checkpoint_digest"] == digest(last)
    assert end({**good, "end_reason": "again"}).json() == first                # closing twice changes nothing
    assert post_cp(rig, next_payload(rig)).json()["error"] == "SESSION_CLOSED"   # nothing is anchored after the end
    assert [r["code"] for r in rig.export()["rejections"]].count("END_MISMATCH") == 4


def test_collector_does_not_accept_an_end_receipt_that_is_not_bound_to_its_request(rig):
    rig.anchored(2)
    genuine_call = rig.client.call

    def swapped(method, path, body=None):
        status, answer = genuine_call(method, path, body)
        if path.endswith("/end"):                       # validly signed by the server, but another object
            return status, rig.export()["checkpoints"][-1]["receipt"]
        return status, answer

    rig.client.call = swapped
    assert rig.cp.close("test") is None
    assert not (rig.dir / "receipts" / "session_end.json").exists()
    assert "INVALID_SERVER_RECEIPT" in rig.alerts()


# ---------------------------------------------------------------- P2: authorised policy
def test_server_rejects_a_checkpoint_that_names_another_policy(rig):
    rig.cp.open_session()
    seg, w = rig.segment(); w.finalize()
    rig.cp.checkpoint([seg], start_utc_ms=1, end_utc_ms=2)
    rig.wait()
    rig.cp.policy_hash = "0" * 64                      # the collector now claims another policy
    seg, w = rig.segment(); w.finalize()
    rig.cp.checkpoint([seg], start_utc_ms=2, end_utc_ms=3, final=True)
    rig.wait()
    export = rig.export()
    assert [c["seq"] for c in export["checkpoints"]] == [1]                  # nothing was anchored for seq 2
    assert [r["code"] for r in export["rejections"]] == ["POLICY_MISMATCH"]
    assert rig.cp.records[2]["receipt"] is None and "rejected by server" in rig.cp.records[2]["transmission"]
    assert "RECEIPT_MISSING" in rig.alerts()
    v = rig.verify()
    assert results(v) == ["VERIFIED", "POLICY_MISMATCH"] and v["chain"]["2"]["policy"] == "POLICY_MISMATCH"
    assert v["summary"]["evidence_integrity"] == "FAILED" and v["session"]["complete"] is False
    assert {"POLICY_MISMATCH", "MISSING_RECEIPT"} <= codes(v)
    assert post_cp(rig, next_payload(rig, policy_hash=None)).json()["error"] == "POLICY_MISMATCH"   # field removed


def test_verifier_does_not_trust_an_anchored_checkpoint_with_another_policy(rig):
    """Independent of the server: the receipt and both signatures are valid, the policy hash is not."""
    rig.anchored(2)
    export = reforge_last(rig, rig.export(), cp_changes={"policy_hash": "0" * 64})
    v = rig.verify(export=export)
    assert v["chain"]["2"]["signature"] == "VALID" and v["chain"]["2"]["receipt"] == "VERIFIED"
    assert v["chain"]["2"]["policy"] == "POLICY_MISMATCH" and v["chain"]["1"]["policy"] == "VERIFIED"
    assert results(v) == ["VERIFIED", "POLICY_MISMATCH"]
    assert v["summary"]["evidence_integrity"] == "FAILED" and "POLICY_MISMATCH" in codes(v)


def test_session_cannot_open_under_another_policy_or_without_custodian_authorisation(rig):
    def open_with(policy_hash, auth):
        request = rig.m.collector.sign({"type": "session_open", "flight_id": rig.flight, "session_id": rig.session,
                                        "policy_hash": policy_hash, "interval_s": 60, "created_utc_ms": 1})
        return rig.tc.post("/sessions", json={"request": request, "enrolment": rig.m.enrolment,
                                              "run_authorisation": auth})
    assert open_with("0" * 64, rig.auth).json()["error"] == "AUTHORISATION_MISMATCH"
    self_signed = K.SigningKey.generate().sign(rig.auth["payload"])            # not signed by the custodian
    assert open_with(rig.cp.policy_hash, self_signed).json()["error"] == "RUN_NOT_AUTHORISED"
    other_flight = {**rig.auth, "payload": {**rig.auth["payload"], "flight_id": "F-TEST-9999"}}
    assert open_with(rig.cp.policy_hash, other_flight).json()["error"] == "RUN_NOT_AUTHORISED"   # edited authorisation
    assert open_with(rig.cp.policy_hash, rig.auth).status_code == 200


def test_unbound_run_authorisation_is_reported_and_never_fully_trusted(rig):
    closed(rig, 2)
    auth = json.loads((rig.dir / "metadata" / "run_authorisation.json").read_text())
    auth["payload"]["policy_hash"] = "0" * 64                                  # edited after the flight
    (rig.dir / "metadata" / "run_authorisation.json").write_text(json.dumps(auth))
    v = rig.verify()
    assert v["policy"]["bound_to_run"] is False and "POLICY_NOT_TRUSTED" in codes(v)
    assert v["summary"]["evidence_integrity"] != "VERIFIED"


# ---------------------------------------------------------------- P3: anchor link and chain
def test_server_rejects_wrong_link_digest_wrong_nonce_replayed_nonce_and_broken_chain(rig):
    rig.anchored(2)
    export = rig.export()
    r1, r2 = (c["receipt"]["payload"] for c in export["checkpoints"])
    link = lambda d, n: {"type": "receipt", "digest": d, "nonce": n}        # noqa: E731
    cases = {"wrong digest": link("0" * 64, r2["next_nonce"]),
             "wrong nonce": link(digest(r2), "0" * 32),
             "nonce of an older receipt": link(digest(r2), r1["next_nonce"]),
             "older receipt replayed whole": link(digest(r1), r1["next_nonce"]),
             "grant nonce replayed": link(digest(r2), export["grant"]["payload"]["nonce"])}
    for name, bad in cases.items():
        assert post_cp(rig, next_payload(rig, anchor_link=bad)).json()["error"] == "BAD_RECEIPT_LINK", name
    assert post_cp(rig, next_payload(rig, prev_checkpoint_digest="0" * 64)).json()["error"] == "BROKEN_CHAIN"
    older = digest(export["checkpoints"][0]["checkpoint"]["payload"])
    assert post_cp(rig, next_payload(rig, prev_checkpoint_digest=older)).json()["error"] == "BROKEN_CHAIN"
    export = rig.export()
    assert len(export["checkpoints"]) == 2                                   # none of them was anchored
    assert [r["code"] for r in export["rejections"]] == ["BAD_RECEIPT_LINK"] * 5 + ["BROKEN_CHAIN"] * 2
    assert post_cp(rig, next_payload(rig)).json()["receipt"]["payload"]["anchoring_status"] == "on_time"


@pytest.mark.parametrize("name", ["wrong digest", "wrong nonce", "nonce of an older receipt",
                                  "link removed but receipt says on_time",
                                  "valid link but receipt says after_reconnect"])
def test_verifier_recomputes_the_anchor_link_itself(rig, name):
    """Signatures, checkpoint digests and receipt digests all verify; only the link is wrong."""
    rig.anchored(3)
    export = rig.export()
    r1, r2 = export["checkpoints"][0]["receipt"]["payload"], export["checkpoints"][1]["receipt"]["payload"]
    cp_changes, receipt_changes = {}, {}
    if name == "wrong digest":
        cp_changes["anchor_link"] = {"type": "receipt", "digest": digest(r1), "nonce": r2["next_nonce"]}
    elif name == "wrong nonce":
        cp_changes["anchor_link"] = {"type": "receipt", "digest": digest(r2), "nonce": "0" * 32}
    elif name == "nonce of an older receipt":
        cp_changes["anchor_link"] = {"type": "receipt", "digest": digest(r2), "nonce": r1["next_nonce"]}
    elif name == "link removed but receipt says on_time":
        cp_changes["anchor_link"] = {"type": "none", "reason": "no_receipt_available"}
    else:
        receipt_changes["anchoring_status"] = "after_reconnect"
    v = rig.verify(export=reforge_last(rig, export, cp_changes, receipt_changes))
    c3 = v["chain"]["3"]
    assert c3["signature"] == "VALID" and c3["receipt"] == "VERIFIED"       # the signatures alone look fine
    assert c3["anchor_link"] == "BAD_RECEIPT_LINK" and c3["chain"] == "BROKEN_CHAIN"
    assert results(v) == ["VERIFIED", "VERIFIED", "BROKEN_CHAIN"]
    assert v["summary"]["evidence_integrity"] == "FAILED" and "BAD_RECEIPT_LINK" in codes(v)


def test_verifier_detects_a_wrong_previous_receipt_digest(rig):
    rig.anchored(3)
    v = rig.verify(export=reforge_last(rig, rig.export(), receipt_changes={"prev_receipt_digest": "0" * 64}))
    assert v["chain"]["3"]["receipt"] == "VERIFIED" and v["chain"]["3"]["chain"] == "BROKEN_CHAIN"
    assert results(v)[2] == "BROKEN_CHAIN" and "BROKEN_CHAIN" in codes(v)


def test_replayed_receipts_and_checkpoints_are_not_accepted(rig):
    closed(rig, 3)
    export = rig.export()
    # a genuine receipt of this session presented for another sequence number
    e = copy.deepcopy(export)
    e["checkpoints"][1]["receipt"] = e["checkpoints"][0]["receipt"]
    v = rig.verify(export=e)
    assert v["chain"]["2"]["receipt"] == "INVALID_RECEIPT" and results(v)[1] == "INVALID_RECEIPT"
    # a session grant presented as a checkpoint receipt
    e = copy.deepcopy(export)
    e["checkpoints"][2]["receipt"] = e["grant"]
    assert rig.verify(export=e)["chain"]["3"]["receipt"] == "INVALID_RECEIPT"
    # a genuine checkpoint + receipt of ANOTHER session of the same collector and server
    auth = P.run_authorisation(rig.m.custodian, flight_id="F-TEST-0002", policy=rig.m.policy,
                               collector_key_id=rig.m.collector.key_id, clock_mode="real", declared_offset_s=0,
                               now_ms=rig.clock())
    twin = Checkpointer(flight_id="F-TEST-0002", session_id="u" * 32, flight_dir=rig.cfg.flight_dir("F-TEST-0002"),
                        materials=rig.m, client=rig.client, bus=rig.bus, interval_s=60, run_auth=auth)
    twin.open_session()
    seg, w = rig.segment(); w.finalize()
    twin.checkpoint([seg], start_utc_ms=1, end_utc_ms=2, final=True)
    deadline = time.time() + 5
    while time.time() < deadline and twin.records[1]["receipt"] is None:
        time.sleep(0.02)
    foreign = rig.tc.get(f"/sessions/{'u' * 32}/receipts").json()["checkpoints"][0]
    e = copy.deepcopy(export)
    e["checkpoints"][0] = {**foreign, "seq": 1}
    v = rig.verify(export=e)
    assert v["chain"]["1"]["chain"] == "REPLAY_DETECTED" and "REPLAY_DETECTED" in codes(v)
    assert v["summary"]["evidence_integrity"] == "FAILED"
    # the same foreign checkpoint submitted to this session's endpoint
    assert rig.tc.post(f"/sessions/{rig.session}/checkpoints",
                       json=foreign["checkpoint"]).json()["error"] == "REPLAY_DETECTED"


# ---------------------------------------------------------------- legitimate behaviour is preserved
def test_outage_recovery_and_late_receipts_still_verify(rig):
    rig.cp.open_session()
    seg, w = rig.segment(); w.finalize()
    rig.cp.checkpoint([seg], start_utc_ms=1, end_utc_ms=2)
    rig.wait()
    rig.client.fault = "drop"                                                # network interruption
    seg, w = rig.segment(); w.finalize()
    rig.cp.checkpoint([seg], start_utc_ms=2, end_utc_ms=3)                    # linked to receipt 1, sent later
    seg, w = rig.segment(); w.finalize()
    rig.cp.checkpoint([seg], start_utc_ms=3, end_utc_ms=4)                    # built without a receipt
    rig.clock.offset += 200_000                                              # the outage lasts 200 s
    rig.client.fault = None
    rig.wait(10)
    seg, w = rig.segment(); w.finalize()
    rig.cp.checkpoint([seg], start_utc_ms=4, end_utc_ms=5, final=True)        # normal again
    rig.wait()
    assert rig.cp.close("test") is not None
    v = rig.verify()
    assert {k: c["anchoring"] for k, c in v["chain"].items()} == {"1": "on_time", "2": "late",
                                                                  "3": "after_reconnect", "4": "on_time"}
    assert {k: c["anchor_link"] for k, c in v["chain"].items()} == {"1": "VERIFIED", "2": "VERIFIED",
                                                                    "3": "NONE_AFTER_RECONNECT", "4": "VERIFIED"}
    assert results(v) == ["VERIFIED"] * 4 and v["session"]["complete"] is True
    assert v["summary"]["evidence_integrity"] == "VERIFIED" and not v["findings"]


def test_identical_resubmission_returns_the_same_receipt_and_adds_no_anchor(rig):
    rig.anchored(2)
    before = rig.export()
    cp2 = before["checkpoints"][1]["checkpoint"]
    again = rig.tc.post(f"/sessions/{rig.session}/checkpoints", json=cp2).json()
    assert again["duplicate"] is True and again["receipt"] == before["checkpoints"][1]["receipt"]
    assert rig.export()["checkpoints"] == before["checkpoints"]


# ---------------------------------------------------------------- sessions recorded before A5-02-FZ
def test_session_closed_before_the_fix_is_reported_as_unbound_not_as_verified(rig):
    """An old end receipt (no terminal digest) with no stored end request: nothing proves what it closed."""
    closed(rig)
    export = rig.export()
    old_style = {k: v for k, v in export["end"]["payload"].items() if k != "last_checkpoint_digest"}
    export["end"], export["end_request"] = server_key(rig).sign(old_style), None
    (rig.dir / "metadata" / "session_end_request.json").unlink()
    v = rig.verify(export=export)
    assert v["session"]["end"] == "UNBOUND" and "receipt_terminal_digest" not in v["session"]["end_checks"]
    assert v["session"]["complete"] is False and v["summary"]["evidence_integrity"] == "INCOMPLETE"
    assert results(v) == ["VERIFIED"] * 3                    # the segments themselves are still verified
    assert "SESSION_END_UNBOUND" in codes(v)


def test_open_session_without_a_recorded_policy_binding_fails_closed(rig):
    """A session opened by a server from before the fix has no recorded policy hash: nothing more is anchored."""
    import sqlite3
    rig.anchored(1)
    db = sqlite3.connect(rig.cfg.server_path / "checkpoints.sqlite")
    db.execute("DELETE FROM session_bindings WHERE session_id=?", (rig.session,))
    db.commit()
    db.close()
    assert post_cp(rig, next_payload(rig)).json()["error"] == "POLICY_MISMATCH"
    export = rig.export()
    assert export["authorised_policy_hash"] is None and len(export["checkpoints"]) == 1
