# A4-20-MJ and A4-W-MJ — Data plan and report handoff

Mohammed Aljaafari · 3 December 2026 · Draft for 4 December review

## A4-20-MJ — A5 pilot and Semester 2 plan input

| Work | Proposed minimum | What to preserve |
|---|---|---|
| A5 pilot | Six new flight groups. Two normal, two altitude, one geofence and one operating-time. Add four assigned evidence variants for ten case bundles and 40 B0–B3 case executions. | Parent and case IDs, frozen split, original captures, per-case manifests and evaluator labels. The single-flight scenarios are feasibility checks. |
| Semester 2 core benchmark | Three distinct parents within each E01–E11 scenario. The proposed allocation uses 18 new flights and 15 related bundles, for 33 cases and 132 B0–B3 case executions. | The case ledger linking variants to their parents, scenario controls, eligible rule instances and documented exclusions. |
| Timing | Ten attempted repetitions per eligible input/variant or input-size-level/variant pair scheduled by the applicable protocol. E20 uses three proposed size levels. | Individual elapsed times, comparable start and stop points, hardware, cache conditions, failed attempts and actual timing denominator. |
| E21 reproduction | One independent replay of the full frozen benchmark by a different member on a second documented computer. | Versions, input hashes, execution commands, output artifacts and differences in decisions, trust states, reason codes and metric counts. |

[A5 pilot matrix](A4-12-MJ_A5_Held_Out_Run_Matrix_Draft.md) · [Semester 2 run matrix](A4-12-MJ_S2_Run_Matrix_Draft.md)

### Collection, storage and restart

1. Use Feras’s approved benchmark environment. Record the OS, simulator build and commit, recorder and tool versions, parameter hash, policy hash, clock source and reference Home. Use known A3 evidence for the initial parser and dependency smoke check. Freeze the evaluable inputs and rule schedule with Mohammed Alqahtani before opening the held-out set.
2. Assign a unique run ID, confirm the recorder outputs use that ID and start them before the required flight interval. Keep the `.BIN`, recorder `.jsonl`, Mission Planner `.tlog` and approved configuration where available. Record armed boundaries and the time source. Close and flush the recorders after disarm, then hand the files to preservation for hashing and signing under the approved procedure. Log missing sources and indicate why they are missing.
3. Store each bundle under its own `runs/<run_id>/` directory and keep the parent-to-case relationships in the dataset ledger. Preserve originals, manifests and raw tool outputs in the project evidence store. Preserve the clock and SIM reference in the evaluator-only area, including the reference ID and hash. Use the [team’s proposed directory structure and interfaces](https://github.com/Feras1z63/DroneGuard/tree/3eff677/results/A4-FZ/interfaces/v0.1).
4. For a failed capture or restart, close the active recorders and preserve the original attempt, including any partial files and the failure reason. Check that the old simulator and recorder processes have exited. Start the pinned environment and recorders with the same verified configuration and a fresh run ID. Confirm that telemetry reaches the new bundle and that the previous attempt remains separately identifiable. Apply the pre-agreed rules for admissibility, retries and reporting.
5. End the campaign after the frozen case schedule and the applicable timing attempts have been attempted. Document tool failures, missing results and exclusions. Report early termination and its cause as an incomplete benchmark. Record any change to the scope and the planned versus achieved counts. Report unsupported conclusive decisions and conclusive coverage together, with correctness and raw counts tracked separately. [Evaluation protocol Rev 3](https://docs.google.com/document/d/17ebBnMolUNE20RboIMesupgm3YJRVHLDjRyKRofRpG4/edit)

### Semester 2 backlog for Feras’s plan

| Item | Acceptance evidence |
|---|---|
| Capture separate normal, breach and navigation-quality flight groups | Complete manifest, known reference interval, pinned environment and filled parent-to-case ledger. |
| Verify recorder restarts and log closure | A documented interrupted capture and clean restart, with distinct run IDs, preserved files and traceable timing. |
| Prepare E20 input-size levels | Frozen size bands and representative bundles with byte and record counts. Timing outputs preserve attempts and failures by band and variant. |
| Run E21 independent reproduction | Runbook exercised on the second computer, input hashes checked, outputs compared and differences documented. Timing is reported separately from semantic agreement. |

**Review items.** Confirm the six-flight A5 minimum and S2 parent allocations with Feras and Mohammed Alqahtani. Agree eligible timing inputs and how the team will handle early termination and replaceable capture failures before scoring.

## A4-W-MJ — Report text

### Section 3 — Measurement quality and temporal coverage

C5 assesses measurement quality and temporal coverage for each relevant evidence source. Quality depends on the position fields, their reference frame, and the associated GPS and EKF status. Coverage depends on the recorded arm and disarm boundaries and the gaps between usable records. Verified deficiencies are marked Failed, and evidence that cannot be assessed is marked Unknown. A GPS or EKF warning is recorded as a quality signal. The decision component uses these findings together with the other relevant trust states. Thresholds are frozen before held-out testing.

### Section 6 — Datasets and reference outcomes

The proposed A5 pilot uses six new SITL flights and four related evidence bundles. The Semester 2 benchmark proposes 33 cases across 11 scenarios, with 18 parent flights and 15 derived evidence bundles. Derived bundles retain their parent flight ID and dataset split. A3 evidence supports development. The evaluator uses simulator altitude and distance for the spatial rules and a documented clock reference for the operating-time rule. The policy, thresholds and case schedule are frozen before held-out scoring. We report independent flights, related cases and timing attempts separately.

### Section 8 — Data collection and independent reproduction

The A5 pilot will check the integrated workflow on held-out SITL evidence, including log collection, manifest creation and restart handling. Semester 2 extends the benchmark and adds an independent rerun on a second computer. A teammate will use the frozen input bundles, pinned dependencies and documented commands to reproduce decisions, reason codes and metric counts. Pilot and Semester 2 results will be reported separately.
