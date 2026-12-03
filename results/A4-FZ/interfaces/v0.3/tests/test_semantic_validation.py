"""Synthetic semantic validation tests for A4."""

import copy
import sys
from pathlib import Path

import pytest

from test_schema_rules import example, errors

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent)
)

from semantic_validation import (
    validate_bundle,
    validate_decision,
    validate_trust_state,
)


VALIDATORS = {
    "evidence_bundle": validate_bundle,
    "decision": validate_decision,
    "trust_state": validate_trust_state,
}


@pytest.mark.parametrize("name", VALIDATORS)
def test_positive_control(name):
    doc = example(name)

    assert not errors(name, doc)
    assert not VALIDATORS[name](doc)


def conclusive(doc):
    return next(
        r for r in doc["rule_results"]
        if r["outcome"] in ("compliant", "violation")
    )


def duplicate_source(doc):
    doc["sources"].append(
        copy.deepcopy(doc["sources"][0])
    )


def duplicate_rule(doc):
    doc["rule_results"].append(
        copy.deepcopy(doc["rule_results"][0])
    )


def failed_state(doc):
    conclusive(doc)["required_states"][0]["status"] = "failed"


def reversed_records(doc):
    doc["states"][0]["scope"] = {
        "kind": "record_range",
        "record_index_range": [100, 10]
    }


def reversed_time(doc):
    doc["states"][0]["scope"] = {
        "kind": "utc_interval",
        "from_utc": "2026-12-09T16:10:00Z",
        "to_utc": "2026-12-09T16:00:00Z"
    }


CASES = [
    (
        "SV01", "evidence_bundle",
        lambda d: d["sources"][0].update(
            source_id="RUN-999:bin"
        ),
        "SOURCE_RUN_MISMATCH"
    ),
    (
        "SV02", "evidence_bundle",
        duplicate_source,
        "DUPLICATE_SOURCE_ID"
    ),
    (
        "SV03", "evidence_bundle",
        lambda d: d["sources"][0].update(
            source_type="jsonl"
        ),
        "SOURCE_TYPE_MISMATCH"
    ),
    (
        "SV04", "decision",
        duplicate_rule,
        "DUPLICATE_RULE_RESULT"
    ),
    (
        "SV05", "decision",
        lambda d: d["rule_results"].pop(),
        "RULE_SET_MISMATCH"
    ),
    (
        "SV06", "decision",
        lambda d: conclusive(d).update(
            required_states=[]
        ),
        "REQUIRED_STATES_EMPTY"
    ),
    (
        "SV07", "decision",
        failed_state,
        "REQUIRED_STATE_UNSATISFIED"
    ),
    (
        "SV08", "decision",
        lambda d: d["mission_result"].update(
            outcome="compliant"
        ),
        "MISSION_COMPLIANCE_CONFLICT"
    ),
    (
        "SV09", "trust_state",
        reversed_records,
        "REVERSED_RECORD_RANGE"
    ),
    (
        "SV10", "trust_state",
        reversed_time,
        "REVERSED_TIME_RANGE"
    ),
    (
        "SV11", "trust_state",
        lambda d: d["states"][0].update(
            scope={"kind": "unknown"}
        ),
        "SATISFIED_WITH_UNKNOWN_SCOPE"
    ),
]


@pytest.mark.parametrize(
    "test_id,name,mutate,expected",
    CASES,
    ids=[case[0] for case in CASES]
)
def test_semantic_constraint(
    test_id, name, mutate, expected
):
    original = example(name)

    assert not errors(name, original)
    assert not VALIDATORS[name](original)

    doc = copy.deepcopy(original)
    mutate(doc)

    assert doc != original

    # The input remains structurally valid.
    assert not errors(name, doc)

    # The semantic validator detects the issue.
    assert expected in VALIDATORS[name](doc)
