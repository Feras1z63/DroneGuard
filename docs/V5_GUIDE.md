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
Variants: B0 rule-only on the onboard log, B1 integrity-only, B2 cross-log-only, B3 full.

## 7. Tests

    .venv/bin/python -m pytest tests/unit -q
    .venv/bin/python tests/integration/run_scenarios.py normal altitude_violation --interval 60
    .venv/bin/python tests/integration/run_scenarios.py geofence_violation --interval 20 \
        --lab modify_committed_bytes@15 --lab delete_committed_segment@50

The integration runner needs the SITL binary and flies in real time.

## 8. Known limits of this increment

No Gazebo, camera or video segments; no Mission Planner or GRYPHON adapter (shown as N/A);
no TLS (local simulated trust boundary); recorder does not reconnect after link loss; PDF
export and presentation mode missing; documents are not yet validated against the
Interfaces v0.4 schemas; evaluation data so far are development flights.
