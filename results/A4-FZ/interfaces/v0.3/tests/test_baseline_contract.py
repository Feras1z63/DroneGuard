"""G17 and G18 baseline contract tests."""

import pytest

from test_schema_rules import example, errors


def baseline():
    return example("baseline_result")


def test_g17_t01_unscoped_observation_accepted():
    doc = baseline()
    doc["rule_outputs"].append({
        "output_kind": "observation",
        "original_output": "General forensic observation"
    })
    assert not errors("baseline_result", doc)


def test_g17_t02_scoped_observation_accepted():
    doc = baseline()
    doc["rule_outputs"].append({
        "rule_id": "altitude",
        "output_kind": "observation",
        "original_output": "Observed altitude measurement"
    })
    assert not errors("baseline_result", doc)


def test_g17_t03_unscoped_decision_rejected():
    doc = baseline()
    del doc["rule_outputs"][0]["rule_id"]
    assert errors("baseline_result", doc)


def test_g17_t04_unscoped_na_rejected():
    doc = baseline()
    del doc["rule_outputs"][2]["rule_id"]
    assert errors("baseline_result", doc)


def test_g18_t01_completed_accepted():
    doc = baseline()
    assert doc["execution_status"] == "completed"
    assert not errors("baseline_result", doc)


def test_g18_t02_failed_accepted():
    doc = baseline()
    doc["execution_status"] = "failed"
    doc["execution_reason"] = "Synthetic parser failure"
    doc["rule_outputs"] = []
    assert not errors("baseline_result", doc)


def test_g18_t03_unavailable_accepted():
    doc = baseline()
    doc["execution_status"] = "unavailable"
    doc["execution_reason"] = "Synthetic unavailable tool"
    doc["rule_outputs"] = []
    assert not errors("baseline_result", doc)


def test_g18_t04_failed_with_decision_rejected():
    doc = baseline()
    doc["execution_status"] = "failed"
    doc["execution_reason"] = "Synthetic execution failure"
    assert errors("baseline_result", doc)


def test_g18_t05_invalid_status_rejected():
    doc = baseline()
    doc["execution_status"] = "unknown_status"
    assert errors("baseline_result", doc)


def test_g18_t06_missing_status_rejected():
    doc = baseline()
    del doc["execution_status"]
    assert errors("baseline_result", doc)


@pytest.mark.parametrize("status", ["failed", "unavailable"])
def test_g18_t07_missing_reason_rejected(status):
    doc = baseline()
    doc["execution_status"] = status
    doc["rule_outputs"] = []
    assert errors("baseline_result", doc)


def test_g18_t08_completed_without_outputs_rejected():
    doc = baseline()
    doc["rule_outputs"] = []
    assert errors("baseline_result", doc)


def test_g17_t05_unscoped_warning_rejected():
    doc = baseline()
    doc["rule_outputs"].append({
        "output_kind": "warning",
        "original_output": "Synthetic warning"
    })
    assert errors("baseline_result", doc)


def test_g17_t06_observation_with_verdict_rejected():
    doc = baseline()
    doc["rule_outputs"].append({
        "output_kind": "observation",
        "original_output": "Synthetic observation",
        "baseline_decision": "compliant"
    })
    assert errors("baseline_result", doc)


def test_v03_rejects_v02_document():
    doc = baseline()
    doc["schema_version"] = "0.2.0-draft"
    assert errors("baseline_result", doc)
