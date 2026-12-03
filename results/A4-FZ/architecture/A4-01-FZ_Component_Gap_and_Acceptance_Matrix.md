# DroneGuard - Component Gap and Acceptance Matrix

Task: A4-01-FZ
Owner: Feras Alzahrani
Date: 2026-12-03
Status: Draft - Team Review Required

## 1. Purpose

Review existing implementation evidence,
identify component gaps, and define proposed
acceptance tests for A5 and Semester 2.

The matrix distinguishes existing capabilities,
design-validation results, planned implementation,
and future experimental validation.

No planned acceptance test is claimed as passed.

## 2. Existing Evidence

Reference snapshots:

- A3 submission: a3-submission
- Architecture v3: 668433b
- Trust-state design: 6722e59
- Full capstone roadmap: 54cb4e2
- Interface v0.2: 25f6f01
- SM baseline reproduction: 20f2b21
- SM baseline adapter design: d0eab03
- SM dashboard design: 7f866c6
- MQ evaluation protocol Rev3: 9f0212d
- MJ C5 specification and dataset drafts:
  Google Drive, 3 December 2026

Existing evidence supports component feasibility.
It does not establish integrated system effectiveness.

## 3. Component Review

### C1 - Telemetry Recorder

Existing:
- scripts/record_telemetry.py
- JSONL recording and receive timestamps.
- Position, heartbeat and GPS information.
- Sequence and receive-time observations.

Gaps:
- EKF message fields are not fully preserved.
- Run identity and recorder lifecycle metadata
  require improvement.
- Receive time is not necessarily measurement time.
- Sequence discontinuities alone do not prove loss.

MJ reported 1,547 matched EKF messages carrying
flags in TLOG and no corresponding flags in JSONL.
This audit has not been independently rerun by FZ.

A5:
- Define the recorder field contract.
- Preserve required GPS and EKF fields.
- Record mission/run identity and session metadata.
- Close and flush recordings before preservation.

Semester 2:
- Integrate live telemetry services.
- Improve interruption and recovery handling.

Proposed acceptance:
- C1-T01: All matched test EKF records preserve
  the required flags without value changes.
- C1-T02: Restart creates a distinct run identity
  and preserves earlier recording artifacts.
- C1-T03: Missing or malformed required fields
  are observable and never fabricated.

Coordination: FZ, MJ, SM.

### C2 - Evidence Preservation

Existing:
- scripts/a3_file_manifest.py
- results/A3-FZ-SF01/
- SHA-256 and Ed25519 feasibility evidence.

Gaps:
- Manifest generation and signing are not
  integrated into one operational workflow.
- Mission, run and policy binding require
  enforcement.
- Trusted key provisioning and canonical
  serialization require agreement.

A5:
- Preserve closed evidence files.
- Bind manifests to approved mission/run context.
- Sign using the approved test-key procedure.

Semester 2:
- Extend key lifecycle and access controls.
- Improve evidence storage and audit services.

Proposed acceptance:
- C2-T01: Manifest hashes match every protected
  file in the valid control bundle.
- C2-T02: The approved signature verifies against
  an independently trusted public key.
- C2-T03: Existing protected artifacts are not
  silently overwritten during preservation.

Coordination: SA, FZ, MJ.

### C3 - Interfaces and Evidence Management

Existing:
- results/A4-FZ/interfaces/v0.1/
- results/A4-FZ/interfaces/v0.2/
- 39 structural and 14 semantic tests passed.
- 13 generated JSON hashes reproduced unchanged.
- Nine selected design targets matched.

Gaps:
- Actual file and cross-document verification.
- Authorized path validation.
- Evidence reference resolution.
- Recorder field contract.
- Baseline execution-status representation.
- Non-rule-scoped forensic observations.

A5:
- Integrate schema and semantic validation.
- Resolve actual evidence and configuration files.
- Enforce mission/run/policy identity.
- Reject invalid paths and unresolved references.

Semester 2:
- Reuse approved contracts in REST services.
- Extend versioning and service integration.

Proposed acceptance:
- C3-T01: Existing 53-test suite remains passing
  after approved interface migration.
- C3-T02: Reject mismatched run or policy identity.
- C3-T03: Reject references outside authorized
  evidence directories.
- C3-T04: Reject nonexistent records and
  mismatched evidence/configuration hashes.

Coordination: FZ and all interface producers.

### C4 - Integrity Assessment

Existing:
- SF01 cryptographic feasibility checks.
- Draft integrity trust-state representation.

Gaps:
- Operational trust-state assessment.
- Trusted reference and key validation.
- Handling missing versus invalid evidence.

A5:
- Integrate actual signature and file verification.
- Return scoped integrity assessments with reasons.
- Keep missing evidence distinct from confirmed
  integrity failure.

Semester 2:
- Extended key, binding and policy tests.

Proposed acceptance:
- C4-T01: Valid protected evidence is Satisfied.
- C4-T02: Confirmed hash or signature mismatch
  is Failed under the approved policy.
- C4-T03: Missing trusted reference is Unknown
  when integrity cannot be established.
- C4-T04: Integrity failure alone does not
  automatically produce a mission Violation.

Coordination: SA, AH, FZ.

### C5 - Time, Coverage and Measurement Quality

Existing:
- FZ collection-time specification.
- MJ quality and coverage specification.
- MJ proposed 19 test vectors.

Gaps:
- Verified collection-time mapping.
- Reliable assessment of required intervals.
- GPS/EKF field availability and source mapping.
- Approved numeric thresholds and reason codes.

Draft threshold candidates:
- Position gap: 750 ms.
- GPS status age: 3 seconds.
- EKF status age: 3 seconds.
- GPS fix: approved moving 3D fix types.

These are candidates, not frozen thresholds.

A5:
- Implement scoped time, coverage and quality
  assessment using approved source mappings.
- Preserve separate Satisfied, Failed and Unknown
  outcomes and supporting references.

Semester 2:
- Strengthen clock verification.
- Extend navigation-quality evaluation.

Proposed acceptance:
- C5-T01: Verified time reference satisfies
  the approved uncertainty requirement.
- C5-T02: Missing time mapping remains Unknown.
- C5-T03: Confirmed clock contradiction fails.
- C5-T04: Execute the agreed MJ quality and
  coverage vectors, including boundary cases.
- C5-T05: Missing required EKF information does
  not produce Satisfied without eligible evidence.

Coordination: FZ, MJ, SA, AH.

### C6 - Cross-Source Consistency

Existing:
- scripts/align_timestamps.py
- results/A3-FZ-ALIGN-Official/
- 3,081 of 3,081 overlapping records matched.
- 8,987 total telemetry position records.
- Maximum observed time difference: 39.108 ms.
- Maximum observed MSL difference: 0.099963 m.

Gaps:
- Explicit clock mapping and overlap requirements.
- Position comparison and reference-frame checks.
- Measurement-specific assessment scope.
- Mapping pairwise findings to source eligibility.

A5:
- Reuse and extend timestamp alignment.
- Assess comparable measurements only.
- Record overlap and unresolved discrepancies.

The 150 ms alignment tolerance remains a draft.

Semester 2:
- Extend multi-source assessment and evaluation.
- Evaluate residual shared-controller limitations.

Proposed acceptance:
- C6-T01: Comparable aligned control data
  satisfies the frozen consistency profile.
- C6-T02: Confirmed relevant discrepancy fails.
- C6-T03: Insufficient overlap or incompatible
  measurement frames remain Unknown.
- C6-T04: Agreement is not reported as proof
  of independent physical accuracy.

Coordination: FZ, MJ, AH.

### C7 - Evidence Eligibility and Decisions

Existing:
- Draft rule-specific eligibility design.
- Decision interface and selected semantic checks.
- Existing A3 single-log checker as a comparator.

Gaps:
- Operational eligibility and rule evaluator.
- Outcome-specific coverage requirements.
- Mission aggregation and reason-code policy.
- Four operational ablation variants.

A5:
- Implement the shared rule evaluator.
- Apply approved rule-specific trust requirements.
- Return Compliant, Violation or Inconclusive.
- Preserve eligible/excluded evidence references.
- Implement four agreed variant configurations.

Semester 2:
- Extend decision validation and traceability.

Proposed acceptance:
- C7-T01: Reliable normal controls return
  correct supported Compliant decisions.
- C7-T02: Eligible breach evidence supports
  the correct Violation outcome.
- C7-T03: Insufficient required evidence or
  unresolved material conflict prevents an
  unsupported conclusive decision.
- C7-T04: Mission aggregation follows the
  approved policy for every outcome combination.

Coordination: AH, SA, MJ, FZ, MQ.

### C8 - Reports and Operator Interface

Existing:
- SM dashboard design at 7f866c6.
- Static HTML mockups and synthetic examples.
- Eight proposed A5 interface tests.

Gaps:
- Dynamic rendering of actual backend outputs.
- Migration from v0.1 examples to the
  approved interface version.
- Display of scoped trust and configuration
  references.

A5:
- Generate file-based static reports.
- Preserve actual backend decisions, reasons,
  assessments and evidence references.

Semester 2:
- Live dashboard and alert presentation.
- Authorized audit presentation.
- E18 and coordinated E17 interface checks.

Proposed acceptance:
- C8-T01: Pass all agreed applicable A5 UI tests.
- C8-T02: Zero semantic mismatches between
  tested backend decisions and displayed results.
- C8-T03: Missing assessments are not fabricated.
- C8-T04: Warnings remain distinct from decisions.

Coordination: SM, FZ, AH, SA.

### C9 - Baseline Adapters

Existing:
- A3 Mission Planner and GRYPHON evidence.
- scripts/single_log_check.py
- SM baseline reproduction at 20f2b21.
- SM adapter fixtures at d0eab03.
- Reported six fixture checks, five rejection
  checks and six v0.1 schema checks passed.

Gaps:
- Operational adapter implementation.
- Revalidation against approved interfaces.
- Unscoped forensic observations (G17).
- Separate execution failure status (G18).

A5:
- Preserve native baseline output meaning.
- Record input and output provenance.
- Integrate normalized results with C8 and C10.

Semester 2:
- Extend comparison and reproduction coverage.

Proposed acceptance:
- C9-T01: Reproduce approved fixture mappings.
- C9-T02: Preserve insufficient_data, N/A,
  warning, observation and decision categories.
- C9-T03: Failed execution is not converted
  into N/A or a fabricated verdict.
- C9-T04: The original A3 checker and baseline
  configurations remain unchanged.

Coordination: SM, MQ, FZ.

### C10 - Evaluation and Experimental Analysis

Existing:
- scripts/a3_sim_ground_truth.py
- MQ Evaluation Protocol Rev3.
- MQ four-variant ablation design.
- MJ proposed A5 and S2 case matrices.

Gaps:
- Integrated evaluation harness.
- Frozen case labels and eligibility adjudication.
- Metric computation and reproducibility.
- Numeric coverage and performance criteria.

A5:
- Evaluate a proposed 10-case pilot from six
  new parent flights and four derived bundles.
- Run four variants on identical case bundles.
- Preserve actual outputs and failed attempts.

Semester 2:
- Proposed 33 core cases from 18 new parent
  flights and 15 derived bundles.
- Complete E12-E21 security and system tests.

Proposed acceptance:
- C10-T01: Independently reproduce metric
  numerators and denominators from raw outputs.
- C10-T02: Keep derived cases grouped by parent.
- C10-T03: Ensure SIM truth is not consumed by
  the operational decision implementation.
- C10-T04: Preserve correct supported control
  decisions and report coverage with unsupported
  conclusive decision counts.
- C10-T05: Report failures and negative results
  without changing the frozen scoring policy.

Coordination: MQ, MJ and all component leads.

## 4. Integration Priority

A5 critical path:

C1 -> C2 -> C3 -> C4-C6 -> C7 -> C8

C9 supplies baseline results to C8 and C10.
C10 evaluates preserved outputs against
separate evaluator-only reference labels.

Basic mission/run binding is an A5 requirement.
Semester 2 extends it rather than introducing
the requirement for the first time.

## 5. Acceptance Evidence

For every executed test record:

- Test ID and component.
- Software and configuration revision.
- Input identifiers and hashes.
- Expected and observed outcomes.
- Actual execution status.
- Output artifacts and reason codes.
- Contributor and reviewer.
- Deviations and known limitations.

Retain failed tests and subsequent retest results.

## 6. Approval Boundary

This matrix is a review and planning document.

Security assumptions, exact rule eligibility,
threshold values, variant switches, final test
counts and numerical acceptance criteria require
team approval.

SA and AH detailed specifications remain pending
direct review by FZ.

No A5 or Semester 2 implementation is introduced
by this document.

The official A3 submission remains preserved.
