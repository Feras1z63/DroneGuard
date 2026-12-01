# DroneGuard A3 TC4-001 Ground Truth Evidence

Mohammed Aljaafari | 1 December 2026

## SIM results

- Complete SIM samples: 1,656.
- Peak altitude: 30.01 m above Home (limit 120 m).
- Maximum horizontal distance: 0.064 m from Home (limit 150 m).
- No altitude or geofence breach was observed.

## Operating-time evidence

- Approved window: 18:00–21:00, Riyadh (UTC+3).
- 21:46:48 — First heartbeat reporting armed.
- 21:49:19 — First heartbeat reporting disarmed after the flight.
- Result: Operating-time breach observed. The recorded armed interval was after 21:00.
- Source: Receiver timestamps in the published `mav.tlog`, converted to Riyadh time. These times reflect observed arm-state transitions at heartbeat resolution.

## Log notes

- Reproduced from the published onboard `00000001.BIN`.
- The reader reported `Truncated final packet` at byte 12,079,092. SIM results cover complete records.

## Sources

- [Flight files](https://github.com/Feras1z63/DroneGuard/tree/main/flights/TC4-001)
- [Published ground truth](https://github.com/Feras1z63/DroneGuard/blob/main/flights/TC4-001/ground_truth.txt)
- [Telemetry log](https://github.com/Feras1z63/DroneGuard/blob/main/flights/TC4-001/mav.tlog)
