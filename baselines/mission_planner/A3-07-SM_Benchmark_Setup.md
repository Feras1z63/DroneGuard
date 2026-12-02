# A3-07-SM – Official Benchmark Setup

## Environment

- Benchmark computer: Feras's approved desktop.
- Operating system: Windows 11.
- Mission Planner: 1.3.83.
- Build: 1.3.9384.38258.
- ArduCopter SITL: 4.6.3 (92b0cd78).
- Connection: UDP 14550.
- Benchmark time zone: Riyadh (UTC+3).

## Configuration Verification

The baseline parameter file was compared with the actual parameter records of TC1-001, TC2-001 and TC3-004.

| Parameter | Verified value |
|---|---:|
| FENCE_ENABLE | 1 |
| FENCE_ALT_MAX | 120 m |
| FENCE_RADIUS | 150 m |
| FENCE_ACTION | 0 |
| FENCE_MARGIN | 2 m |
| LOG_BACKEND_TYPE | 1 |
| LOG_DISARMED | 0 |

All listed parameters matched across the three flights.

## Telemetry Log Directory Verification

The configured Mission Planner log directory was verified by Feras Alzahrani on the approved benchmark desktop on 2 December 2026.

Configured log directory:

`%USERPROFILE%\OneDrive\Documents\Mission Planner\logs`

Observed SITL telemetry subdirectory:

`SITL\QUADROTOR\1`

PowerShell filesystem verification was performed at 13:55:56 Riyadh time (UTC+3).

The directory exists, and five existing TLOG files were confirmed.

No configuration settings were changed, and no additional simulation was required.

The verification confirms the configured storage directory and the presence of telemetry files. It does not establish a one-to-one mapping between local session logs and official repository flight logs.

## Evidence

- [Benchmark connection screenshot](MissionPlanner_SITL_Connection.png)
- [Connection test](connection_test.md)
- [Approved configuration](../../DroneGuard_Baseline_4.6.3.param)
- [TC1 parameters](../../flights/TC1-001/mav.parm)
- [TC2 parameters](../../flights/TC2-001/mav.parm)
- [TC3 parameters](../../flights/TC3-004/mav.parm)
- [Mission Planner log path verification](https://github.com/Feras1z63/DroneGuard/blob/9da4db8/results/A3-FZ-Final-Audit/Mission_Planner_Log_Path_Verification.md)

## Documentation Correction

Updated on 2 December 2026 to incorporate the benchmark PC owner's log directory verification.

Original evidence files and recorded reference hashes remain unchanged.

## Status

All documented Mission Planner baseline setup requirements for A3-07-SM have been addressed.

Final reviewer approval remains pending.
