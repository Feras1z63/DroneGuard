### 6. Baseline Results — Mission Planner

Mission Planner was evaluated using the official SITL flight records and supporting evidence.

| Test case | Observed result |
|---|---|
| TC1 | No altitude or geofence breach warnings were observed during telemetry replay. |
| TC2 | Altitude breach warnings were recorded at 18:35:55 and 18:36:03, followed by clearance at 18:37:33 (UTC+3). |
| TC3 | The team reported a "Fence Breach BOUNDARY" alert. |
| TC4 | Pending. |
| TC5 | Pending. |

The independent SIM ground truth confirmed a maximum altitude of 150.01 m in TC2 and a maximum horizontal distance of 162.831 m in TC3.

Mission Planner displayed flight information and supported manual review of reported fence warnings. No automatic mission-compliance decision was observed.

Official screenshots and the TC3 alert timestamp remain pending. Separate-computer replay evidence is retained as supplementary evidence. Truncated final packets were reported during onboard log analysis.

Supporting evidence: [Mission Planner observation table](mission_planner_observations.csv).
