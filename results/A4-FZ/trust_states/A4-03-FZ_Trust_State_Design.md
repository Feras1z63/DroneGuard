# A4-03-FZ - Evidence Trust State Design

Owner: Feras Alzahrani
Date: 2026-12-03
Status: A4 target design - implementation and calibration pending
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

## 9. Implementation and Integration Requirements

- Approve collection-time verification conditions.
- Coordinate clock and manifest evidence with SA.
- Coordinate coverage and quality criteria with MJ.
- Coordinate per-rule eligibility with AH.
- Approve reason codes and threshold policy.
- Review required evidence references in schemas.
- Define how pairwise states inform source eligibility.

The design specifies assessment behaviour.
Numeric thresholds and operational decision
policy require documented validation before
held-out evaluation.

## 10. Collection-Time Verification Algorithm

Architecture: v4
Interface contract: v0.3

### 10.1 Timestamp semantics

Distinguish four time concepts:

- Measurement or event time.
- Ground-station receive time.
- Evidence preservation time.
- Evidence signing time.

These timestamps are not interchangeable.

UTC receive time describes observation at
the recorder, not necessarily the original
measurement event.

Monotonic time supports elapsed-time analysis
within the same recorder session.

Boot-relative timestamps require a documented
mapping before use as absolute UTC timestamps.

### 10.2 Required clock evidence

Record:

- Clock reference and synchronization source.
- Clock offset estimates and uncertainty.
- Clock evidence before and after collection.
- Recorder session identity.
- Clock discontinuities or resets.
- Collection start and end timestamps.
- Applicable timestamp mapping.
- Transport-delay assumptions.

A5 must establish which clock evidence
is available and reproducible in SITL.

### 10.3 Conservative uncertainty model

For a mapped event timestamp, estimate:

U_total = U_clock + U_mapping + U_transport
          + U_resolution + U_drift

All terms use the same time unit.

Each term represents a justified upper bound,
not an arbitrary estimate.

Avoid double-counting uncertainty already
included in another bound.

Transport uncertainty applies when event time
is inferred from a received observation.

If a required bound cannot be established,
the corresponding event-time assessment
remains Unknown.

A numerical timestamp alone is insufficient.

### 10.4 Assessment procedure

1. Validate mission, run and session identity.
2. Identify the timestamp semantics.
3. Validate the applicable clock evidence.
4. Check for resets and contradictions.
5. Establish the timestamp mapping.
6. Calculate the justified uncertainty bound.
7. Compare against the frozen time profile.
8. Record scope, reasons and references.

Satisfied:
The applicable reference and mapping are valid,
with uncertainty within the approved limit.

Failed:
A confirmed contradiction or invalid reference
is demonstrated, or an approved limit is
confirmed to be exceeded.

Unknown:
Required evidence or uncertainty bounds
cannot be established.

A failed or unknown integrity assessment must
not be bypassed when C7 selects eligible evidence.

### 10.5 Operating-time boundary handling

Represent an event timestamp as:

[t_estimated - U_total, t_estimated + U_total]

Use the mission policy's authorized interval
and explicitly documented boundary semantics.

An event is certainly inside the interval
only when its entire uncertainty interval
is inside the authorized interval.

An event is certainly outside only when its
entire uncertainty interval is outside.

An event whose uncertainty overlaps an
authorization boundary is not conclusive
for that boundary.

A full Compliant decision additionally requires
sufficient evidence for the required interval.

Eligible outside-window evidence may support
a Violation under the approved C7 policy.

A collection-time assessment is not itself
an operating-time compliance decision.

## 11. Cross-Source Consistency Algorithm

### 11.1 Source comparability

Before comparing two sources, establish:

- Same authorized mission and run.
- Compatible controller and session context.
- Compatible timestamp units and mapping.
- Comparable measurement definitions.
- Compatible coordinate and altitude frames.
- Valid and finite measurement values.

MSL altitude and relative-to-home altitude
must be assessed separately.

Home references must be established before
relative altitude or geofence comparisons.

Do not infer physical independence from
different file formats or recording locations.

### 11.2 Timestamp normalization

Convert comparable boot-relative timestamps
to a common integer microsecond representation.

BIN TimeUS and MAVLink time_boot_ms require
explicit unit conversion and session mapping.

The A3 zero-offset assumption is a development
starting point, not a universal clock guarantee.

Clock resets, rollover, incompatible sessions
and uncertain offsets must be handled explicitly.

### 11.3 Matching procedure

1. Identify the comparable source intervals.
2. Determine their valid temporal overlap.
3. Select records of the required measurement.
4. Apply deterministic nearest-time matching.
5. Enforce the frozen alignment tolerance.
6. Record unmatched and ambiguous observations.
7. Preserve references to both matched records.
8. Calculate measurement differences.

Use deterministic tie handling.

Do not silently count repeated matches to the
same target record as independent observations.

Report unique matched records for both sources
and the number of reused target records.

The initial alignment candidate is 150 ms.

This value must be calibrated using development
data before held-out evaluation.

### 11.4 Coverage reporting

For each source pair and measurement report:

- Total source records.
- Comparable records.
- Records within the valid overlap.
- Matched and unmatched record counts.
- Unique matched records per source.
- Overlap duration.
- Maximum alignment difference.
- Maximum gap between matched observations.

Define directional matching coverage as:

coverage_A = unique_matched_A / comparable_overlap_A

coverage_B = unique_matched_B / comparable_overlap_B

A zero denominator is undefined, not 100 percent.

Matching coverage is distinct from temporal
coverage of the complete mission.

Both are required to interpret a consistency
assessment correctly.

### 11.5 Measurement differences

Altitude:

d_alt = abs(altitude_A - altitude_B)

Use the same altitude reference and metre units.

Horizontal position:

d_pos = horizontal_geodesic_distance(A, B)

Use a documented distance method with
compatible coordinate frames.

Account for relevant temporal-alignment
uncertainty and movement during the match.

Do not interpret a difference as a confirmed
measurement conflict when time uncertainty
or incompatible references can explain it.

### 11.6 Assessment outcome

Satisfied:
Comparable records, justified alignment,
adequate overlap and matching coverage,
with no unresolved relevant discrepancy.

Failed:
A confirmed relevant discrepancy exceeds
the frozen measurement-specific limit.

Unknown:
Missing data, insufficient overlap, ambiguous
alignment, incompatible frames or uncertainty
prevents a reliable assessment.

A confirmed discrepancy may be reported
even when overall coverage is insufficient.

In that case, preserve the discrepancy scope
and separate coverage limitation.

Do not extend a local finding to the whole run.

### 11.7 Conflict handling

C6 identifies agreement or disagreement.

C6 does not automatically determine which
source is physically correct.

A valid signature does not resolve a
measurement discrepancy.

Repeated observations derived from the same
controller do not provide majority-vote truth.

C7 must exclude unsupported evidence from
conclusive outcomes.

If a material discrepancy remains unresolved
and no sufficient eligible evidence supports
the outcome, the affected rule is Inconclusive.

An altitude conflict does not automatically
invalidate unrelated position measurements.

Any shared cause affecting multiple
measurements must be assessed separately.

## 12. Threshold Configuration and Calibration

| Parameter | Unit | Current design setting |
|---|---|---|
| alignment_tolerance_ms | ms | 150, development candidate |
| position_gap_limit_ms | ms | 750, MJ candidate |
| gps_status_age_s | s | 3, MJ candidate |
| ekf_status_age_s | s | 3, MJ candidate |
| time_uncertainty_limit_ms | ms | To be calibrated |
| minimum_matching_coverage | ratio | To be calibrated |
| minimum_overlap_duration_s | s | To be calibrated |
| altitude_tolerance_m | m | To be calibrated |
| position_tolerance_m | m | To be calibrated |

The position-gap and status-age candidates
belong to the coordinated C5 quality and
coverage specification.

Calibration procedure:

1. Use A3 and designated development data.
2. Inspect record cadence and time residuals.
3. Identify normal measurement differences.
4. Test candidate values with positive and
   negative development controls.
5. Document justified limits and limitations.
6. Freeze the selected threshold profile.
7. Record its identifier and SHA-256 hash.
8. Evaluate on separate held-out cases.

A3 maximum observed differences are
development observations, not automatic
acceptance thresholds.

Do not adjust thresholds using held-out
results without a new evaluation revision.

## 13. Detailed Acceptance Test Plan

All cases below are proposed A5 tests.

| ID | Test condition | Expected result |
|---|---|---|
| TIME-01 | Valid reference and justified uncertainty | Satisfied |
| TIME-02 | Missing clock reference | Unknown |
| TIME-03 | Confirmed clock contradiction | Failed |
| TIME-04 | Boot-relative time without UTC mapping | Unknown |
| TIME-05 | Signing timestamp only | Unknown |
| TIME-06 | Required transport uncertainty unavailable | Unknown |
| TIME-07 | Justified uncertainty equals allowed limit | Satisfied if other conditions pass |
| TIME-08 | Confirmed uncertainty exceeds allowed limit | Failed |
| TIME-09 | Timestamp interval overlaps policy boundary | No conclusive boundary classification |
| TIME-10 | Clock reset without valid remapping | Unknown |
| CONS-01 | Valid comparable normal control | Satisfied |
| CONS-02 | Confirmed altitude discrepancy | Failed for altitude scope |
| CONS-03 | Confirmed position discrepancy | Failed for position scope |
| CONS-04 | Insufficient comparable overlap | Unknown |
| CONS-05 | Incompatible altitude references | Unknown |
| CONS-06 | Uncertain timestamp mapping | Unknown |
| CONS-07 | Zero comparable records | Unknown |
| CONS-08 | Reused nearest-time target records | Report reuse explicitly |
| CONS-09 | Difference equals approved tolerance | Within tolerance |
| CONS-10 | Confirmed difference exceeds tolerance | Failed |
| CONS-11 | Agreement from shared controller | No independence claim |
| CONS-12 | Local altitude conflict | Do not extend to unrelated scope |

Preserve exact inputs, threshold profile,
expected results, actual results and references.

These tests extend the component-level
acceptance matrix and are not independent
executed test results.

## 14. Mapping to Interface v0.3

Use the existing trust_state document.

Collection-time assessment:
- state: collection_time
- assessed_by: C5
- source_id: assessed source
- scope.measurement: time

Consistency assessment:
- state: source_consistency
- assessed_by: C6
- source_pair: two assessed source identifiers
- scope.measurement: altitude or position
- scope.kind: aligned_overlap when applicable

Use measurements for computed statistics.

Use threshold_name to identify the applicable
parameter in the threshold profile.

Use evidence_refs to identify the assessed
source records and protected file hashes.

For aligned_overlap, preserve the exact
pairwise matching details in an auditable
assessment artifact during A5.

A nonempty evidence reference list alone
does not establish sufficient evidence.

Actual reference resolution and semantic
scope validation remain A5 requirements.

## 15. Additional Reason Codes

Collection-time candidates:

- TIME_UNCERTAINTY_EXCEEDED
- TRANSPORT_BOUND_UNKNOWN
- CLOCK_RESET_UNRESOLVED
- TIME_BOUNDARY_UNCERTAIN

Consistency candidates:

- NO_COMPARABLE_RECORDS
- INSUFFICIENT_MATCHING_COVERAGE
- AMBIGUOUS_ALIGNMENT
- SOURCE_CONTEXT_MISMATCH
- TARGET_RECORD_REUSED

Diagnostic reason codes must not be
interpreted as mission-rule verdicts.

## 16. Final A4 Design Scope

This specification establishes the target
C5 collection-time and C6 consistency design.

The operational implementation, calibration,
reference validation and held-out experiments
belong to A5 and Semester 2.

This document makes no new claim of
operational detection performance.
