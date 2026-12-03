# A4-01-FZ - System Architecture

Owner: Feras Alzahrani
Date: 2026-12-03
Version: v3
Status: Draft - pending final review

## Deliverables
- architecture_v3_detailed_draft.pdf
- architecture_v3_highlevel_draft.pdf

## Design updates
- Ten components organized into five layers.
- Five explicit evidence trust states.
- Signed evidence manifests and mission rules.
- Per-rule evidence eligibility before decisions.
- Separation of N/A and Inconclusive outcomes.
- SIM ground truth restricted to evaluation.
- A5 file-based storage, CLI and static reports.
- Semester 2 REST API and live dashboard.

## Open items for 4 December
- Collection-time verification and Unknown conditions.
- Binding signed mission rules to mission and run IDs.
- Add the TLOG-to-C2 path in the high-level diagram.
- Clarify integrity guarantees and signing limitations.
- Finalize trust requirements and decision policies.

## Limitations
- Architecture describes the proposed system,
  not a completed implementation.
- Editable v3 diagram source is pending.
- The old v1 DOT source is excluded.
- Final visual formatting is pending.

## Component Review - 3 December

[Component Gap and Acceptance Matrix](A4-01-FZ_Component_Gap_and_Acceptance_Matrix.md)

The review covers:
- All ten components, C1-C10.
- Existing implementation and reusable evidence.
- Remaining implementation gaps.
- A5 and Semester 2 scope.
- Forty proposed acceptance checks.

The matrix incorporates reviewed MJ, SM and MQ
design contributions.

Detailed SA and AH specifications, final thresholds
and rule eligibility remain pending direct review.

The architecture diagram itself remains a draft.
