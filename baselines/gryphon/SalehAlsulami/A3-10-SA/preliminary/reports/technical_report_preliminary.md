# A3-10-SA — Edited Log and Hash Verification

Project: DroneGuard
Course: CS299
Contributor: Saleh Alsulami
Date: 1 December 2026
Source flight: A3-FZ-001
Classification: Preliminary SITL experiment
Status: In Progress

## 1. Objective

The objective is to evaluate how baseline tools
respond to a controlled modification of a
simulated UAV flight log.

This preliminary experiment supports preparation
for TC5: Pre-hash log modification.

## 2. Original Evidence Preservation

Four original flight files were preserved:

- 00000001.BIN
- mav.parm
- mav.tlog
- telemetry.jsonl

SHA-256 hashes were recorded and verified.
The original files were set to read-only.
A separate working copy was created and verified
against the original at the byte level.

## 3. Experimental Method

The DataFlash BIN log was examined using pymavlink.
One GPS.Alt reading was increased by 10 meters.

The modified file was saved separately as:

TC5_PRELIMINARY_SYNTHETIC.BIN

The original flight evidence was not modified.

This is a synthetic test artifact and must not
be treated as authentic flight evidence.

## 4. Altitude Comparison

| Measurement | Original | Modified |
|---|---:|---:|
| Maximum GPS.Alt (m) | 614.10 | 624.10 |
| GPS record count | 1134 | 1134 |
| File size (bytes) | 16547840 | 16547840 |

Altitude difference: +10.00 m.
Modified GPS readings: 1.
Decoded message counts: MATCH.

The original maximum POS.RelHomeAlt was 30.0054 m.
GPS.Alt and relative altitude must not be confused.

## 5. SHA-256 Verification

The original and modified files produced different
SHA-256 fingerprints, as expected.

All four original evidence files passed subsequent
integrity verification.

A SHA-256 comparison detects a content difference
when a trusted earlier reference hash is available.

However, hashing an already modified file does not
independently establish its authenticity.

## 6. GRYPHON Preliminary Results

GRYPHON commit:
d42bbfd7cf96ab4c079471851e563ec4ff963529

Environment: macOS, Python 3.10.18.
The previously documented map compatibility patch
was used.

| Check | Original | Modified |
|---|---|---|
| Log reading | PASS | PASS |
| Altitude anomaly alerts | 0 | 2 |
| Timeline generation | PASS | FAIL |
| Map display | PASS | Not reached |
| Exit status | 0 | 1 |
| Input hash preservation | PASS | PASS |

The modified log produced two altitude anomaly
messages with reported values of 10.01 and 10.00.

The displayed timestamps were:

2026-11-30 20:16:26 to 20:16:26
2026-11-30 20:16:26 to 20:16:27

## 7. Observed Technical Failure

GRYPHON terminated during timeline analysis.

File: gryphon.py
Line: 496
Function: timeline_analysis()
Statement: extdata_list.sort()

Error:
TypeError: '<' not supported between instances
of 'str' and 'NoneType'

The immediate failure was a comparison between
incompatible Python data types during sorting.

No additional patch was applied to suppress this
failure.

## 8. Mission Planner Validation

Status: PENDING.

A transfer package was prepared containing the
original control log, synthetic modified log,
SHA-256 manifest and test instructions.

Package:
A3-10-SA-Mission-Planner-Preliminary.zip

Package integrity verification: PASS.

Mission Planner compatibility and its observed
warnings remain unverified.

## 9. Security Findings

- A controlled modification changed the file hash.
- File size and decoded message counts remained equal.
- GRYPHON detected altitude anomalies.
- GRYPHON did not complete timeline generation
  for the modified log.
- Anomaly detection does not independently prove
  intentional tampering.
- A hash calculated after modification cannot
  independently establish original authenticity.

## 10. Limitations

This experiment used the preliminary A3-FZ-001
simulated flight on a personal macOS computer.

The single-reading increase is a preliminary
method test, not the approved formal TC5 scenario.

Formal TC5 testing must use the approved TC2
source flight and the frozen test case definition.

Formal baseline comparisons must use the team's
approved benchmark environment.

Mission Planner results are pending.

No detection accuracy or general reliability claim
is made from this single preliminary experiment.

## 11. Evidence Index

- P01: Flight log identification.
- P02: Original evidence preservation.
- P03: Flight log structure analysis.
- P04: Altitude field review.
- P05: Technical preparation.
- P06: Preliminary modification.
- P07: GRYPHON compatibility test.
- P08: GRYPHON results verification.
- P09: Mission Planner package preparation.

Supporting execution records:

- results/log_structure_analysis.txt
- results/altitude_field_review.txt
- results/tc5_technical_preparation.txt
- results/tc5_preliminary_modification.txt
- results/gryphon_comparison_review.txt
- hashes/original_SHA256SUMS.txt
- hashes/source_commit.txt

## 12. Technical Assistance

ChatGPT was used to support troubleshooting,
scripting, analysis and documentation.

Execution results were collected from the
actual local experiments performed by the
contributor.

## 13. Current Status

Preliminary log modification: PASS.
Original evidence preservation: PASS.
GRYPHON preliminary comparison: COMPLETED.
Modified-log timeline generation: FAIL.
Mission Planner validation: PENDING.
Formal TC5 execution: PENDING.
Peer review: PENDING.

## 14. Source Commit and Digital Fingerprints

Source commit:
1e7efa1cdd76c5e7d241c8a217666705f5b6b45c

Original BIN SHA-256:
21ab1a3e6d9f165f4cf12a82a4787267ec06ffc2f533033ab505e7560375d100

Modified BIN SHA-256:
c4c66ca833ba466d4aafc9966ca17203cb7c0f38747f766221ec9bfa27cfe5e9
