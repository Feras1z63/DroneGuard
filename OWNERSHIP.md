# Ownership and AI disclosure

State described: commit `337032a` of branch `a5-final-integration` (tree
`8a5cccf7fc01a9f2e0b6d27988742d107c1ae918`). Prepared on 9 December 2026 from the Git history with the
help of an AI assistant, reviewed and committed by FZ. Entries marked **pending** are not confirmed.

## How to read this file
- Git author and committer identities do not prove who personally wrote each line of code.
- Commit counts are not a measure of authorship or effort.
- **V5 has mixed human and AI authorship.** Feras Alzahrani (FZ) wrote parts of the implementation
  and an AI assistant (Claude, Anthropic) assisted with other parts. The exact line-by-line split was
  not recorded. This applies to commits under the author `Claude` and to V5 commits under FZ's name.
- The history is kept as it is. No author name was rewritten.

## Git authors on this branch

208 commits: 198 ordinary commits and 10 merges.

| Git author identity | Member | Commits |
|---|---|---|
| `Feras Alzahrani`, `Feras1z63` | Feras Alzahrani (FZ) | 50 |
| `sul6an22` | Sultan Almutairi (SM) | 40 |
| `m7mdsmq-creator` | Mohammed Saad Alqahtani (MQ) | 38 |
| `Aljaafari10` | Mohammed Aljaafari (MJ) | 22 |
| `SalehAlsulami`, `SALEH`, `Saleh Alsulami` | Saleh Alsulami (SA) | 21 |
| `abdulaziz00610-glitch` | Abdulaziz Alhashel (AH) | 19 |
| `Claude` | AI assistant, working for FZ | 18 |

The identity-to-member mapping follows the names. Each member confirms their own row: **pending**.
Most commits of SM, MQ, MJ, SA and AH belong to A3 and A4 (reports, baselines, flights, design) and
their files are on `main` and on the A3 and A4 branches, not in this V5 tree.

## V5 tree: who committed what

| Path | Commits (Git author) | Notes |
|---|---|---|
| `droneguard/` (base), `tests/`, `docs/`, `launch.sh`, `requirements-v5.txt`, `configurations/` | `b6abdea`, `9e49c60`, `c0cedbc`, `72cc56a`, `fd2c9f3`, `c9f4a7b` (`Claude`, 5 December) | V5 base. Mixed authorship as stated above. |
| `droneguard/ui/satellite.js`, vendored Leaflet | `87e97b6` (FZ) | Live map. Mixed authorship as stated above. |
| `droneguard/sim/clock_*.py`, `droneguard/trust/clock.py`, `tests/unit/test_sim_clock.py`, related changes in the recorder, orchestrator, engine and live monitor | `359acd8`, `ed28922` (FZ) | Simulation clock evidence and armed-interval coverage. Mixed authorship as stated above. |
| `.gitignore` | `d28cf82` and earlier (FZ) | |
| Session-end, policy and anchor-link binding; reset, scenario and re-verification fixes; Gazebo clock decision | `980895a`, `a0eea32`, `cdf9dd6`, `3da62a4` (`Claude`, 7 December) | Written by the AI assistant against defects that FZ reported or confirmed on the benchmark PC and acceptance criteria that FZ set. Applied and tested on the benchmark PC by FZ. |
| `README.md` (V5 version), Python 3.13 fix | `c3d8929`, `90a8093` (`Claude`, 7 December) | As above. |
| Signed MAVLink requirement, build provenance, B0–B3 correction, authorised Home, interface schemas and documents | `9859a4f`, `c509269`, `11babef`, `aa2c0fa`, `a320e9d`, `3b8e6ef` (`Claude`, 8 December) | Written by the AI assistant under FZ's integration directive of 8 December. Applied and tested on the benchmark PC by FZ. Review by the component owners: **pending**. |
| Recorder video source status: `droneguard/collection/recorder.py`, `droneguard/video/recorder.py`, `tests/unit/test_recorder_source_status.py` | `8c45cc1` (FZ) | **Contribution of MJ**, integrated by FZ. FZ is the Git author because he committed the patch. AI assistance: as MJ records it (**pending**). |
| `tools/rev7_scorer/` | `337032a` (FZ) | **Candidate from MQ's task A5-02-MQ**, imported by FZ. Its README states that it was produced by an AI assistant. MQ's personal changes: **pending**. |
| `scripts/align_timestamps.py`, `scripts/record_telemetry.py` | FZ (A3) | |
| `scripts/single_log_check.py`, `DroneGuard_Baseline_4.6.3.param` | AH (A3) | |
| `scripts/a3_file_manifest.py` | MJ (A3) | |
| `setup/` | FZ, MJ (A3) | |
| `interfaces/v0.3/` | FZ (A4) | |

## Integration work

Integration is listed separately because it is not authorship of the integrated code.

- FZ applied the patches of 7 and 8 December with `git am`, which keeps the original author, and
  ran the unit tests and the development flights on the benchmark PC.
- FZ committed MJ's patch (`8c45cc1`) and imported MQ's scorer candidate (`337032a`).
- FZ published the branch and ran the clean-clone reproduction.

## Team contribution integration status

| Member | Contribution | State |
|---|---|---|
| FZ | Core V5 and integration | Integrated |
| MJ | Recorder and scorer adapters | Integrated at 8c45cc1, 083be0c and 1da62bf |
| SM | C8/C9 reconciliation | Integrated at e43cf07 |
| MQ, MJ, SM | Shared C10 evaluation and capture gate | Integrated at 8469993 |
| SA | Security fixes and regression tests | Integrated at 9a113e5 |
| AH | Standalone C7 work | Integration pending |

Full joint validation and independent acceptance remain pending.

## AI use

- FZ used Claude (Anthropic) for parts of V5, for the patches of 7 and 8 December, for reviews and
  for documentation. Commits written that way say so in their message and carry a
  `Co-Authored-By` trailer where the assistant created the commit.
- Results reported for the benchmark PC were produced by FZ on that machine. Runs by the AI
  assistant happened in a separate cloud workspace and are labelled as such wherever they are cited.
- AI use by other members is recorded by each member in the team tracker.
- Conditions set by the supervisor for AI use: **pending** (to be entered by FZ once confirmed).

## Additional Validation — 9 December 2026

- MQ reviewed the standalone Rev7 scorer at commit 337032a.
- All 17 scorer tests passed.
- The seven synthetic cases matched the expected output.
- This was historical standalone validation; shared C10 integration subsequently completed at 8469993.

MQ validation evidence:
https://drive.google.com/file/d/1vAGFRQhbDLcKDRwzNWEt9_0oh72v0YH5/view

The documentation update was drafted with AI assistance,
then applied and reviewed locally by FZ.

## MJ adapter integration

- A5-03-MJ contribution, AI-assisted, integrated by FZ at `083be0c`.
- Package hashes: 7/7 MATCH. MJ reported 24/24 PASS.
- Final integrated validation pending.
- Evidence: A5_FZ_110_MJ_Scorer_Integration.txt.

## Integrated candidate - 9 December 2026

- SM C8/C9 integrated by FZ at e43cf07.
- MJ initial adapter integrated at 083be0c.
- MJ follow-up integrated at 1da62bf.
- Component authorship is distinct from integration authorship.
- Integration and documentation were AI-assisted.

Validation on 1da62bf:
- V5: 317/317 PASS.
- Rev7/C9: 44/44 PASS.
- C8 UI: 10/10 checks passed.
- Python 3.12.3; Node.js 18.19.1.
- No broken requirements.

Evidence: A5_FZ_112 through A5_FZ_116.
Final joint validation remains pending.

## Shared C10 and security integration

- Shared C10 contribution by MQ, MJ and SM:
  integrated by FZ at 8469993; 61 targeted tests passed.
- SA security contribution from 28d2372:
  integrated by FZ at 9a113e5; 53 targeted tests passed.
- Security test import path resolved without modifying tests.
- Independent intake manifest signing limitation documented
  at bd362c8.
- Integration and documentation were AI-assisted.
- Evidence: A5_FZ_118 through A5_FZ_123.

Historical UID2 exposure, C7 integration, live security tests
and final joint regression remain pending.
