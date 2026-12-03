# DroneGuard - Team Integration Review

Reviewer: Feras Alzahrani
Date: 2026-12-03
Status: Preliminary review - Team approval pending

## 1. Review Scope

Reviewed:
- Existing A3 implementation scripts.
- FZ architecture and trust-state specifications.
- FZ interface v0.2 validation results.
- MJ C5 specification and dataset proposals.
- MJ A4-20 data and environment handoff.
- SM C8 and C9 specifications and test plans.
- SM presentation timed run sheet.
- MQ four Rev3 evaluation deliverables.

Pending:
- Direct review of SA and AH detailed specifications.
- Independent rerun of MJ's EKF audit.
- Independent rerun of SM's fixture validation.
- Visual inspection of SM's presentation and mockups.

## 2. Integration Findings

| ID | Finding | Required action | Coordination |
|---|---|---|---|
| IR01 | EKF flags absent from JSONL | Extend recorder field preservation in A5 | FZ/MJ |
| IR02 | Recorder lifecycle metadata incomplete | Define run identity, closure and restart contract | FZ/MJ/SA |
| IR03 | High-level TLOG path missing | Correct architecture figure | FZ |
| IR04 | Receive and measurement time differ | Define timestamp mapping and uncertainty | FZ/MJ |
| IR05 | C5 thresholds remain proposed | Calibrate and freeze approved profile | FZ/MJ/AH |
| IR06 | Pairwise agreement is scoped | Define measurement-specific eligibility mapping | FZ/AH |
| IR07 | C8 examples use v0.1 | Migrate to approved interface contract | SM/FZ |
| IR08 | C9 fixtures use v0.1 | Revalidate against approved interfaces | SM/FZ |
| IR09 | G17 unscoped forensic observations | Agree representation without false rule attribution | SM/FZ/MQ |
| IR10 | G18 execution failure representation | Separate unavailable execution from N/A | SM/FZ/MQ |
| IR11 | Four variant names supported | Freeze operational switch semantics | AH/MQ/FZ |
| IR12 | Dataset counts now proposed | Confirm parent flights and repetitions | MJ/MQ/FZ |
| IR13 | Policy identity across variants | Agree common policy verification requirements | SA/AH/MQ/FZ |
| IR14 | SIM truth may exist inside BIN | Test exclusion from decision inputs | MJ/AH/FZ |
| IR15 | Numeric coverage limits pending | Approve success and stopping conditions | MQ/AH/FZ |
| IR16 | Editable architecture source pending | Produce and review editable source | FZ |

## 3. Current Design Evidence

FZ:
- 53/53 interface validation tests passed.
- 9/9 selected design comparison targets matched.
- 13/13 regenerated JSON hashes unchanged.
- Ten components reviewed.
- Forty proposed component acceptance checks.

MJ:
- Reported audit of 1,547 matched EKF messages.
- Nineteen proposed C5 test vectors.
- A5 and Semester 2 dataset proposals.

SM:
- Reported six fixture checks, five rejection
  checks and six v0.1 schema checks passed.
- Eight proposed A5 UI acceptance tests.
- Eight proposed E18 checks, two optional.
- Two proposed E17 interface checks.
- Draft 15-minute presentation run sheet.

MQ:
- Eight proposed metric definitions.
- Four ablation variants.
- Expanded evaluation protocol covering E01-E21.

Reported member results are attributed to
their respective contributors.

Planned tests are not executed results.

## 4. Integration Outcome

The current design direction is retained.

The FZ component matrix and delivery documents
have been updated to incorporate reviewed
team proposals.

A5 remains the minimum integrated prototype
and limited held-out pilot.

Semester 2 remains the extended development
and full experimental evaluation phase.

No final interface, threshold, security policy
or experimental count is approved by this review.

No integrated effectiveness claim is made.
