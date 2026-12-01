# TC3-004 - GRYPHON Baseline Results

## Test Information
- Date: 1 December 2026
- Test case: Geofence violation
- Official log: 00000002.BIN
- Environment: macOS, gryphon_env
- Original file size: 21565440 bytes

## Ground Truth
- Maximum altitude above home: 30.01 m
- Approved altitude limit: 120 m
- Altitude breach: No
- Maximum distance from home: 162.831 m
- Geofence limit: 150 m
- Geofence breach: Yes
- Boundary exceedance: 12.831 m
- Operating time verification: Pending independent evidence

## GRYPHON Results
- Execution exit code: 0
- GPS altitude anomaly: Not detected
- Timeline analysis: Created
- Timeline lines: 1508
- First timestamp: 19:55:05
- Last timestamp: 20:00:06
- Timeline coverage: 301 seconds
- Map view: Displayed
- Flight path: Visible
- Flight modes shown: GUIDED, ALT_HOLD, LAND

## Evidence Integrity
- Original SHA-256:
  5fd13844ecd9b749f3f6ffedd2ce9fbde02fbf34c7b60a83312045e8686089a0
- Manifest verification: PASS
- Before and after hashes: Match
- Original evidence: Unchanged

## Baseline Comparison
Ground truth confirms a geofence violation.
GRYPHON displayed the flight path and generated
timeline evidence. Map visualization alone does not
establish automatic geofence violation detection.

## Technical Limitations
Full log completeness and terrain coverage
were not independently verified.
Timeline coverage does not establish the exact
airborne duration.
Validation on the unified test PC remains pending.

## Conclusion
GRYPHON successfully processed the official TC3 log
on macOS and generated timeline and map evidence
without changing the input file.

## AI Assistance
ChatGPT supported scripting, result interpretation,
and technical documentation.

## Additional Verified Findings
- GPS signal loss: Not detected.
- No fence or breach keyword matches were found
  in the generated timeline.
- This does not establish absence of a violation.

## Updated Team Evidence
- Complete SIM samples: 3015.
- Mission Planner alert: Fence Breach BOUNDARY.
- Truncated final packet at byte 21565432.
- The geofence crossing was recorded in complete
  packets, according to the team ground truth.
- No matching truncation warning was observed
  in the reviewed GRYPHON output.
- Independent operating time confirmation is pending.

Source: results/TC3-004_Ground_Truth_Evidence.md
