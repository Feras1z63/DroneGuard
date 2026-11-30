# GRYPHON Preliminary Execution Test

Date: 30 November 2026
Performed by: Feras Alzahrani
Input flight: A3-FZ-001

## Objective

Validate GRYPHON execution on the proposed
central benchmark computer.

## Environment

- Ubuntu 24.04.5 LTS (WSL2)
- Python 3.12.3
- wxPython 4.2.1
- NumPy 1.26.4
- OpenCV 4.10.0.84
- pymavlink 2.4.50
- MAVProxy 1.8.75
- GRYPHON commit: d42bbfd7

## Compatibility Issue

The original source failed during map initialization
because elevation=True was incompatible with MAVProxy.

The compatibility patch changes elevation=True
to elevation="SRTM3", reproducing the A2 workaround.

## Results

- Log extraction completed.
- Analysis file generated.
- Map window displayed successfully.
- GUIDED and LAND flight modes displayed.
- No GPS signal loss reported by GRYPHON.
- No GPS altitude anomaly reported by GRYPHON.
- Input SHA256 unchanged after analysis.
- No traceback observed in the patched execution log.

## Limitations

Python, wxPython and OS differ from the A2 environment.
Complete terrain and map download was not verified.
The reported absence of anomalies does not establish
mission compliance or evidence authenticity.

This is a preliminary execution test, not a formal
comparative benchmark or independent validation
of GRYPHON's detection accuracy.

The patched session was manually interrupted
with Ctrl+C after the map was displayed.
Normal automatic process termination was not verified.
