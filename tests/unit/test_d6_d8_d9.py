"""Regression tests for the benchmark-PC findings D6, D8 and D9 (A5-02-FZ, 7 December).

  D6  after Stop / reset nothing of the ended session is presented as current
  D8  the scenario of an automated mission is persisted before the mission runs
  D9  re-verification from the signed receipts kept with the evidence, saved as a new report

D7 (Gazebo simulation clock and R3) is in test_d7_gazebo_clock.py.

Everything runs in pytest's temporary directory with temporary keys. No simulator is started, and
no flight evidence, runtime key or repository file is read or written.
"""
import copy
import json
import time

import pytest
from fastapi.testclient import TestClient

from droneguard.app import orchestrator as ORCH
from droneguard.app import pipeline
from droneguard.app.main import create_api
from droneguard.app.orchestrator import Orchestrator
from droneguard.collection.commit import Segment, SegmentWriter
from droneguard.core import keys as K
from droneguard.integrity.preserved import preserved_export, preserved_session_id
from test_integrity import Rig


class FlightRig(Rig):
    """Rig whose segments hold telemetry-shaped records, so that C5-C7 can read them."""

    def segment(self, records=20):
        self.n += 1
        seg = Segment("telemetry", self.n, self.dir / "raw" / "telemetry" / f"seg_{self.n:06d}.jsonl")
        w = SegmentWriter(seg, self.journal, block_interval_ms=0)
        for i in range(records):
            w.write(json.dumps({"i": i, "msg": "NOTE", "sig": "valid", "rx_utc_ms": 1000 + i, "rx_mono_ms": i,
                                "d": None}).encode() + b"\n", i)
        return seg, w


@pytest.fixture
def flown(tmp_path):
    """A finished, closed flight with the report that finalization writes."""
    rig = FlightRig(tmp_path)
    rig.anchored(3)
    assert rig.cp.close("test") is not None
    report = pipeline.analyse(rig.dir, rig.m.verifier_trust, rig.export())
    report.update(flight={"flight_id": rig.flight, "session_id": rig.session, "scenario": "normal"},
                  live_alerts={"rule_alerts": [], "security_alerts": []}, session_end="anchored")
    (rig.dir / "reports" / "flight_report.json").write_text(json.dumps(report, indent=1))
    (rig.dir / "metadata" / "flight.json").write_text(json.dumps(
        {"flight_id": rig.flight, "session_id": rig.session, "scenario": None, "lab_mode": False,
         "clock": {"mode": "real", "label": "REAL TIME"}, "interval_s": 60, "started_utc_ms": 1}))
    return rig


def snapshot(folder):
    """Bytes of every file below a folder (to prove that nothing existing was rewritten)."""
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def results(report):
    return [s["result"] for s in report["verification"]["segments"]]


def codes(report):
    return {f["code"] for f in report["verification"]["findings"]}


# ================================================================ D6: state after Stop / reset
def ended_session(orch, rig):
    """Put the orchestrator in the state it has after a completed flight (no simulator involved)."""
    orch.flight = {"flight_id": rig.flight, "session_id": rig.session, "lab_mode": False, "scenario": "normal",
                   "backend": "sitl", "mavlink_signing": "ENABLED - incoming frames verified",
                   "clock": {"mode": "simulation", "label": "SIMULATION CLOCK"}}
    orch.report = json.loads((rig.dir / "reports" / "flight_report.json").read_text())
    orch.security_alerts = [{"alert": "HASH_MISMATCH", "alert_id": "A-1", "t_utc_ms": 1}]
    orch.lab_records = [{"action": "modify_committed_bytes", "outcome": None}]
    orch.state = "COMPLETED"


def test_stop_clears_the_active_session_and_keeps_every_stored_file(flown):
    orch = Orchestrator(flown.cfg)
    ended_session(orch, flown)
    before = snapshot(flown.dir)
    assert orch.status()["report_ready"] is True and orch.status()["flight"]["flight_id"] == flown.flight
    orch.stop_simulation()
    view = orch.status()
    assert view["state"] == "IDLE"
    assert view["flight"] is None                       # no flight ID, no cached "MAVLink ENABLED" string
    assert view["report_ready"] is False                # the previous decisions are not a live report
    assert view["security_alerts"] == [] and view["rule_alerts"] == [] and view["lab"] == []
    assert view["checkpoints"] == [] and view["server_ok"] is None and view["backend"]["active"] is None
    assert view["last_completed"]["flight_id"] == flown.flight and view["last_completed"]["report_available"] is True
    assert view["last_completed"]["mission"] == orch.last_completed["mission"]
    assert snapshot(flown.dir) == before                # history, evidence and reports untouched


def test_stop_without_a_flight_is_harmless_and_a_new_session_does_not_inherit_the_old_one(flown):
    orch = Orchestrator(flown.cfg)
    orch.stop_simulation()
    assert orch.status()["last_completed"] is None and orch.status()["flight"] is None
    ended_session(orch, flown)
    orch.stop_simulation()
    orch.stop_simulation()                              # pressing Stop again keeps the pointer
    assert orch.status()["last_completed"]["flight_id"] == flown.flight
    assert orch.report is None and orch.flight is None and orch._armed_once is False


def test_api_status_after_stop_and_history_still_serves_the_stored_report(flown):
    api = create_api(flown.cfg)
    tc = TestClient(api)
    ended_session(api.state.orch, flown)
    assert tc.post("/api/sim/stop", json={}).json() == {"ok": True}
    status = tc.get("/api/status").json()
    assert status["flight"] is None and status["report_ready"] is False
    assert status["last_completed"]["flight_id"] == flown.flight
    stored = tc.get(f"/api/flights/{flown.flight}").json()
    assert stored["flight_id"] == flown.flight and stored["mode"] == "live"      # the stored report is unchanged
    assert [f["flight_id"] for f in tc.get("/api/flights").json()] == [flown.flight]


# ================================================================ D8: scenario of an automated mission
def test_scenario_is_persisted_before_the_mission_runs(flown, monkeypatch):
    orch = Orchestrator(flown.cfg)
    meta_path = flown.dir / "metadata" / "flight.json"
    orch.flight = json.loads(meta_path.read_text())      # simulation was started manually: scenario is None
    assert orch.flight["scenario"] is None
    orch.state, orch.vehicle = "READY", object()
    seen = {}

    def fake_mission(vehicle, scenario, log):
        seen["on_disk_when_the_mission_started"] = json.loads(meta_path.read_text())

    monkeypatch.setattr(ORCH, "run_mission", fake_mission)
    orch.run_scenario("normal")
    deadline = time.time() + 5
    while time.time() < deadline and not seen:
        time.sleep(0.02)
    on_disk = seen["on_disk_when_the_mission_started"]
    assert on_disk["scenario"] == "normal" and isinstance(on_disk["scenario_set_utc_ms"], int)
    assert on_disk["flight_id"] == flown.flight and on_disk["session_id"] == flown.session   # nothing else lost
    assert not list(meta_path.parent.glob("*.tmp"))


def test_a_second_mission_in_one_session_keeps_the_earlier_scenario_on_record(flown, monkeypatch):
    orch = Orchestrator(flown.cfg)
    orch.flight = dict(json.loads((flown.dir / "metadata" / "flight.json").read_text()), scenario="normal")
    orch.state, orch.vehicle = "READY", object()
    done = []
    monkeypatch.setattr(ORCH, "run_mission", lambda vehicle, scenario, log: done.append(scenario))
    orch.run_scenario("altitude_violation")
    deadline = time.time() + 5
    while time.time() < deadline and not done:
        time.sleep(0.02)
    on_disk = json.loads((flown.dir / "metadata" / "flight.json").read_text())
    assert on_disk["scenario"] == "altitude_violation" and on_disk["previous_scenarios"] == ["normal"]


def test_unknown_scenario_is_refused_and_nothing_is_written(flown):
    orch = Orchestrator(flown.cfg)
    before = snapshot(flown.dir)
    with pytest.raises(ValueError):
        orch.run_scenario("no-such-scenario")
    assert snapshot(flown.dir) == before


def test_history_reads_the_scenario_of_an_older_flight_from_its_report_without_rewriting_metadata(flown):
    """Flights recorded before the fix: flight.json says nothing, the stored report says 'normal'."""
    before = snapshot(flown.dir)
    assert json.loads(before["metadata/flight.json"])["scenario"] is None
    tc = TestClient(create_api(flown.cfg))
    row = tc.get("/api/flights").json()[0]
    assert row["flight_id"] == flown.flight and row["scenario"] == "normal"
    assert snapshot(flown.dir) == before


# ================================================================ D9: re-verification
def test_reverification_never_overwrites_the_original_report(flown):
    before = snapshot(flown.dir)
    first = pipeline.reverify(flown.dir, flown.m.verifier_trust, flown.client)
    second = pipeline.reverify(flown.dir, flown.m.verifier_trust, flown.client)
    after = snapshot(flown.dir)
    assert {k: v for k, v in after.items() if k in before} == before      # every earlier file is byte-identical
    new = sorted(set(after) - set(before))
    assert len(new) == 2 and all(n.startswith("reports/reverification/flight_report_") for n in new)
    assert {first["reverification"]["saved_as"], second["reverification"]["saved_as"]} == set(new)
    assert first["reverification"]["original_report"].endswith("(unchanged)")
    assert json.loads(after[new[0]])["reverification"]["receipt_source"] == "server_export"


def test_live_server_basis_is_labelled_as_such(flown):
    rep = pipeline.reverify(flown.dir, flown.m.verifier_trust, flown.client)
    v = rep["verification"]
    assert v["session"]["receipt_source"] == "server_export" and v["session"]["server_export"] == "available"
    assert v["summary"]["basis"] == "live checkpoint server export"
    assert "live checkpoint server export" in rep["mode"] and rep["reverification"]["server_log_available"] is True
    assert v["summary"]["evidence_integrity"] == "VERIFIED" and v["session"]["complete"] is True
    assert rep["flight"]["scenario"] == "normal" and rep["session_end"] == "anchored"    # facts of the flight kept


def test_offline_reverification_from_preserved_signed_receipts(flown):
    flown.client.fault = "drop"                                   # checkpoint server not running
    rep = pipeline.reverify(flown.dir, flown.m.verifier_trust, flown.client)
    v, r = rep["verification"], rep["reverification"]
    assert r["receipt_source"] == "preserved_local" and r["server_log_available"] is False
    assert r["attempts"] and r["attempts"][0].startswith("server: not reachable")
    assert v["session"]["server_export"] == "not consulted" and v["session"]["receipt_source"] == "preserved_local"
    assert "checkpoint server not consulted" in v["summary"]["basis"] and "not consulted" in rep["mode"]
    assert any("Offline basis" in text for text in rep["limitations"])
    assert results(rep) == ["VERIFIED"] * 3 and v["summary"]["evidence_integrity"] == "VERIFIED"
    assert v["session"]["complete"] is True and v["session"]["end"] == "VERIFIED" and not v["findings"]
    assert r["saved_as"].endswith("_preserved_local.json") and (flown.dir / r["saved_as"]).is_file()


def test_forced_server_source_without_a_server_reports_nothing_as_anchored(flown):
    flown.client.fault = "drop"
    rep = pipeline.reverify(flown.dir, flown.m.verifier_trust, flown.client, source="server")
    assert rep["reverification"]["receipt_source"] == "none" and "WITHOUT receipts" in rep["mode"]
    assert set(results(rep)) == {"MISSING_RECEIPT"} and rep["verification"]["summary"]["evidence_integrity"] != "VERIFIED"
    with pytest.raises(ValueError):
        pipeline.reverify(flown.dir, flown.m.verifier_trust, flown.client, source="trust-me")


def test_preserved_basis_trusts_signatures_only_never_unsigned_metadata(flown):
    flown.client.fault = "drop"
    # unsigned metadata rewritten to point at another session and to claim success: it is not read
    (flown.dir / "metadata" / "flight.json").write_text(json.dumps({"flight_id": flown.flight, "session_id": "x" * 32}))
    (flown.dir / "metadata" / "recording_session.json").write_text(json.dumps({"verified": True}))
    clean = pipeline.reverify(flown.dir, flown.m.verifier_trust, flown.client, save=False)
    assert results(clean) == ["VERIFIED"] * 3 and clean["verification"]["session"]["session_id"] == flown.session
    assert preserved_session_id(flown.dir, flown.m.verifier_trust) == flown.session

    def with_file(relative, change):
        path = flown.dir / relative
        original = path.read_text()
        path.write_text(json.dumps(change(json.loads(original))))
        try:
            return pipeline.reverify(flown.dir, flown.m.verifier_trust, flown.client, save=False)
        finally:
            path.write_text(original)

    intruder = K.SigningKey.generate()
    # a receipt whose content was edited: the server signature no longer verifies
    rep = with_file("receipts/rc_000002.json", lambda r: {**r, "payload": {**r["payload"], "anchoring_status": "on_time",
                                                                          "server_received_utc_ms": 1}})
    assert results(rep)[1] == "INVALID_RECEIPT" and rep["verification"]["summary"]["evidence_integrity"] == "FAILED"
    # a receipt re-signed by a key that is not the pinned server key
    rep = with_file("receipts/rc_000002.json", lambda r: intruder.sign(r["payload"]))
    assert results(rep)[1] == "INVALID_RECEIPT"
    # a grant signed by somebody else: the chain has no trusted start and the session cannot be complete
    rep = with_file("metadata/session_grant.json", lambda g: intruder.sign(g["payload"]))
    session = rep["verification"]["session"]
    assert session["grant"] == "INVALID_RECEIPT" and results(rep)[0] == "BROKEN_CHAIN"
    assert session["end"] == "INVALID" and session["complete"] is False
    assert rep["verification"]["summary"]["evidence_integrity"] == "FAILED"
    # an end receipt signed by somebody else
    rep = with_file("receipts/session_end.json", lambda e: intruder.sign(e["payload"]))
    assert rep["verification"]["session"]["end"] == "INVALID" and rep["verification"]["session"]["complete"] is False
    # a checkpoint whose content was edited after signing
    rep = with_file("checkpoints/cp_000001.json", lambda c: {**c, "payload": {**c["payload"], "final": True}})
    assert results(rep)[0] != "VERIFIED" and rep["verification"]["summary"]["evidence_integrity"] == "FAILED"


def test_preserved_basis_detects_removed_receipts_and_a_cut_tail(flown):
    flown.client.fault = "drop"
    trust = flown.m.verifier_trust
    export = preserved_export(flown.dir)
    assert export["source"] == "preserved_local" and [c["seq"] for c in export["checkpoints"]] == [1, 2, 3]
    verify = lambda e: flown.verify(export=e)                              # noqa: E731

    cut = copy.deepcopy(export)
    cut["checkpoints"] = cut["checkpoints"][:2]                             # newest checkpoint's receipt removed
    v = verify(cut)
    assert v["session"]["end"] == "INVALID" and v["session"]["complete"] is False
    assert [s["result"] for s in v["segments"]] == ["VERIFIED", "VERIFIED", "MISSING_RECEIPT"]

    no_end = dict(copy.deepcopy(export), end=None)                          # end receipt removed as well
    v = verify(no_end)
    assert v["session"]["end"] == "MISSING" and v["summary"]["evidence_integrity"] == "INCOMPLETE"

    (flown.dir / "receipts" / "rc_000002.json").unlink()                    # on disk: a middle receipt is gone
    rep = pipeline.reverify(flown.dir, trust, flown.client, save=False)
    assert results(rep)[1] == "MISSING_RECEIPT" and rep["verification"]["summary"]["evidence_integrity"] != "VERIFIED"
    assert "CHAIN_INCOMPLETE" in codes(rep)


def test_preserved_basis_of_a_flight_closed_before_p1_is_unbound_not_verified(flown):
    flown.client.fault = "drop"
    (flown.dir / "metadata" / "session_end_request.json").unlink()          # older flights never stored it
    rep = pipeline.reverify(flown.dir, flown.m.verifier_trust, flown.client, save=False)
    assert rep["verification"]["session"]["end"] == "UNBOUND" and rep["verification"]["session"]["complete"] is False
    assert results(rep) == ["VERIFIED"] * 3 and "SESSION_END_UNBOUND" in codes(rep)


def test_without_a_preserved_grant_there_is_no_offline_basis(flown):
    flown.client.fault = "drop"
    (flown.dir / "metadata" / "session_grant.json").unlink()
    assert preserved_export(flown.dir) is None
    rep = pipeline.reverify(flown.dir, flown.m.verifier_trust, flown.client, save=False)
    assert rep["reverification"]["receipt_source"] == "none" and "VERIFIED" not in results(rep)
    assert len(rep["reverification"]["attempts"]) == 2


def test_reverify_endpoint_saves_a_new_report_and_lists_it(flown):
    """Through the application API; its checkpoint server is not running, so the basis is the preserved one."""
    before = snapshot(flown.dir)
    tc = TestClient(create_api(flown.cfg))
    rep = tc.post(f"/api/flights/{flown.flight}/reverify", json={"source": "preserved"}).json()
    assert rep["reverification"]["receipt_source"] == "preserved_local"
    assert rep["verification"]["summary"]["evidence_integrity"] == "VERIFIED"
    listed = tc.get(f"/api/flights/{flown.flight}/reverifications").json()
    assert [x["file"] for x in listed] == [rep["reverification"]["saved_as"]]
    assert listed[0]["reverification"]["receipt_source"] == "preserved_local"
    after = snapshot(flown.dir)
    assert {k: v for k, v in after.items() if k in before} == before
    assert tc.get(f"/api/flights/{flown.flight}").json()["mode"] == "live"   # history still serves the original
    assert tc.post("/api/flights/F-NOT-THERE/reverify", json={}).status_code == 400
