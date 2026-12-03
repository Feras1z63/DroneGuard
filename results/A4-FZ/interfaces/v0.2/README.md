# DroneGuard Interfaces v0.2

Task: A4-02-FZ
Date: 2026-12-03
Status: Draft - Team Review Required

## 1. Purpose

Version 0.2 extends the original v0.1 interface
design with stronger structural constraints and
preliminary semantic validation.

The original v0.1 package remains unchanged.

This package is an A4 design-validation prototype,
not the integrated A5 operational system.

## 2. Interface Ownership

| Document | Producer | Consumer |
|---|---|---|
| mission_rules.json | AH / SA | C3, C4, C7 |
| manifest.json | SA - C2 | C3, C4, C5 |
| bundle.json | FZ - C3 | C4-C7, C9, C10 |
| trust_state.json | FZ / SA / MJ - C4-C6 | C7, C8, C10 |
| decision.json | AH - C7 | C8, C10 |
| baseline_result.json | SM - C9 | C10, C8 |

Component ownership represents coordination.
All team members contribute across technical domains.

MQ owns C10 evaluation coordination.

## 3. Improvements over v0.1

- Exact schema version validation.
- Nonempty evidence references for conclusive results.
- Supporting references for satisfied trust states.
- Explicit assessment scope.
- Measurement-specific consistency scope.
- Explicit authorized run identifiers.
- Threshold configuration references.
- Decision policy references.
- Explicit controller identity or unknown dependence.
- Four named ablation variants.
- Preliminary semantic validation.

## 4. Validation Pipeline

1. Structural validation.
2. Semantic consistency validation.
3. Context and cryptographic verification.
4. Trust assessment.
5. Evidence eligibility.
6. Rule decision and mission aggregation.
7. Auditable reporting.

Steps 1 and selected checks in step 2 are
demonstrated by this package.

The remaining stages require A5 implementation
and integration.

## 5. Semantic Validation Prototype

semantic_validation.py implements selected
document-level consistency checks:

- Source run identity.
- Duplicate source identifiers.
- Source type consistency.
- Duplicate and missing rule results.
- Empty required states in full conclusive results.
- Unsatisfied required states in full conclusions.
- Inconsistent compliant mission aggregation.
- Reversed record ranges.
- Reversed UTC intervals.
- Satisfied states with unknown assessment scope.

Run structural validation before semantic checks.

These checks do not establish cryptographic
integrity or actual evidence eligibility.

## 6. Proposed CLI

| Command | Component |
|---|---|
| dg record | C1 |
| dg seal | C2 |
| dg bundle | C3 |
| dg assess | C4-C6 |
| dg decide | C7 |
| dg report | C8 |
| dg baseline | C9 |
| dg evaluate | C10 |

Proposed decision variants:

- rule_only
- integrity_only
- cross_log_only
- full

These variant names are supported by the schema.
Their operational behaviour remains to be implemented.

## 7. Evidence and Trust Principles

Unknown is not Satisfied.

Unknown controller dependence does not
establish source independence.

A signed hash does not establish physical
measurement accuracy or pre-signing truth.

Assessment scope must not be extended beyond
the measurements and records actually assessed.

SIM ground truth is used exclusively for
evaluation and is not a verifier input.

## 8. Validation Results

Executed locally on 3 December 2026:

- Structural tests: 39/39 passed.
- Semantic tests: 14/14 passed.
- Combined suite: 53/53 passed.
- Nine design targets: 9/9 matched by v0.2.
- JSON regeneration: 13/13 unchanged file hashes.
- Post-regeneration retest: 53/53 passed.

The comparison uses equivalent synthetic
mutations on each version's examples.

v0.1 uses structural validation.
v0.2 uses structural and draft semantic validation.

Raw evidence and comparison scripts are available
in ../../design_review/.

## 9. Reproduction

From this directory:

python3 build_interfaces.py
python3 -m pytest tests/ -v

From the repository root:

python3 results/A4-FZ/design_review/compare_interfaces.py

Dependencies are documented in the existing
A4-02-FZ requirements evidence.

## 10. Open Design Decisions

Before freezing the interfaces:

- Approve the five trust-state definitions.
- Approve per-rule eligibility requirements.
- Finalize measurement and time scopes.
- Finalize threshold values and reason codes.
- Define mission aggregation for all outcome combinations.
- Define ablation-specific requirements.
- Define canonical policy serialization.
- Define trusted public-key provisioning.
- Agree on appropriate evidence reference types.
- Reconcile C9 adapter fixtures with v0.2.

## 11. A5 Integration Requirements

- Cross-document mission and run binding.
- Verify actual evidence and configuration hashes.
- Verify signatures using independently trusted keys.
- Validate evidence paths inside authorized run directories.
- Validate references against actual source records.
- Verify assessment provenance and configuration.
- Enforce the approved per-rule eligibility policy.
- Handle incomplete and inconsistent evidence safely.
- Integrate structural and semantic checks into the CLI.
- Produce traceable decisions and static reports.

## 12. Semester 2

Reuse these interfaces for the planned REST API,
live dashboard and expanded experimental evaluation.

Semester 2 implementation is outside the
current A4 design-validation scope.

## 13. Limitations

All examples are synthetic.

Supporting references and configuration hashes
in examples are illustrative, not verified artifacts.

The semantic prototype is not a complete validator.

The tests do not demonstrate operational security,
mission decision accuracy or improvement against
external baseline tools.

Final approval remains pending team review.
