# A3-07-SM – Preliminary Mission Planner Setup

## Important Note

This document describes the preliminary setup performed on Sultan's personal computer on 30 November 2026.

It does not represent the approved benchmark environment used for the official A3 experiments.

The approved environment uses ArduCopter SITL 4.6.3 on Feras's benchmark desktop, with Mission Planner connected through UDP port 14550.

See the [Official Benchmark Setup](A3-07-SM_Benchmark_Setup.md) for the approved configuration.

## 1. Preliminary Environment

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

Preliminary local log directory:

`C:\Users\engsu\Documents\Mission Planner\logs`

Recorded file: `2026-11-30 19-55-01.tlog`

File size: 3,072,119 bytes.

## 5. Differences from the Official Benchmark

| Configuration | Preliminary | Official |
|---|---|---|
| SITL version | 4.8.0-dev | 4.6.3 |
| Connection | TCP 5760 | UDP 14550 |
| Geofence enabled | No | Yes |
| Maximum altitude | 100 m | 120 m |
| Fence radius | 150 m | 150 m |
| FENCE_ACTION | 1 | 0 (Report Only) |

No official TC1–TC5 tests were performed during this preliminary setup session.

The preliminary results must not be combined with the formal benchmark results.

## 6. Evidence

- [SITL connection](A3-07-SM-SITL-Connection.png)
- [Startup messages](A3-07-SM-Startup-Messages.txt)
- [Initial parameters](A3-07-SM-Initial-Parameters.param)
- [Geofence configuration](A3-07-SM-Geofence.png)
- [Telemetry replay](A3-07-SM-Telemetry-Replay.png)
- [Log verification](A3-07-SM-Log-Verification.txt)
- [Official benchmark setup](A3-07-SM_Benchmark_Setup.md)

## 7. Status

Preliminary setup completed on 30 November 2026.

The official benchmark environment was subsequently approved using SITL 4.6.3 on Feras's desktop.

This document is retained as historical evidence of the preliminary setup.

## Documentation Correction

Updated on 2 December 2026 to clearly distinguish the preliminary environment from the approved benchmark configuration.

Original evidence files and recorded hashes remain unchanged.
