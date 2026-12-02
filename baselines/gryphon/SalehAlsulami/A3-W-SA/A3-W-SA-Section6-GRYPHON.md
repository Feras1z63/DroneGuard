# Section 6 - GRYPHON Results and Technical Feasibility

## Experimental Results

GRYPHON generated timeline and map evidence
for all five evaluated test cases. TC1 was
reproduced on WSL2, while TC2-TC5 were
executed on macOS.

| Case | Ground Truth | Timeline Lines | Observed GRYPHON Result |
|---|---|---:|---|
| TC1 | Normal flight | 634 | Timeline and map generated; no GPS anomalies reported. |
| TC2 | Altitude violation: 150.01 m against 120 m limit | 1331 | No GPS altitude anomaly reported; automatic altitude compliance was not established. |
| TC3 | Geofence violation: 162.831 m against 150 m limit | 1508 | Flight path displayed; no matching violation keywords in the timeline. |
| TC4 | Operation after 21:00 Riyadh time | 828 | Timestamps extracted; automatic operating-time compliance was not established. |
| TC5 | Controlled POS altitude modification | 1331 | No controlled modification reported; timeline identical to TC2. |

## Evidence Integrity

SHA-256 hashes calculated before and after
GRYPHON analysis matched for all five inputs.

For TC5, a separate synthetic copy was created
from the official TC2 log. The maximum recorded
POS.RelHomeAlt changed from 150.017 m to 110.000 m
across 1,083 modified records.

The original log remained unchanged. GPS, SIM,
BARO and other decoded fields were preserved.

The original and synthetic hashes differed,
confirming modification through external
comparison against the trusted original hash.

GRYPHON produced identical timelines for TC2
and TC5. The controlled POS modification was
not reported in this experiment.

## Baseline Comparison

Team Mission Planner results reported altitude
and geofence breach warnings for TC2 and TC3.

GRYPHON provided useful forensic timelines,
flight modes, timestamps and map visualization.
However, automatic evaluation against the
approved mission limits was not established.

The results demonstrate a difference between
forensic reconstruction, anomaly detection
and mission compliance verification.

Team Results Rev3 reports that Mission Planner
identified altitude-field differences and retained
breach messages in TC5. No automatic tampering
alert was observed.

The Single-log check reported 110.0 m and an
altitude result of Compliant, a false negative
relative to the original TC2 SIM ground truth.
Confirmation of its input SHA-256 remains pending.

Different altitude reference frames alone do not
establish tampering.

[Team Results Rev3](../../../../results/A3-MQ/A3_TC1-TC5_Results_Rev3.csv).

## Technical Limitations

- TC1 terrain download failed.
- Full terrain coverage was not verified.
- Truncated final packets were reported in
  several official logs.
- Timeline coverage does not establish exact
  airborne duration.
- A hash generated after modification cannot
  independently establish original authenticity.
- Unified test PC validation remains pending.
- TC5 Single-log input SHA-256 confirmation
  remains pending.

## Implications for DroneGuard

The observed results support the feasibility
and motivation of combining:

- Explicit altitude, geofence and operating-time
  compliance checks.
- Trusted reference hashes.
- Cross-field flight-log consistency verification.
- Traceable forensic evidence and investigation.

These are proposed DroneGuard capabilities,
not completed system-level evaluation results.

## Supplementary Verification

TC2-TC5 were executed on a MacBook Pro
(MacBookPro14,2), Intel Core i7-7567U,
16 GB RAM, macOS 13.7.8 and Python 3.10.18.
The environment was verified on 2 December 2026.

GRYPHON uses time.localtime() for timestamp
formatting. Recorded timeline boundaries are
consistent with the team's Riyadh-time evidence
(UTC+3). Timeline coverage is not airborne
duration or replay-session duration.

TC1 was reproduced by Sultan on WSL2.
Exact hardware and historical timezone
configuration require his confirmation.

SIM data is reserved for ground truth
evaluation, not baseline compliance decisions.

TC1 telemetry verification confirmed that the
original prefix matches the recorded SHA-256.
The published file contains 65 additional
receive_timeout records (8,710 bytes).

The official TC1 evaluation BIN matches its
manifest. Original evidence and the original
manifest remain unchanged.

See the supplementary evidence package:
[Environment, timestamp and integrity verification](../../../../results/A3-SA-Followup/README.md).

## Evidence Locations

- baselines/gryphon/TC1-GRYPHON/
- baselines/gryphon/TC2-GRYPHON/
- baselines/gryphon/TC3-GRYPHON/
- baselines/gryphon/TC4-GRYPHON/
- baselines/gryphon/TC5-GRYPHON/
