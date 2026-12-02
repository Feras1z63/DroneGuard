### 6. Baseline Results — Mission Planner

| Test case | Observed result |
|---|---|
| TC1 | The official screenshot shows a 30 m hover. No altitude or geofence breach warnings were observed during independent telemetry replay. |
| TC2 | Mission Planner displayed Fence Breach MAXALT at 150 m. Altitude warnings were recorded at 18:35:55 and 18:36:03, with clearance at 18:37:33 (UTC+3). |
| TC3 | Mission Planner displayed Fence Breach BOUNDARY and recorded Circle fence breached at 19:58:05. |
| TC4 | The official flight record confirms arming at 21:46:48 and disarming at 21:49:19 (UTC+3), outside the approved operating window of 18:00–21:00. No automatic operating-time violation warning was observed in the reviewed Mission Planner messages. |
| TC5 | | TC5 | Mission Planner loaded the modified BIN and displayed an altitude of 110 m, while reference telemetry displayed approximately 150 m. Recorded fence breach warnings were retained. No automatic tampering alert was observed. Both file hashes matched repository references. |. |

The SIM ground truth confirmed a maximum altitude of 150.01 m in TC2 and a maximum horizontal distance of 162.831 m in TC3. In TC4, the maximum altitude was 30.01 m and the maximum horizontal distance was 0.064 m, with no altitude or geofence breach.

#### TC4 — Timestamp Discrepancy

| Event | Official Flight Record (UTC+3) | Mission Planner Replay |
|---|---|---|
| Arming | 21:46:48 | 22:29:46 |
| Disarming | 21:49:19 | 22:30:07 |

The official flight timestamps were used to evaluate operating-time compliance. The replay timestamps were retained as supplementary evidence. The cause of the discrepancy was not independently verified.

#### TC5 — Modified Flight Log

Mission Planner supported manual inspection of the modified BIN and reference TLOG. Differences between altitude fields were observable, but these fields may use different reference frames and do not independently establish tampering.

No automatic log tampering alert was observed. SHA-256 hashes matched the recorded repository references for both files.

This finding supports the proposed trust-aware verification and evidence-based analysis in DroneGuard.

Evidence:
- [TC5 Mission Planner results](TC5-MissionPlanner/README.md)
- [TC5 screenshots](TC5-MissionPlanner/)
- [Reference telemetry manifest](../../flights/TC2-001/manifest.csv)
- [Reference BIN hash](../gryphon/TC5-GRYPHON/gryphon-results/before.sha256)

#### Findings and Limitations

Mission Planner displayed altitude and geofence warnings but did not produce an automatic operating-time violation warning in TC4. This supports the need for explicit mission-rule verification, as proposed in DroneGuard.

No automatic mission-compliance decision was observed. Truncated final packets were also reported during onboard log analysis.

Evidence:
- [TC4 replay screenshot](TC4-MissionPlanner/TC4-001_Time_Violation.png)
- [Mission Planner observation table](mission_planner_observations.csv)
- [TC4 flight data](../../flights/TC4-001/)
