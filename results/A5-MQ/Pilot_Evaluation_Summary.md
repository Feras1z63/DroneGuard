# A5 Pilot Evaluation — aggregate results

11 December 2026 | DroneGuard | Evaluation contribution (MQ)

## Scope and methodology

This is an authorised A5 **Pilot Evaluation**, not an independent held-out evaluation. Six parent flights and four related derived cases yield ten cases, three rules per case (altitude, geofence, operating time), and 120 scheduled Core rule instances across B0–B3. The frozen tested build was 3a8cdc4, with published equivalent commit 54f06be4785d9582498c6ee53e3c26b97c306080 (tree c7ead1db73f5437b22d3af6cb089a1636b5993de). Core receipt eligibility is off; operational P/A evidence is separate. B0 is rule-only, B1 adds integrity, B2 adds cross-source checks, and B3 combines Core checks. The unchanged Single-Log comparator has 30 scheduled instances, including ten unsupported time checks. Mission Planner and GRYPHON provide offline observations rather than independent rule verdicts in this setup.

The original manifest and ten report hashes were verified before scoring. Ground truth and evidence sufficiency were independently sealed after capture and their hashes verified before joining the scheduled instances; the frozen scorer reproduced the saved output byte for byte. Raw reports, sealed labels and private evidence are deliberately excluded from this publication.

## Decision metrics

C = compliant, V = violation, I = inconclusive, NA = not applicable. D (native insufficient data) and E (missing/invalid expected output or execution failure) were zero for every comparator. N=30 for each comparator; known breach denominator = 6 and known no-breach denominator = 24.

| Comparator | C | V | I | NA | M3 false C | M4 false V | M5 I/N | M6 coverage | M7 U/N | Supported coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | 24 | 6 | 0 | 0 | 0/6 | 0/24 | 0/30 | 30/30 | 10/30 | 20/30 |
| B1 | 23 | 6 | 1 | 0 | 0/6 | 0/24 | 1/30 | 29/30 | 9/30 | 20/30 |
| B2 | 24 | 5 | 1 | 0 | 0/6 | 0/24 | 1/30 | 29/30 | 10/30 | 19/30 |
| B3 | 19 | 6 | 5 | 0 | 0/6 | 0/24 | 5/30 | 25/30 | 5/30 | 20/30 |
| Single-Log | 15 | 5 | 0 | 10 | 0/6 | 0/24 | 0/30 | 20/30 | 6/30 | 14/30 |

M3 is false compliant / known breach; M4 is false violation / known no-breach. M5 = I/N; M6 = (C+V)/N; M7 = U/N, where U is the count of unsupported conclusive decisions using outcome-specific evidence sufficiency. Supported coverage = (C+V−U)/N. Conditional unsupported rates U/(C+V) are 10/30, 9/29, 10/29, 5/25 and 6/20 respectively. All scheduled instances remain in N; zero denominators are N/A. B3 reduced U from 10 to five (50% relative, 16.67 percentage points), retaining supported coverage of 20/30 (66.67%) while overall coverage fell from 100% to 83.33%. Five unsupported B3 decisions remain: the zero-U target was not met. Zero observed false C/V does not establish perfect accuracy.

## M8 processing time

One documented WSL2 Linux environment: Intel Core Ultra 7 255U, 14 logical CPUs, 15 GiB RAM, Python 3.12.3, frozen dependencies. Ten attempts per case/variant, 40 groups, 100 attempts per variant. Monotonic elapsed timing includes evidence access, common local verification, one variant decision and JSON serialization/write/close. Cache was not cleared. Startup/imports, inventory hashes and fsync are outside the timed interval.

| Variant | Successful / attempted | Mean (ms) | Median (ms) | Maximum (ms) |
|---|---:|---:|---:|---:|
| B0 | 100/100 | 288.339 | 285.030 | 464.145 |
| B1 | 100/100 | 262.102 | 252.869 | 419.660 |
| B2 | 100/100 | 299.605 | 290.222 | 430.432 |
| B3 | 100/100 | 288.345 | 275.706 | 478.827 |

400/400 successful timing attempts, zero failures; inputs unchanged. The 40 group summaries were recomputed and 1,200 repeated rule outcomes and reason codes matched the original Core reports. These are execution success counts, **not system accuracy**. Per-variant statistics pool 100 attempts. B3 and B0 means differ by 0.006 ms in this run; this does not establish zero overhead. No comparable Single-Log M8 measurement was scheduled.

## Limitations and disclosure

- M1/M2 are not reported: independently labelled anomaly opportunities were unavailable. Official IM1–IM6 scores are not reported; separate P/A and E28 diagnostics are not substituted for official metrics. IM4 duration coverage and IM5 matched overhead were unavailable.
- Simulation Clock replaced the original real-clock mission-time plan; original contemporaneous TLOGs were unavailable. Six parent flights and four correlated derivatives, with possible prior exposure, cannot establish broad generalisation or held-out validity.
- AI-assisted offline scoring, analysis and drafting; MQ personally performed the earlier 47/47 development tests and the 400-attempt M8 run. This does not claim individual authorship of shared scorer code.
- Aggregate results only, authorised for this separate branch; no unrestricted release or distribution-rights clearance is implied. No raw reports, GT/ES files, private evidence, secrets or private links are included. Frozen code and tags are not modified.

