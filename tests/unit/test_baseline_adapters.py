"""C9 adapters against the design fixtures of the team's specification (A4-18-SM, commit d0eab03)."""
import json
from pathlib import Path

import pytest

from droneguard.baselines import adapters as A

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "c9_a4_18_sm"
SHA = "0" * 63 + "2"


def rows(doc):
    """Rule rows without the artifact reference (the fixtures carry placeholder hashes)."""
    return [{k: v for k, v in r.items() if k != "artifact"} for r in doc["rule_outputs"]]


def expected(name):
    return json.loads((FIX / f"{name}.json").read_text())


@pytest.mark.parametrize("name,raw", [("single_log_tc2", "single_log_tc2.csv"), ("single_log_tc5", "single_log_tc5.csv"),
                                      ("single_log_insufficient", "single_log_insufficient_synthetic.csv")])
def test_single_log_rows_match_the_specification(name, raw):
    exp = expected(name)
    doc = A.single_log((FIX / raw).read_text(), FIX / raw, run_id=exp["run_id"], mission_id=exp["mission_id"], input_sha256=SHA, provenance={"kind": "synthetic_example"})
    assert rows(doc) == rows(exp) and doc["baseline"] == exp["baseline"]
    assert all(r["artifact"]["sha256"] != SHA for r in doc["rule_outputs"] if "artifact" in r)   # real artifact hash


def test_mission_planner_and_gryphon_rows_match_the_specification_and_carry_no_verdict():
    exp = expected("mission_planner_tc5")
    doc = A.mission_planner(FIX / "mp_tc5.json", run_id=exp["run_id"], mission_id=exp["mission_id"], input_sha256=SHA, provenance={"kind": "synthetic_example"})
    assert rows(doc) == rows(exp)
    exp = expected("gryphon_tc5")
    doc = A.gryphon(FIX / "gryphon_timeline_excerpt.txt", run_id=exp["run_id"], mission_id=exp["mission_id"], input_sha256=SHA, provenance={"kind": "synthetic_example"})
    assert rows(doc) == rows(exp) and doc["baseline"] == exp["baseline"]
    assert not any("baseline_decision" in r for r in doc["rule_outputs"])


def test_contract_violations_are_rejected_and_missing_output_is_not_turned_into_na(tmp_path):
    good = A.single_log((FIX / "single_log_tc5.csv").read_text(), FIX / "single_log_tc5.csv", run_id="R", mission_id="M",
                        input_sha256=SHA, provenance={"kind": "synthetic_example"})
    for mutate in (lambda d: d["rule_outputs"][-1].update(baseline_decision="compliant"),            # verdict on N/A
                   lambda d: d["rule_outputs"][1].update(baseline_decision="inconclusive"),          # never Inconclusive
                   lambda d: d["rule_outputs"][1].update(original_output="UNKNOWN"),                 # unknown vocabulary
                   lambda d: d.update(inputs=[])):                                                   # no provenance
        bad = json.loads(json.dumps(good))
        mutate(bad)
        with pytest.raises(A.AdapterError):
            A.check(bad)
    with pytest.raises(A.AdapterError):
        A.single_log("file,altitude\nx,Compliant\n", FIX / "single_log_tc5.csv", run_id="R", mission_id="M", input_sha256=SHA, provenance={"kind": "synthetic_example"})
    (tmp_path / "raw" / "onboard").mkdir(parents=True)
    log = tmp_path / "raw" / "onboard" / "00000001.BIN"
    log.write_bytes(b"log")
    out = A.collect(tmp_path, {"status": "executed", "altitude": "Violation", "geofence": "Compliant", "max_altitude_m": 132.3},
                    run_id="F-1", mission_id="M", bin_path=log,
                    provenance={"kind": "synthetic_example"})
    assert out["single_log_check"]["status"] == "ingested" and out["gryphon"]["status"] == "not_executed"
    assert out["mission_planner"]["status"] == "not_executed" and "result" not in out["gryphon"]
    decisions = {r["rule_id"]: r["baseline_decision"] for r in out["single_log_check"]["result"]["rule_outputs"]
                 if r["output_kind"] == "decision"}
    assert decisions == {"altitude": "violation", "geofence": "compliant"}
