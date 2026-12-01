# A3-07-SM – Mission Planner Baseline Setup

## 1. Environment

- Operating system: Windows
- Mission Planner: 1.3.83
- Build: 1.3.9384.38258
- ArduCopter SITL: V4.8.0-dev (6034266b)
- Vehicle frame: QUAD/PLUS
- Connection: TCP, port 5760
- Simulation speed: 1x

## 2. Setup Procedure

1. Launch Mission Planner.
2. Open the Simulation tab.
3. Select Skip Download and Multirotor.
4. Confirm the SITL connection.
5. Review the GPS and EKF startup messages.
6. Open CONFIG and Full Parameter List.
7. Review and export the current parameters.
8. Disconnect to finalize the telemetry log.
9. Load the saved telemetry log and verify playback.

## 3. Initial Geofence Configuration

| Parameter | Value |
|---|---:|
| FENCE_ENABLE | 0 |
| FENCE_ALT_MAX | 100 m |
| FENCE_ALT_MAX_TP | 1 |
| FENCE_RADIUS | 150 m |
| FENCE_ACTION | 1 |
| FENCE_TYPE | 7 |
| FENCE_MARGIN | 2 m |
| FENCE_AUTOENABLE | 0 |

No fence parameters were changed during this preliminary test.

## 4. Observed Results

- SITL connection: Successful.
- GPS initialization: Successful.
- EKF3 initialization: Successful.
- Parameter export: Successful.
- Telemetry recording: Successful.
- Telemetry replay: Successful.

Log directory:

`C:\Users\engsu\Documents\Mission Planner\logs`

Recorded file: `2026-11-30 19-55-01.tlog`

File size: 3,072,119 bytes.

## 5. Limitations and Pending Work

The current SITL firmware differs from the version specified in the A3 tracker (V4.7.3). The geofence is disabled, and the current altitude limit is 100 m rather than the planned 120 m.

The benchmark laptop and final configuration still need team approval. No official TC1–TC5 tests were performed during this setup session.

## 6. Status

Preliminary baseline setup completed. Final benchmark configuration and repository documentation are pending.