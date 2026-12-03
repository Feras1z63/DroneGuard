"""Compare baseline contract design targets in v0.2 and v0.3."""

import json
import copy
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent / "interfaces"


def load(version):
    root = ROOT / version

    schemas = {
        p.name.replace(".schema.json", ""):
        json.loads(p.read_text())
        for p in (root / "schemas").glob("*.schema.json")
    }

    registry = Registry().with_resources([
        (s["$id"], Resource.from_contents(s))
        for s in schemas.values()
    ])

    validator = Draft202012Validator(
        schemas["baseline_result"],
        registry=registry,
        format_checker=Draft202012Validator.FORMAT_CHECKER
    )

    example = json.loads(
        (root / "examples/baseline_result.example.json").read_text()
    )

    return validator, example


def unscoped_observation(doc):
    doc["rule_outputs"].append({
        "output_kind": "observation",
        "original_output": "Synthetic general observation"
    })


def failed_execution(doc):
    doc["execution_status"] = "failed"
    doc["execution_reason"] = "Synthetic parser failure"
    doc["rule_outputs"] = []


def unavailable_execution(doc):
    doc["execution_status"] = "unavailable"
    doc["execution_reason"] = "Synthetic unavailable tool"
    doc["rule_outputs"] = []


def failed_with_verdict(doc):
    doc["execution_status"] = "failed"
    doc["execution_reason"] = "Synthetic failure"


def unscoped_decision(doc):
    del doc["rule_outputs"][0]["rule_id"]


def observation_with_verdict(doc):
    doc["rule_outputs"].append({
        "rule_id": "altitude",
        "output_kind": "observation",
        "original_output": "Synthetic observation",
        "baseline_decision": "compliant"
    })


cases = [
    ("Control", lambda d: None, True),
    ("G17-A General observation", unscoped_observation, True),
    ("G17-B Decision without rule", unscoped_decision, False),
    ("G17-C Observation with verdict", observation_with_verdict, False),
    ("G18-A Failed execution", failed_execution, True),
    ("G18-B Unavailable tool", unavailable_execution, True),
    ("G18-C Failed with verdict", failed_with_verdict, False),
]

versions = {v: load(v) for v in ("v0.2", "v0.3")}
scores = {v: 0 for v in versions}

print("Baseline Interface Comparison")
print("Synthetic design probes, not operational experiments")
print()

print(f"{'Test':38} {'v0.2':10} {'v0.3':10} Expected")
print("-" * 75)

for name, mutate, expected in cases:
    outcomes = []

    for version, (validator, example) in versions.items():
        doc = copy.deepcopy(example)
        mutate(doc)
        accepted = validator.is_valid(doc)

        scores[version] += int(accepted == expected)
        outcomes.append("Accepted" if accepted else "Rejected")

    target = "Accepted" if expected else "Rejected"

    print(
        f"{name:38} {outcomes[0]:10} "
        f"{outcomes[1]:10} {target}"
    )

print()

for version, score in scores.items():
    print(f"{version}: {score}/{len(cases)} design targets matched")

assert scores["v0.3"] == len(cases)

print("PASS: All v0.3 comparison targets matched")
