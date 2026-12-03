# DroneGuard - Interface Design Gap Assessment

Date: 2026-12-03
Owner: Feras Alzahrani
Task: A4-02-FZ
Status: Experimental findings - proposed remediation
Reference implementation: interfaces/v0.1
Base commit: 54cb4e2

## 1. Objective

Identify limitations in the current interface design
before freezing the architecture and implementing
the integrated A5 prototype.

## 2. Method

Use the existing synthetic JSON examples as
schema-valid positive controls.

Create modified copies in memory and evaluate
them using the existing JSON Schema validators.

Confirm that every mutation changes its input.

Original schemas, examples and flight evidence
remain unchanged.

## 3. Results

- Original regression tests: 17/17 passed.
- Design gap probes completed: 9/9.
- Positive controls: 9/9 schema-valid.
- Undesired representations accepted: 8.
- Requested ablation variant unsupported: 1.
- Probe script exit code: 0.

| ID | Finding | Actual | Proposed target |
|---|---|---|---|
| G01 | Conclusive result with empty required states | Accepted | Reject for full variant |
| G02 | Conclusive result with empty evidence references | Accepted | Reject |
| G03 | Conclusive result with failed required states | Accepted | Prevent unsupported conclusion |
| G04 | Satisfied state without evidence references | Accepted | Require supporting references |
| G05 | Duplicate rule result | Accepted | Reject |
| G06 | Source from another run | Accepted | Reject mismatched binding |
| G07 | Compliant mission with all rules inconclusive | Accepted | Reject inconsistent aggregation |
| G08 | Missing controller identifier | Accepted | Reject or represent unknown dependence |
| G09 | Rule-only ablation variant | Rejected | Support explicit variant |

## 4. Additional Observation

The original trust-state example contains three
satisfied states without evidence references:

- Integrity.
- Temporal coverage.
- Measurement quality.

The first saved G04 probe did not modify its input
because the targeted state already lacked references.

The mutation assertion correctly stopped execution.

G04 was corrected to modify a state containing
evidence references, and all nine probes completed.

## 5. Proposed Remediation

### A4 Interface Design

- G01: Define variant-specific required-state constraints.
- G02: Require nonempty evidence references
  for conclusive rule results.
- G04: Define appropriate supporting references
  for satisfied trust assessments.
- G08: Represent source dependence explicitly.
  Unknown dependence must not imply independence.
- G09: Add rule_only to the ablation interface.

### A5 Semantic Validation and Decision Engine

- G03: Enforce relevant trust requirements
  using verified assessments and the decision policy.
- G05: Enforce one result per configured mission rule.
- G06: Validate mission, run, policy and evidence binding.
- G07: Compute mission aggregation from rule outcomes.

### Additional Design Requirements

- Bind thresholds to a versioned configuration hash.
- Specify assessment scope by measurement and time.
- Distinguish collection, receive and signing times.
- Define canonical policy serialization.
- Obtain the trusted public key independently
  of the evidence bundle.

These additional requirements were identified
through design review and were not individually
tested by the nine probes.

## 6. Validation Layers

Structural validation checks document structure.

Semantic validation checks relationships between
documents, evidence references and configurations.

Trust assessment evaluates the evidence.

The decision engine determines whether eligible
evidence supports each rule outcome.

Passing structural validation alone must never
authorize a conclusive mission decision.

## 7. Acceptance and Follow-up

Retain the original v0.1 assessment as a baseline.

After team approval, introduce revised interfaces
and regression tests for the applicable constraints.

Test cross-document relationships and decision
conditions during A5 integration.

Extend testing during Semester 2 using the
controlled benchmark and independent reproduction.

## 8. Limitations

These findings concern schema-level representations.

They do not demonstrate operational vulnerabilities
or actual false mission decisions.

The targets require team approval.

The nine probes do not measure detection accuracy,
security effectiveness or real-world performance.

No claim of gap closure is made.

## 9. Reproduction

From repository root:

python3 results/A4-FZ/design_review/design_gap_probes.py

python3 -m pytest results/A4-FZ/interfaces/v0.1/tests/ -q

Raw probe output:
Design_Gap_Probe_Results.txt
