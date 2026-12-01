# A3-W-SA - Section 2: GRYPHON Baseline

## Report Contribution

GRYPHON was selected as the forensic baseline for
offline UAV flight log analysis. It extracts flight
information, GPS records, flight modes, and altitude
anomalies from ArduPilot DataFlash (.BIN) logs.

The team installed GRYPHON using commit d42bbfd7
on the shared benchmark computer running Ubuntu
24.04.5 LTS (WSL2), with Python 3.12.3,
pymavlink 2.4.50, MAVProxy 1.8.75, NumPy 1.26.4,
OpenCV 4.10.0.84, and wxPython 4.2.1.

A compatibility issue prevented the map from
opening. The team resolved it by replacing
elevation=True with elevation="SRTM3" in
mavflightview.py. This change addressed map
compatibility without modifying the anomaly
detection logic.

The preliminary flight A3-FZ-001 was processed
through log extraction, timeline generation, and
map visualization. Additional testing on macOS
verified the original log integrity and demonstrated
altitude anomaly detection on a synthetic modified
copy. However, the modified-log run failed during
timeline sorting.

Installation instructions, dependencies, compatibility
patches, execution records, and SHA-256 manifests
are available in the project repository. Formal
benchmark results will be reported separately
in Section 6.

## Supporting Evidence

Team preliminary baseline:
https://github.com/Feras1z63/DroneGuard/tree/main/baselines/gryphon/GRYPHON-001

A3-09-SA setup and technical verification:
https://github.com/Feras1z63/DroneGuard/pull/1

A3-10-SA preliminary modification and integrity:
https://github.com/Feras1z63/DroneGuard/pull/2

GRYPHON source repository:
https://github.com/emantas/gryphon_dft

GRYPHON source commit:
d42bbfd7cf96ab4c079471851e563ec4ff963529

## Limitations

- Preliminary results are not formal benchmark results.
- Fresh WSL2 installation was not independently verified.
- The modified-log GRYPHON execution was incomplete.
- Mission Planner validation remains pending.
- Formal results must use the approved benchmark environment.

## Technical Assistance

ChatGPT was used to support troubleshooting,
scripting, analysis, and documentation.

## Current Status

Section 2 draft prepared for team integration.
Section 6 and formal benchmark results remain pending.
Reviewer approval remains pending.
