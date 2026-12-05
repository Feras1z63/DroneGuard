# Run evidence, 5 Dec 2026 (cloud workspace, ArduCopter SITL 4.6.3 at 92b0cd78, Python 3.12.3)

Generated from the stored flight reports; nothing here is typed by hand.

| Flight | Scenario | Clock | Interval | Lab | C4 segments verified | Checkpoints (anchoring) | B0 alt/geo/time | B3 alt/geo/time | Reference breached alt/geo/time | Live alerts (latency ms) | Landing to decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F-20261205-161735 | normal | SIMULATION CLOCK | 60 s | no | 4/4 | 1:on_time, 2:on_time, 3:on_time | Compliant / Compliant / Compliant | Compliant / Compliant / Compliant | no / no / no | none | 18.9 s |
| F-20261205-161959 | altitude_violation | SIMULATION CLOCK | 60 s | no | 6/6 | 1:on_time, 2:on_time, 3:on_time, 4:on_time, 5:on_time | Compliant / Compliant / Compliant | Compliant / Compliant / Compliant | no / no / no | none | 20.8 s |
| F-20261205-162453 | geofence_violation | SIMULATION CLOCK | 60 s | no | 4/4 | 1:on_time, 2:on_time, 3:on_time | Compliant / Violation / Compliant | Compliant / Violation / Compliant | no / yes / no | R2 100 | 19.1 s |
| F-20261205-162746 | time_violation | SIMULATION CLOCK | 60 s | no | 4/4 | 1:on_time, 2:on_time, 3:on_time | Compliant / Compliant / Violation | Compliant / Compliant / Violation | no / no / yes | R3 104 | 18.8 s |
| F-20261205-163009 | multiple_violations | SIMULATION CLOCK | 60 s | no | 6/6 | 1:on_time, 2:on_time, 3:on_time, 4:on_time, 5:on_time | Compliant / Compliant / Violation | Compliant / Compliant / Violation | no / no / yes | R3 98 | 20.3 s |
| F-20261205-163605 | altitude_violation | SIMULATION CLOCK | 60 s | no | 5/5 | 1:on_time, 2:on_time, 3:on_time, 4:on_time | Violation / Compliant / Compliant | Violation / Compliant / Compliant | yes / no / no | R1 98 | 19.6 s |
| F-20261205-163930 | multiple_violations | SIMULATION CLOCK | 60 s | no | 5/5 | 1:on_time, 2:on_time, 3:on_time, 4:on_time | Violation / Violation / Violation | Violation / Violation / Violation | yes / yes / yes | R3 97, R1 98, R2 105 | 19.6 s |
| F-20261205-164332 | manual (API demo) | SIMULATION CLOCK | 60 s | yes | 6/7 | 1:on_time, 2:on_time, 3:late, 4:on_time, 5:on_time, 6:on_time | Violation / Violation / Compliant | Violation / Violation / Compliant | yes / yes / no | R1 105, R2 99 | 20.5 s |
| F-20261205-165131 | normal | REAL TIME | 60 s | no | 4/4 | 1:on_time, 2:on_time, 3:on_time | Compliant / Compliant / Violation | Compliant / Compliant / Violation | no / no / yes | R3 98 | 18.8 s |

## Security Lab flight F-20261205-164332 (driven through the HTTP API)

- 16:43:45 RECORDING_TRUNCATED telemetry/seg_000001.jsonl before_checkpoint_submission status=active - continuous commitment monitor (protected block hashes vs bytes on disk)
- 16:45:24 EVIDENCE_MODIFICATION_DETECTED telemetry/seg_000002.jsonl before_checkpoint_submission status=active - continuous commitment monitor (protected block hashes vs bytes on disk)
- 16:45:37 HASH_MISMATCH telemetry/seg_000002.jsonl before_checkpoint_submission status=active - pre-submission re-hash against the write-time commitment
- 16:45:52 EVIDENCE_SEGMENT_MISSING telemetry/seg_000002.jsonl after_checkpoint_submission status=active - continuous commitment monitor (protected block hashes vs bytes on disk)
- 16:46:37 CHECKPOINT_SERVER_DISCONNECTED   status=active - checkpoint submission failed
- 16:47:07 CHECKPOINT_SERVER_DISCONNECTED   status=resolved - 

Live injection records (lab layer):

- modify_committed_bytes -> target telemetry/seg_000002.jsonl expected EVIDENCE_MODIFICATION_DETECTED
- delete_committed_segment -> target telemetry/seg_000002.jsonl expected EVIDENCE_SEGMENT_MISSING
- server_disconnect -> target checkpoint transport expected CHECKPOINT_SERVER_DISCONNECTED
- server_reconnect -> target checkpoint transport expected None

C4 per segment:

- telemetry/seg_000001.jsonl: hash MATCH, signature VALID, receipt VERIFIED, anchoring on_time -> VERIFIED
- telemetry/seg_000002.jsonl: hash MISSING, signature VALID, receipt VERIFIED, anchoring on_time -> FAILED_BEFORE_SUBMISSION
- telemetry/seg_000003.jsonl: hash MATCH, signature VALID, receipt VERIFIED, anchoring late -> VERIFIED
- telemetry/seg_000004.jsonl: hash MATCH, signature VALID, receipt VERIFIED, anchoring on_time -> VERIFIED
- telemetry/seg_000005.jsonl: hash MATCH, signature VALID, receipt VERIFIED, anchoring on_time -> VERIFIED
- telemetry/seg_000006.jsonl: hash MATCH, signature VALID, receipt VERIFIED, anchoring on_time -> VERIFIED
- onboard/00000001.BIN: hash MATCH, signature VALID, receipt VERIFIED, anchoring on_time -> VERIFIED

## Offline derived cases (parent F-20261205-163605, altitude violation)

| Case | Test outcome | C4 | B0 altitude | B2 altitude | B3 altitude (reason) |
|---|---|---|---|---|---|
| bin_coherent | PASSED - expected finding detected | FAILED | Compliant | Inconclusive | Violation (RULE_BREACH_CONFIRMED) |
| bin_missing | PASSED - expected finding detected | FAILED | Insufficient data | Violation | Violation (RULE_BREACH_CONFIRMED) |
| bin_single_field | PASSED - expected finding detected | FAILED | Compliant | Violation | Violation (RULE_BREACH_CONFIRMED) |
| no_receipts | PASSED - expected finding detected | INCOMPLETE | Violation | Violation | Inconclusive (INTEGRITY_FAILED) |
| tlm_bin_coherent | PASSED - expected finding detected | FAILED | Compliant | Compliant | Inconclusive (INTEGRITY_FAILED) |
| tlm_segment_deleted | PASSED - expected finding detected | FAILED | Violation | Violation | Violation (RULE_BREACH_CONFIRMED) |
| tlm_segment_modified | PASSED - expected finding detected | FAILED | Violation | Violation | Violation (RULE_BREACH_CONFIRMED) |
| wrong_key | PASSED - expected finding detected | INCOMPLETE | Inconclusive | Inconclusive | Inconclusive (POLICY_NOT_TRUSTED) |

## Evaluation on development data (9 live flights + 8 derived cases of one parent)

Development flights flown while the code was written; not the held-out pilot. Derived cases are not independent.

| Variant | Instances | Cases (parents) | False compliance | Violation detection | False violation | Inconclusive | Decision coverage | Insufficient data |
|---|---|---|---|---|---|---|---|---|
| A3-single-log | 32 | 16 (9) | 3/13 (23.1 %) | 10/13 (76.9 %) | 0/19 (0.0 %) | 0/32 (0.0 %) | 32/32 (100.0 %) | 0 |
| B0 | 51 | 17 (9) | 3/18 (16.7 %) | 13/18 (72.2 %) | 0/33 (0.0 %) | 3/51 (5.9 %) | 45/51 (88.2 %) | 3 |
| B1 | 51 | 17 (9) | 0/18 (0.0 %) | 15/18 (83.3 %) | 0/33 (0.0 %) | 9/51 (17.6 %) | 42/51 (82.3 %) | 0 |
| B2 | 51 | 17 (9) | 1/18 (5.6 %) | 15/18 (83.3 %) | 0/33 (0.0 %) | 4/51 (7.8 %) | 47/51 (92.2 %) | 0 |
| B3 | 51 | 17 (9) | 0/18 (0.0 %) | 15/18 (83.3 %) | 0/33 (0.0 %) | 9/51 (17.6 %) | 42/51 (82.3 %) | 0 |

Checkpoint overhead over 36 checkpoints (median): segment hash 0.923 ms, Ed25519 sign 0.161 ms, submit round trip 4.37 ms, receipt verification 0.171 ms, checkpoint size 1441 bytes, segment size 978239 bytes.
