# DroneGuard V5 - A5 slice (increment 1)

Simulation only. All keys are test keys. Thresholds are provisional until the team freeze.
Status and run evidence: see the team record "DroneGuard V5 - A5 Implementation Record".

## 1. Install once (Ubuntu 24.04 / WSL2)

    git clone <repository> ~/DroneGuard-V5 && cd ~/DroneGuard-V5 && git checkout v5-dev
    bash scripts/setup_v5_env.sh

This creates `.venv` inside the checkout and `~/DroneGuard-V5-Data` (evidence, keys, config)
and `~/DroneGuard-V5-Server` (checkpoint server). It does not touch `~/ardupilot`,
`~/venv-ardupilot`, `~/venv-gryphon` or any A3 folder. ArduPilot is expected at `~/ardupilot`
(override with `DG_ARDUPILOT`). No Node.js, Docker or MAVProxy is needed.

## 2. Start

    ./launch.sh          (or the Windows shortcut DroneGuard.bat)

Open http://localhost:8000. Everything else happens in the interface: start the simulator,
fly manually or run a mission, watch alerts, checkpoints and receipts, run Security Lab
tests, land, read the decisions, compare with the baseline, open the evaluation.

## 3. Component to code

| Component | Code |
|---|---|
| C1 recorder, continuous commitment | `droneguard/collection/{recorder,mavframe,commit}.py` |
| C2 checkpoints | `droneguard/integrity/checkpoint.py` |
| C3 evidence store | `<DG_HOME>/evidence/flights/<flight_id>/{metadata,raw,checkpoints,receipts,verification,decisions,reports,quarantine}` |
| Checkpoint server | `droneguard/server/app.py` (separate process, own home and key) |
| C4 verification | `droneguard/integrity/verify.py` |
| C5, C6, C7 | `droneguard/trust/sources.py`, `droneguard/decisions/engine.py` |
| C8 interface | `droneguard/app/main.py`, `droneguard/ui/` |
| C9 baselines | B0 in `decisions/engine.py`; A3 checker adapter in `app/pipeline.py` |
| C10 evaluation | `droneguard/evaluation/{reference,metrics}.py` |
| Orchestration, missions | `droneguard/app/orchestrator.py`, `droneguard/sim/` |
| Live monitoring | `droneguard/live/monitor.py` |
| Security Lab | `droneguard/lab/inject.py` |

## 4. What is hashed and what is signed

* Evidence bytes: each line of `raw/telemetry/seg_NNNNNN.jsonl` is one received MAVLink frame
  (original frame bytes in hex, signature status, collector receive times, decoded subset).
  `SegmentDigest = SHA-256(file bytes)`.
* Continuous commitment: while a segment is open, a block commitment is taken every 2 s:
  `block_sha256 = SHA-256(block bytes)`, `chain_i = SHA-256(chain_{i-1} || block_sha256 || end_offset)`.
  Expected values are kept in collector memory and in `<DG_HOME>/collector_state/<flight>/commit_journal.jsonl`.
* Canonical form: `droneguard/core/canonical.py` (RFC 8785 subset: sorted ASCII keys, no
  whitespace, UTF-8, integers only - floats are rejected).
* `CheckpointDigest = SHA-256(canon(manifest))`; `Signature = Ed25519(collector key, canon(manifest))`.
  The manifest holds flight, session, mission and policy hash, sequence number, interval,
  per-segment size / digest / record range / block chain / status, the previous checkpoint
  digest, and `anchor_link` (previous receipt digest + server nonce, or "none").
* Receipt (server-signed): flight, session, sequence, checkpoint digest, server receive time,
  previous receipt digest, gap, anchoring status (`on_time`, `late`, `after_reconnect`), next nonce.
* Onboard `.BIN`: copied and hashed after disarm; listed in the final checkpoint with
  `first_committed = post_flight`. It is not protected during flight.

## 5. Result vocabulary (never `Hash=0` / `Signature=1`)

* Cryptographic verification: hash comparison MATCH / MISMATCH / MISSING; signature VALID /
  INVALID_SIGNATURE / UNKNOWN_SIGNER; receipt VERIFIED / MISSING_RECEIPT / INVALID_RECEIPT;
  segment result VERIFIED / HASH_MISMATCH / MISSING_EVIDENCE / FAILED_BEFORE_SUBMISSION /
  BROKEN_CHAIN / REPLAY_DETECTED / ERROR.
* Automated test outcome (Security Lab, tests): PASSED - expected finding detected / FAILED.
* Flight rule decision (C7): Compliant / Violation / Inconclusive, with a reason code.

## 6. Decision table (A4 Appendix B, C)

1. Policy or run binding not verified -> Inconclusive (POLICY_NOT_TRUSTED).
2. Eligible evidence = records whose trust states meet the rule's requirements
   (integrity, binding / collection time, quality and plausibility, no intra-source conflict).
3. Unresolved material conflict between eligible sources -> Inconclusive (SOURCE_CONFLICT).
4. Eligible breach beyond limit + margin for 2 or more consecutive samples -> Violation.
5. Eligible records cover the whole armed period and all values are inside the limit -> Compliant.
6. Otherwise Inconclusive (INSUFFICIENT_EVIDENCE, COVERAGE_INSUFFICIENT, INTEGRITY_FAILED,
   WITHIN_MARGIN, TIME_PRECISION).
Mission = Violation if any rule is, Compliant only if all are, else Inconclusive.
Variants: B0 rule-only, B1 integrity-only, B2 cross-log-only, B3 full. All four read the same sources
(telemetry and onboard log); only the integrity, cross-log and other-trust-gate switches differ
(`docs/VARIANT_COMPARISON_B0_B3.md`).

## 7. Tests

    .venv/bin/python -m pytest tests/unit -q                       # 145 tests, no simulator needed
    .venv/bin/python tests/integration/run_scenarios.py normal altitude_violation --interval 60
    .venv/bin/python tests/integration/run_experiments.py E-DEL E-TIME E-COV E-QUAL E-CONS E-CONS-HIDE clean:normal
    .venv/bin/python tests/integration/mavlink_signing_live.py --out signing.json
    .venv/bin/python tests/integration/monitor_race.py --seconds 60
    .venv/bin/python tests/integration/collect_results.py --out evaluation.json   # offline, nothing is flown

The integration runners need the SITL binary and fly in real time (one flight is 2-7 minutes).
Hands-on interface test: `docs/UI_TEST_CHECKLIST.md`. Gazebo: `docs/GAZEBO_INTEGRATION.md`.

## 8. Increment 2 (5 December, evening)

**Security Laboratory.** Injection code (`droneguard/lab/`) only changes bytes, transport or the
telemetry stream in front of the collector. It contains no call that emits an alert (enforced by
`test_lab_code_contains_no_alert_emission`), and two guards refuse any target that is not inside a
flight recorded in Security Lab mode or inside `<DG_HOME>/lab/cases`. Alerts come from the
commitment monitor, the pre-submission re-hash, the link and clock monitors, and C4.

| Lab action | What changes | Finding a working detector raises |
|---|---|---|
| modify_committed_bytes | one byte in a committed block of the open segment | EVIDENCE_MODIFICATION_DETECTED (bytes_modified), before checkpoint |
| delete_committed_block | one committed block cut out of the open segment | EVIDENCE_MODIFICATION_DETECTED (block_removed), before checkpoint |
| delete_open_segment | the segment being recorded | EVIDENCE_SEGMENT_MISSING, before checkpoint |
| truncate_recording | tail of the open segment | RECORDING_TRUNCATED, before checkpoint |
| delete_pending_segment | finalized segment whose signed checkpoint is still queued | EVIDENCE_SEGMENT_MISSING, checkpoint signed awaiting receipt |
| delete_committed_segment | segment with a verified receipt | EVIDENCE_SEGMENT_MISSING, after checkpoint |
| server_disconnect / reconnect | transport to the checkpoint server | CHECKPOINT_SERVER_DISCONNECTED |
| telemetry_blackout_start / stop, evidence_link_drop | telemetry before the collector | RECORDING_INTERRUPTED (the recorder reconnects by itself) |
| telemetry_forge_altitude | altitude in validly re-signed frames before the collector | no integrity alert (committed as received); judged by C5/C6 in the final decision |
| vehicle clock option at start | simulated vehicle clock differs from the authorised clock | TIMESTAMP_INCONSISTENCY |

File actions take `source` = telemetry or video.

**Phases of a finding.** `before_checkpoint_submission` (recording or finalized),
`checkpoint_signed_awaiting_receipt` (signed locally, the server has not acknowledged it),
`after_checkpoint_submission` (receipt verified).

**C5 changes (provisional, need team approval - CR6).** Plausibility is judged from the last
plausible sample, so a step that lasts several samples is rejected as a whole; after
`c5_reanchor_ms` (3 s) of a self-consistent new track the anchor moves. A live clock monitor
compares the vehicle clock with collector time plus the declared offset.

**Evaluation layer.** `evaluation/expected.py` holds each scenario's objective and compares it
with the reference truth: a run whose intended breach did not happen is marked NOT_ACHIEVED and is
scored by what actually happened. `metrics.alert_quality` counts false and missed live alerts with
fixed denominators.

**Baselines (C9).** `droneguard/baselines/adapters.py` follows the team's C9 specification
(A4-18-SM): the A3 checker's verdicts become `decision` rows; a GRYPHON `.BIN.analysis` file placed
in `<flight>/baselines/gryphon/` and a Mission Planner transcription in
`<flight>/baselines/mission_planner/transcription.json` are ingested as observations / warnings
with an explicit N/A per rule. Without those files the baseline is "not executed" - never N/A,
never a decision. Running GRYPHON and Mission Planner themselves stays a manual step on the
benchmark PC.

**Gazebo backend and video evidence.** See `docs/GAZEBO_INTEGRATION.md`.

**Zero-terminal start on Windows.** `scripts/windows/Create-DroneGuard-Shortcut.ps1` creates a desktop
shortcut that starts `launch.sh` hidden; "Shut down" in the interface stops everything.

## 9. Known limits

No TLS (local simulated trust boundary); PDF export and presentation mode missing; documents are
not yet validated against the Interfaces v0.4 schemas (the v0.4 package is not in this repository; the
A5 additions to it are listed in `docs/INTERFACES_V0.4_A5_ADDENDUM.md`); GRYPHON and Mission
Planner are not executed by the application; the Gazebo backend, the setup script and the Windows
shortcut have not been run on the benchmark PC yet; all evaluation data are development flights,
not the independent pilot of the approved protocol.
