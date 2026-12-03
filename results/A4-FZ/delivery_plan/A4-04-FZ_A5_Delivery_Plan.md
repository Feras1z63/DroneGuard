# A4-04-FZ - A5 Delivery Plan

Owner: Feras Alzahrani
Date: 2026-12-03
Status: Draft - Team Review Required

## 1. Objective

Our goal is to build and evaluate a working
end-to-end DroneGuard prototype by 12 December.

We will reuse our A3 scripts where possible
and develop the missing trust-aware verification
and decision-making functions.

## 2. Existing Work

The repository already contains:

- scripts/record_telemetry.py (45 lines)
- scripts/a3_file_manifest.py (22 lines)
- scripts/align_timestamps.py (173 lines)
- scripts/a3_sim_ground_truth.py (89 lines)
- scripts/single_log_check.py (253 lines)

These scripts provide a starting point.
Their compatibility with A5 must be tested.

The original v0.1 interface draft passed 17/17 tests.

The v0.2 design-validation package (25f6f01)
achieved:
- 39/39 structural tests.
- 14/14 semantic tests.
- 53/53 combined tests.
- 9/9 selected design comparison targets.
- 13/13 unchanged regenerated JSON hashes.

These results demonstrate design-validation
improvements, not operational system effectiveness.

## 3. Team Working Model

Each member leads one technical domain but
also contributes to the other five domains.

A domain lead coordinates development,
integration, testing and documentation.

Domain leadership does not mean exclusive
ownership of the work.

Every member must make identifiable code
contributions and participate in shared tests,
integration, review and documentation.

## 4. Shared Technical Responsibilities

### D1 - Architecture and Integration
Lead: FZ

- FZ: CLI and component integration.
- SA: Integrate signature verification.
- MJ: Integrate data and quality checks.
- AH: Integrate the decision engine.
- SM: Connect report generation to the CLI.
- MQ: Connect evaluation and baseline outputs.

### D2 - Evidence Security
Lead: SA

- FZ: Collection-time verification.
- SA: Evidence signing and integrity checks.
- MJ: Missing and incomplete evidence tests.
- AH: Test decision eligibility after trust failure.
- SM: Implement integrity result presentation.
- MQ: Evaluate the contribution of integrity checks.

### D3 - Data Collection and Experiments
Lead: MJ

- FZ: Improve the telemetry recorder.
- SA: Seal and verify collected evidence.
- MJ: Run SITL experiments and extract ground truth.
- AH: Prepare mission rules and expected outcomes.
- SM: Collect and process Mission Planner logs.
- MQ: Track test cases, repetitions and outputs.

### D4 - Trust and Decision Engine
Lead: AH

- FZ: Collection-time and consistency functions.
- SA: Integrity trust-state integration.
- MJ: Coverage and measurement-quality functions.
- AH: Eligibility, rule checks and aggregation.
- SM: Test decision output and report integration.
- MQ: Implement decision evaluation tests.

### D5 - Operator Report and Demonstration
Lead: SM

- FZ: CLI report integration.
- SA: Implement the evidence integrity section.
- MJ: Implement coverage and quality summaries.
- AH: Implement rule decisions and reason display.
- SM: Build and integrate the static HTML report.
- MQ: Implement baseline comparison summaries.

### D6 - Evaluation and Baselines
Lead: MQ

- FZ: Alignment and consistency evaluation.
- SA: Integrity verification experiments.
- MJ: Ground-truth extraction and flight data.
- AH: Decision correctness tests.
- SM: C9 baseline adapters and native output extraction.
- MQ: C10 evaluation harness, metrics and ablation.

## 5. A5 Minimum Working Scope

- Telemetry recording with receive timestamps.
- Preserve required GPS and EKF fields.
- Unique mission/run identity and recorder metadata.
- Controlled log closure and restart handling.
- Basic evidence-to-mission/run/policy binding.
- Signed mission rules and evidence manifest.
- File-based evidence storage.
- Integrity and trust-state assessment.
- Evidence eligibility and per-rule decisions.
- Static report with reasons and evidence.
- Baseline comparison and pilot evaluation.

The priority is one working integrated pipeline.
Advanced features must not delay this objective.

SIM ground truth is used only for evaluation.

## 6. Daily Schedule

### 7 December - Development
- Confirm interface version and dependencies.
- Assign concrete coding tasks.
- Start implementation and unit tests.
- Test integration using synthetic fixtures.

### 8 December - Integration
- Connect the minimum working pipeline.
- Run development tests using A3 data copies.
- Record integration problems and fixes.

### 9 December - Calibration
- Complete development tests.
- Review trust-state and decision behaviour.
- Freeze thresholds and decision policy.
- Commit the frozen configuration.

### 10 December - Held-out Experiments
- Collect the agreed held-out runs.
- Preserve original evidence and record hashes.
- Follow the approved run matrix.
- Record failures and actual repetition counts.

### 11 December - Evaluation
- Run DroneGuard and applicable baselines.
- Calculate metrics and ablation results.
- Preserve raw outputs.
- Complete results and limitations sections.

### 12 December - Submission
- Verify reproducibility and repository contents.
- Finalize the report and demonstration.
- Complete the restart checklist.
- Create the A5 submission tag.
- Complete individual A7 videos.

Report writing and video preparation begin
during development, not on the last day.

## 7. Evaluation Rules

- Use identical inputs where applicable.
- Pin baseline versions and configurations.
- Keep development and held-out data separate.
- Freeze thresholds before held-out evaluation.
- Preserve unsupported baseline capabilities as N/A.
- Report actual results, including failures.
- Never relax trust conditions to improve scores.

MQ's Rev3 evaluation plan defines four variants:

- B0: rule_only
- B1: integrity_only
- B2: cross_log_only
- B3: full

All four names are supported by the v0.2 schema.
Operational switch behaviour remains unimplemented.

All variants must use the same rule evaluator,
limits and predeclared case bundles.

Proposed common prerequisite:
verified mission policy and policy identity.

Exact variant requirements remain subject
to AH, MQ and team approval.

## 8. Contribution Tracking

For each contribution, record:

- Contributor and technical domain.
- Task description.
- Commit or pull request.
- Test result or evidence.
- Reviewer and review status.

Shared work is recorded once and linked to
the relevant domains.

Every member must understand the complete
pipeline and be able to explain their own code.

## 9. Risks and Fallbacks

- Late integration:
  Use synthetic fixtures for early module tests.

- Limited development time:
  Prioritize the minimum working pipeline.

- Insufficient clock evidence:
  Keep collection-time trust Unknown when required.

- Insufficient held-out runs:
  Follow the agreed minimum and report actual counts.

- Signing key exposure:
  Use test keys and do not commit private keys.

- Unsupported baseline capabilities:
  Report N/A rather than inventing decisions.

## 10. Pending Team Review

- Approve shared domain responsibilities.
- Confirm individual coding deliverables.
- Confirm MJ's dataset and run plan.
- Finalize the trust conditions and interfaces.
- Reconcile ablation variants with MQ and AH.
- Confirm held-out repetitions and stopping criteria.
- Confirm Semester 2 priorities.

No final assignments or thresholds are
approved by this draft.

## 11. Full Capstone Planning Update - 3 December

Following the instructor discussion on 3 December,
the delivery plan now extends across both semesters.

Related documents:

- [Full Capstone Roadmap](A4-04-FZ_Full_Capstone_Roadmap.md)
- [Semester 2 Experimental Plan](A4-04-FZ_Semester_2_Experimental_Plan.md)
- [Semester 2 Backlog](A4-04-FZ_Semester_2_Backlog.md)
- [Instructor Feedback](../instructor_feedback/Instructor_Feedback_2026-12-03.md)

The A5 pilot remains the Semester 1 priority.
The full benchmark and extended security tests
are planned for Semester 2.

Detailed scenarios, repetitions and acceptance
criteria remain subject to team approval.

## 12. Team Integration Update - 3 December

Status: Proposed for team review.

### A5 pilot dataset

Based on MJ's A4-12 and A4-20 drafts:

| Scenario | New parent flights | Derived cases |
|---|---:|---:|
| Normal | 2 | 0 |
| Altitude violation | 2 | 0 |
| Geofence violation | 1 | 0 |
| Operating-time violation | 1 | 0 |
| Missing coverage | 0 | 1 |
| Missing integrity reference | 0 | 1 |
| Relevant source discrepancy | 0 | 1 |
| Invalid signature | 0 | 1 |
| Total | 6 | 4 |

Proposed workload:
- 6 fresh SITL parent flights.
- 4 derived evidence bundles.
- 10 total pilot cases.
- 40 internal variant-case executions.
- 120 scheduled rule instances across four variants.
- Up to 400 timing attempts if all variant-case
  pairs receive ten timing repetitions.

Timing repetitions are not independent flights.

Geofence and operating-time scenarios each
have one proposed independent flight and
therefore support limited feasibility conclusions.

Keep A3 development evidence separate from
fresh A5 held-out parent groups.

### Recorder and trust integration

MJ's development audit reported:

- 1,547 matched EKF messages.
- EKF flags present in all matched TLOG records.
- EKF flags absent from corresponding JSONL records.

FZ has reviewed the reported specification but
has not independently rerun the raw TLOG audit.

A5 shall address this field-preservation gap
and test the recorder against same-run TLOG data.

Draft C5 candidates:
- Position gap: 750 ms.
- GPS status age: 3 seconds.
- EKF status age: 3 seconds.

The separate C6 alignment candidate is 150 ms.

Thresholds require calibration and approval
before held-out evaluation.

### Component acceptance

Use the component review matrix:

[Component Gap and Acceptance Matrix](../architecture/A4-01-FZ_Component_Gap_and_Acceptance_Matrix.md)

It defines 40 proposed acceptance checks
across components C1-C10.

Additional detailed test plans include:
- MJ: 19 proposed C5 test vectors.
- SM: 8 proposed A5 UI acceptance checks.
- SM: 6 baseline fixture checks and
  5 rejection checks previously reported passed.
- MQ: Rev3 metric and ablation protocol.

The component-level checks and member test
vectors may overlap and must not be counted
as independent executed tests.

### Evaluation and stopping

- Freeze case schedules and eligible rules.
- Freeze thresholds, policy and variant switches.
- Maintain separate evaluator-only references.
- Keep derived cases with their parent split.
- Record raw outputs before joining scoring labels.
- Preserve execution failures and exclusions.
- Stop after the agreed schedule is attempted.
- Do not tune using held-out results.
- Report planned and achieved counts separately.

Correct supported controls and useful coverage
must accompany any reduction in unsupported
conclusive decisions.

### Team input references

- [MJ C5 specification](https://drive.google.com/file/d/11FJhMKgwpXN51QExXBXnbeKS3-ulqchZ/view)
- [MJ A5 run matrix](https://drive.google.com/file/d/13r3zsmVlLTCDxn8mTULARDKmTGGZlwtV/view)
- [MJ S2 run matrix](https://drive.google.com/file/d/1PenO46-DyEuXVRJdaC2vYuVk2x_7K3FK/view)
- [MJ A4-20 handoff](https://drive.google.com/file/d/1vAVuqJjaHeHoNv28pdMoX2ZTIuGZo-aG/view)
- [MQ Rev3](https://github.com/Feras1z63/DroneGuard/tree/9f0212d/results/A4-MQ)
- [SM C8 design](https://github.com/Feras1z63/DroneGuard/pull/13)
- [SM C9 design](https://github.com/Feras1z63/DroneGuard/pull/12)
- [Interface v0.2](https://github.com/Feras1z63/DroneGuard/tree/25f6f01/results/A4-FZ/interfaces/v0.2)

The proposed workload and acceptance conditions
remain pending team approval.

## 13. Current A4 Design Snapshot

Current target architecture: v4 (d320a1f).
Current target interface contract: v0.3 (11a84a7).

Architecture validation:
- Six architecture file hashes verified.
- Two SVG diagrams reproduced identically.
- Both diagrams visually reviewed.

Interface validation:
- 69/69 structural and semantic tests passed.
- 7/7 selected baseline comparison targets matched.
- 13/13 regenerated JSON hashes unchanged.
- 69/69 tests passed after regeneration.
- Previous interface versions preserved.

Trust-state specification:
- Detailed C5 collection-time algorithm.
- Conservative timestamp uncertainty model.
- Detailed C6 consistency algorithm.
- Directional matching coverage.
- Threshold calibration procedure.
- 22 proposed time and consistency test cases.

Current references:

- [Architecture v4](../architecture/README.md)
- [Interfaces v0.3](../interfaces/v0.3/README.md)
- [Trust-state specification](../trust_states/A4-03-FZ_Trust_State_Design.md)

The v0.3 baseline contract addresses G17 and G18.
Operational adapter compatibility remains to
be verified during integration.

These are A4 design deliverables.
A5 implementation and calibration remain pending.
