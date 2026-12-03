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
