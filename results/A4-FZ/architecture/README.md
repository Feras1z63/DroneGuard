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
