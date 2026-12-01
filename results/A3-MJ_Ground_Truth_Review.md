# A3 Ground Truth Review

| Run | Complete SIM samples | Peak above Home | Maximum horizontal distance | Observed breaches |
| --- | ---: | ---: | ---: | --- |
| TC1-001 | 1267 | 30.02 m | 0.035 m | No altitude or geofence breach in the analyzed records |
| TC2-001 | 2663 | 150.01 m | 0.078 m | Altitude breach at 57.399531 s after first SIM record, no geofence breach reported |

TC1 was reproduced from the onboard BIN. Mission Planner recorded arming at 18:06:36, ground contact at 18:08:25, and disarming at 18:08:27 on 1 December 2026 (Riyadh, UTC+3). The arming-to-disarming interval falls within the approved 18:00–21:00 window.

TC2 values were checked against the published SIM output. Its breach time is relative to the first SIM record. Operating-time verification requires separate timestamp evidence.

- [TC1 flight evidence](../flights/TC1-001)
- [TC2 flight evidence](../flights/TC2-001)
- [SIM analysis script](../scripts/a3_sim_ground_truth.py)
- [SHA-256 manifest script](../scripts/a3_file_manifest.py)
- [SITL flight procedure](../setup/A3_SITL_Flight_Procedure.md)
