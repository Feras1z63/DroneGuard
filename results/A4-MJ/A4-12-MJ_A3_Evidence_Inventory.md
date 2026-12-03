# A4-12-MJ — A3 evidence inventory

Mohammed Aljaafari, 3 December 2026

This inventory indexes the submitted A3 evidence for A4 protocol design and A5 development checks. The A3 cases are already known to the team. Reserve fresh flight groups for the held-out evaluation. Group each flight with all its derivatives when assigning datasets to development or evaluation.

[A3 submission snapshot](https://github.com/Feras1z63/DroneGuard/tree/a3-submission) · [Flight evidence guide](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/README.md)

## Inputs and reference outcomes

The A3 runs used ArduCopter SITL 4.6.3 (92b0cd78) with a 120 m altitude limit above Home, a 150 m radius and an approved window of 18:00–21:00 Riyadh time (UTC+3). All altitude and radius values below are relative to Home. Armed intervals describe recorded arming and disarming events.

| Case | Input bundle | Reference outcome | Armed interval (UTC+3) | Evidence |
| --- | --- | --- | --- | --- |
| TC1-001 | `00000002.BIN`, `mav.tlog`, `telemetry.jsonl`, `mav.parm` | 1,267 SIM samples. Peak 30.02 m, max radius 0.035 m. No violation. | 18:06:36–18:08:27 | [Files](https://github.com/Feras1z63/DroneGuard/tree/a3-submission/flights/TC1-001) · [Manifest](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/TC1-001/manifest.csv) · [SIM output](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/TC1-001/ground_truth.txt) |
| TC2-001 | `00000002.BIN`, `mav.tlog`, `telemetry.jsonl`, `mav.parm` | 2,663 SIM samples. Peak 150.01 m, max radius 0.078 m. First altitude breach at 57.399531 s from the first SIM sample. | 18:34:58–18:39:09 | [Files](https://github.com/Feras1z63/DroneGuard/tree/a3-submission/flights/TC2-001) · [Manifest](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/TC2-001/manifest.csv) · [SIM output](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/TC2-001/ground_truth.txt) |
| TC3-004 | `00000002.BIN`, `mav.tlog`, `telemetry.jsonl`, `mav.parm` | 3,015 SIM samples. Peak 30.01 m, max radius 162.831 m. First geofence breach at 178.599365 s from the first SIM sample. | 19:55:06–19:59:52 | [Files](https://github.com/Feras1z63/DroneGuard/tree/a3-submission/flights/TC3-004) · [Manifest](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/TC3-004/manifest.csv) · [SIM output](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/TC3-004/ground_truth.txt) |
| TC4-001 | `00000001.BIN`, `mav.tlog`, `telemetry.jsonl`, `mav.parm` | 1,656 SIM samples. Peak 30.01 m, max radius 0.064 m. Operating-time violation. | 21:46:48–21:49:19 | [Files](https://github.com/Feras1z63/DroneGuard/tree/a3-submission/flights/TC4-001) · [Manifest](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/TC4-001/manifest.csv) · [SIM output](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/TC4-001/ground_truth.txt) |
| TC5 (TC2 derivative) | `TC5_SYNTHETIC_POS_ONLY.BIN`, with the original TC2 telemetry as the corresponding reference record | Same flight truth as TC2. Peak SIM altitude 150.01 m and an altitude violation. The altered log reports 110.0 m on the relative-Home field. | Inherits the TC2 interval | [Derived input](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/baselines/gryphon/TC5-GRYPHON/artifacts/TC5_SYNTHETIC_POS_ONLY.BIN) · [TC2 reference](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/TC2-001/ground_truth.txt) · [File hashes](https://drive.google.com/file/d/1k07-ukHQOuKX99iuFO5f_rpo08pI23Fg/view) |

## Observed A3 baseline outputs

| Case | Mission Planner observation | GRYPHON timeline on the approved PC | Single-log altitude / geofence |
| --- | --- | --- | --- |
| TC1-001 | No breach warning observed. | 634 lines, exit 0. | Compliant / Compliant |
| TC2-001 | MAXALT warning. | 1,331 lines, exit 0. | Violation / Compliant |
| TC3-004 | BOUNDARY warning. | 1,508 lines, exit 0. | Compliant / Violation |
| TC4-001 | No automatic operating-time warning observed. | 828 lines, exit 0. | Compliant / Compliant |
| TC5 | Modified height visible on manual inspection. No automatic tampering alert observed. | 1,331 lines, exit 0. Timeline identical to TC2. | Compliant (false for altitude) / Compliant |

Mission Planner observations are alerts or manual findings. GRYPHON timelines describe the log. The Single-log control evaluates altitude and geofence. Operating-time output is unsupported by the control.

[Consolidated A3 results Rev7](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/results/A3-MQ/A3_TC1-TC5_Results_Rev7.csv) · [Final baseline audit](https://github.com/Feras1z63/DroneGuard/tree/a3-submission/results/A3-FZ-Final-Audit) · [Official TC5 Single-log output](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/flights/TC5_SYNTHETIC_POS_ONLY_results.csv)

## Evidence qualifications carried into A4

- TC1 and TC2 used the second BIN for the official flight. Each first BIN records a short pre-flight arming cycle. TC3-001 through TC3-003 were excluded. A3-FZ-001 was a preliminary pilot.
- The TC1 published telemetry JSONL is 8,710 bytes longer than the historical manifest entry. The historical prefix hash matches. The 65 added records are post-disarm timeouts. Keep both references in the inventory. The root cause remains unconfirmed. [Reconciliation](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/results/A3-FZ-Final-Audit/TC1-001_Evidence_Integrity_Reconciliation.md)
- SIM summaries cover complete records. Tail truncation alone does not establish whether the relevant interval has adequate coverage. BIN and TLOG share a flight-controller origin. Their agreement supports consistency.
- A3 timing labels use original flight evidence. Replay times represent playback timing. Timestamp alignment matched 3,081 overlapping position samples with a maximum time difference of 39.108 ms. The observation concerns overlap. [Alignment evidence](https://github.com/Feras1z63/DroneGuard/tree/a3-submission/results/A3-FZ-ALIGN-Official)
- The independent Single-log rerun verified the TC5 input against the official derivative. The earlier run's input identity remains unconfirmed. Bind comparison results to the verified run and its input hash.

## A5 planning fields

The next revision will record proposed flight groups, repetitions and a feasible run count. It will specify a separate evaluator-only truth record per fresh flight group, with simulator state for spatial rules and a recorded UTC run interval for operating time. Freeze eligibility rules, quality thresholds and acceptance measures before scoring held-out groups. The manifest for each new group should record the run ID, parent and derivative relationships, source file paths, byte counts, SHA-256 values, software and configuration revisions, and the location of the evaluator-only truth record.
