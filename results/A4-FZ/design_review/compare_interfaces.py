"""Compare v0.1 and v0.2 on nine synthetic design probes.

v0.1: structural validation.
v0.2: structural and draft semantic validation.

This is a design-level comparison, not an operational
security or mission compliance evaluation.
"""

import copy
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
INTERFACES = ROOT / "interfaces"

sys.path.insert(0, str(INTERFACES / "v0.2"))

from semantic_validation import (
    validate_bundle,
    validate_decision,
    validate_trust_state,
)

SEMANTIC = {
    "evidence_bundle": validate_bundle,
    "decision": validate_decision,
    "trust_state": validate_trust_state,
}


def load(version, name):
    return json.loads(
        (
            INTERFACES / version / "examples"
            / f"{name}.example.json"
        ).read_text()
    )


def structural_errors(version, name, doc):
    schemas = {
        p.name.replace(".schema.json", ""):
        json.loads(p.read_text())
        for p in (
            INTERFACES / version / "schemas"
        ).glob("*.schema.json")
    }

    registry = Registry().with_resources([
        (s["$id"], Resource.from_contents(s))
        for s in schemas.values()
    ])

    validator = Draft202012Validator(
        schemas[name],
        registry=registry,
        format_checker=(
            Draft202012Validator.FORMAT_CHECKER
        ),
    )

    return list(validator.iter_errors(doc))


def evaluate(version, name, doc):
    errors = structural_errors(version, name, doc)

    if errors:
        return "REJECTED", "Schema"

    if version == "v0.2" and name in SEMANTIC:
        issues = SEMANTIC[name](doc)

        if issues:
            return "REJECTED", "Semantic"

    return "ACCEPTED", "None"


def conclusive(doc):
    return next(
        r for r in doc["rule_results"]
        if r["outcome"] in ("compliant", "violation")
    )


def failed_states(doc):
    states = conclusive(doc)["required_states"]
    assert states

    for state in states:
        state["status"] = "failed"


def unsupported_trust(doc):
    state = next(
        s for s in doc["states"]
        if s["state"] == "source_consistency"
    )

    assert state["evidence_refs"]

    state["status"] = "satisfied"
    del state["evidence_refs"]


def duplicate_rule(doc):
    doc["rule_results"].append(
        copy.deepcopy(doc["rule_results"][0])
    )


def contradictory_mission(doc):
    for rule in doc["rule_results"]:
        rule["outcome"] = "inconclusive"

    doc["mission_result"]["outcome"] = "compliant"


CASES = [
    (
        "G01", "decision",
        lambda d: conclusive(d).update(
            required_states=[]
        ),
        "REJECTED"
    ),
    (
        "G02", "decision",
        lambda d: conclusive(d).update(
            evidence_refs=[]
        ),
        "REJECTED"
    ),
    (
        "G03", "decision",
        failed_states,
        "REJECTED"
    ),
    (
        "G04", "trust_state",
        unsupported_trust,
        "REJECTED"
    ),
    (
        "G05", "decision",
        duplicate_rule,
        "REJECTED"
    ),
    (
        "G06", "evidence_bundle",
        lambda d: d["sources"][0].update(
            source_id="RUN-999:bin"
        ),
        "REJECTED"
    ),
    (
        "G07", "decision",
        contradictory_mission,
        "REJECTED"
    ),
    (
        "G08", "evidence_bundle",
        lambda d: d["sources"][0].pop(
            "controller_id"
        ),
        "REJECTED"
    ),
    (
        "G09", "decision",
        lambda d: d.update(variant="rule_only"),
        "ACCEPTED"
    ),
]

print("DroneGuard Interface Design Comparison")
print("Synthetic examples only")
print("v0.1: Schema")
print("v0.2: Schema + draft semantic checks")
print("=" * 85)

matched = {"v0.1": 0, "v0.2": 0}

for test_id, name, mutate, target in CASES:
    outcomes = {}

    for version in ("v0.1", "v0.2"):
        original = load(version, name)

        assert evaluate(
            version, name, original
        )[0] == "ACCEPTED", (
            f"Invalid positive control: "
            f"{version} {name}"
        )

        doc = copy.deepcopy(original)
        mutate(doc)

        assert doc != original, (
            f"No mutation: {version} {test_id}"
        )

        actual, layer = evaluate(
            version, name, doc
        )

        outcomes[version] = (actual, layer)

        matched[version] += int(actual == target)

    before, _ = outcomes["v0.1"]
    after, layer = outcomes["v0.2"]

    status = "PASS" if after == target else "FAIL"

    print(
        f"{test_id} | "
        f"Before: {before:8} | "
        f"After: {after:8} | "
        f"Layer: {layer:8} | "
        f"{status}"
    )

print("=" * 85)
print(f"Proposed targets: {len(CASES)}")
print(f"v0.1 matched: {matched['v0.1']}/9")
print(f"v0.2 matched: {matched['v0.2']}/9")
print("Scope: selected interface design constraints.")
print("No operational gap-closure claim.")

assert matched["v0.2"] == len(CASES)
