"""Negative tests: the v0.1 schemas must reject these documents. Run: pytest interfaces/v0.1/tests"""
import copy
import json
import pathlib

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

HERE = pathlib.Path(__file__).resolve().parent.parent
SCHEMAS = {p.name.replace(".schema.json", ""): json.loads(p.read_text()) for p in (HERE / "schemas").glob("*.schema.json")}
REGISTRY = Registry().with_resources([(s["$id"], Resource.from_contents(s)) for s in SCHEMAS.values()])


def example(name):
    return json.loads((HERE / "examples" / f"{name}.example.json").read_text())


def errors(name, doc):
    v = Draft202012Validator(SCHEMAS[name], registry=REGISTRY, format_checker=Draft202012Validator.FORMAT_CHECKER)
    return list(v.iter_errors(doc))


@pytest.mark.parametrize("name", ["mission_rules", "evidence_manifest", "evidence_bundle", "trust_state", "decision", "baseline_result"])
def test_example_is_valid(name):
    assert errors(name, example(name)) == []


CASES = [
    ("baseline_result", lambda e: e["rule_outputs"][2].update(baseline_decision="insufficient_data")),
    ("baseline_result", lambda e: e["rule_outputs"][0].update(baseline_decision="inconclusive")),
    ("decision", lambda e: e["rule_results"][0].update(outcome="not_applicable")),
    ("decision", lambda e: e["rule_results"][1].pop("evidence_refs")),
    ("trust_state", lambda e: e["states"][4].pop("source_pair")),
    ("trust_state", lambda e: e["states"][0].update(status="pass")),
    ("trust_state", lambda e: e["states"][0].update(rule_id="altitude")),
    ("evidence_manifest", lambda e: e.update(created_at_utc="2026-12-09T18:52:10+03:00")),
    ("evidence_bundle", lambda e: e["sources"][0].update(role="ground_truth")),
    ("mission_rules", lambda e: e.pop("data_provenance")),
    ("mission_rules", lambda e: e.update(schema_version="v1")),
]


@pytest.mark.parametrize("name,mutate", CASES)
def test_schema_rejects(name, mutate):
    doc = copy.deepcopy(example(name))
    mutate(doc)
    assert errors(name, doc), f"{name} accepted an invalid document"


def test_g02_empty_decision_evidence_rejected():
    doc = example("decision")

    rule = next(
        r for r in doc["rule_results"]
        if r["outcome"] in ("compliant", "violation")
    )

    rule["evidence_refs"] = []

    assert errors("decision", doc)


@pytest.mark.parametrize("mode", ["missing", "empty"])
def test_g04_unsupported_satisfied_rejected(mode):
    doc = example("trust_state")

    state = next(
        s for s in doc["states"]
        if s["status"] == "satisfied"
    )

    assert state["evidence_refs"]

    if mode == "missing":
        del state["evidence_refs"]
    else:
        state["evidence_refs"] = []

    assert errors("trust_state", doc)


def test_unknown_without_evidence_allowed():
    doc = example("trust_state")

    state = next(
        s for s in doc["states"]
        if s["status"] == "unknown"
    )

    state.pop("evidence_refs", None)

    assert not errors("trust_state", doc)


def test_g15_old_version_rejected():
    doc = example("mission_rules")
    doc["schema_version"] = "0.1.0-draft"

    assert errors("mission_rules", doc)


def test_missing_scope_rejected():
    doc = example("trust_state")
    del doc["states"][0]["scope"]
    assert errors("trust_state", doc)


def test_incomplete_utc_interval_rejected():
    doc = example("trust_state")
    doc["states"][0]["scope"] = {
        "kind": "utc_interval",
        "from_utc": "2026-12-09T16:00:00Z"
    }
    assert errors("trust_state", doc)


def test_missing_record_range_rejected():
    doc = example("trust_state")
    doc["states"][0]["scope"] = {
        "kind": "record_range"
    }
    assert errors("trust_state", doc)


def test_consistency_without_measurement_rejected():
    doc = example("trust_state")
    state = next(
        s for s in doc["states"]
        if s["state"] == "source_consistency"
    )
    del state["scope"]["measurement"]
    assert errors("trust_state", doc)


def test_unknown_scope_allowed():
    doc = example("trust_state")
    state = next(
        s for s in doc["states"]
        if s["status"] == "unknown"
    )
    state["scope"] = {"kind": "unknown"}
    assert not errors("trust_state", doc)


@pytest.mark.parametrize("mode", ["missing", "empty"])
def test_missing_authorized_runs_rejected(mode):
    doc = example("mission_rules")

    if mode == "missing":
        del doc["planned_run_ids"]
    else:
        doc["planned_run_ids"] = []

    assert errors("mission_rules", doc)


def test_threshold_reference_required():
    doc = example("trust_state")
    del doc["thresholds_profile"]["file"]
    assert errors("trust_state", doc)


def test_frozen_profile_requires_timestamp():
    doc = example("trust_state")
    doc["thresholds_profile"]["status"] = "frozen"
    doc["thresholds_profile"].pop("frozen_at", None)
    assert errors("trust_state", doc)


def test_decision_policy_reference_required():
    doc = example("decision")
    del doc["decision_policy"]["file"]
    assert errors("decision", doc)


def test_g08_controller_field_required():
    doc = example("evidence_bundle")
    del doc["sources"][0]["controller_id"]
    assert errors("evidence_bundle", doc)


def test_unknown_controller_allowed():
    doc = example("evidence_bundle")
    doc["sources"][0]["controller_id"] = None
    assert not errors("evidence_bundle", doc)


def test_variant_required():
    doc = example("decision")
    del doc["variant"]
    assert errors("decision", doc)


@pytest.mark.parametrize(
    "variant",
    [
        "rule_only",
        "integrity_only",
        "cross_log_only",
        "full"
    ]
)
def test_g09_supported_variants(variant):
    doc = example("decision")
    doc["variant"] = variant
    assert not errors("decision", doc)
