### 6. Baseline Results — Mission Planner

| Test case | Observed result |
|---|---|
| TC1 | The official screenshot shows a 30 m hover. No altitude or geofence breach warnings were observed during independent telemetry replay. |
| TC2 | Mission Planner displayed Fence Breach MAXALT at 150 m. Altitude warnings were recorded at 18:35:55 and 18:36:03, with clearance at 18:37:33 (UTC+3). |
| TC3 | Mission Planner displayed Fence Breach BOUNDARY and recorded Circle fence breached at 19:58:05. |
| TC4 | Mission Planner displayed Arming motors at 22:29:46 and Disarming motors at 22:30:07. Both displayed times were outside the approved operating window (18:00–21:00). No operating-time violation warning was observed in the reviewed messages. Manual comparison was required. [Screenshot evidence](TC4-MissionPlanner/TC4-001_Time_Violation.png). |
| TC5 | Pending. |

The SIM ground truth confirmed a maximum altitude of 150.01 m in TC2 and a maximum horizontal distance of 162.831 m in TC3. In TC4, the maximum altitude was 30.01 m and the maximum horizontal distance was 0.064 m, with no altitude or geofence breach.

Mission Planner displayed flight information and supported manual review of fence warnings. No automatic mission-compliance decision was observed. In TC4, the operating-time violation required manual comparison with the approved time window.

The replay computer's time zone was verified as UTC+3. However, the original recording clock accuracy was not independently verified. Truncated final packets were reported during onboard log analysis.

Official screenshots and telemetry logs are linked in the [Mission Planner observation table](mission_planner_observations.csv). Independent replay evidence is retained as supplementary evidence.
