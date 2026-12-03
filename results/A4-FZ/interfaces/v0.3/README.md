# DroneGuard Interfaces v0.3

Task: A4-02-FZ
Date: 2026-12-03
Status: Current A4 target interface design

## 1. Purpose

Version 0.3 extends v0.2 to resolve two
baseline integration gaps identified during
the review of SM's C9 adapter design.

Versions v0.1 and v0.2 remain unchanged.

This package is a design-validation prototype,
not an integrated operational system.

## 2. Interface Ownership

| Document | Producer | Consumer |
|---|---|---|
| mission_rules.json | AH / SA | C3, C4, C7 |
| manifest.json | SA - C2 | C3, C4, C5 |
| bundle.json | FZ - C3 | C4-C7, C9, C10 |
| trust_state.json | FZ / SA / MJ | C7, C8, C10 |
| decision.json | AH - C7 | C8, C10 |
| baseline_result.json | SM - C9 | C8, C10 |

MQ coordinates C10 experimental evaluation.
Component leads coordinate shared technical work.

## 3. G17 - General Observations

General forensic observations may omit rule_id.

Rule-specific observations may retain rule_id.

Warnings, decisions and not_applicable outputs
require a valid rule identifier.

Observations cannot carry baseline decisions.

## 4. G18 - Execution Status

The baseline result requires execution_status.

Allowed values:
- completed
- failed
- unavailable

Completed means that baseline execution and
normalisation produced a valid result.

Failed and unavailable results require an
execution_reason and an empty rule_outputs array.

Raw execution evidence may be referenced through
execution_artifact.

Execution failure is not equivalent to:
- An unsupported baseline capability.
- Insufficient data for a supported check.
- A DroneGuard Inconclusive decision.

Native output categories remain unchanged.

## 5. Version Migration

Version 0.3 uses schema_version 0.3.0-draft.

All schema identifiers reference v0.3.

Existing valid v0.2 baseline results require
explicit migration and execution-status assignment.

Do not assume completed when execution provenance
is missing or has not been established.

C8 and C9 fixtures require migration and
validation against the current contract.

## 6. Validation Results

Executed on 3 December 2026:

- Six synthetic document examples validated.
- 55 structural tests passed.
- 14 semantic tests passed.
- Combined test suite: 69/69 passed.
- All 53 inherited regression tests passed.
- All 16 additional tests passed.
- Baseline comparison targets:
  v0.2: 4/7; v0.3: 7/7.
- Versions v0.1 and v0.2 preserved unchanged.

These are selected design-validation results,
not operational detection accuracy measurements.

## 7. Reproduction

From this directory:

    python3 build_interfaces.py
    python3 -m pytest tests/ -v

From the repository root:

    python3 results/A4-FZ/design_review/compare_baseline_interfaces.py

Environment:
- Python 3.12.3
- jsonschema 4.23.0
- referencing 0.35.1
- pytest 8.3.4

Raw validation and reproducibility evidence:

    ../../evidence/A4-02-FZ_V03_*

## 8. Architecture and Implementation

Current target architecture:

    ../../architecture/architecture_v4_highlevel.pdf
    ../../architecture/architecture_v4_detailed.pdf

The four ablation variant identifiers remain:

- rule_only
- integrity_only
- cross_log_only
- full

Operational variant behaviour requires
implementation and verification during A5.

## 9. Remaining Operational Requirements

- Verify actual signatures using trusted keys.
- Verify evidence and configuration hashes.
- Enforce mission/run/policy binding.
- Resolve authorized paths and record references.
- Assess all five trust states.
- Enforce rule-specific evidence eligibility.
- Implement baseline adapters.
- Generate reports from actual backend outputs.
- Evaluate integrated behaviour on held-out cases.

## 10. Limitations

All examples and comparison probes are synthetic.

The validation suite does not establish
cryptographic security, physical measurement
accuracy or operational decision correctness.

The selected comparison targets do not measure
overall interface quality or baseline accuracy.

Numeric thresholds require calibration before
held-out evaluation.

Earlier design decisions and limitations remain
documented in v0.2 and the component gap matrix.
