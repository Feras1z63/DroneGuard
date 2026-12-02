# TC2 – Mission Planner Results

## Test Scenario
Altitude breach exceeding the approved maximum altitude of 120 m.

## Input
- Flight ID: TC2-001
- Telemetry log: mav.tlog
- Mission Planner: 1.3.83
- ArduCopter: 4.6.3

## Original Flight and Replay Timing

Original flight timestamps are based on the original TLOG timings reported in the team lead's evidence review on 2 December 2026 (UTC+3).

| Event | Original Flight (UTC+3) | Replay Session |
|---|---|---|
| Arming motors | 18:34:58 | 20:07:21 |
| Max Alt fence breached | 18:35:55 | 20:07:29 |
| Max Alt fence breached | 18:36:03 | 20:07:30 |
| Fence breach cleared | 18:37:33 | 20:07:42 |
| Disarming motors | 18:39:09 | 20:07:56 |
| Armed duration | 251 seconds | 35 seconds |
| First warning to clearance | 98 seconds | 13 seconds |

The replay screenshot also shows an earlier short arming cycle at 20:07:16–20:07:17.

Replay timestamps represent session-display times, not original flight timestamps.

## Findings

- Altitude breach warning: Observed.
- Two altitude breach messages were displayed.
- Fence breach clearance: Observed.
- Automatic mission compliance decision: N/A.

Mission Planner displayed altitude breach warnings reported by ArduPilot.

## Evaluation Ground Truth

- Approved maximum altitude: 120 m.
- SIM maximum altitude: 150.01 m.
- Actual altitude violation: Yes.

SIM ground truth is used for evaluation only and is not a Mission Planner-generated decision.

## Limitations

- Replay was performed on a separate computer using the official flight log.
- Replay time zone and playback speed were not independently verified.
- The cause of the timestamp and duration discrepancy remains unverified.
- Original TLOG timestamps are used for flight and breach timing.
- No automatic mission compliance decision was observed.

## Evidence

- [Replay screenshot](TC2-MissionPlanner.png)
- [Official alert screenshot](../TC2-001_Alert_Timestamp.png)
- [Original telemetry log](../../../flights/TC2-001/mav.tlog)
- [SIM ground truth](../../../flights/TC2-001/ground_truth.txt)

## Documentation Correction

Updated on 2 December 2026 following the team lead's evidence review to distinguish original flight timestamps from replay-session timestamps and correct the screenshot reference.

Original evidence files and recorded hashes remain unchanged.
