# TC4-001 - GRYPHON Baseline Results

## Test Information
- Date: 1 December 2026
- Test case: Operating time violation
- Official log: 00000001.BIN
- Environment: macOS, gryphon_env
- Original file size: 12079104 bytes

## Ground Truth
- Complete SIM samples: 1656
- Maximum altitude above home: 30.01 m
- Approved altitude limit: 120 m
- Altitude breach: No
- Maximum distance from home: 0.064 m
- Geofence limit: 150 m
- Geofence breach: No
- Approved operating window: 18:00-21:00
- Time zone: Riyadh (UTC+3)
- First armed heartbeat: 21:46:48
- First disarmed heartbeat after flight: 21:49:19
- Recorded armed interval: 151 seconds
- Operating time violation: Yes
- Source: Independent mav.tlog receiver timestamps

## GRYPHON Results
- Execution exit code: 0
- GPS signal loss: Not detected
- GPS altitude anomaly: Not detected
- Timeline analysis: Created
- Timeline lines: 828
- First timestamp: 21:46:46
- Last timestamp: 21:49:32
- Timeline coverage: 166 seconds
- Map view: Displayed
- Flight modes shown: GUIDED, LAND

## Evidence Integrity
- Original SHA-256:
  8dec9663b6ced8f6396f419f4b0aed50cb62e967653a3a34c1076f90b96fe83d
- Manifest verification: PASS
- Before and after hashes: Match
- Original evidence: Unchanged

## Baseline Comparison
Independent ground truth confirms an operating
time violation. GRYPHON extracted timestamps
and generated timeline and map evidence.
Automatic operating-window compliance detection
was not established in this experiment.

## Technical Limitations
- Truncated final packet reported by the ground
  truth reader at byte 12079092.
- SIM results cover complete records only.
- Timeline coverage is not exact airborne duration.
- Unified test PC validation remains pending.

## Conclusion
GRYPHON successfully processed the official TC4
flight log on macOS without changing the input.
The extracted timestamps support forensic review,
but automatic operating time compliance was
not established.

## AI Assistance
ChatGPT supported scripting, result interpretation,
and technical documentation.
