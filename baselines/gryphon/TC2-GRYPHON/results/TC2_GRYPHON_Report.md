# TC2-001 - GRYPHON Baseline Results

## Test Information
- Date: 1 December 2026
- Test case: Altitude limit violation
- Official log: 00000002.BIN
- Environment: macOS, gryphon_env
- Original file size: 19415040 bytes

## Ground Truth
- Maximum altitude above home: 150.01 m
- Approved altitude limit: 120 m
- Altitude breach: Yes
- Geofence breach: No
- Operating time violation: No

## GRYPHON Results
- Execution exit code: 0
- GPS signal loss: Not detected
- GPS altitude anomaly: Not detected
- Timeline analysis: Created
- Timeline lines: 1331
- First timestamp: 18:34:56
- Last timestamp: 18:39:22
- Map view: Displayed

## Evidence Integrity
- Original SHA-256:
  30413d86f3076e8c82829d341749427a038d148e48238ab417120c66d5f80750
- Manifest verification: PASS
- Before and after hashes: Match
- Original evidence: Unchanged

## Baseline Comparison
Mission Planner reported an altitude fence breach.
GRYPHON reported no GPS altitude anomaly.
Altitude anomaly detection and mission policy
compliance are different capabilities.

## Technical Limitations
The team reported a truncated final packet.
No matching warning was observed in the reviewed
GRYPHON output.
The effect on complete log coverage is not confirmed.
The map was displayed, but full terrain coverage
was not verified.
Validation on the unified test PC remains pending.

## Conclusion
GRYPHON successfully processed the official TC2 log
on macOS and generated timeline evidence without
changing the input file.

## AI Assistance
ChatGPT supported scripting, result interpretation,
and technical documentation.

## Updated Team Evidence
Mission Planner 1.3.83 displayed two altitude
breach warnings during telemetry replay.
Replay timestamps differ from original flight
timestamps and must not be treated as actual
flight times without verification.
The replay used a separate computer.
Source: baselines/mission_planner/TC2-MissionPlanner/
