# Rev7 core receipt-off candidate (A5, 9 Dec 2026)

AI-assisted development candidate for review; base `db0386f9519e6d5cb827f13849990982e710e023`. Not an approved freeze or a held-out result.

## Separation of controls

- Operational `analyse()` / `verify_flight()` and the default `decide()` profile retain their existing receipt-dependent checks. No change to live collection, the signed policy or the server.
- `verify_local()` checks a custodian-signed policy/authorisation, enrolled collector identity, signed session request and pinned-server session grant, sequential collector-signed checkpoints, flight/session/mission/policy binding, safe segment paths, exact SHA-256 and byte length, pre-submission failure state and duplicate entries. Only `LOCAL_VERIFIED` qualifies as locally intact. An invalid chain cannot supply a trusted suffix. A valid prefix does not imply a complete tail.
- The server-signed **session grant** is retained as a common chain-root prerequisite because the present recorder starts the first checkpoint from its digest. Per-checkpoint receipts, receipt timing, receipt links/nonces and the server's end receipt are not consulted. This is receipt-eligibility-off, not a server-free capture architecture. The local result is not `VERIFIED` or `on_time`; remote session `complete` remains false. Local `local_final` describes the locally signed chain only.
- Core uses the same policy, rules, sources and variant switches. B0/B2 intentionally bypass the segment integrity and MAVLink-admission control; B1/B3 use locally intact segments and accepted recorder signature verdicts. This is an ablation, not an operational safety configuration. B3 also uses the existing other trust gates, plus refuses to establish R1/R2 compliance over an unconfirmed local tail. Confirmed eligible breaches may still be detected.
- For Gazebo, B3 checks authorised simulation epoch, reference continuity, signed telemetry, clock agreement and armed-period coverage without receipt timing; this establishes a simulation-time mapping, not independent wall-clock capture time. For real time or a non-Gazebo shifted vehicle clock, agreement between collector and controller clocks alone is not taken as independent capture-time evidence. B3 R3 is therefore Inconclusive (or clock Failed if inconsistent) until a receipt-independent timing reference/uncertainty policy is approved and implemented. B0–B2 do not have that additional time trust gate. This is a conservative provisional design decision, not a confirmed Rev7 threshold agreement.
- No protection against falsification before the collector's local commitment, or compromise of its signing key. The signature admission still uses the recorder's stored MAVLink verification verdict, not a second verification of original wire packets. The BIN commitment remains post-flight. Local tail presence is not proof of independent capture completeness. P/A comparisons must separately evaluate remote anchoring and receipt timing using the operational verification evidence.
- Enrolment validity is evaluated at verification time, as in the existing verifier. All reports must be generated on a sealed, quiescent evidence copy; changes between hashing and parsing are not covered. Keep the pinned public trust store separate from evidence and preserve the original reports and bundle hashes. Unsafe raw paths or ambiguous multiple BIN inputs are rejected, not silently scored. Missing evidence can be Inconclusive.

## Candidate use (only after targeted tests and review)

From the complete repository root, with the V5 virtual environment:

```sh
PYTHONPATH="$PWD" .venv/bin/python tools/rev7_scorer/capture_core_report.py \
  --flight-dir /path/to/sealed/evidence/F-EXAMPLE \
  --trust /path/to/pinned/verifier_trust.json \
  --out /path/outside/evidence/F-EXAMPLE_rev7_core.json
```

For a derived case with a renamed evidence directory, pass `--flight-id` with the signed original parent flight ID. The output retains that flight identity and the actual evidence directory name. The report has its own `droneguard.rev7.core_report/1` schema marker and cannot overwrite an existing file. This is not an operational `flight_report.json` and is not meant for the operational interface schema or dashboard. It is accepted by the candidate `frozen_gate.py` with **`--require-rev7-core` on both capture and score**. Pin report SHA-256 values in the independent case map; seal the capture manifest before revealing evaluator labels. The old capture mode continues to handle legacy operational development reports; the older `v5_adapter.py` does not support the new report type. Do not mix profiles or report old operational decisions as Rev7 Core results.

## Targeted verification on the full WSL checkout

```sh
PYTHONPATH="$PWD/tests/unit:$PWD" .venv/bin/python -m pytest \
 tests/unit/test_rev7_local_integrity.py \
 tests/unit/test_rev7_core_decisions.py \
 tests/unit/test_d7_gazebo_clock.py \
 tests/unit/test_variant_matrix.py \
 tools/rev7_scorer/test_frozen_gate.py -q
```

Then run the full existing regression suite once after all code changes. Review the changed evaluation profile, local tail semantics, real-time R3 abstention, grant prerequisite, and case-map/profile/build freeze with the team before using it for official scoring. Do not infer MS1–MS4, E28, independent ground truth or P/A outcomes from unit tests.
