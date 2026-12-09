# A5-02-MQ | Rev7 scorer candidate (AI-assisted development)

> **Update (9 Dec 2026):** MJ adapter follow-up and SM C9 integrated through 1da62bf. Development validation: 32/32 unittest tests and 44/44 pytest tests (including those 32). Historical notes below describe the earlier candidate. Final joint validation remains pending.
> **Repository note (FZ, 9 December 2026).** The text below this note is MQ's original README and is
> kept unchanged. Read it with these corrections:
>
> - This folder was imported into `a5-final-integration` by FZ in commit `337032a`. The sentence
>   "Do not push before …" describes the state before that import.
> - Five files were imported: this README, `fixture.csv`, `fixture_output.json`, `rev7_metrics.py`
>   and `test_rev7_metrics.py`. The files `SHA256SUMS.txt`, `original_comparison.txt`,
>   `test_output.txt` and `fixture_console.txt` named below are **not in this repository**.
> - SHA-256 of the imported files at `337032a`:
>   `rev7_metrics.py` `c2e9e404dea3415a48a536c68fd838c4304880db228004127129d7dd402ec155`,
>   `test_rev7_metrics.py` `ddfbbd6dfeee7bdb6d74982d8a0209bcf28707d4100eecc7ccd47a202f310412`,
>   `fixture.csv` `9afc12613c7b371878cae110f5f0b296e9c02abe4101670c69705e86f9662d32`,
>   `fixture_output.json` `d9b6128c0ad340f9cc52389187c02731c86fad84a27f8af67604c9cba2d79a76`.
> - To check the imported copy: `python3 -m unittest -v` (17 tests), then
>   `python3 rev7_metrics.py fixture.csv --out /tmp/out.json` and
>   `cmp /tmp/out.json fixture_output.json`.
> - Status: standalone. Nothing in V5 calls it, and no adapter from a V5 flight report to its input
>   rows exists yet. MQ reviewed the imported scorer and confirmed 17/17 tests passed
>   with matching synthetic output. Personal code changes, production integration,
>   SA security clearance and scorer-of-record approval remain **pending**.
Date: 8 December 2026. Not an official release, not a personal MQ commit, and not a flight experiment. AI produced this independent candidate and ran its tests in a local container. MQ must review, understand, make genuine changes and run/record the tests personally; disclose AI assistance. Do not push before FZ provides the approved integration base and SA clears the exact outgoing content. No team code was modified.

## Provenance and rationale
- Rev7 evaluation protocol, A4-13-MQ/A4-21-MQ, 4 Dec + 6 Dec addendum. Exact definitions retained; this candidate accepts pre-adjudicated scheduled data. The original V5 source `droneguard/evaluation/metrics.py` at d28cf82a27fb2a036ab6a0103dfcbc2a9e7cd1fe excludes unknown-truth instances; original comparison used the exact MJ synthetic fixture via an adapter mapping abbreviations to original outcomes. `original_comparison.txt` records the actual invocation output.
- `fixture.csv` is the seven-row synthetic review fixture provided by MJ on Drive (byte-for-byte downloaded copy; SHA-256 in SHA256SUMS.txt). The input combines truth/support and outcomes for a *synthetic* test only; do not publish real sealed evaluator labels or private evidence. Preserve original file.
- Fawcett, “An introduction to ROC analysis,” Pattern Recognition Letters 27(8), 861–874, 2006, doi:10.1016/j.patrec.2005.10.010 supports conventional detection/false-positive terminology, not the exact DroneGuard denominators. NIST IR 8387, doi:10.6028/NIST.IR.8387 supports provenance and preservation; RFC 9162, RFC 3195 and RFC 5848 motivate anchoring, reliable delivery and authenticated sequencing. Rev7 defines project-specific metrics; the full ten-reference map is retained in A5-01-MQ Evaluation Design Draft. These are design rationale, not proof of performance.

## Reproduce
Python 3.10+ standard library. In this directory:
```
python -m unittest -v
python rev7_metrics.py fixture.csv --out fixture_output.json
```
17 tests passed in the container; `test_output.txt`, `fixture_output.json`, `fixture_console.txt`, `original_comparison.txt` record actual output. Verify SHA256SUMS.txt before rerun; elapsed test time can differ. Expected N=7, C=1,V=2,I=1,D=1,NA=1,E=1; M5=1/7, M6=3/7, U=1, M7=1/7 and conditional=1/3, supported coverage=2/7. The original scorer excludes SYN-07 with unknown truth, producing N=6, M5=1/6, M6=3/6. No fabricated values.

## Integration and remaining gaps
`score_rules` operates on one method/variant's frozen schedule; `join_schedule` inserts E for missing supported outputs, rejects duplicates/unexpected results and undeclared NA, requires separate evaluator labels. Map production `case_id`, `rule_id` (fixture uses `rule`) and `parent_id` to this interface; keep parent grouping and method/variant separate. Production support labels must be identical for decision-capable variants, outcome-specific and independent, and opened only after captured output. Missing conclusive adjudication invalidates scoring. Use identical frozen sources/policy/evidence for B0–B3; server-receipt gate off in core, P/A separate. Never turn MP warnings or GRYPHON observations into verdicts. Single-Log altitude/geofence only; time predeclared NA. This candidate does not implement C7, change V5 gates or perform evidence authentication.

`opportunities` covers arithmetic of M1/M2/IM1/IM2 on already independently matched opportunities; scope matching, availability-vs-content filtering and collection adapters are not implemented. `timing` summarizes scheduled attempts (M8), but the actual monotonic load-to-output runner is not integrated. `im3` summarizes phase-specific prelabelled events; clock validation, matching and uncertainty metadata remain upstream. `im4` unions authenticated complete timely joint intervals, clips to independently expected session, excludes late/missing/invalid; requires complete expected checkpoint ledger upstream, separate per-stream reporting still to add. `im5` calculates single matched resource pair; workload/repetition collector and summary aggregation still to add. `im6` computes recovery ratio from adjudicated flags; independent session/sequence validation, recovery timing and missing counts upstream. All inputs/thresholds, exact grace, supported coverage minimum, P/A applicability and clock evidence require freeze 9 Dec. Candidate does not claim a full production runner or official A5 completion. Verify DG-AUD-01/02/03 fixes in the final pinned integrated version, independently of FZ/SA-reported local tests. Candidate uses no credentials, raw flight evidence or live keys.

## MQ own contribution plan
Review each function and explain it; independently implement actual adaptation to pinned V5 interfaces, add at least one personally designed test (e.g. different rule/derived case parent and exact-key join), run in your environment and preserve command/output and git diff. Record your actual modifications, AI assistance, personal commit/PR and reviewer. Do not label this AI-generated candidate as wholly personally authored.
