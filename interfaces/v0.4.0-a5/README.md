# Interface schemas, DroneGuard V5 (documents `…/0.4.0-a5`)

JSON Schema (draft 2020-12) for the documents the V5 application writes and exchanges.

| Schema | Document | Written by |
|---|---|---|
| `run_authorisation` | `metadata/run_authorisation.json` (custodian-signed envelope) | start of a run |
| `server_export` | `GET /sessions/{id}/receipts`, and the export rebuilt from preserved receipts | checkpoint server / C4 |
| `anchoring_verification` | `verification/anchoring_verification.json`, `verification` in the report | C4 |
| `decision` | `decisions/decision_B0…B3.json`, `decisions.<variant>` in the report | C7 |
| `flight_report` | `reports/flight_report.json`, `reports/reverification/*.json` | pipeline |
| `flight_metadata` | `metadata/flight.json` (unsigned, descriptive) | application |

Field-by-field description and what each owner has to change: `docs/INTERFACES_V0.4_A5_ADDENDUM.md`.

## Use

```bash
.venv/bin/python interfaces/v0.4.0-a5/validate.py flight_report  <flight>/reports/flight_report.json
.venv/bin/python interfaces/v0.4.0-a5/validate.py decision       <flight>/decisions/decision_B3.json
.venv/bin/python interfaces/v0.4.0-a5/build_schemas.py           # regenerate schemas/ after a code change
.venv/bin/python interfaces/v0.4.0-a5/build_schemas.py --check   # exit 1 if schemas/ is out of date
```

`validate.py` prints `conforms` or one line per violation. It has no third-party dependency and
implements exactly the keywords these schemas use; any standard draft 2020-12 validator accepts the
same files.

## Rules

- Do not edit `schemas/*.json` by hand. Enumerations come from the constants in the code
  (`RESULTS`, `END_STATES`, `FINDING_CODES`, `REJECTION_CODES`, `OUTCOMES`, `REASON_CODES`,
  `VARIANTS`); `tests/unit/test_interface_schemas.py` fails if the files differ from the generator
  output or if the code emits a code that is not declared.
- Objects are open unless the schema says otherwise: descriptive fields that are not listed are
  allowed. Closed objects are the ones a decision depends on (`home`, `evidence_link`, `rules`,
  `signature_requirement`).
- A consumer treats any value it does not know as "not verified" / "not satisfied".

## Scope and limits

- These schemas describe documents written by this build. Documents stored by earlier builds lack
  the fields added by P1–P5 and the provenance change, and a stored B0 decision can carry the
  former outcome `Insufficient data`. Stored documents are not rewritten; a re-verification writes a
  new report that conforms.
- The Interfaces v0.4 package of A4 (`DroneGuard_Interfaces_v0.4_A4.zip`) could not be opened when
  these files were written, so nothing here was copied from or compared with it. Its owner has to
  reconcile the two before the package is declared final.
- Checkpoints, receipts, the session grant and the session-end request and receipt are described
  inside `server_export`.
