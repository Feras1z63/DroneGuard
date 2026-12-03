# A4-07-SA - Protected Assets

Date: 2026-12-03
Version: Rev1
Architecture: v4 target (d320a1f); v3 retained as historical source
Historical v3 reference commit: 668433b
Status: Draft for team review

## Objective

Protect the evidence, trusted references,
mission context, configuration and decisions
used by DroneGuard.

## Asset Register

| ID | Protected Asset | Security Requirement | Component |
|---|---|---|---|
| PA01 | Original BIN, TLOG and JSONL evidence | Integrity, availability and controlled access | C1-C4 |
| PA02 | Signed evidence manifest | Integrity, authenticity and evidence binding | C2-C4 |
| PA03 | Private signing key | Confidentiality and integrity | Key custodian, C2 |
| PA04 | Pinned public key | Integrity and trusted distribution | C4 |
| PA05 | Signed mission rules | Integrity, authenticity and policy binding | C2, C4, C7 |
| PA06 | Collection metadata and mission context | Integrity and verifiable provenance | C1, C2, C5, C6 |
| PA07 | Trust states and decision records | Integrity and traceability | C4-C8 |
| PA08 | SIM ground truth | Integrity and evaluation isolation | C10 |
| PA09 | Verification code and configuration | Integrity and reproducibility | C4-C7, C9, C10 |

## Mission and Evidence Binding

Evidence and approved mission rules must be
associated with the correct trusted context:

- mission_id
- run_id
- policy_hash

The identifiers must be protected by signatures
and checked against the expected trusted context.

A valid signature alone does not prevent
substitution of evidence from another flight.

## Security Principles

- Preserve original evidence without modification.
- Protect manifests and mission rules with signatures.
- Keep the private signing key offline.
- Pin the trusted public key out of band.
- Verify mission, run and policy binding.
- Separate integrity from measurement accuracy.
- Separate signed timestamps from verified time.
- Preserve decision traceability.
- Restrict SIM ground truth to evaluation only.
- Freeze verification configurations before held-out tests.

## Limitations

These are proposed design requirements,
not completed implementation or validation.

Matching hashes and valid signatures do not
establish measurement accuracy, verified
collection time or complete temporal coverage.

Cross-source agreement does not establish
independent physical truth.

## Current target alignment — proposed Rev 2.2

PA01 explicitly follows all three v4 evidence paths (BIN, TLOG, JSONL) into C2. PA02 and PA05 include the v0.3 manifest and detached mission-rules signature. PA04 is independently provisioned; bundle key_id metadata does not create trust. PA06 includes the C3 bundle and resolved run/policy context. PA07 includes scoped trust_state.json and decision.json with provenance. PA09 includes the frozen threshold profile and decision policy; C3 resolves authorized configuration references. No new asset IDs or risk ratings are created.

- Architecture v4: https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture
- Interfaces v0.3: https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3
