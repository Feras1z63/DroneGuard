# A4-07-SA — Architecture/interface alignment review (Rev 2.2 proposed)

Date: 3 December 2026. Status: local review candidate only; no team acceptance.

## Sources inspected, read only
- Internal tracker (reference withheld in public copy), A4 - Alzahrani, A4 - Alsulami, A4 Start Here, A4 - Almutairi and A4 - Alqahtani.
- [Architecture v4](https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture): README, detailed DOT, component gap/acceptance matrix.
- [Interfaces v0.3](https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3): README, evidence_manifest, mission_rules, evidence_bundle, trust_state schema JSON.
- [Updated delivery plan](https://github.com/Feras1z63/DroneGuard/tree/7c68b25/results/A4-FZ/delivery_plan): A5 and S2 plan documents.
- User-provided E015 source ZIP, verified against supplied SHA-256: 6add46e3b297fcc86828af86ff571cdc40a8a02853f3d07242b3fc8eb41b8e56.

## Findings and proposed treatment
| Topic | Finding | Treatment in this candidate |
|---|---|---|
| Target | A4 Start Here still mentions v3; FZ task and pinned current design identify v4 | Current target v4, older references retained as historical; FZ confirm gate |
| C2 | all three evidence paths, close before hash, actual Ed25519 | explicit design notes; C2-T01–T03 planned |
| C3 | schema/semantic, authorized paths, context and references | TB03/TB04 and R11/R12/R14 treatment, C3-T02–T04 planned |
| C4 | independent trust anchor, actual hashes/signatures, policy binding | v0.3 field mapping, distinguish Failed/Unknown and no automatic Violation |
| Policy | detached signature, planned_run_ids, canonical policy_hash distinct from raw file hash | basic A5 binding; E13/E14 updated |
| C5/C6/C7 | scoped five states and eligibility before decision | keep integrity separate; exact thresholds and reason codes pending |
| C8/C9/C10 | no recalculation; G17/G18; truth only evaluator | E17/E18 coordination; distinguish failed execution; no new metrics |
| Counts | A5 6+4; S2 18+15; derived cases not independent | updated plan and matrix; fixtures separate from benchmark |
| MQ | U/N primary and U/(C+V) secondary in updated FZ plan | document proposed denominator policy; MQ final sign-off pending |
| Privacy | raw screenshot/terminal evidence includes local account/path or unrelated desktop metadata | omit raw captures/transcript and historical manifests from sharing candidate; retain originals privately |

## Pending coordination (not performed)
FZ: confirm current target at trust-state gate, canonical JSON/fingerprint representation, path checks, API authorization and audit. AH: approved policy/run binding and evidence eligibility/outcome mapping. SM: C8 E17/E18 audit display and privacy. MQ/MJ: freeze counting, labels, metrics, repetitions and exclusions. Team: key custodian, retention/deletion duration/authorization, access roles, custody integrity and all proposed risk treatment. Full graphical PDF visual review, other interface schemas, MQ primary Rev3 file and runtime validations not performed in this review. Tracker FZ records 69/69 structural/semantic tests, not cryptographic efficacy; not independently rerun.

All 18 risk entries and 23 template headers retained. No runtime security test executed and no actual custody events. No publication, edits to shared sources or team approval. This candidate is not the historical E015 package; original ZIP and its hashes are unchanged.
