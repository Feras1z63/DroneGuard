import pytest

from c9_case_adapter import single_log_outputs
from rev7_metrics import join_schedule


def report(evidence_dir="F-001", status="completed"):
    entry = {"execution_status": status}
    if status == "completed":
        entry["result"] = {
            "baseline": {"name": "single_log_check"},
            "run_id": "RUN-001",
            "result_id": "BSL-001",
            "rule_outputs": [
                {
                    "rule_id": "altitude",
                    "output_kind": "decision",
                    "baseline_decision": "compliant",
                },
                {
                    "rule_id": "geofence",
                    "output_kind": "decision",
                    "baseline_decision": "violation",
                },
                {
                    "rule_id": "operating_time",
                    "output_kind": "not_applicable",
                },
            ],
        }
    else:
        entry["execution_reason"] = "Synthetic test"

    return {
        "flight_id": "F-001",
        "evidence_dir": evidence_dir,
        "baselines": {"c9": {"single_log_check": entry}},
    }


def binding(case_id="SYN-001", evidence_dir="F-001"):
    return {
        "case_id": case_id,
        "parent_id": "SYN-PARENT",
        "flight_id": "F-001",
        "evidence_dir": evidence_dir,
    }


def test_original_and_derived():
    a = single_log_outputs(report(), binding())
    b = single_log_outputs(
        report("F-001__derived"),
        binding("SYN-002", "F-001__derived"),
    )

    assert len({(r["case_id"], r["rule"]) for r in a+b}) == 4
    assert len({r["parent_id"] for r in a+b}) == 1
    assert len({r["result_id"] for r in a+b}) == 1


@pytest.mark.parametrize("status", ["failed", "unavailable"])
def test_execution_status(status):
    outputs = single_log_outputs(report(status=status), binding())

    schedule = [
        dict(case_id="SYN-001", rule=r,
             supported=r != "operating_time")
        for r in ("altitude", "geofence", "operating_time")
    ]

    labels = [
        dict(case_id=r["case_id"], rule=r["rule"],
             truth_breach="unknown",
             support_c="unknown", support_v="unknown")
        for r in schedule
    ]

    assert outputs == []
    assert [r["outcome"] for r in
            join_schedule(schedule, outputs, labels)] == ["E", "E", "NA"]


def test_wrong_binding():
    with pytest.raises(ValueError):
        single_log_outputs(report(), binding(evidence_dir="WRONG"))


def test_duplicate_rule():
    r = report()
    rows = r["baselines"]["c9"]["single_log_check"]["result"]["rule_outputs"]
    rows.append(rows[0].copy())

    with pytest.raises(ValueError):
        single_log_outputs(r, binding())
