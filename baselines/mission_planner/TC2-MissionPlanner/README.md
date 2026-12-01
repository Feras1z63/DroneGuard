# TC2 – Mission Planner Results

## Test Scenario
Altitude breach exceeding the approved maximum altitude of 120 m.

## Input
- Flight ID: TC2-001
- Telemetry log: mav.tlog
- Mission Planner: 1.3.83
- ArduCopter: 4.6.3

## Observed Results

| Event | Timestamp |
|---|---|
| Arming motors | 20:07:21 |
| Max Alt fence breached | 20:07:29 |
| Max Alt fence breached | 20:07:30 |
| Fence breach cleared | 20:07:42 |
| Disarming motors | 20:07:56 |

## Findings
- Altitude breach warning: Observed.
- Two altitude breach messages were displayed.
- Time between the first breach warning and clearance: 13 seconds.
- Automatic mission compliance decision: N/A.

Mission Planner successfully displayed altitude breach warnings reported by ArduPilot.

## Limitations
- Maximum actual altitude requires independent ground-truth verification.
- Time zone verification remains pending.
- Telemetry replay was performed on a separate computer using the official flight log.

## Evidence
- TC2-MissionPlanner-Messages.png
- Official telemetry log: flights/TC2-001/mav.tlog