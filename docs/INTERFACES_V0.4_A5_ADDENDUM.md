# Interfaces v0.4 — A5 addendum (A5-02-FZ)

For the owners of the Evaluation Runner, the Scorer and C7. This lists every field, value and code
that the A5-02-FZ changes (P1–P3 and D6–D9) added to the documents the V5 application writes. It is
an addendum to the Interfaces v0.4 package of A4 (`DroneGuard_Interfaces_v0.4_A4.zip`). That package
is not part of this repository (only `interfaces/v0.3/` is), so its schema files were **not** edited
here; they need these additions before V5 documents are validated against them.

All changes are additive. No existing field was removed or renamed, no threshold was changed, and the
schema strings (`droneguard.anchoring_verification/0.4.0-a5`, `droneguard.flight_report/0.4.0-a5`,
`droneguard.decision/0.4.0-a5`) are unchanged. A consumer that ignores unknown fields keeps working;
a consumer that enumerates codes must add the new ones.

## 1. Rule for consumers

Three results stay separate everywhere, and a scorer must not merge them:

1. cryptographic verification (C4: `verification.*`),
2. the flight compliance decision (C7: `decisions.<variant>.rules.*`),
3. the automated test outcome (Security Lab / Runner).

Treat any value you do not know as "not verified" / "not satisfied", never as success.

## 2. C4 — `verification` (file `verification/anchoring_verification.json`, also inside the report)

### 2.1 `verification.session`

| Field | Values | Since | Meaning |
|---|---|---|---|
| `end` | `VERIFIED`, `MISSING`, `INVALID`, `UNBOUND` | P1 (`INVALID`, `UNBOUND` new) | State of the session-end receipt. Only `VERIFIED` lets `complete` be true. |
| `end_checks` | object of booleans (`end_digest` may be `null`) | P1 | `server_signature`, `type`, `session_id`, `flight_id`, `last_seq`, `receipt_terminal_digest` (only for receipts that carry the field), `end_digest`, `request_signature`, `request_binding`. |
| `terminal_checkpoint` | `{seq, digest, final}` | P1 | Newest checkpoint the server anchored. |
| `receipt_source` | `server_export`, `preserved_local`, `none` | D9 | Where the receipts used for this verification came from. |
| `server_export` | `available`, `unavailable`, `not consulted` | D9 (`not consulted` new) | `not consulted` goes with `preserved_local`. |
| `complete` | boolean | unchanged name, stricter | True only if every checkpoint is anchored, the terminal checkpoint is final and `end == VERIFIED`. |

`UNBOUND` means: the end receipt is well-formed, but the collector's signed session-end request is
not available, so `end_digest` cannot be recomputed. Every flight recorded before P1 is in this
state. It is not a tamper finding, and it is not a verified closure.

### 2.2 `verification.chain[<seq>]`

| Field | Values | Since |
|---|---|---|
| `policy` | `VERIFIED`, `POLICY_MISMATCH`, `UNKNOWN` | P2 |
| `anchor_link` | `VERIFIED`, `NONE_AFTER_RECONNECT`, `BAD_RECEIPT_LINK`, `UNKNOWN` | P3 |

`NONE_AFTER_RECONNECT` is legitimate: the checkpoint was built during an outage and its receipt says
`after_reconnect`. `UNKNOWN` means the check could not be made (no valid authorisation, or an earlier
receipt is unusable).

### 2.3 `verification.segments[].result`

New value: `POLICY_MISMATCH` (P2) — the checkpoint that lists the segment names a policy other than
the authorised one. Full list now: `VERIFIED`, `HASH_MISMATCH`, `MISSING_EVIDENCE`,
`FAILED_BEFORE_SUBMISSION`, `INVALID_SIGNATURE`, `UNKNOWN_SIGNER`, `MISSING_RECEIPT`,
`INVALID_RECEIPT`, `BROKEN_CHAIN`, `REPLAY_DETECTED`, `POLICY_MISMATCH`, `ERROR`.

### 2.4 `verification.findings[].code`

New: `INVALID_SESSION_END` (P1), `SESSION_END_UNBOUND` (P1), `POLICY_MISMATCH` (P2),
`BAD_RECEIPT_LINK` (P3). Server rejections now copied into the findings also include
`BAD_RECEIPT_LINK`, `POLICY_MISMATCH` and `END_MISMATCH`.

Unchanged: `POLICY_NOT_TRUSTED`, `CHAIN_INCOMPLETE`, `MISSING_RECEIPT`, `INVALID_RECEIPT`,
`BROKEN_CHAIN`, `REPLAY_DETECTED`, `UNEXPECTED_EVIDENCE`, `CONFLICTING_CHECKPOINT`, `SEQUENCE_GAP`,
and the per-segment results repeated as findings.

### 2.5 `verification.summary`

| Field | Values | Since |
|---|---|---|
| `basis` | `live checkpoint server export`, `signed receipts preserved with the evidence (checkpoint server not consulted)`, `no receipts available` | D9 |
| `evidence_integrity` | `VERIFIED`, `FAILED`, `INCOMPLETE` | unchanged; `POLICY_MISMATCH` segments make it `FAILED`; an end that is not `VERIFIED` makes it `INCOMPLETE` |

Scoring note: `evidence_integrity == VERIFIED` on the `preserved_local` basis proves the same
signatures and bindings as on the live basis, but the server's rejection and incident log was not
available. Report the basis next to the result; do not count the two as the same condition.

## 3. Checkpoint server

| Item | Change | Since |
|---|---|---|
| Rejection code `POLICY_MISMATCH` | Checkpoint names a policy hash other than the one authorised at session open. Nothing is anchored. | P2 |
| `END_MISMATCH` | Now also for a wrong request type or flight. | P1 |
| End receipt payload | New field `last_checkpoint_digest`. | P1 |
| Export `GET /sessions/{id}/receipts` | New fields `authorised_policy_hash`, `end_request` (the collector's signed session-end request). | P1, P2 |
| Storage | New table `session_bindings`; existing tables and rows unchanged. | P1, P2 |

Full rejection list: `COLLECTOR_NOT_TRUSTED`, `RUN_NOT_AUTHORISED`, `AUTHORISATION_MISMATCH`,
`INVALID_SIGNATURE`, `REPLAY_DETECTED`, `CONFLICTING_CHECKPOINT`, `SESSION_CLOSED`, `POLICY_MISMATCH`,
`SEQUENCE_GAP`, `BROKEN_CHAIN`, `BAD_RECEIPT_LINK`, `END_MISMATCH`, `UNKNOWN_SESSION`.

## 4. Evidence folder

| Path | Signed by | Since | Note |
|---|---|---|---|
| `metadata/session_end_request.json` | collector | P1 | Needed to recompute `end_digest`. Absent in older flights. |
| `reports/reverification/flight_report_<UTC>_<ms>_<basis>.json` | — | D9 | One file per re-verification. `reports/flight_report.json` is written once, at finalization, and never replaced. |
| `metadata/flight.json` | unsigned | D8 | New fields `scenario_set_utc_ms`, `previous_scenarios`. Descriptive only. |

`metadata/flight.json`, `metadata/recording_session.json` and the reports are unsigned. They identify
and describe a flight; they are not evidence and must not be used to decide whether evidence is
trusted.

## 5. Flight report (`droneguard.flight_report/0.4.0-a5`)

| Field | Values | Since |
|---|---|---|
| `mode` | `live` (written at finalization) or one of the three re-verification texts | D9 |
| `reverification` | object, only in re-verification reports: `requested_source` (`auto`, `server`, `preserved`), `receipt_source`, `basis`, `attempts[]`, `server_log_available`, `original_report`, `original_evidence_integrity`, `saved_as` | D9 |

For case identification use `flight.scenario` in `reports/flight_report.json`. In flights recorded
before D8 the scenario of a mission started after the simulation was initialised exists only there;
`metadata/flight.json` holds `null` for those flights and was not rewritten.

API: `POST /api/flights/{id}/reverify` with body `{"source": "auto" | "server" | "preserved"}`;
`GET /api/flights/{id}/reverifications` lists the saved re-verification reports.
`GET /api/status` has a new field `last_completed` (`flight_id`, `report_available`, `mission`,
`cleared_utc_ms`); after Stop / reset `flight` is `null` and `report_ready` is false (D6).

## 6. C7 — decision document, Gazebo simulation clock path (D7)

Applies to variant B3 when the run authorisation declares `clock.mode = simulation` and
`clock.reference = gazebo`. For the C7 owner: the change is in `decisions/engine.py` only, in the
branch that sets `trust_state.telemetry.collection_time`.

| Field | Values | Change |
|---|---|---|
| `trust_state.clock` | `{state, reason, ...statistics}` | unchanged |
| `trust_state.telemetry.clock_coverage` | `{state, reason, max_gap_ms, matched_points, armed_duration_ms}` | unchanged; it now decides the next field |
| `trust_state.telemetry.collection_time.state` | `Satisfied`, `Unknown`, `Failed` | `Satisfied` is now reachable |

`collection_time` is `Satisfied` only if all of these hold: session complete, clock evidence
`Satisfied`, a vehicle clock mapping exists, the segments holding arm and disarm are anchored on
time, and `clock_coverage.state == Satisfied`. Before D7 the last step assigned `Unknown` with the
text "Session binding and monotonic coverage verification pending" in every case, so R3 could not be
decided on this path. No reason code was added or renamed; R3 keeps `REQUIREMENTS_SATISFIED`,
`RULE_BREACH_CONFIRMED`, `WITHIN_MARGIN`, `TIME_PRECISION`, `SOURCE_CONFLICT`,
`INSUFFICIENT_EVIDENCE`, `INTEGRITY_FAILED`.

The coverage limit is still the constant 3000 ms in `engine.py`. It is not a policy threshold yet;
moving it into the signed policy is a parameter change that needs team approval.

Open point for the C7 owner: for R1 and R2 the engine does not read `session.complete`; an incomplete
session changes the integrity summary and the alerts, not those two decisions.

## 7. Compatibility with flights recorded before these changes

| Flight recorded | Re-verified with this build |
|---|---|
| before P1 | Segments keep their results. `session.end = UNBOUND`, `complete = false`, `evidence_integrity = INCOMPLETE`, finding `SESSION_END_UNBOUND`. On the Gazebo clock path `trust_state.clock` is then `Unknown` ("Session chain is incomplete") and R3 stays Inconclusive. |
| before D8 | Scenario read from the stored report by the history and evaluation views. |
| any | The stored report and verification files are left as they are; a re-verification is a new file. |
