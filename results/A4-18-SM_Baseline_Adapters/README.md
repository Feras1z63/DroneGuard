# A4-18-SM — Baseline adapters (C9)

**Owner:** Sultan Almutairi (SM) · **Reviewer:** Mohammed Aljaafari (MJ)  
**Date:** 3 December 2026 · **Status:** Design draft for review (A4); implementation planned for A5.

## 1. Purpose and boundary

C9 translates the existing outputs of Mission Planner, GRYPHON and Single-Log Rule Check into a common, file-based baseline result for C10. It is not a new detector, a rule engine or a trust assessor. It must not modify baseline settings, repair missing evidence, apply additional detection logic, or reclassify a baseline warning as a conclusive mission decision. C10 alone compares results against ground truth. C8 may show the results side by side, without treating them as DroneGuard decisions.

**Inputs:** archived baseline output, associated input file SHA-256 and source ID from C3, baseline version/configuration, run/mission identifiers and artifact reference. **Output:** one `droneguard.baseline_result` JSON per baseline/run, following the team's draft `baseline_result.schema.json` (v0.1). A5: file-based CLI (`dg baseline`); no REST API required. The adapter code itself is an A5 deliverable.

## 2. Output inventory and mappings

| Baseline | Existing format / extraction | Observed A3/A4 evidence | Normalized kind | Mapping restriction |
|---|---|---|---|---|
| Mission Planner 1.3.83 | Offline DataFlash BIN review; POS graph, logged message text; screenshot and structured manual transcription. Reference TLOG separately when reviewed. | `POS.RelHomeAlt` 110 m; `POS.RelOriginAlt` approximately 150 m; retained `Max Alt fence breached` messages | `observation` for readings; `warning` for original fence message | Preserve field and reference frame. A difference alone is not tampering proof. A retained message is not a new automatic tampering alert or rule decision. |
| GRYPHON | Tab-separated `.BIN.analysis` timeline; execution log and comparison file | Both TC2 and TC5 timelines have 1,331 lines and identical SHA-256 | `observation` | Preserve the raw timeline/artifact. The identical hash is an external comparison observation, not a native GRYPHON verdict. No inferred geofence, altitude or time decision. |
| Single-Log (`scripts/single_log_check.py`, A3 tag) | CSV header: `file,home_lat,home_lon,max_altitude_m,altitude_result,geofence_result,result_source` | TC2: 150.01724243164062 m, `Violation`, `Compliant`; TC5: 110.0 m, `Compliant`, `Compliant` | `decision` for altitude/geofence; `observation` for measured altitude | Preserve original decision strings. No independent threshold recalculation by C9. The A3 code uses altitude limit 120 m, fence radius 150 m. No operating-time decision. |

### Normalization contract

- `warning`: native warning/message; no `baseline_decision` field.
- `observation`: reported measurement or forensic record; no `baseline_decision` field.
- `decision`: native rule verdict. Map `Compliant` → `compliant`, `Violation` → `violation`, `Insufficient data` → `insufficient_data` only. Retain the original text. Never convert insufficient data to DroneGuard `inconclusive`.
- `not_applicable` (display: N/A): capability absent within the tested configuration, not missing output and not a verdict. Use an explicitly labelled adapter-generated capability note; omit `baseline_decision`. For Mission Planner and GRYPHON, N/A applies to a formal mission-rule decision, even when warning/observation rows exist for the same rule. For Single-Log, operating time is N/A. Do not infer absence of a warning from unavailable output.

The tested interfaces do not expose a native rule decision from Mission Planner or GRYPHON. Preserve warnings and observations without inventing verdicts. General GRYPHON timeline observations are currently not naturally rule-scoped: v0.1 requires `rule_id` on every row. The fixtures attach the raw record to the altitude test context with an explicit note, **not** a claim that the record proves altitude compliance. Proposed review item: allow unscoped forensic observations or agree an external artifact record convention; do not change the shared schema unilaterally.

## 3. Adapter workflow (planned A5)

1. Resolve baseline run metadata and actual input hashes from the C3 bundle; compare against the A3 reference configuration. Do not claim that a baseline consumed a source it did not use.
2. Execute or ingest the baseline unchanged. Preserve raw artifact files and their SHA-256; record actual adapter execution UTC timestamp separately from flight record time.
3. Extract Mission Planner evidence using a documented manual transcription linked to the original screenshot/log. Parse GRYPHON timeline as raw records (retain original time string; do not assign UTC without evidence). Parse Single-Log CSV by exact header and native vocabulary. Multiple CSV rows must be tied to the correct execution/run; do not silently choose one.
4. Normalize output kinds using the mapping above. Preserve original native values, input/source IDs and artifact references; explicitly label any adapter-generated observation or N/A description.
5. Validate against the shared schema and check semantic invariants (no decision field on warnings, observations or N/A; only native decision vocabulary; no `inconclusive`). On parse error, unknown vocabulary, missing artifact or hash mismatch, stop the affected normalization, retain diagnostic context and report an unavailable execution to C10 through an agreed status mechanism. Never fabricate a baseline N/A or decision from a failure.
6. Save `runs/<run_id>/baselines/<baseline>.json`; supply C10 with result and raw artifact provenance. C10 computes applicable metrics using independent ground truth and agreed denominators. N/A and failed executions are not DroneGuard Inconclusive outcomes.

## 4. Provenance and fair comparison

- Reference source: immutable A3 tag `a3-submission`; A4 recorded demo PR #11 reproduces the scenario.
- Pin baseline version/configuration and input hashes; maintain distinction between file integrity relative to the known reference and authenticity of the originally received data.
- Record source and output hashes, artifact paths relative to run directory, exact output text and run association. Do not put SIM ground truth in C9 inputs. The same case and applicable input set are used in comparison; a baseline's narrower native source capability must be recorded, not hidden by adding a new algorithm.
- A5 implementation shall not add rules, thresholds or detectors to the baseline. Any interpretation performed by an evaluator must be explicit and separate.

## 5. Fixtures and acceptance checks

`fixtures/raw/` contains source-backed excerpts/transcriptions and CSV rows; `fixtures/expected/` contains proposed normalized **synthetic_example** documents. The fixture mission/run IDs, input hashes, artifact hashes and production timestamps are illustrative placeholders (not actual experiment metadata). The real archive references and hashes are in `fixtures/evidence_reference.json`. These are design test vectors, not fresh runs, not A5 performance results. The extra insufficient-data example is illustrative only.

| Fixture | Expected behaviour |
|---|---|
| MP TC5 | Two altitude observations and a retained fence warning; no baseline decision; N/A for unavailable formal decisions |
| GRYPHON TC2 / TC5 | Raw timeline record retained, no formal decision; actual archived equality evidence remains separately traceable |
| Single-Log TC2 | Altitude `violation`, geofence `compliant`, time N/A |
| Single-Log TC5 | Altitude `compliant`, geofence `compliant`, time N/A; C10 (not C9) establishes false altitude compliance |
| Single-Log synthetic insufficient-data | `insufficient_data` preserved; never mapped to `inconclusive` |
| Negative cases | Reject decision on warning/N/A, unknown native verdict, missing input provenance; do not treat missing output as N/A |

Review the fixture files against the shared v0.1 schema; run `python3 check_fixtures.py` for local semantic checks. For full structural validation against the shared team schema, supply its actual directory with `python3 check_fixtures.py --schema-dir /path/to/interfaces/v0.1/schemas` (requires Python `jsonschema`). No adapter implementation or benchmark result is claimed.

## 6. Open points for team review

1. Agree C9 ownership in the shared interface README: the tracker assigns C9 to SM; the existing interface README still lists MQ. C10 remains MQ's component.
2. Decide representation of non-rule-specific timeline observations and unavailable execution/parse status without introducing a false decision or misusing N/A.
3. Confirm C10 treatment of warning/observation-only baselines and decision denominators. Do not change the eight approved metrics.
4. Freeze interface and metadata policy through the team's review process; no new thresholds are set here.

## References (project evidence)

- [A3 Mission Planner TC5 evidence and limitations](https://github.com/Feras1z63/DroneGuard/tree/a3-submission/baselines/mission_planner/TC5-MissionPlanner)
- [A3 GRYPHON independent audit](https://github.com/Feras1z63/DroneGuard/tree/a3-submission/results/A3-FZ-Final-Audit/GRYPHON)
- [A3 Single-Log source code](https://github.com/Feras1z63/DroneGuard/blob/a3-submission/scripts/single_log_check.py)
- [A4 reproduced evidence, PR #11](https://github.com/Feras1z63/DroneGuard/pull/11)
- [Team interface v0.1 draft](https://github.com/Feras1z63/DroneGuard/tree/a4-fz-design/results/A4-FZ/interfaces/v0.1)
