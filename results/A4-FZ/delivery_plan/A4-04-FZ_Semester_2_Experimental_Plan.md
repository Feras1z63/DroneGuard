# DroneGuard - Semester 2 Experimental Plan

Owner: Feras Alzahrani
Date: 2026-12-03
Status: Draft - Team Review Required

## 1. Research Objective

Evaluate whether trust-aware verification
reduces unsupported conclusive decisions
compared with a single-log rule checker
while maintaining useful decision coverage.

Evaluate other baseline tools only on
their supported capabilities.

## 2. Relationship to Semester 1

A3 established component-level feasibility
using four official flights and five test cases.

A5 will implement an integrated prototype
and conduct a limited held-out pilot.

Semester 2 will extend this work into
a larger controlled benchmark and additional
security and system-level tests.

## 3. Experimental Environment

- ArduPilot SITL simulation.
- Recorded BIN, TLOG and JSONL evidence.
- Approved mission rules.
- Pinned software versions and configurations.
- Recorded input hashes and run identifiers.
- Separate development and evaluation datasets.

SIM ground truth is used only for evaluation,
never as an input to DroneGuard decisions.

## 4. Core Experimental Matrix

The following matrix expands the original
A2 nine-group plan into eleven explicit scenarios.

| ID | Scenario | Proposed cases | Expected behaviour |
|---|---|---:|---|
| E01 | Normal mission | 3 | Compliant with sufficient eligible evidence |
| E02 | Altitude violation | 3 | Violation with eligible breach evidence |
| E03 | Geofence violation | 3 | Violation with eligible breach evidence |
| E04 | Operating-time violation | 3 | Violation with verified time evidence |
| E05 | Pre-signing modification | 3 | Inconclusive if material conflict remains |
| E06 | Post-signing modification | 3 | Integrity Failed for affected evidence |
| E07 | Missing evidence | 3 | Decision depends on remaining evidence |
| E08 | Missing hash reference | 3 | Integrity Unknown |
| E09 | Invalid signature | 3 | Integrity Failed |
| E10 | GPS/EKF anomaly | 3 | Assess measurement eligibility |
| E11 | Shared-controller error | 3 | Measure residual decision errors |
| Total | Core evaluation cases | 33 | |

The proposed count is 33 evaluation cases.
Some evidence-security cases can use derived
copies of independently collected flight records.

Derived cases are not independent flights.
Record parent flight IDs and actual counts.

Based on MJ's 3 December dataset proposal,
the core benchmark comprises:

| Scenario | New parent flights | Derived cases |
|---|---:|---:|
| E01 | 3 | 0 |
| E02 | 3 | 0 |
| E03 | 3 | 0 |
| E04 | 3 | 0 |
| E05 | 0 | 3 |
| E06 | 0 | 3 |
| E07 | 0 | 3 |
| E08 | 0 | 3 |
| E09 | 0 | 3 |
| E10 | 3 | 0 |
| E11 | 3 | 0 |
| Total | 18 | 15 |

Proposed evaluation workload:
- 18 new SITL parent flights.
- 15 derived evidence bundles.
- 33 core evaluation cases.
- 132 variant-case executions across B0-B3.
- Up to 396 rule instances if all three rules
  are scheduled for every variant-case pair.

Derived cases retain their parent flight ID
and remain within the same dataset split.

A5 pilot data are separate from the final
Semester 2 held-out benchmark.

The feasibility of E10 and E11 independent
captures requires confirmation.

All counts remain subject to team approval.

## 5. Additional Security Tests

| ID | Test | Expected behaviour |
|---|---|---|
| E12 | Timestamp inconsistency | Failed or Unknown according to available clock evidence |
| E13 | Evidence from another flight | Reject mismatched mission or run binding |
| E14 | Unauthorized rule changes | Reject unverified mission rules |
| E15 | Untrusted signing key | Reject untrusted signatures |
| E16 | Key rotation and revocation | Apply the documented key policy |

Each security test should include a valid
control and an invalid or missing-evidence case.

Use synthetic evidence and test keys.

An integrity failure does not automatically
determine the mission outcome. Evaluate the
remaining eligible evidence for each rule.

## 6. System-Level Tests

### E17 - API Access and Audit Logs

Verify authorized and unauthorized requests,
evidence access permissions and audit records.

Expected result:
Unauthorized access is rejected and relevant
access events are recorded.

### E18 - Dashboard and Alerts

Compare displayed decisions, reasons and
evidence references with backend outputs.

Expected result:
The dashboard accurately represents the
verification output and distinguishes warnings
from conclusive decisions.

### E19 - Ablation Study

Evaluate four proposed variants:

- Rule-only.
- Integrity-only.
- Cross-log-only.
- Full DroneGuard.

Use identical evaluation inputs and rule limits.
Document the enabled and disabled checks.

Compare decision coverage, correctness and
unsupported conclusive decisions.

### E20 - Performance and Scalability

Measure processing time and resource usage
across three proposed evidence-size levels.

Repeat processing-time measurements ten times
per configuration on the same benchmark computer.

Report mean, median and maximum processing time,
alongside evidence size and resource usage.

### E21 - Independent Reproduction

Reproduce the final benchmark on a separate
team member's computer using documented
installation instructions and pinned dependencies.

Compare decisions, reason codes and metrics.

Ignore documented nondeterministic metadata,
such as execution timestamps, when comparing
semantic outputs.

## 7. Baselines

- Mission Planner.
- GRYPHON.
- Single-log rule checker.

Record baseline warnings and observations
separately from actual compliance decisions.

Use identical evidence inputs where applicable.

N/A means the capability is unsupported.
Insufficient Data means the required input
is missing or inadequate for a supported check.
Inconclusive is a DroneGuard decision outcome.

Do not convert warnings into compliance
decisions without a defined evaluation policy.

## 8. Evaluation Metrics

Use the eight metrics proposed in A2:

1. Anomaly detection rate.
2. False-positive rate.
3. False Compliant decision rate.
4. False Violation decision rate.
5. Inconclusive rate.
6. Decision coverage.
7. Unsupported conclusive decision rate.
8. Processing time.

Report raw counts and denominators.

Assess decision correctness against
simulator ground truth.

Assess evidence support against independently
specified eligibility requirements.

Record unsupported baseline capabilities
separately from missing data.

MQ's Rev3 protocol proposes the eight metrics
and their denominators.

Use U/N as the primary unsupported conclusive
decision rate, with raw U and U/(C+V) reported
alongside decision coverage.

Keep insufficient data, unsupported capabilities
and execution failures separate.

Compare paired variants on identical scheduled
rule instances. Report results by scenario and
rule, accounting for related parent-flight cases.

Final metric conventions require team approval.

## 9. Experimental Procedure

1. Define the scenario and expected outcome.
2. Define evidence eligibility before testing.
3. Collect or prepare the evaluation evidence.
4. Record configuration and evidence hashes.
5. Run applicable baselines and DroneGuard.
6. Preserve raw outputs and reason codes.
7. Compare outcomes against ground truth.
8. Calculate metrics and record failures.

Freeze thresholds, variant definitions and
evaluation policies before held-out testing.

Do not tune the system using held-out results.

If policy changes are required, report the
original results separately and evaluate the
revised system on fresh held-out cases.

## 10. Proposed Acceptance Criteria

- Zero unsupported conclusive decisions is
  the target for the defined test scenarios,
  not an assumed result.

- Full DroneGuard should produce fewer
  unsupported conclusions than the rule-only
  control without unacceptable coverage loss.

- Valid integrity controls should pass.

- Invalid signatures and mismatched protected
  evidence should be rejected.

- Every conclusive decision should include
  relevant evidence references.

- Independent reproduction should preserve
  semantic decisions and reported counts.

The team will approve numerical coverage,
correctness and performance targets before
the final evaluation.

A failed criterion must be reported.
It must not be removed after testing.

## 11. Required Experimental Evidence

For each test, preserve:

- Scenario ID and parent flight ID.
- Expected result and evidence requirements.
- Input hashes and software versions.
- Commands and configuration.
- Actual output and reason codes.
- Ground truth and metric contribution.
- Contributor and reviewer.
- Deviations and limitations.

## 12. Known Limitations

- Shared-controller data is not independent
  physical evidence.
- Signing does not establish pre-signing truth.
- SITL results do not establish real-world
  drone or radio performance.
- Derived evidence cases may be correlated.
- Benchmark size limits statistical conclusions.

## 13. Pending Review

- MJ: flight counts, datasets and repetitions.
- SA: security controls and test assumptions.
- AH: rule eligibility and expected decisions.
- SM: baseline outputs and operator tests.
- MQ: metric formulas and ablation definitions.
- FZ: integration and full capstone roadmap.

All six members contribute across the domains.

This plan is proposed, not yet executed.
