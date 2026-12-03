# DroneGuard - A4 Report Contribution

Contributor: Feras Alzahrani
Date: 3 December 2026
Architecture: v4
Interface contract: v0.3
Status: Ready for report integration

## 1. Introduction

DroneGuard investigates whether explicit
evidence-trust assessment can improve drone
mission verification beyond conventional
single-log checks. The system evaluates maximum
altitude, geofence boundaries and permitted
operating time while distinguishing reliable
evidence from incomplete or inconsistent records.

The A3 experiments established component-level
feasibility and demonstrated limitations of
existing baseline tools. Following instructor
feedback, A4 introduces five explicit trust
states and rule-specific evidence eligibility
to prevent unsupported conclusive decisions.

## 2. System Architecture - FZ Contribution

The proposed architecture comprises ten
components (C1-C10). DataFlash BIN, Mission
Planner TLOG and independently recorded JSONL
files enter evidence preservation and management
before trust assessment. C4-C6 assess integrity,
collection time, temporal coverage, measurement
quality and cross-source consistency.

C7 evaluates eligible evidence and produces
Compliant, Violation or Inconclusive decisions
with supporting references. C8 presents these
results, while C9 preserves native baseline
outputs for C10 evaluation. Simulator reference
data are restricted to evaluation.

Architecture v4 includes editable diagram
sources. Six file hashes were verified and both
SVG diagrams were reproduced identically.

Figure: architecture_v4_highlevel.pdf

## 3. Evidence Trust States - FZ Contribution

Collection-time verification distinguishes
measurement time, recorder receive time,
preservation time and signing time. A Satisfied
assessment requires a justified time reference,
timestamp mapping and acceptable uncertainty.
Confirmed contradictions produce Failed;
insufficient clock evidence produces Unknown.

Cross-source consistency compares measurements
within compatible temporal and reference-frame
scopes. Confirmed relevant discrepancies produce
Failed, while insufficient overlap or uncertain
alignment produces Unknown.

A3 alignment matched all 3,081 overlapping
telemetry records out of 8,987 total records,
with maximum temporal and MSL altitude
differences of 39.108 ms and 0.099963 m,
respectively. These results demonstrate
alignment feasibility rather than full flight
coverage, absolute UTC accuracy or independent
physical measurement accuracy.

## 4. Interfaces and Algorithms - FZ Contribution

The v0.3 JSON interface contract defines
mission policy, evidence manifests, bundles,
trust assessments, decisions and baseline results.
It includes explicit scope, evidence references,
configuration identifiers and execution status.

Structural and selected semantic validation
passed 69 tests. Regeneration preserved all
13 JSON file hashes. Seven selected baseline
contract comparison targets were satisfied,
compared with four in v0.2.

These results validate selected interface
constraints, not operational integrity or
mission-decision correctness. Actual signature
verification, reference resolution and
eligibility enforcement are A5 requirements.

## 8. Delivery Plan and Semester 2 - FZ Contribution

A5 will integrate the minimum file-based
verification pipeline, including evidence
binding, trust assessment, rule decisions,
static reporting and baseline comparison.
The proposed pilot uses six new parent flights
and four derived evidence bundles.

Semester 2 extends the prototype with REST
services, live reporting, stronger time
verification, key management and expanded
experimental evaluation. The proposed core
benchmark includes 18 new parent flights and
15 derived bundles, covering 33 cases and
four internal ablation variants.

Thresholds and scoring policies will be
calibrated using development data and frozen
before held-out evaluation.

## Supporting Evidence - Outside Report Body

Architecture v4:
https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture

Interface v0.3:
https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3

Trust-state design:
https://github.com/Feras1z63/DroneGuard/tree/7c68b25/results/A4-FZ/trust_states

Delivery and experimental plans:
https://github.com/Feras1z63/DroneGuard/tree/7c68b25/results/A4-FZ/delivery_plan

## Integration Notes - Outside Report Body

- Combine Sections 2-4 with the relevant
  SM, SA, MJ and AH contributions.
- Combine the proposed experiment allocation
  with MQ's evaluation protocol.
- Keep detailed algorithms and test matrices
  in linked technical evidence.
- Do not report proposed experiments as
  completed tests.
- Check all final links and page allocation
  during report integration.
