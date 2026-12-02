# Independent GRYPHON Baseline Verification

## Environment

- Date: 2 December 2026
- Execution window: approximately 14:08-14:20 UTC+3
- Auditor: Feras Alzahrani
- Platform: Approved benchmark desktop, Ubuntu WSL2
- Python: 3.12.3
- pymavlink: 2.4.50
- MAVProxy: 1.8.75
- wxPython: 4.2.1

GRYPHON source commit:
d42bbfd7cf96ab4c079471851e563ec4ff963529

DroneGuard source commit: e7b0b09

The reference compatibility patch was confirmed
as already applied using a reverse application check.

No broken Python requirements were reported.

## Independent Execution Results

| Case | Timeline lines | Exit status | Input integrity |
|---|---:|---:|---|
| TC1 | 634 | 0 | PASS |
| TC2 | 1331 | 0 | PASS |
| TC3 | 1508 | 0 | PASS |
| TC4 | 828 | 0 | PASS |
| TC5 | 1331 | 0 | PASS |
| Total | 5632 | - | 5/5 PASS |

All five executions completed successfully on
the approved benchmark desktop.

## TC2 and TC5 Comparison

TC2 and TC5 have different input BIN hashes.

Their generated GRYPHON timelines are byte-identical.

Shared timeline SHA-256:

9fbfb5963460f7210960646204945670de6bf462787859eca6254295c2029120

TC5 synthetic input SHA-256:

f5f51c1b90c1c106f28513ab05cd97613bac899dfd5c897d26086f8013112084

The comparison confirms that the tested synthetic
modification did not produce a distinguishable
GRYPHON timeline in this configuration.

## Evidence Preservation

All executions used independent copies of the
repository BIN files.

Input hashes remained unchanged before and after
each execution.

Original BIN files are not duplicated in this folder.

Each case includes:

- Generated analysis timeline
- Execution log
- Exit status
- Before-execution SHA-256
- After-execution SHA-256

Environment details and timeline comparisons
are included separately.

## Limitations

Successful execution does not establish automatic
mission-rule violation detection.

GRYPHON is evaluated as a forensic analysis baseline,
not a complete mission compliance verifier.

Identical timelines do not establish input authenticity.

Findings are limited to the tested cases, software
configuration and synthetic modification scenario.

No live aircraft or additional simulation flights
were required for this verification.

## Conclusion

Independent execution: PASS (5/5).
Input evidence preservation: PASS (5/5).
Timeline line-count reproduction: PASS (5/5).
TC2-TC5 byte-identical timeline comparison: confirmed.

Final reviewer approval remains pending.
