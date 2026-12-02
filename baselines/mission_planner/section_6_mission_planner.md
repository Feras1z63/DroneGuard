### 6. Baseline Results — Mission Planner

| Test case | Observed result |
|---|---|
| TC1 | The official screenshot shows a 30 m hover. No altitude or geofence breach warnings were observed during independent telemetry replay. The original flight occurred between 18:06:36 and 18:08:27 (UTC+3). |
| TC2 | Mission Planner displayed Fence Breach MAXALT at 150 m. Original flight warnings were recorded at 18:35:55 and 18:36:03, with clearance at 18:37:33 (UTC+3). |
| TC3 | Mission Planner displayed Fence Breach BOUNDARY and recorded Circle fence breached at 19:58:05. |
| TC4 | The official flight record confirms operation between 21:46:48 and 21:49:19 (UTC+3), outside the approved operating window of 18:00–21:00. No automatic operating-time violation warning was observed. |
| TC5 | Mission Planner loaded the modified BIN and displayed a modified relative-home altitude of 110 m, while reference telemetry displayed approximately 150 m. Recorded fence warnings were retained. No automatic tampering alert was observed. Both file hashes matched repository references. |

The SIM ground truth confirmed a maximum altitude of 150.01 m in TC2 and a maximum horizontal distance of 162.831 m in TC3. In TC4, the maximum altitude was 30.01 m and the maximum horizontal distance was 0.064 m, with no altitude or geofence breach.

SIM ground truth is used exclusively for evaluation and is not an input to Mission Planner's baseline decisions.

#### TC1 and TC2 — Original Flight and Replay Timing

| Test case | Original armed duration | Replay armed duration |
|---|---|---|
| TC1 | 111 seconds | 27 seconds |
| TC2 | 251 seconds | 35 seconds |

Original flight timestamps are used for mission evaluation. Replay-session timestamps are supplementary observations. The previous playback speeds and causes of the duration discrepancies were not independently verified.

#### TC4 — Controlled Replay Timing Investigation

A supplementary replay was conducted on 2 December 2026 using Mission Planner 1.3.83 at the 1x playback setting.

The local TLOG SHA-256 hash matched the official TC4-001 manifest.

| Event | Original Flight (UTC+3) | Previous Replay | New Replay (1x) |
|---|---|---|---|
| Arming | 21:46:48 | 22:29:46 | 11:21:24 |
| Disarming | 21:49:19 | 22:30:07 | 11:24:20 |
| Armed duration | 151 seconds | 21 seconds | 176 seconds |

The new replay duration differed from the original flight duration by 25 seconds. Displayed message timestamps and observed durations differed across replay sessions.

The exact cause of the discrepancy remains unverified. Playback speed alone cannot be established as the cause.

Original flight timestamps remain the basis for operating-time compliance evaluation. The supplementary investigation does not replace the original benchmark results.

#### TC5 — Modified Flight Log

Mission Planner successfully loaded TC5_SYNTHETIC_POS_ONLY.BIN and supported manual inspection of the modified flight data.

The modified POS.RelHomeAlt field displayed 110 m, while POS.RelOriginAlt reached approximately 150 m in the inspected samples. The reference TLOG also displayed approximately 150 m and a maximum-altitude fence breach warning.

The modified BIN retained two recorded Max Alt fence breached messages. However, no automatic log tampering alert was observed during the test.

Both post-test SHA-256 hashes matched their recorded repository references:

- Modified BIN: GRYPHON before.sha256.
- Reference TLOG: TC2-001 flight manifest.

Hash matching establishes file integrity relative to the recorded references, not the authenticity of the data before hashing.

#### Findings and Limitations

- Mission Planner displayed recorded altitude and geofence breach warnings.
- No automatic operating-time violation warning was observed in TC4.
- No automatic log tampering alert was observed in TC5.
- Replay-session timestamps must not be treated as original flight timestamps.
- The exact cause of replay timing discrepancies remains unverified.
- Altitude fields may use different reference frames; numerical differences alone do not establish tampering.
- No automatic mission-compliance decision was observed.
- Truncated final packets were reported during onboard log analysis.
- Findings are limited to the executed scenarios and reviewed evidence.

These observations support the need for explicit mission-rule verification, trust-aware assessment, and evidence-based forensic analysis as proposed in DroneGuard.

#### Evidence

- [Mission Planner observation table](mission_planner_observations.csv)
- [TC1 results and timing](TC1-MissionPlanner/README.md)
- [TC2 results and timing](TC2-MissionPlanner/README.md)
- [TC4 controlled replay investigation](TC4-MissionPlanner/README.md)
- [TC4 original flight data](../../flights/TC4-001/)
- [TC5 evaluation report](TC5-MissionPlanner/README.md)
- [TC5 evidence screenshots](TC5-MissionPlanner/)
- [TC5 post-test SHA-256 hashes](TC5-MissionPlanner/TC5_SHA256_After.png)
- [Reference BIN hash](../gryphon/TC5-GRYPHON/gryphon-results/before.sha256)
- [Reference TLOG manifest](../../flights/TC2-001/manifest.csv)

#### Documentation Correction

Updated on 2 December 2026 following the team lead's evidence review and supplementary TC4 replay investigation. Original evidence files and recorded reference hashes were preserved.
