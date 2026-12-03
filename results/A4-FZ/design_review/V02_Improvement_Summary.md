# DroneGuard v0.2 - Design Improvement Summary

Date: 2026-12-03
Task: A4-02-FZ
Status: Draft for team review
Baseline commit: 10f40e5

## 1. Development Stages

P1 - Version isolation.
P2 - Evidence traceability.
P3 - Assessment scope.
P4 - Context and configuration requirements.
P5 - Preliminary semantic validation.
P6 - Before/after experimental comparison.

## 2. Measured Results

| Measure | Result |
|---|---|
| Original v0.1 regression suite | 17/17 |
| v0.2 structural tests | 39/39 |
| v0.2 semantic tests | 14/14 |
| v0.2 combined suite | 53/53 |
| v0.1 proposed target matches | 0/9 |
| v0.2 proposed target matches | 9/9 |
| Regenerated JSON hashes unchanged | 13/13 |
| Post-regeneration retest | 53/53 |

The nine comparison cases are selected
design constraints, not mission accuracy metrics.

## 3. Remediation Results

| Gap | Demonstrated control | Remaining requirement |
|---|---|---|
| G01 | Nonempty required states in full decisions | Verify policy completeness |
| G02 | Nonempty decision evidence references | Verify actual supporting records |
| G03 | Required states must be satisfied in full conclusions | Verify assessments and eligibility |
| G04 | References required for satisfied states | Validate appropriate supporting artifacts |
| G05 | Duplicate rule results detected | Integrate with approved rules |
| G06 | Source/run identifier mismatch detected | Verify signed cross-document binding |
| G07 | Contradictory compliant mission detected | Complete aggregation policy |
| G08 | Controller field required; null allowed | Establish actual source dependence |
| G09 | Rule-only variant accepted | Implement ablation behaviour |

## 4. Additional Design Observations

| Gap | Current status |
|---|---|
| G10 - Configuration references | Structural support added |
| G11 - Authorized run list | Structural support added |
| G12 - Evidence record precision | Partially addressed through explicit scope |
| G13 - Signature verification | Pending A5 integration |
| G14 - Safe evidence path resolution | Pending A5 integration |
| G15 - Exact schema version | Tested in v0.2 |
| G16 - Canonical serialization | Pending team decision |

## 5. Next Milestones

A4:
Review interfaces, trust conditions, evidence
references and the complete decision policy.

A5:
Integrate validation, cryptographic checks,
trust assessment and decision logic into the
working prototype.

Semester 2:
Complete the system and execute the expanded
benchmark, security tests and independent
reproduction.

## 6. Scientific Limitations

The original and revised examples are version-specific.

The same mutation scenarios are used where applicable,
but the comparison does not use byte-identical documents.

The revised pipeline includes semantic validation;
therefore this is not a schema-only comparison.

Positive controls establish acceptance by the
tested validators, not operational trustworthiness.

The results do not establish complete gap closure,
physical accuracy or external baseline superiority.

## 7. Evidence

- compare_interfaces.py
- Interface_Comparison_Results.txt
- V02_Validation_Results.txt
- V02_before.sha256
- V02_Reproducibility_Results.txt
- V02_Retest_Results.txt

All findings are subject to team review.
