# C8 dashboard and alert acceptance test plan

**A4-17-SM | Proposed for review on 4 December 2026 | All tests planned, not executed**

## Scope and method

A5 is a file-based static report. Semester 2 adds a live operator view, alerts and audit information through future backend/API interfaces. The UI renders the backend result; it does not decide mission compliance, reassess evidence, verify hashes, or infer conclusions from a warning. The C9 baseline adapter supplies normalized baseline outputs separately. C10/MQ owns evaluation scoring. This plan uses the shared v0.1 draft examples and the S2 experimental plan (E17/E18); the interface version, policy and acceptance criteria must be confirmed before formal tests. Map and connection-status presentation are proposed enhancements only.

For each executed test, record test ID, interface version, input file IDs and hashes, mission/run ID, expected result, observed result, evidence screenshot or DOM capture, pass/fail, reviewer and any defect. Execute again after fixes; retain failed results. The four team JSON examples are synthetic fixtures with placeholder hashes. They do not establish cryptographic integrity or experimental performance.

## A5 — static report acceptance tests (proposed)

| ID | Input / action | Expected UI result / pass criterion | Evidence to retain |
|---|---|---|---|
| A5-UI-01 | Load the team decision example, matching trust-state example and evidence bundle. | Display mission `Inconclusive`; altitude `Inconclusive`, geofence `Compliant`, operating time `Inconclusive`. The mission/run identifiers and policy status match the backend. | Screenshot + comparison with decision JSON |
| A5-UI-02 | Inspect the BIN and JSONL source assessments and BIN↔JSONL pair. | BIN integrity, temporal coverage and measurement quality are `Satisfied`; JSONL collection time is `Unknown`; pair consistency is `Failed`. Show 40 m altitude discrepancy and 38 ms alignment offset, as backend observations. Preserve scope (per-source versus pair). | Trust matrix screenshot + trust-state JSON |
| A5-UI-03 | Inspect geofence evidence and excluded altitude sources. | Display `WITHIN_LIMIT`, BIN `POS` records 0–2662 and source ID/hash/path; retain 0.1 m observation. Display `NO_ELIGIBLE_EVIDENCE`, excluded BIN/JSONL and `UNRESOLVED_CONFLICT`. Pair evidence references remain trust-state evidence, not eligible decision evidence. | Expanded evidence details + JSON comparison |
| A5-UI-04 | Inspect TLOG cells, missing fields and unprovided assessments. | Use `Not reported` for absent assessments (UI-only label); preserve explicit `Unknown` separately. No fabricated trust assessment, reason or decision. | Missing-field fixture + screenshot |
| A5-UI-05 | Load same-run `baseline_result.example.json`. | Single-Log altitude/geofence `Compliant`; operating time `N/A` (unsupported). Preserve native baseline result separately from C7 mission `Inconclusive`. Do not infer results for absent MP/GRYPHON data. | Baseline and decision screenshot + input JSON |
| A5-UI-06 | Supply separate matching-run C9 fixtures for warning, observation and `insufficient_data` decisions; then supply a different-run fixture. | Preserve output kind, original text and provenance; `insufficient_data` remains a native baseline verdict, not DroneGuard `Inconclusive`. Prevent cross-run association; show an explicit mismatch/unavailable state instead. | C9 fixture IDs, screenshots and mismatch log |
| A5-UI-07 | Load an invalid/missing decision document or a missing evidence reference. | Show clear report/input error; do not create a substitute mission decision or evidence link. Retain available valid data only if clearly identified as partial. | Negative fixture and error output |
| A5-UI-08 | Use team-approved compliant/violation decision fixtures for the same policy; inspect long reason codes and references at desktop and mobile widths, and printed output. | All supplied outcomes, source references and reasons match JSON without truncating essential data or relying on color alone. No UI-generated decision. | Fixtures + desktop/mobile/print screenshots |

A5 acceptance proposal: all required applicable tests pass against the agreed backend contract; zero mismatched displayed outcomes, reasons or evidence references for tested fixtures. This is UI fidelity, not a claim of decision correctness. Additional negative and compliant/violation fixtures must be agreed or generated for implementation testing; the included examples do not cover all cases.

## Semester 2 — E18 Dashboard and Alerts (proposed)

| ID | Input / action | Expected UI result / pass criterion | Evidence to retain |
|---|---|---|---|
| E18-01 | Replay a normal telemetry interval and a backend-issued altitude warning (controlled scenario). | Present the backend signal, source, field, reported value, limit, sample identifier and time. No warning is converted into a C7 `Violation` or other decision. | Event replay log + alert screenshot |
| E18-02 | Replay geofence and other supported backend alert types, with a no-alert control. | Display only emitted supported signals; preserve alert type, provenance and time. Absence of a warning does not mean compliance. | Input/control replay + alert list |
| E18-03 | Deliver a matching-run C7 decision and trust state after live warnings. | Show actual backend outcomes, reason codes, trust states and evidence references, independently of the alert list. A subsequent decision is not inferred from alert severity. | Backend payloads + rendered results |
| E18-04 | Replay inconsistent sources and unavailable assessment/decision payloads. | Show the reported conflict if emitted; distinguish `Not issued`/`Not reported` from explicit backend `Inconclusive`/`Unknown`. Prevent cross-run association. | Conflict and missing-payload cases + screenshots |
| E18-05 | Reproduce delayed, duplicate and out-of-order events under an agreed event contract. | Preserve event identity, source time and receive time; follow approved ordering/deduplication rules without inventing or silently changing an alert. | Timestamped replay log + rendered sequence |
| E18-06 | Propose telemetry interruption and recovery case (optional connection-status enhancement). | Mark the last reported values stale only under an approved freshness rule; no apparent current position during the stale interval. Recover after valid fresh data per policy. | Replay timeline + status captures |
| E18-07 | Propose map display case (optional enhancement). | Render position/reference frame and approved boundary consistently with the reported position and mission policy; label stale/unknown locations and avoid claiming ground truth. | Coordinates and map screenshot |
| E18-08 | Inspect matching-run baseline results after the run. | Preserve C9 warning/observation/decision/N/A and native verdicts separately; do not use them as C7 decisions or live signals. | C9 output + dashboard comparison |

E18 acceptance proposal: all mandatory applicable cases pass with exact outcome/reason/reference fidelity and no warning-as-decision conversions. Alert timing, freshness thresholds, supported event types and event ordering/deduplication policies are pending approval; no latency or threshold guarantee is made. E18-06/07 remain optional proposals, not commitments.

## E17 — evidence access and audit UI (coordinate with SA)

| ID | Input / action | Expected result / pass criterion | Owner coordination |
|---|---|---|---|
| E17-UI-01 | Attempt approved access and denied access under SA's agreed policy. | Backend authorizes or rejects the requests. UI accurately displays allowed/denied backend results and exposes no unauthorized evidence. A hidden control alone is not security enforcement. | SA: access policy/enforcement; SM: rendering |
| E17-UI-02 | Inspect audit events for the allowed and denied requests. | Display the backend-provided audit ID, actor/role, resource, action/result and timestamp permitted by policy. Missing audit output is labelled unavailable, not invented. | SA: audit contract, retention and access; SM: rendering |

Audit payload and role model are proposals. SA and the team must confirm them. Keep E17 security testing distinct from E18 UI rendering; MQ coordinates scoring under the evaluation protocol.

## Open review decisions

- AH: confirm decision/reason/evidence presentation matches C7 semantics and the final schema.
- FZ: confirm the file contract and future API/event contract; agree which UI data are provided by backend services.
- SA: confirm E17 audit fields, authorization and evidence access; do not expose raw evidence without approved access.
- MQ: confirm baseline applicability and evaluation scoring; UI fidelity tests remain acceptance checks, not extra research metrics.
- Team: approve E18 replay scenarios, repetitions, freshness policy (if included) and any latency acceptance target before execution. Map and connection status remain optional enhancements.

## References

- [Team interface v0.1 snapshot](https://github.com/Feras1z63/DroneGuard/tree/10f40e56caa649ec2dd7c6bf9bf282c304588116/results/A4-FZ/interfaces/v0.1)
- [Semester 2 experimental plan](https://github.com/Feras1z63/DroneGuard/blob/54cb4e2/results/A4-FZ/delivery_plan/A4-04-FZ_Semester_2_Experimental_Plan.md)
- [C9 adapter design and fixtures — PR #12](https://github.com/Feras1z63/DroneGuard/pull/12)
