# TC4 – Mission Planner Replay Timing Verification

## 1. Objective

Investigate the timestamp and duration discrepancy between the original TC4 flight and Mission Planner replay sessions.

## 2. Test Environment

- Test date: 2 December 2026
- Mission Planner: 1.3.83
- Build: 1.3.9384.38258
- Recorded ArduCopter version: 4.6.3
- Operating system: Windows
- Flight ID: TC4-001
- Local telemetry file: mav (5).tlog
- Replay speed setting: 1x

## 3. File Integrity Verification

The SHA-256 hash of the local TLOG matched the reference hash recorded in the official TC4-001 manifest.

SHA-256:

F871BA96A4823C674AED080EAD929091981EDFE5B89DF08691729B4CB52CC8A3

The reference file was not modified.

## 4. Timing Comparison

| Event | Original Flight (UTC+3) | Previous Replay | New Replay (1x) |
|---|---|---|---|
| Arming motors | 21:46:48 | 22:29:46 | 11:21:24 |
| Disarming motors | 21:49:19 | 22:30:07 | 11:24:20 |
| Armed duration | 151 seconds | 21 seconds | 176 seconds |

## 5. Observed Results

- Mission Planner displayed different message timestamps across replay sessions.
- The previous replay duration was 21 seconds.
- The new replay at the 1x setting produced an observed duration of 176 seconds.
- The difference between the original flight duration and the new replay duration was 25 seconds.
- The exact cause of the previous timing discrepancy was not established.

## 6. Limitations

- The playback speed used during the previous replay was not independently verified.
- Playback speed alone cannot be established as the cause of the discrepancy.
- Replay-session message timestamps must not be treated as original flight timestamps.
- The original TLOG timestamps remain the reference for operating-time compliance evaluation.

## 7. Evidence

- [Previous replay evidence](TC4-001_Time_Violation.png)
- [Replay speed setting](TC4_Replay_1x_Settings.png)
- [SHA-256 verification](TC4_SHA256_Verificatio.png)
- [New replay timestamps](TC4_Replay_1x_Timing.png)
- [Official flight manifest](../../../flights/TC4-001/manifest.csv)
- [Original telemetry log](../../../flights/TC4-001/mav.tlog)

## 8. Conclusion

The controlled replay confirmed that displayed message timestamps and observed durations can differ across Mission Planner replay sessions, even when using a telemetry file matching the official reference hash.

The original flight timestamps remain the basis for mission-time compliance evaluation. The exact cause of the timing discrepancy remains unverified.

This investigation was supplementary and does not replace the original TC4 benchmark results.
