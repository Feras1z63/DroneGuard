"""DroneGuard v0.1 design gap assessment.

Synthetic examples only.
This script does not modify schemas or original evidence.
"""

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(ROOT / "interfaces/v0.1/tests")
)

from test_schema_rules import example, errors

def conclusive(doc):
    return next(
        r for r in doc["rule_results"]
        if r["outcome"] in ("compliant", "violation")
    )

def failed_state(doc):
    states = conclusive(doc)["required_states"]
    assert states, "Expected nonempty initial trust states"

    for state in states:
        state["status"] = "failed"

def unsupported_trust(doc):
    state = next(
        s for s in doc["states"]
        if s.get("evidence_refs")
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
        "Conclusive with empty trust states",
        lambda d: conclusive(d).update(required_states=[]),
        "REJECTED"
    ),
    (
        "G02", "decision",
        "Conclusive with empty evidence references",
        lambda d: conclusive(d).update(evidence_refs=[]),
        "REJECTED"
    ),
    (
        "G03", "decision",
        "Conclusive with failed required states",
        failed_state,
        "REJECTED"
    ),
    (
        "G04", "trust_state",
        "Satisfied without evidence references",
        unsupported_trust,
        "REJECTED"
    ),
    (
        "G05", "decision",
        "Duplicate rule result",
        duplicate_rule,
        "REJECTED"
    ),
    (
        "G06", "evidence_bundle",
        "Source belonging to another run",
        lambda d: d["sources"][0].update(
            source_id="RUN-999:bin"
        ),
        "REJECTED"
    ),
    (
        "G07", "decision",
        "Compliant mission with inconclusive rules",
        contradictory_mission,
        "REJECTED"
    ),
    (
        "G08", "evidence_bundle",
        "Missing controller identifier",
        lambda d: d["sources"][0].pop(
            "controller_id", None
        ),
        "REJECTED"
    ),
    (
        "G09", "decision",
        "Rule-only ablation variant",
        lambda d: d.update(variant="rule_only"),
        "ACCEPTED"
    ),
]

print("DroneGuard v0.1 Design Gap Assessment")
print("Synthetic examples only")
print("Targets are proposed design requirements.")
print("=" * 65)

gaps = 0

for test_id, schema, description, mutate, target in CASES:

    original = example(schema)
    assert not errors(schema, original), (
        f"Invalid positive control: {schema}"
    )

    doc = copy.deepcopy(original)
    mutate(doc)

    assert doc != original, (
        f"Mutation did not change input: {test_id}"
    )

    result = errors(schema, doc)
    actual = "REJECTED" if result else "ACCEPTED"

    gap = actual != target
    gaps += int(gap)

    print(f"\n{test_id}: {description}")
    print(f"  Positive control: PASS")
    print(f"  Actual schema result: {actual}")
    print(f"  Proposed system target: {target}")
    print(f"  Design gap: {'YES' if gap else 'NO'}")

    if result:
        print(f"  Reason: {result[0].message}")

print("\n" + "=" * 65)
print(f"Probes completed: {len(CASES)}")
print(f"Gaps against proposed targets: {gaps}")
print("Scope: schema-level assessment only.")
print("No operational security or compliance claims.")
