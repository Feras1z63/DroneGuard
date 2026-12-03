# A4-07-SA - Data Handling Plan

Date: 2026-12-03
Version: Rev2
Architecture: v4 target (d320a1f); v3 retained as historical source
Historical architecture reference: 668433b
Historical interface v0.1 reference: 54cb4e2
Status: Draft for team review

## 1. Objective

Define how DroneGuard collects, preserves,
stores, processes, shares, retains and
disposes of evidence and related data.

The plan protects original evidence,
trusted references, sensitive information
and the reproducibility of evaluation.

## 2. Data Classification

| Data type | Proposed classification | Handling requirement |
|---|---|---|
| Original BIN, TLOG and JSONL | Restricted | Preserve original files and limit access |
| Private signing key | Highly restricted | Encrypted offline storage |
| Trusted public key | Integrity critical | Protect against unauthorized replacement |
| Signed evidence manifest | Integrity critical | Preserve signatures and reference hashes |
| Mission rules | Integrity critical | Protect approved rules and mission binding |
| Collection metadata | Restricted | Preserve provenance and time information |
| Synthetic flight logs | Controlled test data | Label and separate from original evidence |
| SIM ground truth | Evaluation only | Isolate from operational decision inputs |
| Trust states and decisions | Controlled | Preserve evidence references and reasons |
| Baseline outputs | Controlled | Preserve original output semantics |
| Reports and screenshots | Controlled sharing | Review and sanitize before sharing |

## 3. Data Handling Controls

| ID | Control | Proposed requirement |
|---|---|---|
| DH01 | Collection | Collect only data required for approved project objectives |
| DH02 | Recording closure | Confirm disarm and closure of all recording processes before final sealing |
| DH03 | Original preservation | Preserve original evidence without modification or silent replacement |
| DH04 | Integrity protection | Calculate SHA-256 hashes and protect trusted references with signatures |
| DH05 | Evidence identification | Associate evidence with mission_id, run_id, source_id and policy_hash |
| DH06 | Secure storage | Store evidence in controlled storage with restricted write access |
| DH07 | Working copies | Perform analysis on verified copies or through read-only access |
| DH08 | Synthetic data | Label modified test files and preserve their original source references |
| DH09 | Ground truth isolation | Restrict SIM ground truth to evaluation in C10 |
| DH10 | Access management | Apply least privilege and record authorized access and transfers |
| DH11 | Data sharing | Share only approved evidence and sanitized reporting copies |
| DH12 | Backup and recovery | Maintain protected backups and verify integrity after restoration |
| DH13 | Retention | Retain required evidence through assessment and reproducibility review |
| DH14 | Disposal | Require authorization and record approved evidence disposal |
| DH15 | Incident handling | Preserve affected evidence and document integrity or access incidents |
| DH16 | Auditability | Maintain evidence provenance, version references and custody records |

## 4. Collection and Preservation

Before flight, approve and sign the mission rules, verify the
policy signature, and establish the trusted expected mission_id,
run_id and policy_hash outside the evidence bundle.

The initial project scope uses SITL-generated
flight data.

Collection sources include:

- Onboard DataFlash BIN.
- Mission Planner TLOG.
- DroneGuard telemetry JSONL.
- Collection and execution metadata.

Before final sealing:

1. Confirm the flight has ended.
2. Confirm recorder closure.
3. Confirm that relevant writers have stopped.
4. Identify and preserve the original files.
5. Record file sizes and SHA-256 hashes.
6. Construct the evidence manifest with file hashes, sizes, source
   identifiers and the trusted expected mission_id, run_id and policy_hash.
7. Sign the completed manifest. Preserve it and its signature alongside
   the original evidence; verify the binding using the trusted context.

File stability checks may support closure
verification but do not replace confirmation
that the recording processes have stopped.

A matching hash alone does not establish
measurement accuracy, collection time
or complete temporal coverage.

## 5. Storage and Access

Original evidence must be protected against
unauthorized modification and deletion.

Analysis tools should use read-only inputs
or verified working copies.

Private signing keys must not be stored
with evidence, source code or shared reports.

Access permissions should distinguish:

- Evidence custodian.
- Authorized project members.
- Verification and analysis processes.
- Evaluation personnel.
- Approved report recipients.

Actual access roles and storage locations
require team approval.

## 6. Mission Context and Time

Evidence must retain its association with:

- mission_id
- run_id
- source_id
- policy_hash

Use the approved interface conventions
for identifiers and timestamp fields.

Interface timestamps use RFC 3339 UTC.

Local operating rules retain their
approved IANA timezone, such as Asia/Riyadh.

Recorded timestamps and signing times
are not automatic proof of verified
collection time.

## 7. Original and Synthetic Data Separation

Original evidence and synthetic test files
must remain separately identified.

Synthetic artifacts must record:

- Original source identifier.
- Original SHA-256 reference.
- Description of the controlled modification.
- Derived file SHA-256.
- Test purpose.
- Relevant script or version reference.

Never overwrite original evidence
with a synthetic test artifact.

## 8. Ground Truth Isolation

SIM ground truth is reserved for C10
evaluation and must not enter the
operational evidence bundle.

The verifier and decision engine must
not consume SIM ground truth.

Shared-controller measurements must not
be presented as independent physical truth.

## 9. Data Sharing and Privacy

Use restricted project sharing locations.

Review screenshots, reports and exported
records for unnecessary personal information,
credentials and sensitive metadata.

Do not distribute private keys, tokens,
passwords or recovery information.

When sanitization is required, create
a separate sharing copy.

Do not alter the original evidence
to produce a sanitized report.

Real-flight data collection and external
publication require separate authorization
and appropriate privacy review.

## 10. Retention and Disposal

Proposed retention policy:

- Preserve original flight evidence and
  trusted references through project
  assessment and reproducibility review.

- Preserve required documentation,
  results, custody records and version
  references during the retention period.

- Retain synthetic artifacts required
  to reproduce reported experiments.

- Remove unnecessary temporary working
  copies only after confirming that
  required evidence is preserved.

- Suspend deletion when evidence is
  required for an investigation,
  assessment or unresolved review.

- Dispose of data only after authorized
  approval and documented confirmation.

- Apply suitable disposal methods for
  local storage, cloud copies and backups.

The final retention period and deletion
authority must follow approved project
and university requirements.

No fixed retention duration is claimed as approved in this draft.

Proposed authorization workflow:

1. The evidence custodian prepares a retention inventory and identifies
   any assessment, reproducibility, investigation or other retention hold.
2. The project lead reviews the request; obtain supervisor or university
   approval where required. No disposal occurs while authority is unclear.
3. The authorized custodian executes approved disposal only after
   confirming the retention obligations and hold status.
4. Record the evidence identifiers, reason, approval reference, actor,
   UTC time, method and outcome in the custody record.
5. Include local copies, cloud versions and backups in the scope; record
   any copies subject to provider retention or technical limitations.

Retain the disposal record under the approved documentation policy.
The team must confirm the responsible people, storage and duration
before implementation.

## 11. Existing A3 Evidence

TC5 demonstrated the importance of
separating original and synthetic logs.

The original TC2 evidence was preserved.

The synthetic test modified 1083 of
2663 POS.RelHomeAlt records, reducing
the recorded maximum altitude from
150.017 m to 110.000 m.

The derived file had a different
SHA-256 hash from the original.

TC1 demonstrated the importance of
recording closure and reference history.

The published telemetry contained 65
additional receive_timeout records.

The original hashed prefix matched,
while the complete published file
had a different SHA-256 hash.

The historical references must be
preserved. The exact reason for
continued logging remains unconfirmed.

## 12. Risk Traceability

Related protected assets:

PA01 PA02 PA03 PA04 PA05 PA06
PA07 PA08 PA09

Related trust boundaries:

TB01 TB02 TB03 TB04 TB06 TB07

Related risks:

R01 R02 R03 R05 R06 R07
R10 R11 R12 R13 R14 R15 R17 R18

Detailed evidence transfer records
are addressed in the Chain of Custody plan.

## 13. Scope and Approval

This document describes proposed
data-handling requirements.

It does not establish implemented
access controls, approved retention
durations or completed security testing.

Final approval of storage locations,
access roles, retention durations
and disposal procedures remains pending.

## References

Architecture v3:
https://github.com/Feras1z63/DroneGuard/tree/668433b/results/A4-FZ/architecture

Interfaces v0.1:
https://github.com/Feras1z63/DroneGuard/tree/54cb4e2/results/A4-FZ/interfaces/v0.1

TC5 evidence:
https://github.com/Feras1z63/DroneGuard/tree/main/baselines/gryphon/TC5-GRYPHON

TC1 verification:
https://github.com/Feras1z63/DroneGuard/tree/main/results/A3-SA-Followup

## Current target alignment — proposed Rev 2.2

C3 must resolve only authorized evidence/configuration paths and verify cross-document references; C4 still independently checks actual authenticated hashes and signatures. Preserve source_id, source_type, size_bytes, sha256, hashed_at_utc, closure evidence where available, controller_id and provenance. A timestamp or NTP label is not proof of collection time. v0.3 separates raw file sha256 from canonical policy_hash: do not assume equality. The bundle must not contain SIM ground truth. Retention duration, deletion authority, location and roles remain pending; nothing is disposed under this draft.

- Architecture v4: https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture
- Interfaces v0.3: https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3
