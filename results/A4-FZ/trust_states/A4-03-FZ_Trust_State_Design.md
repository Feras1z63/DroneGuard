# A4-03-FZ - Evidence Trust State Design

Owner: Feras Alzahrani
Date: 2026-12-03
Status: Draft - pending 4 December review
Components: C5 and C6

## 1. Objective

Define collection-time verification and
cross-source consistency as explicit evidence
trust states before per-rule decision-making.

Each assessment returns:
- Satisfied
- Failed
- Unknown

Unknown must never be treated as Satisfied.

## 2. Collection Time Verification (C5)

### Required inputs

- Ground-station receive timestamps in UTC.
- Clock synchronization status.
- Clock offset and uncertainty evidence.
- Evidence collection start and end times.
- Signed manifest and signing time.
- Mission and run identifiers.
- Boot-relative timestamps where available.

### Satisfied

A documented time reference and valid clock
evidence establish the collection time within
the approved uncertainty limits for the
assessed interval.

### Failed

Available evidence demonstrates an invalid
timestamp, unacceptable clock offset, or
a confirmed timestamp contradiction.

### Unknown

The time reference, synchronization evidence,
clock uncertainty, or timestamp mapping is
missing or insufficient.

Boot-relative timestamps alone cannot verify
absolute collection time.

NTP status and manifest signing time alone
do not establish trusted collection time.

### Proposed reason codes

- TIME_REFERENCE_VERIFIED
- TIME_OFFSET_EXCEEDED
- TIME_CONTRADICTION
- TIME_REFERENCE_MISSING
- CLOCK_EVIDENCE_INSUFFICIENT
- TIMESTAMP_MAPPING_UNKNOWN

## 3. Cross-source Consistency (C6)

### Required inputs

- Onboard BIN POS records.
- Ground telemetry GLOBAL_POSITION_INT records.
- Source identifiers and controller identifiers.
- TimeUS and time_boot_ms.
- Comparable altitude and position fields.
- Approved alignment and discrepancy thresholds.

Mission Planner TLOG comparison is subject
to compatible field and timestamp availability.

### Proposed assessment procedure

1. Confirm source and run identity.
2. Check timestamp units and clock mapping.
3. Identify overlapping recording intervals.
4. Align comparable records.
5. Compare measurements in the same units
   and coordinate or altitude reference frame.
6. Record differences and matching coverage.
7. Return a scoped trust state with reasons
   and evidence references.

### Satisfied

Comparable records have sufficient overlap
and valid alignment, and no unresolved
discrepancy exceeds the approved thresholds
within the assessed scope.

### Failed

A confirmed discrepancy between comparable,
validly aligned records exceeds the approved
discrepancy threshold.

### Unknown

Insufficient overlap, incompatible fields,
uncertain clock mapping, or missing evidence
prevents a reliable comparison.

### Proposed reason codes

- SOURCES_CONSISTENT
- ALTITUDE_CONFLICT
- POSITION_CONFLICT
- INSUFFICIENT_OVERLAP
- ALIGNMENT_UNCERTAIN
- INCOMPATIBLE_MEASUREMENTS

## 4. A3 Experimental Basis

Evidence: results/A3-FZ-ALIGN-Official/

- Four official SITL flights evaluated.
- 8,987 telemetry position records.
- 3,081 records within overlapping intervals.
- 3,081/3,081 overlapping records matched.
- Initial alignment tolerance: 150 ms.
- Maximum observed time difference: 39.108 ms.
- Maximum observed MSL difference: 0.099963 m.
- Eight input file hashes remained unchanged.
- Twelve archived output hashes were verified
  on 3 December 2026.

These results establish alignment feasibility,
not independent measurement accuracy.

## 5. Proposed Threshold Profile

Initial alignment tolerance: 150 ms (draft).

Pending calibration and approval:
- Clock offset and uncertainty limits.
- Minimum sufficient matching coverage.
- Altitude discrepancy tolerance.
- Position discrepancy tolerance.

Threshold values must be frozen before
held-out evaluation.

## 6. A5 Validation Plan

Collection-time cases:
- Documented valid clock reference.
- Missing synchronization evidence.
- Confirmed clock contradiction.
- Missing absolute timestamp mapping.

Cross-source consistency cases:
- Comparable consistent recordings.
- Confirmed measurement discrepancy.
- Insufficient overlap.
- Incompatible timestamp or measurement fields.

These are planned tests, not completed results.

## 7. Interface Integration

Output: trust_state.json

C5 returns collection_time states per source.
C6 returns source_consistency states per pair.

Each assessment records:
- State and status.
- Source identity or source pair.
- Assessment scope.
- Reason codes and descriptions.
- Relevant measurements.
- Evidence references where available.

C7 consumes the trust states through the
approved per-rule requirements matrix.

C5 and C6 do not issue mission-rule decisions.

## 8. Limitations

- Sources from the same controller are correlated.
- Agreement does not prove physical accuracy.
- Timestamp alignment does not prove UTC accuracy.
- Overlap does not establish full flight coverage.
- MSL and relative altitude must not be mixed.
- The historical TC1 manifest mismatch remains
  documented separately and unresolved.
- Missing evidence must not imply trust.

## 9. Pending 4 December Review

- Approve collection-time verification conditions.
- Coordinate clock and manifest evidence with SA.
- Coordinate coverage and quality criteria with MJ.
- Coordinate per-rule eligibility with AH.
- Approve reason codes and threshold policy.
- Review required evidence references in schemas.
- Define how pairwise states inform source eligibility.

This document is a design proposal.
No final trust thresholds or decision policy
are approved by this draft.
