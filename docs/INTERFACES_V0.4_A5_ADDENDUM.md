# Interfaces v0.4 — A5 addendum (A5-02-FZ)

For the owners of the Evaluation Runner, the Scorer, C5 and C7. This lists every field, value and
code that the A5 changes added to the documents the V5 application writes: P1–P3 and D6–D9
(sections 2–7, 7 December) and P4, P5, build provenance and the B0–B3 correction (sections 8–12,
8 December, authorised by the team lead).

Machine-readable schemas of these documents are in `interfaces/v0.4.0-a5/schemas/` (section 12).
They were written from the documents this code emits. The Interfaces v0.4 package of A4
(`DroneGuard_Interfaces_v0.4_A4.zip`) is not part of this repository (only `interfaces/v0.3/` is) and
was **not** edited; its owner has to reconcile it with these schemas.

Sections 2–7 are additive: no field was removed or renamed there. Sections 8–11 add fields and, in
three places, change behaviour that a consumer can see; those are marked **Behaviour change**. No
threshold of the signed mission policy was changed, and the schema strings
(`droneguard.anchoring_verification/0.4.0-a5`, `droneguard.flight_report/0.4.0-a5`,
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
| before P4 (no `evidence_link` in the authorisation) | Signing is treated as required (`signature_requirement.source = default_required`). A flight recorded with signing switched off therefore has no eligible telemetry in B1 and B3. |
| before P5 (no `home` in the authorisation) | Decisions as before, from the Home the evidence reports; `home_reference.source = observed_legacy`, `official_evaluation` says the flight is not eligible as an official evaluation flight. |
| before the provenance change | `verification.policy.software` is `null`; the build that recorded the flight is not known from signed data. |
| any | The stored report and verification files are left as they are; a re-verification is a new file. |

## 8. P4 — MAVLink signing requirement (signed, required by default)

For the C7 owner, the Runner and anyone who starts flights.

| Document | Field | Values |
|---|---|---|
| run authorisation (custodian-signed) | `payload.evidence_link.mavlink_signing` | `required`, `not_required` |
| C4 | `verification.policy.evidence_link` | the object above, only when the authorisation is valid and bound to the run; otherwise `null` |
| C7 | `trust_state.telemetry.signature_requirement` | `{required, applied, source}`; `source` is `run_authorisation` or `default_required` |

- `required` is `true` unless a valid authorisation bound to the run says `not_required`. A missing,
  malformed or unknown value means required.
- `applied` is `required` AND the variant has the integrity control (B1, B3). In B0 and B2 it is
  `false`: those variants do not filter on signatures.
- **Behaviour change.** `metadata/recording_session.json` (unsigned) is no longer read by the
  decision engine. Before P4, writing `"signing_expected": false` into that file made the engine
  accept unsigned frames.
- **Behaviour change.** A run whose configuration asks for signing does not start without a
  provisioned signing secret (`MAVLink signing is required for this run but no signing secret is
  provisioned`). Before P4 it started without signing.
- To run a flight without signing on purpose, set `"mavlink_signing": false` in `config.json`
  before the run starts; the custodian then signs `not_required`, and the decision says so.

## 9. P5 — authorised Home for altitude and geofence

For the C5 and C7 owners, the Runner and the Scorer.

| Document | Field | Values |
|---|---|---|
| run authorisation | `payload.home` | `{lat_e7, lon_e7, alt_msl_mm, horizontal_tolerance_mm, vertical_tolerance_mm}`, all integers |
| C4 | `verification.policy.home` | the object above when the authorisation is valid and bound; otherwise `null` |
| C7 | `home_reference` (document level) | `{source, authorised, official_evaluation}`; `source` is `run_authorisation` or `observed_legacy` |
| C7 | `trust_state.<source>.home_reference` | `{state, reason, horizontal_ok, vertical_ok, horizontal_error_mm, vertical_error_mm, horizontal_tolerance_mm, vertical_tolerance_mm}`; `state` is `Satisfied`, `Failed` or `Unknown` |
| C7 | `rules.geofence.center_source`, `rules.altitude.reference_source` | `run_authorisation`, `observed_legacy` |
| C7 | `rules.<rule>.reason_code` | new value `HOME_REFERENCE_MISMATCH` |
| live status | `live.dist_home_reference` | `run_authorisation`, `reported` |

- The Home is the configured launch point (`home_location`, the value SITL is started with). The
  tolerances are 1000 mm horizontal and 500 mm vertical; how they were measured and why:
  `docs/HOME_REFERENCE_TOLERANCES.md`. They are carried in the signed authorisation; the signed
  mission policy and its hash are unchanged.
- **Behaviour change.** With an authorised Home, distance from Home is measured from it in every
  variant (B0–B3). In B3 a source whose reported Home is outside the tolerance is not eligible:
  horizontally for the geofence rule (R2), vertically for the altitude rule (R1). The other rule is
  not affected by the other axis.
- `HOME_REFERENCE_MISMATCH` is always `Inconclusive`. It is given when no eligible source is left
  and a Home mismatch is the reason. Precedence when several exclusions apply: `INTEGRITY_FAILED`,
  then `HOME_REFERENCE_MISMATCH`, then `INSUFFICIENT_EVIDENCE`. A breach shown by a source that is
  still eligible remains `Violation` / `RULE_BREACH_CONFIRMED`.
- Scorer: add `HOME_REFERENCE_MISMATCH` to the Inconclusive reason codes. Runner: official
  evaluation flights must have `home_reference.source == "run_authorisation"`; reject or flag a
  flight with `observed_legacy`.
- Every new run is authorised with a Home; a malformed `home_location` stops the start.

## 10. Build provenance

| Document | Field | Content |
|---|---|---|
| `metadata/flight.json` (unsigned) | `software.droneguard_build` | `{droneguard_version, git_commit, git_tree, git_dirty, git_dirty_paths, source}` |
| run authorisation (signed) | `payload.software` | the same without `git_dirty_paths` |
| C4 | `verification.policy.software` | the signed object when the authorisation is valid and bound; otherwise `null` |
| flight report | `analysis_build` | the build that produced this report (it can differ from the recording build in a re-verification) |

Compare `git_tree`, not `git_commit`: a patch applied with `git am` on another machine gives another
commit hash and the same tree. `git_dirty = true` means files tracked by git differed from that tree
when the flight was recorded; such a flight should not be used as an official evaluation flight.
`source` is `git`, or a text starting with `unavailable` (no git repository or git not runnable: the
three git fields are then `null`).

## 11. B0–B3 controlled comparison

For the Runner, the Scorer and the protocol owner. Full before/after matrix and the four points that
need a protocol decision: `docs/VARIANT_COMPARISON_B0_B3.md`.

- **Behaviour change.** B0 now reads the same two sources as B1–B3 (`telemetry` and `onboard_bin`);
  before, it read the onboard log only. `variant_label` of B0 is `Rule-only (matched control)`.
- **Behaviour change.** B0 no longer returns the outcome `Insufficient data`; it returns
  `Inconclusive` with `INSUFFICIENT_EVIDENCE` like the other variants. The outcome vocabulary of all
  four variants is `Compliant`, `Violation`, `Inconclusive`.
- B0 results produced by earlier builds are not comparable with B0 results of this build; re-analyse
  stored flights (re-verification writes a new report and keeps the stored one).

## 12. Schema files

`interfaces/v0.4.0-a5/schemas/`: `run_authorisation`, `server_export`, `anchoring_verification`,
`decision`, `flight_report`, `flight_metadata` (JSON Schema, draft 2020-12).

```bash
.venv/bin/python interfaces/v0.4.0-a5/validate.py flight_report <flight folder>/reports/flight_report.json
.venv/bin/python interfaces/v0.4.0-a5/build_schemas.py --check
```

The enumerations are generated from the constants in the code (`RESULTS`, `END_STATES`,
`FINDING_CODES` in `integrity/verify.py`; `REJECTION_CODES` in `server/app.py`; `OUTCOMES`,
`REASON_CODES`, `VARIANTS` in `decisions/engine.py`), and `tests/unit/test_interface_schemas.py`
fails when a code is emitted that is not declared, or when the files are out of date. The schemas
describe documents written by this build: documents stored by earlier builds lack the fields of
sections 2, 8, 9 and 10, and stored B0 decisions can carry `Insufficient data`.
