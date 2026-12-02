# A3-07-SM - Mission Planner Log Path Verification

## Verification Information

- Date: 2 December 2026
- Verified by: Feras Alzahrani
- Environment: Approved benchmark desktop
- Operating system: Windows 11
- Mission Planner baseline version: 1.3.83

## Configured Log Directory

The configured log directory was checked through
Mission Planner settings.

%USERPROFILE%\OneDrive\Documents\Mission Planner\logs

The observed SITL telemetry subdirectory is:

SITL\QUADROTOR\1

The Windows account name is omitted for privacy.

## Filesystem Verification

PowerShell verification was performed at 13:55:56
on 2 December 2026, Riyadh time (UTC+3).

Directory exists: True

| Existing TLOG file | Size (bytes) |
|---|---:|
| 2026-12-01 21-38-45.tlog | 7855424 |
| 2026-12-01 18-02-21.tlog | 23666247 |
| 2026-12-01 17-53-50.tlog | 2053810 |
| 2026-12-01 17-41-11.tlog | 3353313 |
| 2026-12-01 17-35-43.tlog | 508196 |

## Supporting Screenshots

- A3_FZ_25_MP_Tlog_Path.png
- A3_FZ_26_MP_Log_Settings.png

Screenshots are retained by the benchmark PC owner
for inclusion in the team evidence folder.

## Conclusion

The configured log directory and existing telemetry
files were confirmed on the approved benchmark PC.

No configuration settings were changed.
No new flight or simulation was required.

The log-path verification requirement of A3-07-SM
has been addressed.

This verification does not establish a one-to-one
mapping between local session logs and official
repository flight logs.

Final reviewer approval remains pending.
