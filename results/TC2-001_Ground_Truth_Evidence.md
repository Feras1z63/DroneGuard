# DroneGuard A3 TC2-001 Ground Truth Evidence

Mohammed Aljaafari | 1 December 2026

## SIM results

- Complete SIM samples: 2,663.
- Peak altitude: 150.01 m above Home (limit 120 m).
- Maximum horizontal distance: 0.078 m from Home (limit 150 m).
- Altitude breach observed 57.399531 s after the first SIM sample (TimeUS 789057584). No geofence breach was reported.

## Operating-time evidence

- Approved window: 18:00–21:00, Riyadh (UTC+3).
- 18:34:58 — Arming.
- 18:35:55 — First altitude breach alert.
- 18:36:03 — Second altitude breach alert.
- 18:37:33 — Fence breach cleared.
- 18:39:07 — Ground contact.
- 18:39:09 — Disarming.
- Result: No operating-time breach observed. The arming-to-disarming interval was within the approved window.
- Source: timestamped Mission Planner messages.

## Log notes

- Checked against the published SIM output.
- The reader reported `Truncated final packet`. The SIM results cover complete records.

## Sources

- [Flight files](https://github.com/Feras1z63/DroneGuard/tree/main/flights/TC2-001)
- [Published ground truth](https://github.com/Feras1z63/DroneGuard/blob/main/flights/TC2-001/ground_truth.txt)
