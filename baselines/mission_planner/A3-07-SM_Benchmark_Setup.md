# A3-07-SM – Official Benchmark Setup

## Environment
- Benchmark computer: Feras's approved desktop.
- Mission Planner: 1.3.83.
- Build: 1.3.9384.38258.
- ArduCopter SITL: 4.6.3 (92b0cd78).
- Connection: UDP 14550.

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

## Evidence

- [Benchmark connection screenshot](MissionPlanner_SITL_Connection.png)
- [Connection test](connection_test.md)
- [Approved configuration](../../DroneGuard_Baseline_4.6.3.param)
- [TC1 parameters](../../flights/TC1-001/mav.parm)
- [TC2 parameters](../../flights/TC2-001/mav.parm)
- [TC3 parameters](../../flights/TC3-004/mav.parm)

## Pending Verification

The local Mission Planner telemetry log directory on the approved benchmark computer remains to be confirmed. Official flight telemetry files are available in the repository under flights/.
