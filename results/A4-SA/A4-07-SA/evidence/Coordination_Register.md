# DroneGuard — A4-07-SA | Coordination and review register
Date: 3 December 2026 (Riyadh). Historical coordination snapshot prepared before owner-reported group approval. Specific CO-01–CO-07 decisions remain unverified; see Submission_Status.md.

## Local candidate
A4-07-SA_Rev2.2_Team_Review_DRAFT.zip: 14 entries; CRC check passed; 13/13 manifest entries matched. SHA-256: ab4d97bbe42151ec0c3f96c7efcf388803e9b10a0060b8dfb223d307ad4b5b00. These are document integrity checks, not operational security tests. Historical E015 and private evidence remain separate.

## Review decisions requested
| ID | Coordinator(s) | Proposed position / question | Evidence or decision required | Status |
|---|---|---|---|---|
| CO-01 | FZ / SA | Confirm v4 (d320a1f) and v0.3 (11a84a7) as the working targets; confirm C2 close-before-hash, C3 authorized paths/context and C4 actual crypto checks. Agree canonical JSON serialization, public-key fingerprint representation and independent key provisioning. | Approved version and serialization/key contract | Pending |
| CO-02 | FZ / SM / SA | E17 S2: role/action matrix, deny unauthorized read/write/export, preserve evidence/custody history and relevant access/denial events; test redacted output and UI consistency. A5 local permissions/design only. | Agreed access/audit matrix, E17 test IDs and ownership | Pending |
| CO-03 | MQ / MJ / SA | 6 parent + 4 derived A5 pilot; 18 parent + 15 derived S2 core; group derivatives by parent. Confirm U/N primary and U/(C+V) secondary as proposed in FZ plan, eight existing metrics, zero denominator handling, execution failure treatment, repetitions and stopping. | Frozen metric definitions and case ledger; no double counting | Pending |
| CO-04 | AH / SA / MQ | C4 Satisfied/Failed/Unknown; invalid evidence excluded, missing reference not satisfied; other eligible evidence may support rule decision; unresolved material conflict or insufficient relevant evidence means Inconclusive. Confirm policy/run binding and per-rule reasons. | Approved policy and decision table at 4 Dec trust-state gate | Pending |
| CO-05 | AH / MQ / FZ | AH traceability draft describes integrity-only and cross-log-only as checks only; FZ plan requires shared rule evaluator and limits for four variants. Clarify enabled checks and verified policy prerequisite before held-out tests. | Agreed ablation switch matrix | Pending |
| CO-06 | MJ / FZ / SA | Preserve BIN/TLOG/JSONL, close/flush before hash, unique mission/run context, parent IDs and separate truth for scoring. E05 valid signature may protect previously changed data; shared controller agreement is not independent truth. | Confirm data provenance and handoff checklist | Pending |
| CO-07 | Team / key custodian | Approve custodian, key lifecycle, retention/deletion period and authorization, original preservation, custody permissions and corrections. | Named accountable role and approved policy; no keys published | Pending |

## Read-only sources reviewed
- Tracker individual A4 tabs: [internal link withheld] ; SA four tasks Not Started and Pending at check. FZ target architecture/interface Done, review Pending. AH, MJ, MQ relevant tasks In Progress; SM E17 coordination pending.
- AH per-rule draft: [internal link withheld] ; AH traceability draft: [internal link withheld] . Both read directly; aggregation/thresholds and trusted-reference procedures remain open.
- FZ current plans: https://github.com/Feras1z63/DroneGuard/tree/7c68b25/results/A4-FZ/delivery_plan ; architecture https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture ; interfaces https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3 . Counts/denominator proposals are from these plans, not an independent review of MQ's full Rev3 DOCX.
- SM A4-17 tracker points to https://github.com/Feras1z63/DroneGuard/pull/13 ; PR content not independently inspected in this pass.
- Personal Drive tasks folder inspected: [internal link withheld] ; only A2-SA listed at this check.

## Sharing gate
Publication was subsequently authorized by the owner. The group approval was reported by the owner; exact decision-by-decision acceptance and reviewer sign-off are not independently verified. Record actual reviewer replies and decisions; no completion claim before evidence and approval. A4 planning only, no runtime tests executed. Full visual diagram review and MQ primary file review remain pending. Proposed role assignments, thresholds, and retention/key policies not final.

## Subsequent review update
MQ Rev4 and updated AH decision design were directly inspected on 3 December; see Pre_Publication_Alignment_MQ_Rev4.md. CO-03 through CO-05 are aligned in principle, not recorded as approved. The prior MQ review blocker is resolved; the other pending decisions remain.
