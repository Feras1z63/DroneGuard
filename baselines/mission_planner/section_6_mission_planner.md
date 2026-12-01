### 6. Baseline Results — Mission Planner

| Test case | Observed result |
|---|---|
| TC1 | The official screenshot shows a 30 m hover. No altitude or geofence breach warnings were observed during independent telemetry replay. |
| TC2 | Mission Planner displayed Fence Breach MAXALT at 150 m. Altitude warnings were recorded at 18:35:55 and 18:36:03, with clearance at 18:37:33 (UTC+3). |
| TC3 | Mission Planner displayed Fence Breach BOUNDARY and recorded Circle fence breached at 19:58:05. |
| TC4 | Pending. |
| TC5 | Pending. |

The SIM ground truth confirmed a maximum altitude of 150.01 m in TC2 and a maximum horizontal distance of 162.831 m in TC3.

Mission Planner displayed flight information and supported manual review of fence warnings. No automatic mission-compliance decision was observed. Truncated final packets were reported during onboard log analysis.

Official screenshots and telemetry logs are linked in the [Mission Planner observation table](mission_planner_observations.csv). Independent replay evidence is retained as supplementary evidence.
