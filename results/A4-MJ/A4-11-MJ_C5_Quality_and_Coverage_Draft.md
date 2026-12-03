# A4-11-MJ — C5 measurement quality and temporal coverage

**Status** Pre-review design draft · 3 December 2026  
**Owner** Mohammed Aljaafari · **Reviewer** Feras Alzahrani  
**Review and threshold freeze** 4 December 2026, 12:00 Riyadh time

C5 records the quality and coverage of each evidence source for a stated assessment interval. The two states answer different questions. A stream can cover the full flight and contain poor measurements. It can also contain good measurements over only part of the flight. GPS and EKF warnings help explain measurement quality. C7 applies the rule policy and produces the decision.

## Measurement quality

For each spatial assessment, bind the position record and status messages to the same documented source and flight session. Use compatible timestamps for the status-to-position comparison. Evaluate the horizontal estimate for the geofence and the vertical estimate for altitude. For a position-derived field, also verify that it is finite, within its valid range and uses the required frame. Record a usable Home reference when the rule depends on Home.

| Status | Proposed conditions |
|---|---|
| `satisfied` | The position field and frame meet the input requirements, a recent `GPS_RAW_INT` reports a fix suitable for moving 3D measurements, and a recent `EKF_STATUS_REPORT` supports the relevant axis with no applicable invalidating flag. |
| `failed` | A relevant measurement is demonstrably invalid, a fresh GPS status reports a fix below the requirement, or a fresh EKF status reports that the applicable estimate is invalid. Record the specific signal and affected interval. |
| `unknown` | A required status, frame, Home reference, clock mapping or source mapping is missing or unverified. An expired status is also Unknown when no other evidence establishes failure. |

For the initial MAVLink mapping, accept `GPS_RAW_INT.fix_type` values 3–6 and 8 for moving 3D evidence. Treat a current 0–2 or 7 as unsuitable for this profile, and a missing or unsupported value as Unknown. Require `EKF_POS_HORIZ_ABS` for horizontal position and `EKF_POS_VERT_ABS` for the proposed vertical estimate mapping. Disqualify the affected estimate when `EKF_UNINITIALIZED`, `EKF_CONST_POS_MODE` or `EKF_GPS_GLITCHING` applies. Before adopting the mapping, check that the recorder emits these messages and that the fields govern the actual position stream in the pinned build. A DataFlash source needs its own documented mapping or evidence binding. Report GPS/EKF warnings with their original provenance. Record altitude/geofence quality signal findings separately from time-rule evidence. [MAVLink GPS fix types](https://mavlink.io/en/messages/common.html#GPS_FIX_TYPE) · [ArduPilotMega EKF flags](https://mavlink.io/en/messages/ardupilotmega.html#EKF_STATUS_FLAGS)

## Temporal coverage

Use evidenced arm and disarm boundaries for a whole-flight claim. Use the bounded evidence window specified by C7 for an event claim. Use complete decodable records of the required stream and one aligned elapsed-time domain per assessment. Validate the session and event boundaries before checking coverage. Check the gap from the interval start to the first in-window sample, consecutive in-window sample gaps, and the gap from the last in-window sample to the interval end. Check available recorder metadata for dropped records, restarts and whether the capture bracketed the required interval. Report the largest gap and include its source and record range.

| Status | Proposed conditions |
|---|---|
| `satisfied` | The capture covers the known interval, the required stream is observed, and each assessed gap is at or below its allowed limit. Any truncated ending is documented and there is positive evidence that the required interval was already covered by complete records. |
| `failed` | A real gap exceeds its limit or the available record is demonstrably incomplete within the required interval. Examples include verified late start, early stop or a truncated tail that cuts off required coverage. |
| `unknown` | Time boundaries, stream identity, expected cadence or the location of a truncation relative to the required interval cannot be established. If a run is documented with capture disabled for a required stream, that absence is a verified coverage failure. If the source inventory itself is uncertain, record Unknown. |

When confirmed failure and unavailable information both apply to the same assessment, record `failed` and preserve both reasons. Check the complete decoded records around any truncated tail. The A3 SIM summaries describe complete records, so use the original event and stream coverage evidence for a full-flight assessment. Cross-source alignment, clock verification and hash integrity retain their own states. [A3 evidence inventory](https://drive.google.com/file/d/1ODRjmj6MKyL8gS1IToiUNomt-uFbQnor/view)

## Thresholds proposed for review

These are draft acceptance candidates for the SITL design. Verify actual message intervals using development data before adopting them. Record the configured rate, observed median and largest gaps, and the supporting decision-policy rationale for each stream. Freeze the resulting profile before any held-out evaluation. If the recorder cadence cannot support the final gap budget, retain Unknown for an unevaluable stream or revise the capture configuration before the freeze.

| Threshold name | Candidate | Basis |
|---|---:|---|
| `gps_min_3d_fix` | 3 | First moving 3D fix type. Apply the explicit supported fix list above. |
| `max_position_gap_s` | 0.750 s | Three periods at the proposed 4 Hz minimum position rate. Apply the same budget to position gaps at the interval edges, once the capture bracket is established. |
| `max_gps_status_age_s` | 3.000 s | Three periods at the proposed 1 Hz status rate. Compare a position record with the latest same-session GPS status at or before its timestamp. |
| `max_ekf_status_age_s` | 3.000 s | Same candidate for the EKF status stream. Check the actual cadence and field mapping on the pinned build. |

Compare elapsed times in integer microseconds where the input resolution supports it. Exactly at an allowed limit passes the numeric check. A larger position gap fails the coverage check. A status age above the limit leaves the affected quality check Unknown unless a known failure applies. The separate C6 cross-source alignment tolerance belongs to the consistency profile.

### Development check on the A3-FZ-001 recorder export

On 3 December, the team’s local preliminary `telemetry.jsonl` copy (SHA-256 `64e21f8b515a6f74032c87c5c0b607298352711b8137208a59149f51d50e5998`) was read line by line. The inspection grouped messages by `kind` and measured consecutive gaps using unique `boot_ms` values for position and unique `rx_mono_ns` values for the receiver streams.

| Stream | Records | Median gap | Largest observed gap | Relevant field check |
|---|---:|---:|---:|---|
| `GLOBAL_POSITION_INT` | 1,547 | 250.000 ms | 250.000 ms | `boot_ms` available for position cadence |
| `GPS_RAW_INT` | 1,547 | 250.679 ms | 255.837 ms | `payload.fix_type` present in all 1,547 rows |
| `EKF_STATUS_REPORT` | 1,547 | 250.667 ms | 255.765 ms | `flags` and `payload` absent in all 1,547 rows |
| `HEARTBEAT` | 391 | 999.047 ms | 1004.713 ms | `armed` present in the inspected row |

The observed position cadence supports taking 0.750 s to review as a **position-stream** candidate. A heartbeat operates on a different cadence. The gap statistics describe the recorded streams. Assess coverage of the official armed interval separately. The EKF rows in this JSONL establish receipt of a message type and leave EKF quality Unknown when the JSONL is the sole evidence. [Archived preliminary run](https://github.com/Feras1z63/DroneGuard/tree/f95125a/flights/A3-FZ-001)

### Raw TLOG verification

The audit parsed 49,539 TLOG frames and CRC-checked the selected position and EKF messages. A unique contiguous span matched all 1,547 exported position records by ordered system/component/sequence and controller boot time. A unique EKF span matched all 1,547 exported EKF records by ordered system/component/sequence. The largest absolute recorder-receipt timestamp difference for the matched EKF records was **10.922 ms**. All **1,547 matched TLOG records** carried `flags=0x033F`. **Zero corresponding JSONL rows** carried a flags field. Two negative controls confirmed that unmatched and ambiguous spans are rejected, and re-running the audit gave identical results. [TLOG archive](https://github.com/Feras1z63/DroneGuard/blob/f95125a/flights/A3-FZ-001/mav.tlog) · [MAVLink EKF status layout](https://github.com/mavlink/c_library_v2/blob/master/ardupilotmega/mavlink_msg_ekf_status_report.h)

The relevant original TLOG records are in the inclusive zero-based frame range `5893–48875`. The matching JSONL records are in the inclusive zero-based line range `22–42265`. Each range also contains other message types, so filter by `EKF_STATUS_REPORT`. The files represent the same recorder stream. The comparison establishes field preservation and its scope. Full measurement quality, verified collection time and mission compliance require their own evidence. Use the TLOG as evidence for its own matched scope where the approved policy allows it. For A5, preserve EKF flags directly in the JSONL schema and verify with a same-run TLOG control.

Reproduce the audit with `python A4-11-MJ_EKF_Log_Audit.py mav.tlog telemetry.jsonl`. Preserve the audit JSON alongside the input hashes. Run the same field-preservation check after the recorder migration. Assess status age under the approved time-domain mapping and profile. [Audit script and machine-readable results](https://drive.google.com/file/d/1CvkxiwmUMhiB6KTcAqzLbs04ZHTOHqBr/view)

## Interface and rule handoff

Use `temporal_coverage` and `measurement_quality` in `trust_state.json`, with `status` set to `satisfied`, `failed` or `unknown`. Use the existing `source_id`, `assessed_by`, `reasons`, `measurements` and `evidence_refs` fields, and set `assessed_by` to `C5`. Reference named thresholds using the draft or frozen `thresholds_profile`. Record the scope and support for the finding in the reason and evidence references. Confirm with C7 how to represent rule-specific evidence windows when a source-wide state covers a wider interval. Keep rule IDs and compliance outcomes in `decision.json`. [Team interface and trust-state example](https://github.com/Feras1z63/DroneGuard/blob/3eff677/results/A4-FZ/interfaces/v0.1/examples/trust_state.example.json)

Draft v0.2 adds an explicit `scope` object and requires supporting references for Satisfied states. Use the real `source_id`, SHA-256, `message_type`, field and inclusive range for a source-scoped finding. Use `scope.kind = record_range` for the records actually assessed, or `unknown` when the scope cannot be established. Bind the profile configuration to its referenced path and hash. Keep the observed TLOG field-preservation check separate from the formal measurement-quality state until the GPS, frame, age and policy requirements are evaluated. The v0.2 mapping is ready for the team’s interface review. [Pinned v0.2 trust-state example](https://github.com/Feras1z63/DroneGuard/blob/25f6f011e3a0c97ae1bf72fac010dbcf9c2cc785/results/A4-FZ/interfaces/v0.2/examples/trust_state.example.json)

Proposed reason codes for review are `GPS_EKF_OK`, `GPS_FIX_UNSUITABLE`, `EKF_AXIS_INVALID`, `QUALITY_STATUS_STALE`, `QUALITY_EVIDENCE_MISSING`, `ARMED_PERIOD_COVERED`, `COVERAGE_GAP_EXCEEDED`, `COVERAGE_BOUNDARY_UNKNOWN`, `REQUIRED_STREAM_ABSENT`, `TRUNCATED_TAIL_OUTSIDE_INTERVAL` and `TRUNCATED_TAIL_COVERAGE_UNKNOWN`. Refer to the source and record range behind each finding where available.

Full relevant coverage and acceptable quality support a Compliant finding only when the other relevant conditions are satisfied. A specific violation can be supported by eligible evidence covering its event window when the frozen rule allows that scope. A material unresolved conflict or insufficient eligible evidence for the proposed outcome leads to Inconclusive. The simulator reference is reserved for evaluation. [Feras’s collection-time and discrepancy specifications](https://github.com/Feras1z63/DroneGuard/tree/6722e59/results/A4-FZ/trust_states)

## Test vectors for implementation and review

Isolate the named condition in each fixture. Keep the remaining inputs valid unless stated. Run the checks against the frozen thresholds once the evaluator is implemented. The states below are expected results for the proposed profile.

| ID | Input or condition | State checked | Expected |
|---|---|---|---|
| Q01 | Fresh 3D GPS fix, required EKF flag present, valid frame | Quality | `satisfied` |
| Q02 | Fresh 2D GPS fix for the moving 3D profile | Quality | `failed` |
| Q03 | Fresh EKF status has the vertical flag but lacks the horizontal flag, no invalidating flags | Quality | Geofence `failed`, altitude `satisfied` |
| Q04 | Fresh GPS glitch flag applies to the estimate | Quality | `failed`, retain warning separately |
| Q05 | GPS status present and EKF status missing | Quality | `unknown` |
| Q06 | Latest applicable status is exactly 3,000,000 µs old | Quality | `satisfied` |
| Q07 | Latest applicable status is 3,000,001 µs old | Quality | `unknown` |
| Q08 | Current status belongs to another session | Quality | `unknown` |
| C01 | Known arm/disarm and proven capture bracket. All gaps are below 750,000 µs | Coverage | `satisfied` |
| C02 | Maximum gap is exactly 750,000 µs | Coverage | `satisfied` |
| C03 | Maximum gap is 750,001 µs | Coverage | `failed` |
| C04 | Capture demonstrably starts after the required interval begins | Coverage | `failed` |
| C05 | The disarm boundary cannot be placed in the source’s elapsed-time domain | Coverage | `unknown` |
| C06 | Last packet is incomplete, with covered interval and its end established by complete records | Coverage | `satisfied`, retain truncation note |
| C07 | Last packet is incomplete and the known interval extends into a confirmed uncovered region | Coverage | `failed` |
| C08 | Last packet is incomplete and coverage relative to the end remains unverified | Coverage | `unknown` |
| C09 | Required stream was conclusively absent because capture was disabled | Coverage | `failed` |
| I01 | A conclusive spatial outcome requires quality, and the only candidate has Unknown quality | C7 handoff | Inconclusive with the missing evidence reason |
| I02 | Coverage and quality are satisfied, but a material discrepancy remains unresolved | C7 handoff | Inconclusive for the affected rule |

**At the freeze.** Confirm actual recorder fields and cadence with Feras, approve threshold values and version, and agree with Abdulaziz on the minimum evidence window per rule and outcome. Preserve the fixtures and development findings for A5. A live GPS fault experiment is scheduled separately if the team includes it in A5.
