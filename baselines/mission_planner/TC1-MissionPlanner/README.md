# TC1 – Mission Planner Results

## Test Scenario
Normal flight within the approved mission limits.

## Input
- Flight ID: TC1-001
- Telemetry log: mav.tlog
- Mission Planner: 1.3.83
- ArduCopter: 4.6.3

## Observed Results
- Altitude breach alert: Not observed.
- Geofence breach alert: Not observed.
- Arming time: 19:47:27.
- Disarming time: 19:47:54.
- Armed duration: 27 seconds.
- Automatic compliance decision: N/A.

## Additional Observations
- 19:45:52 — PreArm: Fence enabled, need position estimate.
- 19:47:54 — SIM Hit ground at 0.498725 m/s.

Neither message indicates a mission-rule violation.

## Limitations
- Time zone verification remains pending.
- No automatic compliance decision was observed.
- Telemetry replay was performed on a separate computer using the official flight log.

## Evidence
- TC1-MissionPlanner-Messages.png
- Official telemetry log: flights/TC1-001/mav.tlog