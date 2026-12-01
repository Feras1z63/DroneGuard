# DroneGuard A3 TC1-001 Ground Truth Evidence

Mohammed Aljaafari | 1 December 2026

## SIM results

- Complete SIM samples: 1,267.
- Peak altitude: 30.02 m above Home (limit 120 m).
- Maximum horizontal distance: 0.035 m from Home (limit 150 m).
- No altitude or geofence breach was observed.

## Operating-time evidence

- Approved window: 18:00–21:00, Riyadh (UTC+3).
- 18:06:36 — Arming motors.
- 18:08:25 — Ground contact.
- 18:08:27 — Disarming motors.
- Result: No operating-time breach observed. The arming-to-disarming interval was within the approved window.
- Source: timestamped Mission Planner messages.

## Log notes

- Reproduced from `00000002.BIN` using Home latitude −35.3632621, longitude 149.1652375, and altitude 584.17 m MSL.
- The reader reported `Truncated final packet`. The SIM results cover complete records.

## Sources

- [Flight files](https://github.com/Feras1z63/DroneGuard/tree/main/flights/TC1-001)
- [Published ground truth](https://github.com/Feras1z63/DroneGuard/blob/main/flights/TC1-001/ground_truth.txt)
