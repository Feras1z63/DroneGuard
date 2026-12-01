# A3-FZ-SF01 — Cryptographic Evidence Integrity

## Objective
Evaluate the feasibility of protecting flight evidence
using SHA-256 and Ed25519 digital signatures.

Performed by: Feras Alzahrani
Date: 1 December 2026
Environment: Approved benchmark desktop, Ubuntu WSL2.

## Research Gap
This experiment addresses Gap 3 in the A2 report:
File integrity is not connected to the decision.

## Threat Model
An adversary can modify stored flight evidence and its
unsigned hash reference but does not possess the trusted
private signing key or control the trusted public key.

## Dataset
Official TC2-001 onboard flight log: 00000002.BIN.
All modifications were performed on separate local copies.
The original flight evidence remained unchanged.

## Tools
- OpenSSL 3.0.13
- Ed25519 digital signatures
- SHA-256
- Bash and GNU coreutils

## Results

| Test | Hash check | Signature check | Inferred decision |
|---|---|---|---|
| T01 Original evidence | PASS | PASS | Accept |
| T02 Modified evidence | FAIL | PASS | Reject |
| T03 Modified manifest | PASS | FAIL | Reject |
| T04 Hash replacement | PASS | FAIL | Reject |
| T05 Wrong public key | PASS | FAIL | Reject |

All five tests produced the expected results.

T04 demonstrated that an unsigned hash-only check
accepted modified evidence with a replacement hash,
whereas signature verification failed.

## Reproduction

From the repository root:

    bash results/A3-FZ-SF01/reproduce_sf01.sh flights/TC2-001/logs/00000002.BIN

Expected result: Total passed: 5/5
Expected exit code: 0

The reproduction script generates temporary test keys
and removes its temporary workspace after execution.

## Evidence
- results/security_results.csv
- results/environment.txt
- results/SF01-T01.txt through SF01-T05.txt
- results/final_verification.txt
- results/reproduction_test.txt
- manifest.sha256
- manifest.sig
- public.pem

## Limitations
- Signatures cannot establish that evidence was correct
  before signing.
- Trusted public keys and private signing keys require
  secure management.
- Test keys are not production or team signing keys.
- The experiment uses one simulated flight log.
- Independent reproduction on another computer is pending.
- Accept and Reject are inferred evidence decisions,
  not implemented mission compliance decisions.
- This is a supplementary feasibility experiment,
  not the complete DroneGuard Security Engine.

## Conclusion
The experiment demonstrated the feasibility of signed
evidence manifests and detecting post-signing changes
under the defined threat model.

The results support the proposed evidence integrity
component for A4 design and A5 implementation.

Private signing keys must never be published.
