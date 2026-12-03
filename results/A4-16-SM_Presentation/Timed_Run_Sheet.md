# A4-16-SM — timed run sheet

**Status:** presentation draft for team review (3 December 2026). Rehearsal scheduled 5 December. No presenter readiness or completed rehearsal claimed.

**Briefing:** 15:00. **Q&A:** up to 10 minutes. Playback is included in SM’s 2:45 slot. Videos are embedded; check playback on the presentation computer and keep original MP4 files as fallback.

| Slide | Presenter | Start | End | Seconds | Topic |
|---:|---|---:|---:|---:|---|
| 1 | Feras Alzahrani | 0:00 | 0:45 | 45 | DroneGuard |
| 2 | Feras Alzahrani | 0:45 | 2:30 | 105 | Architecture v3: from evidence to decisions |
| 3 | Saleh Alsulami | 2:30 | 3:40 | 70 | Threat model and preservation |
| 4 | Saleh Alsulami | 3:40 | 5:00 | 80 | What evidence can actually establish |
| 5 | Sultan Almutairi | 5:00 | 5:32 | 32 | Baseline 1 — Mission Planner |
| 6 | Sultan Almutairi | 5:32 | 5:52 | 20 | Baseline 2 — GRYPHON |
| 7 | Sultan Almutairi | 5:52 | 6:30 | 38 | Baseline 3 — Single-Log |
| 8 | Sultan Almutairi | 6:30 | 7:00 | 30 | C9 — Preserve native baseline meaning |
| 9 | Sultan Almutairi | 7:00 | 7:45 | 45 | C8 — Explain decisions, not just readings |
| 10 | Mohammed Aljaafari | 7:45 | 9:00 | 75 | Trust depends on quality and coverage |
| 11 | Mohammed Aljaafari | 9:00 | 10:00 | 60 | Dataset design: separate calibration from evaluation |
| 12 | Abdulaziz Alhashel | 10:00 | 11:25 | 85 | C7 — Rule-specific decision eligibility |
| 13 | Abdulaziz Alhashel | 11:25 | 12:30 | 65 | Traceability: why a decision is supported |
| 14 | Mohammed Alqahtani | 12:30 | 13:35 | 65 | Evaluation: fewer unsupported decisions |
| 15 | Mohammed Alqahtani | 13:35 | 14:30 | 55 | Ablation and Semester 2 experiments |
| 16 | Feras Alzahrani | 14:30 | 15:00 | 30 | Roadmap: deliver, validate, reproduce |

## Speaker notes and sources

### 1. DroneGuard (0:00–0:45)
We ask whether a simulated drone mission can be verified when the evidence is incomplete, conflicting or manipulated. Operators and reviewers need more than a reading or a warning: they need a justified decision. We evaluate altitude, geofence and operating time. Our contribution is to assess evidence trust before making a conclusive rule decision. A3 established component feasibility only; A4 specifies the design and evaluation. A5 integrates the prototype, and Semester 2 completes and evaluates it.

Source: A4 Presentation and A4 Tasks (3 Dec 2026); https://github.com/Feras1z63/DroneGuard/tree/54cb4e2/results/A4-FZ/delivery_plan

### 2. Architecture v3: from evidence to decisions (0:45–2:30)
Walk left to right: C1 records telemetry; C2 preserves evidence; C3 manages the bundle, including BIN, TLOG and JSONL. C4–C6 assess five trust states. C7 evaluates eligible evidence for each rule. C8 presents decisions and reasons, while C9 normalizes baseline outputs separately into C10 for comparative evaluation. Ground truth is evaluation only. F1 explicit trust states, F2 rule eligibility, F3 comparative experiments. A3 alignment matched 3,081 of 3,081 samples within 39.1 ms; this supports recording consistency, not independent physical truth. The 150 ms draft tolerance is not frozen. A5 I will integrate recorder, evidence store, CLI and time/consistency assessments; REST belongs to Semester 2. The v0.2 interface is still draft.

Source: A4 Presentation and A4 Tasks (3 Dec 2026); https://github.com/Feras1z63/DroneGuard/tree/668433b/results/A4-FZ/architecture; https://github.com/Feras1z63/DroneGuard/tree/25f6f01/results/A4-FZ/interfaces/v0.2

### 3. Threat model and preservation (2:30–3:40)
The adversary may manipulate GPS in simulation or alter recorded flight logs before import. We do not assume direct access to DroneGuard or its internal database. C2 will hash recordings on close, bind evidence to mission/run and policy, and sign the manifest with Ed25519. The custodian keeps the signing key offline; C4 uses the pinned public key. Signing protects evidence against subsequent changes; it does not establish measurement accuracy or pre-signing authenticity. Mission rules also need a verified reference and binding. In A5 I will implement evidence signing and integrity verification.

Source: A4 Presentation and A4 Tasks (3 Dec 2026); https://github.com/Feras1z63/DroneGuard/tree/668433b/results/A4-FZ/architecture; https://github.com/Feras1z63/DroneGuard/tree/54cb4e2/results/A4-FZ/delivery_plan

### 4. What evidence can actually establish (3:40–5:00)
The A3 SF01 feasibility checks rejected hash replacement T04 and wrong key T05. These are specific controls, not proof of the complete system. The table distinguishes native warnings, integrity and controller-derived consistency. If a source fails integrity, the rule engine evaluates any remaining eligible evidence; integrity failure is not automatically mission violation. Semester 2 adds E12–E16 clock, binding, policy and key tests, and E17 access and audit. Exact controls and thresholds await the team review.

Source: A4 Presentation and A4 Tasks (3 Dec 2026); https://github.com/Feras1z63/DroneGuard/tree/54cb4e2/results/A4-FZ/delivery_plan

### 5. Baseline 1 — Mission Planner (5:00–5:32)
Play the 20-second recording. Mission Planner displays 110 metres relative to Home. The EKF origin reference is different, so the discrepancy is a review observation, not standalone proof. Original fence messages remain; no new automatic tampering alert was observed.

Source: https://github.com/Feras1z63/DroneGuard/pull/11

### 6. Baseline 2 — GRYPHON (5:32–5:52)
Play the 8-second recording. Input hashes differ, but GRYPHON yields byte-identical 1,331-line timelines. This is an observed limitation in this scenario, not a claim that the tool can never detect a modification.

Source: https://github.com/Feras1z63/DroneGuard/pull/11

### 7. Baseline 3 — Single-Log (5:52–6:30)
Play the 26-second recording. The unchanged checker correctly reports TC2 violation but returns compliant for TC5 using the modified relative-home altitude field. SIM ground truth for the parent flight was 150.01 metres; only the evaluator uses it. False compliance is a Single-Log decision, not a Mission Planner or GRYPHON verdict.

Source: https://github.com/Feras1z63/DroneGuard/pull/11; https://github.com/Feras1z63/DroneGuard/blob/9f0212d/results/A4-MQ/A4-13-MQ_Evaluation_Protocol_Rev3.docx

### 8. C9 — Preserve native baseline meaning (6:30–7:00)
C9 produces a common baseline result while preserving the original text, input hash and source/run identity. Warnings, observations, decisions and N/A stay separate. Missing supported data is not N/A, and N/A is never Inconclusive. Six fixtures, five rejection cases and six v0.1 schema checks passed. Revalidation against the new draft v0.2 is pending. In A5 I will implement adapters and the static report.

Source: https://github.com/Feras1z63/DroneGuard/pull/12; https://github.com/Feras1z63/DroneGuard/tree/25f6f01/results/A4-FZ/interfaces/v0.2

### 9. C8 — Explain decisions, not just readings (7:00–7:45)
The A5 report presents C7 decisions and reasons, C4–C6 trust states, C3 evidence references and C9 baseline outputs separately. A5 will be a file-based HTML report. Semester 2 adds live warnings, telemetry and audit presentation through backend services. Alerts are signals, not decisions; the map and connection indicator are optional proposals. Eight A5 and eight E18 checks compare displayed information against backend outputs, plus two E17 UI tests in coordination with Saleh. My A5 deliverables are the static report and baseline adapters.

Source: https://github.com/Feras1z63/DroneGuard/pull/13; https://github.com/Feras1z63/DroneGuard/pull/12

### 10. Trust depends on quality and coverage (7:45–9:00)
A GPS fix or EKF indicator is a quality signal. Coverage is a separate question: does the record cover the required armed interval, and are gaps or truncation within the agreed limits? TC1 is a ground-only log example; a partial log can wrongly suggest compliance if no breach appears. Unknown is not verified. Collection-time and source consistency are other states; do not infer physical accuracy from alignment. A3 records inform design and calibration only; C5 thresholds and recorder mappings will be frozen before held-out trials. In A5 I will integrate quality and coverage functions and prepare data.

Source: A4 Presentation and A4 Tasks (3 Dec 2026); https://github.com/Feras1z63/DroneGuard/blob/9f0212d/results/A4-MQ/A4-13-MQ_Evaluation_Protocol_Rev3.docx

### 11. Dataset design: separate calibration from evaluation (9:00–10:00)
The dataset proposal currently lists A5 ten cases from six parent flights, and Semester 2 33 cases from 18 parent flights. These are planning counts, not executed results. Derived evidence cases stay with their parent flight in the same split. SIM and independent test-clock truth are reserved for evaluation; they never enter DroneGuard decisions. Freeze labels, input hashes, configuration and thresholds before held-out evaluation. The actual number and repetitions will be agreed with MQ and FZ. In A5 I will lead collection and ground-truth documentation.

Source: A4 Presentation and A4 Tasks (3 Dec 2026); https://github.com/Feras1z63/DroneGuard/tree/54cb4e2/results/A4-FZ/delivery_plan; https://github.com/Feras1z63/DroneGuard/blob/9f0212d/results/A4-MQ/A4-13-MQ_Evaluation_Protocol_Rev3.docx

### 12. C7 — Rule-specific decision eligibility (10:00–11:25)
First verify the approved mission rules and collect relevant evidence. Assess integrity, time, coverage, quality and consistency. An untrusted policy or unresolved material conflict prevents a conclusive result. If eligible evidence establishes a specific breach, return Violation; full-mission coverage may not be necessary for a proven breach. If the applicable period is sufficiently covered and eligible evidence supports no breach, return Compliant. Otherwise Inconclusive. Save reason and evidence references. Current rules are 120 metres relative to Home, 150 metre home radius, and 18:00 to 21:00 Riyadh. Final per-rule requirements and mission aggregation will be frozen after the trust-state gate.

Source: https://docs.google.com/document/d/16gbaKbY-d6-p7BgMp2GcgWNSjaCc4VB8/edit; https://github.com/Feras1z63/DroneGuard/blob/9f0212d/results/A4-MQ/A4-13-MQ_Evaluation_Protocol_Rev3.docx

### 13. Traceability: why a decision is supported (11:25–12:30)
TC5 illustrates pre-signing manipulation and unresolved altitude conflict. The C7 design should avoid unsupported compliance for that rule; if no eligible evidence resolves the conflict, the intended result is Inconclusive. TC1 illustrates inadequate coverage; a ground-only record cannot establish full-period compliance. The exact expected outcomes will be fixed per rule before tests. Link the decision to trust requirements, reason codes, source identifiers and evidence records; never treat a warning as a verdict. In A5 I will implement and test the decision engine, aggregation and traceability.

Source: https://docs.google.com/document/d/16gbaKbY-d6-p7BgMp2GcgWNSjaCc4VB8/edit; https://github.com/Feras1z63/DroneGuard/blob/9f0212d/results/A4-MQ/A4-13-MQ_Evaluation_Protocol_Rev3.docx

### 14. Evaluation: fewer unsupported decisions (12:30–13:35)
The primary hypothesis is fewer unsupported conclusive decisions without unacceptable coverage loss. The unit for decision metrics is a predeclared case-rule instance, scored against independent labels. Anomaly metrics use separate predeclared opportunities. Unsupported N/A, insufficient data and execution failures stay separate. Compare the unchanged external Single-Log on its supported rules and Mission Planner/GRYPHON on their supported functions. The matched internal rule-only control is separate. Report raw counts and denominators; timing is comparable only with aligned endpoints. The all-Inconclusive solution is not success. The table lists the eight approved metrics; exact formulas are in Rev3.

Source: https://github.com/Feras1z63/DroneGuard/blob/9f0212d/results/A4-MQ/A4-13-MQ_Evaluation_Protocol_Rev3.docx

### 15. Ablation and Semester 2 experiments (13:35–14:30)
A5 is a limited pilot; Semester 2 evaluates the full benchmark. Rule-only, integrity-only, cross-log-only and full DroneGuard are paired variants on identical cases. Use E01–E11 for 33 core proposed cases, E12–E16 for security controls, E17/E18 for access and dashboard, E19 ablation, E20 performance and E21 independent reproduction. Require supported conclusive control decisions and fewer unsupported conclusions; report failures, exclusions and actual counts. In A5 I will implement the evaluation harness, ablation comparisons and metric calculation.

Source: https://github.com/Feras1z63/DroneGuard/blob/9f0212d/results/A4-MQ/A4-13-MQ_Evaluation_Protocol_Rev3.docx; https://github.com/Feras1z63/DroneGuard/tree/54cb4e2/results/A4-FZ/delivery_plan

### 16. Roadmap: deliver, validate, reproduce (14:30–15:00)
From 7 to 12 December, integrate the minimum C1–C10 pipeline, calibrate and freeze policies, run held-out pilot cases, calculate metrics and publish reproducible results with handover. Semester 2 stabilizes the prototype, adds REST, live dashboard, audit, stronger clock and key management, then runs the expanded benchmark and independent reproduction. We will judge improvement by the measured evidence, not the feature count. Thank you.

Source: https://github.com/Feras1z63/DroneGuard/tree/54cb4e2/results/A4-FZ/delivery_plan

## Rehearsal and review checklist (pending)
- FZ: confirm architecture figure and v0.2 interface status; replace simplified presentation view with finalized architecture if available.
- SA: confirm security design and E17 coordination.
- SM: verify all three embedded videos on PowerPoint; confirm C8/C9 draft interface compatibility after freeze.
- MJ: confirm case/parent flight counts, quality/coverage definitions.
- AH: finalize per-rule eligibility, reason codes and mission aggregation.
- MQ: confirm metric formulas, denominators, variants, coverage and stopping criteria.
- All: rehearse on 5 Dec, record observed timings and update tracker readiness only after rehearsal.

No A5/S2 runtime tests or improvements are claimed.
