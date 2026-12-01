### 2. Baseline Setup — Mission Planner

Mission Planner 1.3.83 (build 1.3.9384.38258) was configured on the approved Windows 11 benchmark desktop and connected to ArduCopter SITL 4.6.3 running under WSL2 through UDP port 14550.

The baseline parameter file specifies an enabled geofence, a maximum altitude of 120 m, a circular boundary with a 150 m radius, and a 2 m fence margin. FENCE_ACTION was set to 0 (Report Only) to support observation of violations without an automatic fence recovery action. DataFlash file logging was enabled, while disarmed logging was disabled.

The authorized mission window was defined as 18:00–21:00 (UTC+3). Mission Planner is evaluated for its reported warnings, telemetry visualization, and manual evidence review rather than assumed automatic mission-compliance decisions. Observed test results and limitations are documented in Section 6.
