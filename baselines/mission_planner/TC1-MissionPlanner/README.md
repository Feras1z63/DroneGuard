# TC1 – Mission Planner Results

## Test Scenario
Normal flight within the approved mission limits.

## Input
- Flight ID: TC1-001
- Telemetry log: mav.tlog
- Mission Planner: 1.3.83
- ArduCopter: 4.6.3

## Observed Results
- Altitude breach alert: Not observed in the reviewed replay.
- Geofence breach alert: Not observed in the reviewed replay.
- Automatic compliance decision: N/A.

## Original Flight and Replay Timing

Original flight timestamps are based on the original TLOG timings reported in the team lead's evidence review on 2 December 2026 (UTC+3).

| Event | Original Flight (UTC+3) | Replay Session |
|---|---|---|
| Arming motors | 18:06:36 | 19:47:27 |
| Disarming motors | 18:08:27 | 19:47:54 |
| Armed duration | 111 seconds | 27 seconds |

Replay timestamps are session-display times and must not be treated as original flight timestamps.

## Additional Replay Observations

- 19:45:52 — PreArm: Fence enabled, need position estimate.
- 19:47:12 — Arming motors (earlier short cycle).
- 19:47:15 — Disarming motors (earlier short cycle).
- 19:47:54 — SIM Hit ground at 0.498725 m/s.

These messages do not establish a mission-rule violation.

## Limitations

- Replay was performed on a separate computer using the official flight log.
- Replay time zone and playback speed were not independently verified.
- The cause of the timestamp and duration discrepancy remains unverified.
- Original flight timestamps are used for mission-time evaluation.
- No automatic compliance decision was observed.

## Evidence

- [Replay screenshot](TC1-MissionPlanner-Messages.png)
- [Official flight screenshot](../30.png)
- [Original telemetry log](../../../flights/TC1-001/mav.tlog)

## Documentation Correction

Updated on 2 December 2026 following the team lead's evidence review to distinguish original flight timestamps from replay-session timestamps.

Original evidence files and recorded hashes remain unchanged.
