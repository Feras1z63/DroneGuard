# A3-FZ-001: MAVLink Telemetry and Time Alignment

## Author
Feras Alzahrani

## Date
30 November 2026

## Objective
Evaluate the feasibility of recording MAVLink telemetry
and matching its boot-relative timestamps with ArduPilot
DataFlash position records.

## Environment
- AMD Ryzen 5 5600X
- 16 GB RAM
- Windows 11 Home with WSL2
- Ubuntu 24.04.5 LTS
- ArduCopter 4.6.3 (92b0cd78)
- Python 3.12.3
- pymavlink 2.4.50
- MAVProxy 1.8.75

## Method
A preliminary SITL experiment was conducted using a
simulated quadcopter. GLOBAL_POSITION_INT messages were
recorded through UDP port 14551 using pymavlink.

The first takeoff attempt failed after automatic
disarming. The second attempt succeeded, and the
reported relative altitude reached 29.998 m.

The onboard POS.TimeUS timestamps were converted from
microseconds to milliseconds and compared with MAVLink
time_boot_ms using nearest-neighbor matching.

A preliminary matching tolerance of 150 ms was used,
with no clock offset correction.

## Results

| Metric | Observed result |
|---|---:|
| MAVLink position records | 1547 |
| BIN position records | 2265 |
| Records within overlapping period | 1156 |
| Matched records | 881 |
| Unmatched records within overlap | 275 |
| Records outside overlap | 391 |
| Overlap match rate | 76.211% |
| Overall match rate | 56.949% |
| Mean matched time difference | 25.019 ms |
| Maximum matched time difference | 43.35 ms |
| Maximum nearest time difference | 34442.54 ms |
| Mean MSL altitude difference | 0.004936 m |
| Maximum MSL altitude difference | 0.110015 m |
| Largest BIN position logging gap | 68.899929 s |

## Findings
Timestamp matching was partially demonstrated.

A significant logging gap occurred between the
disarming and rearming events. LOG_DISARMED was set
to 0, which supports the explanation that position
logging was suspended while disarmed.

The small timestamp differences among matched records
support the feasibility of temporal correlation.

## Limitations
- The experiment used ArduCopter 4.6.3 rather than
  the version specified in the team benchmark plan.
- Clock synchronization was not independently verified.
- The 150 ms tolerance is preliminary.
- Both records originate from the same flight controller.
- Full landing coverage was not confirmed.
- The logging-gap explanation requires a controlled
  follow-up experiment.
- SHA-256 hashes were generated after the experiment,
  not through a signed acquisition-time manifest.

## Next Steps
- Confirm the unified benchmark environment and version.
- Repeat the experiment with continuous logging.
- Validate clock alignment assumptions.
- Evaluate correlation under missing or conflicting data.

## Evidence
- alignment_summary.json
- matched_positions.csv
- environment.txt
- SHA256SUMS.txt
- logging_parameters.txt
- Original telemetry and onboard flight logs

## Conclusion
Preliminary technical feasibility was demonstrated.
However, incomplete logging coverage must be considered
before using correlated evidence for mission decisions.
