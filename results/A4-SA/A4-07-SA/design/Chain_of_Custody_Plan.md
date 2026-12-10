# A4-07-SA - Chain of Custody Plan

Date: 2026-12-03
Version: Rev2
Architecture: v4 target (d320a1f); v3 retained as historical source
Historical architecture reference: 668433b
Historical interface v0.1 reference: 54cb4e2
Status: Draft for team review

## 1. Objective

Maintain a traceable history of evidence
collection, preservation, transfer,
verification, analysis and disposal.

The custody record supports accountability
and reproducibility but does not independently
prove measurement accuracy or authenticity.

## 2. Chain of Custody Controls

| ID | Control | Proposed requirement |
|---|---|---|
| CC01 | Evidence identification | Assign unique evidence and source identifiers |
| CC02 | Collection provenance | Record source, collector and collection context |
| CC03 | Recording closure | Confirm relevant recording processes have stopped |
| CC04 | Initial sealing | Record file size, SHA-256 and signed manifest reference |
| CC05 | Mission binding | Record mission_id, run_id and policy_hash |
| CC06 | Custody accountability | Identify the responsible custodian and authorized actors |
| CC07 | Evidence transfer | Record sender, recipient, purpose and transfer time |
| CC08 | Transfer verification | Verify file hashes against trusted references after transfer |
| CC09 | Original protection | Restrict modifications to original evidence |
| CC10 | Derived evidence | Record parent evidence, modification purpose and derived hash |
| CC11 | Analysis traceability | Record tool versions, inputs and output references |
| CC12 | Incident recording | Preserve mismatches and document investigation findings |
| CC13 | Custody history | Retain prior events and use traceable corrections |
| CC14 | Archival and disposal | Record approved archival, retention and disposal events |

## 3. Required Custody Metadata

Each custody event should record:

- event_id
- evidence_id
- mission_id
- run_id
- source_id
- policy_hash
- event_type
- event_time_utc
- actor_id
- from_custodian
- to_custodian
- file_sha256
- manifest_ref
- parent_evidence_id
- location_ref
- purpose
- verification_result
- reason
- approval_ref
- file_size_bytes
- corrects_event_id
- tool_version_ref
- output_ref

Record file_size_bytes as a non-negative byte count for file events.
Use corrects_event_id for corrections and retain the earlier event.
For analysis events, use tool_version_ref for the version or commit
and configuration reference, and output_ref for the resulting artifact
identifier or manifest reference. Retain output hashes where applicable.
Use parent_evidence_id to identify the source of a derived artifact.

Fields that do not apply must be identified using the agreed recording
conventions; distinguish not applicable from unknown or missing values.

Recorded event time is not independent proof
of the original evidence collection time.

## 4. Proposed Evidence Workflow

1. Collect the flight evidence.
2. Confirm disarm and recording closure.
3. Identify original files and sources.
4. Calculate SHA-256 hashes and record sizes.
5. Create and sign the evidence manifest.
6. Register initial custody.
7. Store original evidence with restricted
   write access.
8. Record every authorized evidence transfer.
9. Verify hashes at the receiving location.
10. Analyze verified copies or read-only inputs.
11. Record tool versions and output references.
12. Archive or dispose of evidence only
    according to the approved handling policy.

## 5. Original and Derived Evidence

Original flight records must not be overwritten.

A derived test artifact must receive a separate
evidence identifier and retain a reference to
its original parent evidence.

The custody history must distinguish between:

- Original evidence.
- Verified working copies.
- Synthetic test artifacts.
- Analysis outputs.
- Evaluation ground truth.

SIM ground truth remains restricted to C10
evaluation and is not an operational input.

## 6. Integrity Failure Handling

When an unexpected hash mismatch occurs:

1. Preserve the affected file.
2. Preserve the historical reference.
3. Record the mismatch and affected evidence.
4. Prevent unsupported reliance on that evidence.
5. Investigate and document the discrepancy.
6. Notify the responsible custodian.
7. Record any authorized reconciliation.

Do not silently replace historical references.

A reconciliation record does not convert a
historical full-file mismatch into a match.

C4 determines integrity trust according to
the approved specification.

C7 returns Inconclusive for an affected rule
when remaining eligible evidence cannot
support a conclusive decision.

## 7. Existing A3 Evidence

TC1 demonstrated the need to retain both
historical and current hash references.

The published telemetry contained 65 additional
receive_timeout records, comprising 8710 bytes.

The original hashed prefix matched the
historical SHA-256 reference, but the complete
published file did not.

Independent verification reproduced this
finding. The exact cause of continued logging
and historical manifest timing remains
unconfirmed.

TC5 demonstrated the need to distinguish
original and derived evidence.

The synthetic artifact modified 1083 of
2663 POS.RelHomeAlt records.

The original source was preserved and
the derived artifact had its own SHA-256
reference and documented modification purpose.

These experiments inform the proposed custody
design but do not establish that a complete
custody management system is implemented.

## 8. Custody Record Protection

Custody records should have restricted
write access and traceable event history.

Corrections must reference earlier events
without silently deleting or rewriting them.

Custody records and their integrity references
must be retained under the approved data
handling policy.

An ordinary CSV file is not inherently
append-only or tamper-proof.

The enforcement and integrity protection
mechanism for custody records requires implementation and validation.
Proposed protection includes restricted append permissions, versioned
records and separately protected integrity checkpoints. A correction is
a new event linked to the earlier event; it is not an overwrite.

## 9. Risk Traceability

Protected assets:

PA01 PA02 PA05 PA06 PA07 PA08 PA09

Trust boundaries:

TB01 TB02 TB03 TB04 TB06 TB07

Related risks:

R01 R02 R03 R05 R06 R07
R10 R11 R12 R13 R14 R17 R18

## 10. Template and Approval

Chain_of_Custody_Template.csv defines a
proposed custody record structure with 23 fields.

The template contains field names only.
It does not contain fabricated custody events
or claim completed evidence transfers.

The designated custodian, access roles,
record protection mechanism and retention
policy require team approval.

## 11. Scope and Limitations

This is a proposed A4 design document.

The custody plan and template do not prove
that all proposed controls are implemented.

Valid signatures, matching hashes and
custody records do not establish independent
physical truth or verified collection time.

## References

Architecture v3:
https://github.com/Feras1z63/DroneGuard/tree/668433b/results/A4-FZ/architecture

Interfaces v0.1:
https://github.com/Feras1z63/DroneGuard/tree/54cb4e2/results/A4-FZ/interfaces/v0.1

TC1 reconciliation:
https://github.com/Feras1z63/DroneGuard/tree/6cf59a0/results/A3-FZ-Final-Audit

TC5 evidence:
https://github.com/Feras1z63/DroneGuard/tree/main/baselines/gryphon/TC5-GRYPHON

## Current target alignment — proposed Rev 2.2

The 23-field CSV remains a separate proposed custody record, not a replacement for the v0.3 JSON contracts. Map file_size_bytes to manifest files.size_bytes; file_sha256 to actual evidence hashes; manifest_ref to the relevant protected reference. Keep mission_id/run_id/policy_hash consistent with independently verified context; use source_id and parent_evidence_id for source and derived lineage. C3 handles authorized paths and references; C4 verifies bytes/signatures. Custody event timestamps do not prove measurement time. E17 S2 audit/correction validation and record protection remain pending; no custody event is fabricated.

- Architecture v4: https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture
- Interfaces v0.3: https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3
