# DroneGuard interfaces v0.1 (DRAFT)

Task: A4-02-FZ. Status: **draft for team review**, not frozen. Trust thresholds, decision conditions and reason-code lists stay open until the 4 Dec review.

All interfaces in A5 are **files plus a command-line tool** (`dg`). The REST API is Semester 2 and will reuse the same documents.

## Files in this folder

| Schema | Example | Produced by | Consumed by |
|---|---|---|---|
| `schemas/mission_rules.schema.json` | `examples/mission_rules.example.json` | Mission owner drafts (AH); custodian signs with a detached Ed25519 signature `mission_rules.json.sig` (C2, SA) | C3 store, C4 integrity, C7 decision, C8 report |
| `schemas/evidence_manifest.schema.json` | `examples/evidence_manifest.example.json` | C2 evidence preservation (SA), after the recorder closes and after disarm | C3 store, C4 integrity, C5 collection time |
| `schemas/evidence_bundle.schema.json` | `examples/evidence_bundle.example.json` | C3 evidence store (FZ), `dg bundle` | C4, C5, C6, C7; baseline runners through C9 (same input files by hash); C10 |
| `schemas/trust_state.schema.json` | `examples/trust_state.example.json` | C4 integrity (SA), C5 per-source trust (FZ collection time; MJ coverage and quality), C6 consistency (FZ), `dg assess` | C7 decision, C8 report, C10 ablation |
| `schemas/decision.schema.json` | `examples/decision.example.json` | C7 per-rule decision (AH), `dg decide` | C8 report, C10 evaluation; C3 stores it |
| `schemas/baseline_result.schema.json` | `examples/baseline_result.example.json` | C9 baseline adapters (MQ), `dg baseline` | C10 evaluation; C8 report (optional side-by-side) |
| `schemas/common.schema.json` | (shared definitions) | — | All schemas reference it |

SIM ground truth is **not** an interface of the verifier. It is read only by C10 and never appears in a bundle (the bundle schema has no ground-truth role).

## Conventions

- **Identifiers** (one set across all files):
  - `mission_id` `MSN-…` (approved mission), `run_id` `RUN-…` (one flight / power cycle), `source_id` `<run_id>:<bin|tlog|jsonl>[-NN]`.
  - Document ids: `MAN-…` manifest, `BND-…` bundle, `TS-…` trust state, `DEC-…` decision, `BSL-…` baseline result.
  - `rule_id`: `altitude`, `geofence`, `operating_time`.
  - `policy_hash`: SHA-256 of the canonical JSON of `mission_rules.json`. How mission rules bind to a flight (`mission_id`, `run_id`, `policy_hash`) is fixed at the 4 Dec review.
- **Time**: every timestamp is RFC 3339 UTC ending in `Z` (field names end in `_utc`). Local time appears only where the rule needs it (operating window `HH:MM` + IANA `timezone`, e.g. `Asia/Riyadh`).
- **Units** are in the field name (`_m`, `_ms`, `_s`, `_deg`, `_bytes`) or in a `unit` field next to the value.
- **Versioning**: each document carries `schema` (e.g. `droneguard.decision`) and `schema_version` (semver; now `0.1.0-draft`). Each schema has a versioned `$id` under `interfaces/v0.1/`. Breaking changes go to a new folder (`v0.2`).
- **Provenance of the data**: every document has `data_provenance.kind` = `synthetic_example` or `experiment_result`. All examples here are `synthetic_example`, use obviously fake hashes (`000…001`), and must never be reported as results.
- **Evidence references**: states and decisions point to `source_id` + file SHA-256 + message type, field, record range or UTC time range.
- **Reasons**: every state and outcome carries one or more `{code, text}` reasons. The code list is open until the 4 Dec review.

## Separations enforced by the schemas

- **Trust states vs rule results.** `trust_state.json` holds only the five states (`integrity`, `collection_time`, `temporal_coverage`, `measurement_quality`, `source_consistency`) with `satisfied` / `failed` / `unknown`; it has no `rule_id` or outcome. `decision.json` copies the states it relied on for traceability but does not re-evaluate them.
- **`unknown` is never `satisfied`.** It is a separate value.
- **Consistency is pairwise.** A `source_consistency` state must name a `source_pair`; the other states must name a single `source_id`.
- **N/A vs Inconclusive.** DroneGuard outcomes are only `compliant`, `violation`, `inconclusive`. Baseline outputs are `warning`, `observation`, `decision` or `not_applicable`; `not_applicable` means the baseline lacks the capability and cannot carry a decision. A baseline decision can only be `compliant`, `violation` or `insufficient_data` (the single-log check's own wording), never `inconclusive`.
- **Conclusive needs evidence.** A `compliant` or `violation` rule result must list at least one eligible source and evidence references.
- **Shared controller.** Bundle sources carry `controller_id`; sources with the same id are correlated, not independent.
- **Thresholds are not in the schemas.** States reference a `thresholds_profile` (`draft` or `frozen`) and name thresholds by `threshold_name` only. Values are frozen before held-out tests.

## Run folder layout (A5)

```
runs/<run_id>/
  mission_rules.json           mission_rules.json.sig
  logs/<n>.BIN                 telemetry/telemetry.jsonl    mp/mav.tlog
  manifest.json                bundle.json
  trust_state.json             decision.json
  baselines/<baseline>.json    report.html (C8, A5 static report)
```

## A5 command-line flow (proposed)

| Step | Command | Component | Writes |
|---|---|---|---|
| 1 | `dg record --run RUN-…` | C1 | `telemetry/telemetry.jsonl` |
| 2 | `dg seal --run RUN-…` | C2 | `manifest.json` (signed) |
| 3 | `dg bundle --run RUN-…` | C3 | `bundle.json` |
| 4 | `dg assess --bundle bundle.json` | C4–C6 | `trust_state.json` |
| 5 | `dg decide --bundle … --trust-state … [--variant full\|integrity_only\|cross_log_only]` | C7 | `decision.json` |
| 6 | `dg report --run RUN-…` | C8 | `report.html` |
| 7 | `dg baseline --run RUN-… --baseline gryphon\|single_log_check\|mission_planner` | C9 | `baselines/*.json` |
| 8 | `dg evaluate --runs … --ground-truth …` | C10 | metrics tables |

Every command validates its input and output against these schemas.

## Validation

`python3 build_interfaces.py` regenerates the schemas and examples and validates every example. `tests/test_schema_rules.py` checks that the schemas reject: a baseline N/A row with a decision, a baseline mapped to `inconclusive`, a DroneGuard `not_applicable` outcome, a conclusive outcome without evidence references, a consistency state without a source pair, a status outside satisfied/failed/unknown, a rule result inside a trust state, a non-UTC timestamp, ground truth as a bundle source, a missing `data_provenance` and a malformed `schema_version`.

## Open for the 4 Dec review

1. Collection-time verification conditions and when the state is `unknown` (NTP time and manifest signing time are not automatic proof).
2. Binding of signed mission rules to the flight (`mission_id`, `run_id`, `policy_hash`).
3. Reason-code list, threshold names and values, and the requirements matrix (`decision_policy`).
4. Mission aggregation rule (the example uses a placeholder, `draft-any-inconclusive`).
