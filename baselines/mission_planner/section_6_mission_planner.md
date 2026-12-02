### 6. Baseline Results — Mission Planner

| Test case | Observed result |
|---|---|
| TC1 | The official screenshot shows a 30 m hover. No altitude or geofence breach warnings were observed during independent telemetry replay. |
| TC2 | Mission Planner displayed Fence Breach MAXALT at 150 m. Altitude warnings were recorded at 18:35:55 and 18:36:03, with clearance at 18:37:33 (UTC+3). |
| TC3 | Mission Planner displayed Fence Breach BOUNDARY and recorded Circle fence breached at 19:58:05. |
| TC4 | The official flight record confirms arming at 21:46:48 and disarming at 21:49:19 (UTC+3), outside the approved operating window of 18:00–21:00. No automatic operating-time violation warning was observed. |
| TC5 | Mission Planner loaded the modified BIN and displayed a modified relative-home altitude of 110 m, while reference telemetry displayed approximately 150 m. Recorded fence breach warnings were retained. No automatic tampering alert was observed. Both file hashes matched repository references. |

The SIM ground truth confirmed a maximum altitude of 150.01 m in TC2 and a maximum horizontal distance of 162.831 m in TC3. In TC4, the maximum altitude was 30.01 m and the maximum horizontal distance was 0.064 m, with no altitude or geofence breach.

#### TC4 — Timestamp Discrepancy

| Event | Official Flight Record (UTC+3) | Mission Planner Replay |
|---|---|---|
| Arming | 21:46:48 | 22:29:46 |
| Disarming | 21:49:19 | 22:30:07 |

The official flight timestamps were used to evaluate operating-time compliance. The replay timestamps were retained as supplementary evidence. The cause of the discrepancy was not independently verified.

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
- Manual inspection revealed differences between altitude fields. However, these fields may use different reference frames, and numerical differences alone do not establish tampering.
- No automatic mission-compliance decision was observed.
- Truncated final packets were reported during onboard log analysis.
- Findings are limited to the executed scenarios and reviewed evidence.

These observations support the need for explicit mission-rule verification, trust-aware assessment, and evidence-based forensic analysis as proposed in DroneGuard.

#### Evidence

- [Mission Planner observation table](mission_planner_observations.csv)
- [TC4 replay screenshot](TC4-MissionPlanner/TC4-001_Time_Violation.png)
- [TC4 flight data](../../flights/TC4-001/)
- [TC5 evaluation report](TC5-MissionPlanner/README.md)
- [TC5 evidence screenshots](TC5-MissionPlanner/)
- [TC5 post-test SHA-256 hashes](TC5-MissionPlanner/TC5_SHA256_After.png)
- [Reference BIN hash](../gryphon/TC5-GRYPHON/gryphon-results/before.sha256)
- [Reference TLOG manifest](../../flights/TC2-001/manifest.csv)
