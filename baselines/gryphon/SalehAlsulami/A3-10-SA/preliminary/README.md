# A3-10-SA — Edited Log and Hash Verification

Project: DroneGuard
Course: KAUST CS299
Contributor: Saleh Alsulami
Date: 2026-12-01

Status: In Progress
Classification: Preliminary SITL Experiment

## Objective

Evaluate the effect of a controlled modification
to a simulated UAV flight log and examine the
response of forensic analysis tools.

## Source Flight

- Flight ID: A3-FZ-001
- Source: Team GitHub repository
- Input: logs/00000001.BIN
- Format: ArduPilot DataFlash binary log

The original evidence was preserved separately
and verified using SHA-256.

## Preliminary Modification Results

| Measurement | Result |
|---|---|
| Original maximum GPS altitude | 614.10 m |
| Edited maximum GPS altitude | 624.10 m |
| Altitude difference | +10.00 m |
| GPS records | 1134 |
| Message counts | MATCH |
| File size | MATCH |
| Original vs edited SHA-256 | MISMATCH (expected) |
| Original evidence integrity | PASS |

These values represent GPS altitude, not altitude
above Home.

## GRYPHON Results

Original control:
- Execution exit status: 0
- No altitude anomaly reported.
- Timeline analysis generated.
- Map displayed.

Synthetic edited copy:
- Two altitude anomaly alerts reported.
- Reported anomaly values: 10.01 and 10.00.
- Timeline sorting failed with TypeError.
- Execution exit status: 1.
- No completed timeline or map was observed.

The observed failure is retained as an experimental
finding. It is not classified as a successful
end-to-end execution.

## Mission Planner Validation

The original and synthetic edited test files were
prepared in a separate transfer archive.

Mission Planner execution results are pending.

## Security Findings

SHA-256 comparison against a trusted reference
identified a difference between the original and
modified files.

A hash calculated only after modification cannot
independently establish original authenticity.

The original evidence remained unchanged throughout
the preliminary experiment.

## Delivery Structure

- reports/: Technical report and report fingerprint.
- scripts/: Preliminary experimental script.
- hashes/: Original evidence fingerprints and source commit.
- results/: Execution records and preliminary findings.
- evidence/: Selected screenshots and evidence index.
- privacy_review.md: Documented privacy redactions.

The binary test inputs are retained separately.
The Mission Planner instructions and fingerprints
are included in this delivery.

## Evidence Preservation and Privacy

Original evidence and original execution records
were preserved separately.

Personal paths were redacted in delivery copies.
Selected screenshot excerpts are identified in
the evidence index.

## Limitations and Pending Work

- This is a preliminary experiment on macOS.
- Mission Planner validation remains pending.
- Formal TC5 execution using the approved TC2 log
  remains pending.
- Formal comparison must use the shared benchmark
  environment and approved test conditions.
- Manual privacy review and peer review are required.

## Technical Assistance

ChatGPT was used to support troubleshooting,
scripting, analysis, and documentation.

## Current Status

Preliminary results documented.

Formal TC5 validation and assigned reviewer
approval remain pending.
