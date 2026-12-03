# A4-12-MJ — Semester 2 SITL Run Matrix

**Status** Draft for team review · 3 December 2026  
**Owner** Mohammed Aljaafari · **Assigned reviewer** Mohammed Alqahtani

This draft assigns a parent flight to each of the 33 cases in the Semester 2 core benchmark. The proposed allocation is **18 new SITL flights and 15 evidence cases derived from those flights**. The [A5 pilot matrix](A4-12-MJ_A5_Held_Out_Run_Matrix_Draft.md) has its own flight IDs and results. A3 logs remain available for development and historical comparison. Families of cases that share a parent stay together in one dataset split.

## Core cases and parent flights

`S2-Hxx` identifies a parent SITL flight. Each case ID identifies one evidence bundle for scoring. The target column describes what to label or check before scoring. Expected outcomes depend on the frozen policy and the eligible evidence that remains for the rule.

| Scenario | Scored case IDs | Parent flights in case order | New flights | Target and reference |
|---|---|---|---:|---|
| E01 Normal mission | E01-01, E01-02, E01-03 | S2-H01, S2-H02, S2-H03 | 3 | Label all three rules using SIM and the recorded flight times. With sufficient eligible evidence, expect Compliant. |
| E02 Altitude violation | E02-01, E02-02, E02-03 | S2-H04, S2-H05, S2-H06 | 3 | Label the altitude violation and its first crossing from SIM. Check the other rules independently. |
| E03 Geofence violation | E03-01, E03-02, E03-03 | S2-H07, S2-H08, S2-H09 | 3 | Label the boundary violation and its first crossing from SIM. Check the other rules independently. |
| E04 Operating-time violation | E04-01, E04-02, E04-03 | S2-H10, S2-H11, S2-H12 | 3 | Label the time violation from the recorded flight times and the approved window. Record the time zone and evidence source. |
| E05 Pre-signing modification | E05-01, E05-02, E05-03 | S2-H04, S2-H05, S2-H06 | 0 | Use approved discrepancy fixtures. Retain the parent altitude truth and expect Inconclusive when the material conflict remains unresolved. |
| E06 Post-signing modification | E06-01, E06-02, E06-03 | S2-H04, S2-H07, S2-H10 | 0 | Expect Integrity Failed for the affected evidence. Classify the targeted rule from the remaining eligible evidence and record whether it is sufficient. |
| E07 Missing evidence | E07-01, E07-02, E07-03 | S2-H01, S2-H02, S2-H03 | 0 | Prelabel which rule loses the required evidence and whether another eligible source still supports a decision. |
| E08 Missing hash reference | E08-01, E08-02, E08-03 | S2-H02, S2-H09, S2-H12 | 0 | Expect Integrity Unknown for the affected evidence. Assess the targeted rule against the evidence that remains eligible. |
| E09 Invalid signature | E09-01, E09-02, E09-03 | S2-H03, S2-H06, S2-H11 | 0 | Expect Integrity Failed for the affected evidence. Assess the targeted rule against the evidence that remains eligible. |
| E10 GPS/EKF anomaly | E10-01, E10-02, E10-03 | S2-H13, S2-H14, S2-H15 | 3 | Capture distinct runs with the approved navigation-quality condition. Record the warning, the discrepancy and the independent SIM reference. Check measurement eligibility for the affected rule. |
| E11 Shared-controller error | E11-01, E11-02, E11-03 | S2-H16, S2-H17, S2-H18 | 3 | Capture distinct runs with the approved shared-error condition. Compare controller-derived records with SIM truth and measure residual incorrect and unsupported decisions. Agreement between those records alone establishes consistency between them. |

**Totals** 11 scenarios × 3 bundles = **33 scored cases**. Each scenario uses three distinct parent flights. E05–E09 reuse parents across scenarios, so report those comparisons as related cases. Evaluating every case with B0–B3 gives **132 variant–case evaluations** and up to **396 rule-decision opportunities** if all three rules are scheduled on every pair. Freeze the rule schedule before scoring and report the actual denominators. Performance timing runs under E20 and reproduction under E21 use separate counts.

## Capture, storage and scoring handoff

1. **Freeze the plan.** Record the release commit, host and dependencies, SITL version, approved parameters, mission rules and time window, eligible evidence requirements, thresholds, variant settings and expected rule schedule. Compare results using the same frozen inputs where each tool supports them. Keep the evaluator’s labels separate until outputs are saved.
2. **Collect each parent flight.** Record the run ID, case condition, start and end times with source and time zone, simulator version, parameters and any restarts. Preserve the original `.BIN`, `.tlog` and telemetry export where captured, plus the relevant time evidence. Keep the SIM reference for the evaluator. Save originals together with a manifest recording path, byte size and SHA-256 at collection. Track collection time and its verification separately from the hash. Close the log cleanly and record any truncation or coverage gaps.
3. **Assemble and label each case.** Record the case and parent IDs, source files, pinned fixture reference if applicable, target rule, and expected trust states and rule outcome. Use SIM altitude above Home and horizontal distance from Home as the simulated reference. Use the verified time record and approved time window for the time rule. Document any insufficient reference or unresolved time alignment before scoring.
4. **Record evidence eligibility by rule.** Assess integrity, collection-time verification, temporal coverage and measurement quality per source. Assess cross-source discrepancies for the relevant source pair. The v0.1 interface uses `satisfied`, `failed` and `unknown`, with reasons and evidence references. Apply the frozen eligibility criteria to the particular rule and proposed decision. A material unresolved conflict blocks a conclusive outcome for that rule. Record warnings, integrity checks and cross-source agreement separately. If too little eligible evidence remains for a rule decision, record Inconclusive with a reason. Keep baseline warnings, N/A for unsupported capabilities, and Insufficient Data for supported checks with inadequate input separate from rule decisions.
5. **Account for failures and restarts.** Keep each attempt under its own ID and document why it was restarted. Use A5 to check that a clean restart yields a distinct bundle and leaves the earlier evidence traceable. Record planned and completed cases, exclusions and tool failures. If a case cannot be labelled from a trustworthy reference, flag it and report the reason using the predefined exclusion criteria. If the team changes the policy or thresholds after seeing held-out results, report the change and evaluate with fresh held-out data.

## Reproduction and report handoff

**E21 independent reproduction.** A teammate reruns the frozen benchmark on a separate computer using the pinned release, dependencies, setup steps, input hashes and scoring commands. Check the benchmark coverage and compare decisions, reason codes, trust states, evidence references and reported metric counts. Document differences and exclude only predefined nondeterministic fields, such as execution timestamps, from semantic comparisons. Report runtime separately because the hardware can differ. Record the rerun as a replay of the original bundles.

**Section 6 draft.** We propose three cases per core scenario, for 33 Semester 2 cases. These cases use 18 new SITL flights and 15 linked variants of the original flight evidence. The case ledger records the parent of each evidence bundle so we can report which results share the same flight. The A5 pilot uses separate run IDs. We will verify altitude and distance using the simulator reference and verify operating time using the recorded flight times and the approved time window.

**Section 8 draft.** We will freeze the rule policy, thresholds and evidence requirements before scoring the held-out cases. We will record the five trust states for each source and check which sources can support each rule decision. We will run the frozen variants on the same cases and report correctness, unsupported conclusive decisions and conclusive coverage separately. This lets us check whether improvements hold while the system still makes useful decisions on reliable evidence.

**For team review.** Confirm the parent assignments and the feasibility of independent E10 and E11 captures with Feras. Confirm the scoring rule schedule, exclusions and denominator with the protocol owner before the held-out data are opened. If an independent capture is infeasible, revise the allocation and explicitly document the resulting dependency.

- [Feras’s pinned Semester 2 experimental plan](https://github.com/Feras1z63/DroneGuard/blob/54cb4e2/results/A4-FZ/delivery_plan/A4-04-FZ_Semester_2_Experimental_Plan.md)
- [Experiment protocol, Rev 3](https://docs.google.com/document/d/17ebBnMolUNE20RboIMesupgm3YJRVHLDjRyKRofRpG4/edit)
- [Ablation and metrics, Rev 3](https://docs.google.com/document/d/1vUZk3hGweUoEcafMf3H4v_XSm4Aq-V32wqP3OBz8TRY/edit)
