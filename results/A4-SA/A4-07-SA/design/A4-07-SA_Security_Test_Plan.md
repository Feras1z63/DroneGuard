# A4-07-SA — Two-Semester Security Test Plan

Date: 2026-12-03
Status: Proposed A4 design addendum — planning only; team review required
Baseline: Risk Register Rev2 and Threat Model Rev2, historical Architecture v3 (668433b); current target v4 (d320a1f) and v0.3 (11a84a7).
Scope: A5 Semester 1 pilot and Semester 2 extended security tests.
No original project documents, risk scores, test IDs or approved baseline are changed.

## 1. Objective and source alignment

Address the 3 December instructor update in A4-07-SA: E05/E06/E08/E09/E13–E17 and SF01 reference replacement; map threat, control, valid/invalid cases, acceptance criteria and residual risk. Coordinate API authorization/audit with FZ/SM and metric denominators with MQ; align integrity states and rule outcomes with A4-05-SA and AH at the 4 December trust-state gate. No new flights or runtime testing under A4.

A5 uses the integrated file-based CLI/static-report pilot; Semester 2 adds REST API, live dashboard, audit and expanded key-management tests. A5 advanced lifecycle/API tests are design reviews only unless the team approves a fixture within pilot scope.

## 2. Test protocol and decision semantics

- Use synthetic evidence, test keys and separate copies of approved records; retain originals and historical references unchanged. Never publish private keys.
- Pin code versions, dependencies, expected mission context, trusted public-key configuration, policy and test inputs; record hashes before execution.
- Valid control must pass all applicable integrity checks. A demonstrably invalid signature/hash or known binding mismatch must not be accepted. Missing trusted references/context are not proof of tampering; proposed integrity Unknown unless a separately established failure applies. Freeze precedence and exact reason codes with A4-05-SA/AH.
- Integrity Satisfied does not prove measurement accuracy, completeness, verified collection time or physical truth. E05 can have a valid signature; unresolved material discrepancy affects eligibility. Shared-controller agreement is not independent physical truth.
- Failed or Unknown evidence cannot satisfy the affected trust requirement. Use other eligible evidence where sufficient. Inconclusive is a rule decision when required eligible evidence is insufficient, not an automatic mission result of any single integrity failure.
- SIM ground truth is evaluation-only. Record expected outcomes independently before held-out tests; never use truth as a verifier input.
- No acceptance or security effectiveness is asserted in A4. Every case below is Planned / Not Run.

## 3. Threat-to-test traceability and acceptance

### E05 — A5 development discrepancy fixture; S2 core

- **Risk IDs:** R01 R09.
- **Components:** C2 C5 C6 C7.
- **Proposed control:** Cross-source comparison and rule-specific evidence eligibility; signatures only protect sealed bytes.
- **Valid control:** Matched clean sources, correctly sealed.
- **Invalid / missing case:** Modify one synthetic source before sealing; reseal with test key; retain conflicting source.
- **Proposed acceptance criteria:** Valid signatures may still be Satisfied for integrity; unresolved material conflict excludes affected support; Inconclusive only if remaining evidence is insufficient.
- **Required evidence:** Signed manifest and verification results; alignment/discrepancy output; rule reasons; independent SIM truth for scoring only.
- **Proposed repetitions / counting:** A5 development pair (not an additional held-out case; relate to the single proposed discrepancy derivative only if its fixture matches); S2 3 derived core cases, subject to approval.
- **Residual risk:** Validly signed false data; coordinated changes/shared controller.

### E06 — A5 development integrity fixture; S2 core

- **Risk IDs:** R02.
- **Components:** C2 C3 C4.
- **Proposed control:** SHA-256 against authenticated manifest; preserve original evidence.
- **Valid control:** Original sealed copy matches signed manifest.
- **Invalid / missing case:** Change a separate evidence copy after sealing; retain original manifest/signature.
- **Proposed acceptance criteria:** Original integrity Satisfied; changed evidence Failed; exclude affected evidence; evaluate remaining eligible evidence.
- **Required evidence:** Original and changed hashes; manifest/signature results; reason and evidence IDs; parent run ID.
- **Proposed repetitions / counting:** A5 development pair; S2 3 core cases total.
- **Residual risk:** Deletion or loss; signing cannot establish earlier truth.

### E08 — A5 pilot: missing-reference control; S2 core

- **Risk IDs:** R03 R06.
- **Components:** C2 C3 C4 C7.
- **Proposed control:** Require available authenticated reference; fail closed for eligibility.
- **Valid control:** Valid reference and signature available.
- **Invalid / missing case:** Remove trusted reference from test input only; no substitute trusted reference.
- **Proposed acceptance criteria:** Integrity Unknown when required reference absent and no affirmative failure; never treat Unknown as Satisfied; rule outcome depends on remaining evidence.
- **Required evidence:** Input inventory; missing-reference reason; verification output and rule evidence IDs.
- **Proposed repetitions / counting:** A5 development pair plus one corresponding proposed held-out derived case (not two independent flights); S2 3 derived core cases.
- **Residual risk:** Missing evidence may make conclusions unavailable.

### E09 — A5 pilot: invalid-signature control; S2 core

- **Risk IDs:** R03 R04.
- **Components:** C2 C4.
- **Proposed control:** Ed25519 signature verification with pinned public key.
- **Valid control:** Correct manifest and valid signature under pinned test public key.
- **Invalid / missing case:** Corrupt signature or signed manifest on separate fixture; keep trusted key fixed.
- **Proposed acceptance criteria:** Valid control Satisfied when all other integrity checks pass; invalid signature Failed; never use affected evidence.
- **Required evidence:** Pinned public-key fingerprint; manifest hash; verification result; rule eligibility and reason.
- **Proposed repetitions / counting:** A5 development pair plus one corresponding proposed held-out derived case (not two independent flights); S2 3 derived core cases.
- **Residual risk:** Trusted key or public-key configuration compromise.

### E13 — A5 required basic binding, development/unit fixture; S2 extended

- **Risk IDs:** R11.
- **Components:** C2 C3 C4.
- **Proposed control:** Signed mission_id, run_id, policy_hash checked against independent expected context.
- **Valid control:** Correctly signed evidence bound to expected mission/run/policy.
- **Invalid / missing case:** Provide correctly signed evidence from different synthetic mission or run; isolate one field mismatch per case; also test missing expected context.
- **Proposed acceptance criteria:** Known mismatch rejected (Failed for proposed binding check); missing trusted context not Satisfied (proposed Unknown); no use of mismatched evidence.
- **Required evidence:** Expected and actual identifiers; hashes; signature result; binding reason; rule evidence IDs.
- **Proposed repetitions / counting:** A5 smoke fixtures proposed; S2 1 valid and 1 per invalid/missing variant per approved repeat set.
- **Residual risk:** Incorrect context before signing.

### E14 — A5 required signed policy and binding fixture; S2 extended

- **Risk IDs:** R10.
- **Components:** C2 C3 C4 C7.
- **Proposed control:** Verify pre-flight signed mission rules and trusted policy_hash; check flight binding.
- **Valid control:** Approved signed policy with correct context.
- **Invalid / missing case:** Modify a rule after signing; test validly signed but wrong policy hash; test absent policy reference.
- **Proposed acceptance criteria:** Reject altered/wrong policy; absent reference not Satisfied; do not issue a conclusive rule decision on an unverified applicable policy.
- **Required evidence:** Policy bytes/hash; signature and context results; rule reason; policy version.
- **Proposed repetitions / counting:** A5 smoke fixtures proposed; S2 1 valid and 1 per invalid/missing variant per approved repeat set.
- **Residual risk:** Incorrect rules approved by trusted authority.

### E15 — A5 wrong-key control; S2 extended

- **Risk IDs:** R04.
- **Components:** C4.
- **Proposed control:** Pin authorized verification public key outside untrusted evidence.
- **Valid control:** Signature verifies under authorized pinned test key.
- **Invalid / missing case:** Signature generated by another test key; present its public key as untrusted input.
- **Proposed acceptance criteria:** Reject signature under trusted pinned key (Failed); no automatic trust of supplied public key; missing trusted key not Satisfied.
- **Required evidence:** Trusted and supplied public-key fingerprints; signature result; reason code; configuration version.
- **Proposed repetitions / counting:** A5 development pair; S2 1 valid and 1 per invalid/missing variant per approved repeat set.
- **Residual risk:** Pinned-key configuration compromise.

### E16 — A5 custody/policy review only unless lifecycle fixture approved; S2 extended

- **Risk IDs:** R04 R05.
- **Components:** C2 C4 Key custodian.
- **Proposed control:** Offline custody; authorized key rotation/revocation and trusted key history.
- **Valid control:** Authorized current test key; historical key only under approved historical-validation policy.
- **Invalid / missing case:** Test revoked/unauthorized key for a new signing event; missing key-status history; simulated key-loss incident.
- **Proposed acceptance criteria:** Reject unauthorized/revoked new signing; historical acceptance only with approved policy and trusted time/status evidence; unresolved status not Satisfied; log incident response.
- **Required evidence:** Key IDs/fingerprints; policy/version and authorization record; revocation/rotation event; verifier reasons; no private keys.
- **Proposed repetitions / counting:** A5 document review; S2 1 valid and 1 per invalid/missing variant per approved repeat set.
- **Residual risk:** Compromised authorized key may create apparently authentic references; uncertain historical time.

### E17 — A5 local file permissions/custody design review; S2 REST API and audit

- **Risk IDs:** R12 R14 R17 R18.
- **Components:** C3 C4 C7 C8 Key custodian.
- **Proposed control:** Role-based access; restricted write/append; evidence custody checkpoints; preserve decision provenance.
- **Valid control:** Authorized test identity accesses permitted synthetic evidence; permitted correction linked to prior record.
- **Invalid / missing case:** Unauthorized identity attempts read/write/export; unauthorized audit modification/deletion; missing audit event; check sanitized report.
- **Proposed acceptance criteria:** Deny unauthorized actions without protected data disclosure or state change; record relevant access/denial events; preserve original custody history; detect or flag missing/altered records per approved design.
- **Required evidence:** Role/action matrix; response status/body redacted; before/after hashes; audit events and correlation IDs; custody correction links; UI comparison coordinated with SM.
- **Proposed repetitions / counting:** A5 local review; S2 each approved role/action pair and audit-negative variant; repetitions TBD with FZ/SM/MQ.
- **Residual risk:** Authorized misuse, compromised verifier/audit store, sensitive metadata disclosure.

### SF01-T04 — A5 repeat/reference-replacement control; S2 regression

- **Risk IDs:** R03.
- **Components:** C2 C4.
- **Proposed control:** Authenticated signed manifest and pinned key rather than unsigned hash alone.
- **Valid control:** Original evidence + original signed reference.
- **Invalid / missing case:** On synthetic copy change evidence and unsigned hash; retain original signature; verify against pinned test key.
- **Proposed acceptance criteria:** Unsigned hash-only comparison may pass; signed-manifest verification must reject; affected integrity Failed; no unsupported conclusion.
- **Required evidence:** Both hash-only and signed checks; original/replacement manifest hashes; signature result; reason codes.
- **Proposed repetitions / counting:** A5 paired control proposed; S2 paired regression, count separately from core unless MQ approves mapping.
- **Residual risk:** Compromised trusted signing infrastructure.

## 4. Additional risk coverage and boundaries

The matrix covers the instructor-assigned security cases; it does not claim to test every risk exhaustively. Other risks are retained and linked to related team experiments or review gates, not added as new benchmark IDs.

| Risk | Related planned treatment or experiment | Limitation |
|---|---|---|
| R06 Missing/incomplete evidence | E07, E08; temporal coverage with MJ | Remaining evidence may be insufficient |
| R07 Timestamp manipulation | E12; collection-time provenance with FZ | Alignment/signing/NTP alone do not prove collection time |
| R08 GPS and measurement errors | E10 with MJ | Undetected measurement errors |
| R09 Coordinated manipulation | E05, E11 | Shared-controller dependence |
| R12 Environment compromise | E17 partially; version pinning and E21 reproduction | Reproduction does not prove verifier uncompromised |
| R13 Ground truth contamination | Evaluation isolation review with MQ/MJ; E01–E11 scoring | Evaluation bias remains |
| R15 Simulator/baseline failure | Environment/configuration review, E21 | Compatibility and reproduction limits |
| R16 Limited development time | A5 delivery milestones and prioritization | Optional features deferred |
| R17 Decision/report manipulation | E17 and E18 with SM/AH | Compromised reporting environment |
| R18 Custody alteration/deletion | E17 and custody history/checkpoint review | Authorized misuse or omitted events |

All R01–R18 remain open pending treatment review and relevant validation. No risk rating or ownership assignment is revised here.

## 5. Repetitions, evidence and measurement coordination

FZ's draft S2 core plan proposes E01–E11 with three cases per scenario (33 cases total). E05/E06/E08/E09 are within that total, not additional flights. Clean controls may reuse eligible E01 cases if MQ agrees; do not double-count controls. Derived evidence copies are not independent flights: preserve parent flight IDs and distinguish independent runs, derived cases, and repeated executions. A5 counts, extended E13–E17 repeats, and SF01 regression counts remain proposals pending MQ/MJ approval; the matrix's one-per-variant sets describe proposed minimum coverage, not final repetition totals.

Use the existing eight metrics only: anomaly detection rate, false-positive rate, false Compliant decision rate, false Violation decision rate, Inconclusive rate, decision coverage, unsupported conclusive decision rate, and processing time. MQ must approve formulas, units, denominators, exclusions and N/A vs Insufficient Data handling. Per-case security acceptance is not a new benchmark metric. Keep raw counts/denominators and preserve failures. Proposed target: no unsupported conclusive decision in the scoped cases and valid integrity controls pass; numerical coverage/performance targets remain team decisions. Do not tune on held-out data.

For each future execution preserve case/parent IDs, stage, source and fixture hashes, test-key fingerprints (never private keys), configuration/commit, commands, expected state, actual state, eligible evidence, decision/reason codes, evaluation truth reference, metric contribution, actual counts, deviations and reviewer. Mark unexecuted cases Not Run.

## 6. Coordination and open gates

| Role | Pending review |
|---|---|
| SA | C2/C4 integrity, custody, test plan and reference replacement |
| FZ | C1/C3/C5/C6, interface v0.3/architecture v4 reconciliation; E17 API and audit with SA/SM |
| SM | C8 display/access audit and E17/E18 UI coordination |
| MQ | Eight metric denominators, counts, stopping and acceptance policy |
| AH | C7 per-rule eligibility, binding and outcome semantics |
| MJ | Dataset, parent flight IDs, temporal coverage, quality and independent run counts |
| Key custodian / team | Approval of key lifecycle, retention/deletion and custody roles |

Coordination above is requested/proposed, not evidence of completed communication or approval. The v4 detailed DOT and v0.3 manifest, mission-rules, bundle and trust-state schemas were inspected for this draft. The v4 target explicitly adds all evidence paths and independent keys. Basic binding is an A5 requirement; final canonicalization, reason codes, state/eligibility policy and thresholds remain open. No full operational schema/test suite rerun is claimed.

## 7. Existing evidence versus future experiments

The existing SF01 README reports five expected outcomes on one simulated flight log: T01 original passes; T02 modified evidence fails hash; T03 modified manifest fails signature; T04 replacement hash passes unsigned hash comparison but fails signature verification; T05 wrong public key fails signature verification. Accept/Reject were inferred evidence decisions, not implemented mission decisions. Independent reproduction was pending in that source. These are A3 feasibility results, not A5/S2 results. The E014 local audit checked document consistency, not live security controls; custody events remain zero.

## 8. References

- A4 tracker, A4 - Alsulami, A4-07-SA and A4-05-SA; A4 Start Here (3 December instructor update): [internal tracker link withheld]
- FZ A5 delivery plan: https://github.com/Feras1z63/DroneGuard/blob/54cb4e2/results/A4-FZ/delivery_plan/A4-04-FZ_A5_Delivery_Plan.md
- FZ S2 experimental plan: https://github.com/Feras1z63/DroneGuard/blob/54cb4e2/results/A4-FZ/delivery_plan/A4-04-FZ_Semester_2_Experimental_Plan.md
- Architecture v3 README: https://github.com/Feras1z63/DroneGuard/blob/668433b/results/A4-FZ/architecture/README.md
- A3 SF01 README: https://github.com/Feras1z63/DroneGuard/blob/a60ba51/results/A3-FZ-SF01/README.md

Source snapshots supplied by user (SHA-256 of uploaded bytes; not an independent verification against E014's on-device manifest):

- Risk_Register.md: `590d0731ebf256000c83d101455c436f7d1cd6e746379e5e113c8ce902fb263f`
- Threat_Model.md: `c82062ab9b809524a6103b5dd58217170246f536ad11907da097d3f08a656ae8`

## 9. Updated team-plan alignment — proposed Rev 2.2

- A5 held-out proposal: 6 new parent flights + 4 derived bundles = 10 cases (2 normal, 2 altitude, 1 geofence, 1 operating time; derived missing coverage, missing integrity reference, relevant discrepancy and invalid signature). Four variants = 40 variant-case executions and 120 scheduled rule instances if all three rules are scheduled. Up to 400 timing attempts under the proposed ten repeats. Development positive/negative fixtures, SF01 repeat and E13–E15 binding/key checks are not automatically additional held-out cases.
- S2 core proposal: E01–E04/E10/E11 each 3 new parent flights; E05–E09 each 3 derived bundles; 18 parents + 15 derived = 33 cases. Four variants = 132 variant-case executions, up to 396 rule instances; E12–E21 and additional regressions separate. Do not count derived bundles or timing repeats as independent flights.
- B0 rule_only, B1 integrity_only, B2 cross_log_only, B3 full. Identical inputs/rule evaluator and limits; verified policy as common proposed prerequisite pending AH/MQ approval.
- MQ Rev3 conventions as reflected in FZ updated S2 plan: primary unsupported conclusive rate U/N (N scheduled rule instances under approved scoring scope), secondary U/(C+V) alongside decision coverage; report raw counts, undefined zero denominators explicitly, and separate failed/unavailable execution from N/A, Insufficient Data, and Inconclusive. Final definitions/exclusions remain for MQ. No new metric.
- v0.3 C3 authorized path/reference checks and cross-document context supplement C4 actual verification. E13/E14 valid control includes expected mission/run/policy binding and signed policy planned_run_ids; invalid cases include unauthorized run, inconsistent context and unauthorized reference path as applicable C3 acceptance fixtures.
- Map C2-T01–T03 (hashes, trusted signature, no overwrite), C3-T02–T04 (identity, paths, references), C4-T01–T04 (valid, invalid, missing, no automatic Violation) to existing cases/fixtures, not extra benchmark groups. All 40 FZ component checks are proposed; not claimed executed.
- C8/C9 v0.3 G17/G18: general observations may omit rule_id; execution_status completed/failed/unavailable is distinct from decision semantics. E17/E18 should verify that reports do not fabricate or recalculate decisions and that audit output preserves authorization.
- Current sources: https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture
  https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3
  https://github.com/Feras1z63/DroneGuard/tree/7c68b25/results/A4-FZ/delivery_plan

## Pre-publication update — MQ Rev4
The primary evaluation protocol Rev4 (970f578) has been reviewed. See ../evidence/Pre_Publication_Alignment_MQ_Rev4.md for the proposed denominator categories, common mission-policy prerequisite, case counts and approval boundaries. The earlier Rev3 references are historical. No test cases, risk ratings or executed results are changed.
