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
- TC5 Mission Planner and single-log validation
  remain pending.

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

## Evidence Locations

- baselines/gryphon/TC1-GRYPHON/
- baselines/gryphon/TC2-GRYPHON/
- baselines/gryphon/TC3-GRYPHON/
- baselines/gryphon/TC4-GRYPHON/
- baselines/gryphon/TC5-GRYPHON/
