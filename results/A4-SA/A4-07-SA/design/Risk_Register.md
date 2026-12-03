# A4-07-SA - Risk Register

Date: 2026-12-03
Version: Rev2
Architecture: v4 target (d320a1f); v3 retained as historical source
Historical v3 reference commit: 668433b
Status: Draft for team review

## Objective

Update the previous project risk register
using Architecture v3, the revised threat
model and the available A3 evidence.

## Assessment Method

Likelihood:
1 = Low
2 = Medium
3 = High

Impact:
1 = Low
2 = Medium
3 = High

Risk score = Likelihood x Impact.

Risk levels:
1-2 = Low
3-4 = Medium
6-9 = High

These scores are qualitative design estimates,
not experimentally measured probabilities.

High-impact trust-anchor risks require
mandatory controls regardless of their score.

## Risk Register

| ID | Risk | Assets | Boundary | L | I | Score | Level | Proposed mitigation | Residual risk | Proposed responsible component |
|---|---|---|---|---|---|---|---|---|---|---|
| R01 | Pre-signing tampering | PA01 PA06 | TB01 | 2 | 3 | 6 | High | Cross-source comparison and trust-aware eligibility | A valid signature may protect already modified data | C2 C5 C6 C7 |
| R02 | Post-signing tampering | PA01 PA02 | TB03 TB04 | 2 | 3 | 6 | High | SHA-256 verification against signed trusted references | Evidence may be unavailable or deleted | C2 C3 C4 |
| R03 | Reference replacement | PA02 PA04 | TB02 TB04 | 2 | 3 | 6 | High | Verify Ed25519 signatures with the pinned public key | Trusted signing infrastructure compromise | C2 C4 |
| R04 | Wrong signing key | PA02 PA04 | TB02 TB04 | 2 | 3 | 6 | High | Reject signatures that fail verification with the trusted pinned key | Public key configuration compromise | C4 |
| R05 | Private key compromise | PA03 | TB02 | 1 | 3 | 3 | Medium | Offline key custody, restricted access and incident response | Forged references may appear authentic | Key custodian C2 |
| R06 | Missing or incomplete evidence | PA01 PA06 | TB01 TB03 TB04 | 2 | 3 | 6 | High | Preserve originals, identify missing data and assess temporal coverage | Remaining evidence may be insufficient | C1 C3 C5 C7 |
| R07 | Incorrect or manipulated timestamps | PA06 | TB01 TB04 | 2 | 3 | 6 | High | Verify collection-time provenance separately from log alignment | Unverified clock accuracy or collection time | C1 C5 |
| R08 | GPS and measurement errors | PA01 PA06 | TB01 TB04 | 2 | 3 | 6 | High | Evaluate GPS and EKF quality and relevant discrepancies | Undetected measurement errors | C5 C6 |
| R09 | Coordinated evidence manipulation | PA01 PA06 | TB01 TB04 | 2 | 3 | 6 | High | Document shared-controller dependence and evaluate available quality indicators | Consistent but incorrect measurements may remain undetected | C5 C6 C7 |
| R10 | Mission policy tampering | PA05 | TB02 TB04 TB05 | 2 | 3 | 6 | High | Signed mission rules and trusted policy_hash verification | Incorrect rules approved by a trusted authority | C2 C4 C7 |
| R11 | Evidence substitution | PA01 PA02 PA06 | TB03 TB04 | 2 | 3 | 6 | High | Verify mission_id, run_id and policy_hash against trusted expected context | Incorrect binding before signing | C2 C4 |
| R12 | Verification environment compromise | PA07 PA09 | TB04 TB05 TB06 | 1 | 3 | 3 | Medium | Version pinning, controlled configuration and restricted access | Compromised verifier may produce misleading results | C4-C8 |
| R13 | Ground truth contamination | PA08 PA09 | TB07 | 2 | 3 | 6 | High | Isolate SIM truth from operational inputs and preserve evaluation references | Evaluation bias or unauthorized access | C10 |
| R14 | Unauthorized data disclosure | PA01 PA03 PA06 PA07 | TB02 TB03 TB06 | 2 | 2 | 4 | Medium | Restricted access, data minimization and sanitized sharing copies | Accidental disclosure through screenshots or metadata | Key custodian C3 C8 |
| R15 | Simulator or baseline failure | PA01 PA09 | TB01 TB07 | 2 | 2 | 4 | Medium | Pin versions, preserve environments and document unsuccessful runs | Compatibility and reproducibility problems | C1 C9 C10 |
| R16 | Limited development time | PA09 | Project-wide | 3 | 2 | 6 | High | Prioritize required components, integration and controlled pilot tests | Optional features may be deferred | Project team |
| R17 | Decision or report manipulation | PA07 PA09 | TB05 TB06 | 2 | 3 | 6 | High | Restrict write access and preserve decision reasons, version references and reproducible outputs | Compromised reporting or verification environment | C7 C8 |
| R18 | Custody record alteration or deletion | PA01 PA02 PA06 PA07 | TB03 TB04 TB06 | 2 | 3 | 6 | High | Restrict append permissions, retain correction links and protect custody history integrity checkpoints | Authorized actor abuse or missing audit events | C3 C4 C8 Key custodian |

## Previous Risk Register Coverage

The previous project risks are retained:

- Inaccurate GPS data: R08.
- Modified flight logs: R02.
- Modification before the first hash: R01.
- Simulator problems: R15.
- Incorrect timestamps: R07.
- Limited time: R16.

## Existing Experimental Evidence

- A3 TC5: the modified onboard altitude
  resulted in false compliance in the
  single-log rule checker.

- A3 SF01-T02: modification after hashing
  was detected using the original reference.

- A3 SF01-T04: reference replacement
  was rejected by signature verification.

- A3 SF01-T05: verification using the
  wrong public key failed.

- A3 TC1: the published telemetry file
  contained additional timeout records.
  The original hashed prefix matched,
  but the complete file hash differed.

The exact cause of continued TC1 logging
and historical manifest timing remains
unconfirmed.

## Risk Treatment Principles

- Do not use failed evidence as support for
  the affected rule.

- Unknown evidence trust must not be treated
  as a satisfied requirement.

- Return Inconclusive when the remaining
  eligible evidence cannot support a
  conclusive rule decision.

- Missing or rejected evidence does not
  automatically invalidate other eligible
  evidence.

- Treat shared-controller agreement as
  recording consistency, not independent
  physical truth.

- Preserve original records and historical
  reference hashes.

## Proposed Risk Ownership

The following are proposed accountable roles, not approved personal
assignments. Component owners coordinate treatment and evidence;
the project lead tracks unresolved risk and approval.

| Risks | Proposed lead role | Supporting roles |
|---|---|---|
| Risks: R01 R02 R03 R04 R05 R10 R11 | Evidence integrity lead / key custodian for key-specific actions | Collection, trust and decision owners |
| Risks: R06 R07 R08 R09 | Collection and trust-verification leads | Integrity and rule-decision owners |
| Risks: R12 | Architecture and integration lead | Verification and reporting owners |
| Risks: R13 | Evaluation lead | Data and architecture owners |
| Risks: R14 | Evidence custodian | Reporting and project leads |
| Risks: R15 | Simulation and baseline leads | Evaluation lead |
| Risks: R16 | Project lead | All component owners |
| Risks: R17 | Decision and reporting leads | Integrity and integration owners |
| Risks: R18 | Evidence custodian | Integrity and reporting owners |

Review treatments before integration and benchmark execution. Record
owner acceptance, control status, validation evidence and residual risk
in the team-approved register. No risk is treated as closed by this draft.

## Review and Maintenance

All proposed mitigations require design
review and appropriate validation.

Risk owners and ratings require team approval.

Review the register before A5 integration
and before subsequent benchmark testing.

Update the register if the architecture,
threat assumptions or evidence handling
procedures change.

## Scope and Limitations

This register describes proposed controls
and remaining risks. It does not establish
that all controls have been implemented
or validated.

Real-world radio attacks and physical GNSS
spoofing tests are not included in the
current SITL evaluation scope.

## References

DroneGuard revised A1 proposal, Section 9.

DroneGuard A3 submission:
https://github.com/Feras1z63/DroneGuard/tree/a3-submission

Architecture v3:
https://github.com/Feras1z63/DroneGuard/tree/668433b/results/A4-FZ/architecture

A3 SF01:
https://github.com/Feras1z63/DroneGuard/tree/a60ba51/results/A3-FZ-SF01

TC1 evidence reconciliation:
https://github.com/Feras1z63/DroneGuard/tree/6cf59a0/results/A3-FZ-Final-Audit

## Current target alignment — proposed Rev 2.2

Retain R01–R18, original qualitative ratings and proposed owners. Extend treatment review (not risk closure): R02/R11 use C2 closure and C3 authorized path/context checks plus C4 actual verification; R03/R04 rely on independently trusted keys; R10 includes detached policy signature and planned_run_ids; R12/R14 include C3 path/reference rejection; R17 includes C8 no-recalculation and separate baseline execution status; R13 requires evaluator-only truth. R18 remains planned custody/audit protection. See the updated security plan and alignment review for proposed tests and residual risks.

- Architecture v4: https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture
- Interfaces v0.3: https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3
