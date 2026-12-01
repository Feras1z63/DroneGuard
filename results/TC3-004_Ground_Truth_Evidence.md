# DroneGuard A3 TC3-004 Ground Truth Evidence

Mohammed Aljaafari | 1 December 2026

## SIM results

- Complete SIM samples: 3,015.
- Peak altitude: 30.01 m above Home (limit 120 m).
- Maximum horizontal distance: 162.831 m from Home (limit 150 m).
- Geofence breach observed 178.599365 s after the first SIM sample (TimeUS 448254793). No altitude breach observed.
- Mission Planner alert: `Fence Breach BOUNDARY`.

## Operating-time evidence

- Approved window: 18:00–21:00, Riyadh (UTC+3).
- 19:55:06 — Arming motors.
- 19:59:52 — Disarming motors.
- Result: No operating-time breach observed. The arming-to-disarming interval was within the approved window.
- Source: Mission Planner screenshot and observations CSV. In the published `mav.tlog`, the matching `STATUSTEXT` messages were received at 19:55:06.355 and 19:59:52.921 Riyadh time.

## Log notes

- Reproduced from the published onboard BIN.
- The reader reported `Truncated final packet` at byte 21,565,432. The crossing was recorded in the complete packets.

## Sources

- [Flight files](https://github.com/Feras1z63/DroneGuard/tree/main/flights/TC3-004)
- [Published ground truth](https://github.com/Feras1z63/DroneGuard/blob/main/flights/TC3-004/ground_truth.txt)
- [Mission Planner observations](https://github.com/Feras1z63/DroneGuard/blob/main/baselines/mission_planner/mission_planner_observations.csv)
- [Mission Planner timing screenshot](https://github.com/Feras1z63/DroneGuard/blob/main/baselines/mission_planner/TC3-004_Time_Evidence.png)
- [Telemetry log](https://github.com/Feras1z63/DroneGuard/blob/main/flights/TC3-004/mav.tlog)
