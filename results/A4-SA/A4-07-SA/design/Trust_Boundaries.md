# A4-07-SA - Trust Boundaries

Date: 2026-12-03
Version: Rev1
Architecture: v4 target (d320a1f); v3 retained as historical source
Historical v3 reference commit: 668433b
Status: Draft for team review

## Objective

Identify security-sensitive transitions
between DroneGuard components and define
the controls required at each transition.

The boundary identifiers below are proposed
security checkpoints mapped to Architecture v3.
They do not replace the official architecture.

## Trust Boundary Register

| ID | Boundary | Threat | Proposed security control |
|---|---|---|---|
| TB01 | Flight and collection to C2 | Pre-signing manipulation, missing records, invalid measurements | Treat measurements as potentially untrusted; preserve source and collection metadata |
| TB02 | Signing key custodian to C2 and C4 | Key compromise, untrusted key, reference replacement | Offline private key custody and out-of-band public key pinning |
| TB03 | C2 to C3 evidence store | Evidence modification, deletion or substitution | Signed manifest, file hashes, read-only originals and custody records |
| TB04 | C3 to C4-C6 verification | Invalid references, replay, incomplete or conflicting evidence | Verify signatures, hashes, mission binding and relevant trust states |
| TB05 | C4-C6 and verified rules to C7 | Unsupported conclusive decisions | Per-rule evidence eligibility and Inconclusive when requirements are not satisfied |
| TB06 | C7 and evidence store to C8 | Misleading or modified decision reports | Preserve decisions, reason codes and evidence references; restrict modifications |
| TB07 | Baselines, SIM ground truth and C10 | Evaluation contamination and biased results | Isolate ground truth from operational decisions and preserve baseline output semantics |

## Mission Context Binding

Evidence must be verified against the expected
trusted mission context using:

- mission_id
- run_id
- policy_hash

A valid signature is not sufficient if the
evidence belongs to another mission or run.

The expected context must not be accepted
solely from the evidence being verified.

## Signing Key Boundary

The trusted private key remains offline
under the responsibility of the key custodian.

C4 uses a trusted pinned public key.

The private key must not be stored in the
evidence repository or verification outputs.

## Trust-State Boundary

C4 verifies integrity and signed references.
C5 evaluates collection time, temporal coverage
and measurement quality.
C6 evaluates cross-source consistency.

Each relevant trust state is recorded as:

- Satisfied
- Failed
- Unknown

C7 evaluates evidence eligibility separately
for each mission rule.

Unresolved relevant conflicts or insufficient
eligible evidence prevent a conclusive decision.

## Evaluation Boundary

SIM ground truth is used exclusively in C10
for evaluation.

Baseline warnings and observations must retain
their original meanings.

N/A means a capability is not supported.
It must not be mapped to Inconclusive.

## Limitations

Signing does not establish measurement accuracy
or verified collection time.

Cross-source agreement does not establish
independent physical truth.

The security design assumes that the trusted
signing key, pinned public key configuration
and verification environment are not compromised.

These boundaries describe the proposed design,
not validated security controls.

## Reference

https://github.com/Feras1z63/DroneGuard/tree/668433b/results/A4-FZ/architecture

## Current target alignment — proposed Rev 2.2

- TB01: BIN, Mission Planner TLOG and recorder JSONL all enter C2 for closure and preservation.
- TB02: trusted public keys are provisioned independently to C4; key IDs in evidence are claims, not trust anchors.
- TB03/TB04: C3 validates structure, semantics, allowed paths and cross-document context before C4–C6 assess evidence. C4 verifies bytes/signatures independently; C3 schema PASS is not integrity Satisfied.
- TB05: C7 eligibility precedes the shared rule evaluator and aggregation; use scoped trust records. TB06: C8 consumes decisions, trust and native baseline results without recalculation. TB07: C9 normalizes baseline outputs and C10 alone receives SIM truth. C9 execution failure is distinct from unsupported capability or insufficient data.
- The seven IDs remain SA-proposed checkpoints; v4 has no requirement to reproduce these exact labels. Confirm boundary ownership with FZ.

- Architecture v4: https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture
- Interfaces v0.3: https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3
