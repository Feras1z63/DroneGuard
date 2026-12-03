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

The A4 interface draft passed 17/17 tests.
All 13 generated JSON files were reproduced
with unchanged SHA-256 hashes.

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
- SM: Mission Planner output extraction.
- MQ: Baseline adapters, metrics and ablation.

## 5. A5 Minimum Working Scope

- Telemetry recording with receive timestamps.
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

MQ's Rev1 evaluation plan lists rule-only,
integrity-only, cross-log-only and full variants.

The architecture currently lists three variants.
The team must reconcile this before implementation.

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
