# A4-07-SA - Key Custody Plan

Date: 2026-12-03
Version: Rev2
Architecture: v4 target (d320a1f); v3 retained as historical source
Historical architecture reference: 668433b
Historical interface v0.1 reference: 54cb4e2
Status: Draft for team review

## 1. Objective

Protect the signing and verification keys
used by DroneGuard to establish trusted
evidence references and mission rules.

## 2. Key Management Design

DroneGuard proposes Ed25519 digital
signatures and SHA-256 file hashes.

Approved mission rules are signed before flight.
C2 creates signed evidence references only
after all relevant recording processes close.

C4 verifies signatures using a trusted
public key configured before collection.

The private signing key must remain
separate from flight evidence and the
verification environment.

## 3. Key Custody Controls

| ID | Control | Proposed requirement |
|---|---|---|
| KC01 | Key generation | Generate keys using an approved cryptographic library and secure randomness |
| KC02 | Custodian | Assign a designated evidence custodian approved by the team |
| KC03 | Private key storage | Keep the private key offline in encrypted restricted storage |
| KC04 | Public key pinning | Establish the trusted public key before evidence collection using an authenticated channel |
| KC05 | Access control | Restrict signing operations to authorized personnel |
| KC06 | Key separation | Separate experimental test keys from operational keys |
| KC07 | Backup and recovery | Maintain an encrypted offline backup with controlled recovery |
| KC08 | Key rotation | Record approved key replacements, key identifiers and validity periods |
| KC09 | Compromise response | Suspend signing, isolate the affected key and review affected evidence |
| KC10 | Repository protection | Never commit private keys, passwords or recovery secrets to GitHub or Drive |
| KC11 | Signing accountability | Record the signing event, custodian, key identifier and evidence reference |
| KC12 | Historical verification | Preserve trusted historical public keys and relevant key status records |

## 4. Evidence and Policy Binding

Signed evidence references must protect
the relevant mission context:

- mission_id
- run_id
- policy_hash

The verifier checks these values against
the trusted expected mission context.

The signed mission rules and evidence
manifest must follow the approved
interface specification.

The exact canonical representation, signature format and binding
procedure remain subject to the team interface review. The policy hash
must be calculated over the same agreed representation in C2 and C4.

## 5. Signing Procedure

Before flight:

1. Approve the mission rules and sign their agreed representation.
2. Verify the policy signature and record the approved policy_hash.
3. Establish the trusted expected mission_id, run_id, policy_hash
   and pinned public key independently of the evidence bundle.

After recording closure:

1. Confirm all relevant recording processes have closed.
2. Preserve the original evidence files.
3. Calculate SHA-256 file hashes.
4. Associate the evidence with its
   mission and run identifiers.
5. Include the approved policy_hash and required source identifiers.
6. Construct the evidence manifest with the context and file references
   already included in the signed content.
7. Sign the manifest with the authorized
   private signing key.
8. Store the manifest, signature and
   original evidence with restricted access.
9. Record the signing event.

A recorded signing time does not by
itself prove the actual collection time.

## 6. Verification Procedure

Proposed procedure:

1. Load the trusted pinned public key.
2. Verify the mission rules signature and recompute the policy hash
   using the agreed representation; compare with the trusted expected value.
3. Verify the evidence manifest signature and its binding to the
   expected mission_id, run_id and policy_hash.
4. Recalculate the evidence file hashes.
5. Compare the calculated hashes with
   the verified signed references.
6. Record the integrity trust state
   and supporting reason codes.

Do not trust a public key simply because
it is supplied with the evidence.

Do not silently replace trusted keys
or historical reference hashes.

Final integrity state mappings and
reason codes belong to A4-05-SA and
the agreed interface specification.

## 7. Key Compromise Response

If signing key compromise is suspected:

- Suspend use of the affected key.
- Record and report the incident.
- Preserve existing signed records.
- Review the potentially affected period.
- Replace the key through an authorized
  and authenticated process.
- Reassess the affected evidence trust.

Do not silently re-sign historical evidence
to conceal or resolve integrity failures.

Key replacement does not retrospectively
prove the authenticity of old evidence.

## 8. Existing Feasibility Evidence

A3 SF01 demonstrated cryptographic
feasibility using test keys.

The reported tests included modified
evidence, modified manifests, reference
replacement and incorrect public keys.

These tests do not establish operational
key custody or complete system security.

## 9. Risk Traceability

Protected assets:

- PA02: Signed evidence manifest.
- PA03: Private signing key.
- PA04: Pinned public key.
- PA05: Signed mission rules.
- PA06: Mission and collection context.

Trust boundaries:

- TB02: Signing and key custody.
- TB03: Evidence storage.
- TB04: Evidence verification.

Related risks:

- R01: Pre-signing tampering.
- R02: Post-signing tampering.
- R03: Reference replacement.
- R04: Wrong signing key.
- R05: Private key compromise.
- R10: Mission policy tampering.
- R11: Evidence substitution.
- R12: Verification environment compromise.
- R14: Unauthorized disclosure.

## 10. Limitations and Approval

Digital signatures and matching hashes
do not prove measurement accuracy,
verified collection time or completeness.

Security depends on trusted key custody,
trusted public key configuration and
an uncompromised verification environment.

The designated custodian, backup location,
key rotation schedule and recovery process
require team approval before implementation.

This document is a proposed design.
No operational keys were generated
or distributed as part of this task.

## References

Architecture v3:
https://github.com/Feras1z63/DroneGuard/tree/668433b/results/A4-FZ/architecture

Interfaces v0.1:
https://github.com/Feras1z63/DroneGuard/tree/54cb4e2/results/A4-FZ/interfaces/v0.1

A3 SF01:
https://github.com/Feras1z63/DroneGuard/tree/a60ba51/results/A3-FZ-SF01

## Current target alignment — proposed Rev 2.2

v0.3 mission_rules.json uses detached Ed25519 signature mission_rules.json.sig and policy_hash = SHA-256 of canonical policy JSON. The policy includes mission_id and planned_run_ids; the expected run must be authorized by that list. manifest.json embeds signature.algorithm=Ed25519, key_id (SHA-256 public-key fingerprint), signed_at_utc, value_b64 and signed_content=canonical_json_without_signature. Verify actual signatures and bytes using independently trusted keys. The exact canonical serialization and public-key fingerprint byte representation require an agreed implementation convention; schema labels do not define these algorithms completely. Record key identity and trusted expected context independently of the bundle. A5 requires basic binding; advanced lifecycle remains S2. No operational keys are generated.

- Architecture v4: https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture
- Interfaces v0.3: https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3
