# DroneGuard - Full Capstone Roadmap

Owner: Feras Alzahrani
Date: 2026-12-03
Status: Draft - Team Review Required

## 1. Overall Capstone Objective

DroneGuard aims to improve mission verification
by assessing evidence trust before making
mission compliance decisions.

The final system will evaluate three rules:

- Maximum altitude.
- Geofence boundary.
- Permitted operating time.

The main research objective is to reduce
unsupported conclusive decisions while
maintaining useful decision coverage.

## 2. Semester 1 - Completed Work

### A1 and A2

- Defined the research problem.
- Reviewed existing monitoring and forensic tools.
- Identified the proposed research contribution.
- Developed the preliminary evaluation protocol.

### A3

- Completed four official SITL flights.
- Evaluated five test cases, including TC5.
- Reproduced GRYPHON and single-log results.
- Matched 3,081 overlapping telemetry samples.
- Completed five cryptographic feasibility tests.
- Documented evidence integrity and data limitations.

These results demonstrate component feasibility,
not integrated DroneGuard effectiveness.

### A4 - Current Design Progress

- Architecture v4 prepared and reproduced.
- Interface v0.3 design validation: 69/69 tests.
- Nine v0.2 and seven v0.3 selected comparison targets matched.
- Thirteen regenerated JSON hashes unchanged.
- Component review covering C1-C10.
- Forty proposed component acceptance checks.
- Reviewed MJ, SM and MQ design contributions.

These are design and feasibility achievements,
not integrated operational results.

## 3. Semester 1 - Remaining Work

### A4: Detailed Design

- Finalize the system architecture.
- Define five explicit evidence trust states.
- Specify evidence eligibility for each rule.
- Finalize file interfaces and reason codes.
- Define evaluation metrics and baselines.
- Prepare the experimental plan for both semesters.

### A5: Integrated Prototype

Implement a minimum working pipeline:

1. Record telemetry.
2. Preserve and sign evidence.
3. Verify evidence integrity.
4. Assess relevant trust states.
5. Evaluate mission rules.
6. Generate decisions and evidence references.
7. Produce a static report.
8. Compare results with applicable baselines.

Use A3 evidence for development and calibration.

The proposed A5 held-out pilot comprises:
- Six new parent flights.
- Four derived evidence bundles.
- Ten evaluation cases.
- Forty internal variant-case executions.

Final counts require team approval.

Basic mission/run/policy binding and required
GPS/EKF field preservation belong to A5.

Expected outputs:

- Working prototype.
- Source code and pinned dependencies.
- Raw experimental results.
- Baseline and ablation comparisons.
- Reproduction instructions.
- Known limitations and Semester 2 handover.

## 4. Semester 2 - System Development

### Phase 1: Prototype Stabilization

- Reproduce the Semester 1 prototype.
- Resolve documented integration issues.
- Improve automated testing.
- Confirm the experimental environment.

### Phase 2: System Completion

- Implement REST API services.
- Develop the live operator dashboard.
- Implement evidence access and audit logging.
- Improve collection-time verification.
- Develop secure key management.
- Strengthen existing mission/run/policy binding.
- Improve missing-data and discrepancy handling.

### Phase 3: Experimental Preparation

- Define the final dataset and test matrix.
- Establish expected outcomes and evidence eligibility.
- Validate baseline configurations.
- Separate calibration and evaluation datasets.
- Freeze thresholds and evaluation policies.
- Record the final experiment protocol.

### Phase 4: Full Experimental Evaluation

Proposed core benchmark:
- 18 fresh parent flights.
- 15 derived evidence bundles.
- 33 core cases across E01-E11.
- 132 internal variant-case executions.

Additional E12-E21 security and system tests
are scheduled separately.

Counts and acceptance limits remain proposed.

- Evaluate normal and violating missions.
- Evaluate incomplete and inconsistent evidence.
- Test cryptographic security controls.
- Test collection-time and evidence binding.
- Evaluate navigation measurement errors.
- Conduct ablation experiments.
- Measure processing time and resource usage.
- Repeat experiments in an independent environment.

### Phase 5: Final Capstone Delivery

- Analyze and document experimental results.
- Compare DroneGuard with existing tools.
- Report security and operational limitations.
- Complete the final system demonstration.
- Deliver the source code and experimental evidence.
- Provide reproducible installation and test procedures.

## 5. Final Evaluation Strategy

DroneGuard will be compared with:

- Mission Planner.
- GRYPHON.
- Single-log rule checker.

Each baseline will be evaluated only on
its supported capabilities.

The planned ablation variants are:

- Rule-only.
- Integrity-only.
- Cross-log-only.
- Full DroneGuard.

The exact variant definitions require approval
before implementation and evaluation.

SIM ground truth is reserved for evaluation.

## 6. Final Success Criteria

The final evaluation should demonstrate:

- Fewer unsupported conclusive decisions.
- Correct decisions when evidence is sufficient.
- Appropriate Inconclusive decisions.
- Detection of supported integrity failures.
- Traceable decisions and supporting evidence.
- Useful decision coverage.
- Reproducible experimental results.

Numerical acceptance criteria will be defined
before held-out evaluation.

Negative results and limitations will be reported.

## 7. Team Responsibilities

All six members participate in development,
security, data collection, decision logic,
operator reporting and experimental evaluation.

Domain leads coordinate work rather than
holding exclusive ownership of components.

Individual contributions will be documented
through code commits, tests and review records.

## 8. Scope Boundaries

- No claim of independent physical truth
  from shared-controller measurements.
- No claim that signing detects manipulation
  performed before evidence preservation.
- No claim of real-world GPS spoofing detection.
- No claim of improved performance until tested.

## 9. Instructor Feedback Traceability

F1: Explicit trust states for each evidence source.

F2: Evidence eligibility and separation of
warnings, integrity and measurement agreement.

F3: Reproducible pilot and full benchmark
demonstrating whether DroneGuard improves
evidence-supported mission verification.

The detailed Semester 2 experimental plan
will define scenarios, repetitions, metrics,
expected outcomes and acceptance criteria.
