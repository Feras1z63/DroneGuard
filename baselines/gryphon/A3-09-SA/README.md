# A3-09-SA — GRYPHON setup and technical review

**Contributor:** Saleh Alsulami  
**Reviewer:** Sultan Almutairi  
**Prepared:** 1 December 2026  
**Status:** Draft for technical review; not yet approved or uploaded.

## Purpose and scope

A3-09-SA requires GRYPHON at commit `d42bbfd`, installation steps, Python and working package versions, the compatibility change, failure reporting, a commit link and terminal output. The benchmark computer is Feras's Windows/WSL2 PC. The benchmark installation and preliminary run were performed by Feras; Saleh prepared and tested a separate macOS setup and reviewed the team's documentation and preliminary outputs. The macOS work is supplementary and is not a formal comparison run.

## Package contents

| Path | Purpose |
|---|---|
| `macos/` | Personal setup, environment snapshots, requirements, installer and patch. |
| `wsl2/` | Supplementary documentation of the team's reported setup and package versions. |
| `results/preliminary/` | Local preliminary execution outputs from the existing macOS environment. |
| `results/reinstall/` | Local fresh-environment installation outputs. |
| `technical_review.md` | Technical findings, source attribution, limitations and recommended checks. |
| `log_consistency_review.txt` | AI-assisted inspection of the uploaded GRYPHON analysis output. |
| `evidence/` | Selected supporting evidence, to be added and checked before upload. |

## GRYPHON source and benchmark reference

- Source: https://github.com/emantas/gryphon_dft
- Pinned commit: `d42bbfd7cf96ab4c079471851e563ec4ff963529`
- Source commit link: https://github.com/emantas/gryphon_dft/commit/d42bbfd7cf96ab4c079471851e563ec4ff963529
- Team setup: https://github.com/Feras1z63/DroneGuard/tree/main/setup
- Preliminary benchmark evidence: https://github.com/Feras1z63/DroneGuard/tree/main/baselines/gryphon/GRYPHON-001

Use the team's `setup/README.md`, `setup/install.sh` and `setup/requirements-gryphon.txt` as the benchmark installation reference. The expanded WSL2 requirements in this package also record an observed Matplotlib version and are not a validated replacement for the team's six-package list. The environment snapshots are records, not pip installation files. The supplementary WSL2 README now links to the team patch; the team's authoritative patch is at `baselines/gryphon/GRYPHON-001/compatibility.patch`. A separate macOS copy is at `macos/gryphon_compatibility.patch`.

## Results at a glance

- **Personal, macOS:** preliminary extraction and map display completed, the process pipeline returned 0 and the input hash verification reported OK (P06a-c, P06b). A fresh Conda environment installation completed with exit status 0 and `pip check` reported no broken requirements (P07e). Full execution in the fresh environment remains unverified.
- **Team, WSL2:** preliminary extraction and timeline generation succeeded; the map initially failed and opened after the patch. Feras reported matching input hashes before and after processing. Full terrain download and normal termination were not verified. Fresh WSL2 installation remains unvalidated.
- **Supplementary review:** an inspection of the supplied GRYPHON timeline found 1,134 rows, 657 excess exact duplicate rows and one 68-second gap. These observations do not establish tampering or noncompliance.

## Integrity and completion

Keep original evidence unchanged. Analyze a working copy. Verify SHA-256 manifests inside `macos/` and `wsl2/`; a final package manifest will be generated after document corrections and evidence selection. Review raw logs and remove or protect personal paths, secrets and unnecessary sensitive information before upload. Never include a private signing key. The task is not formally complete until the team contribution commit and terminal evidence are linked and the reviewer approves it.

## AI assistance disclosure

ChatGPT assisted with command preparation, document drafting, static script review and programmatic inspection of the supplied analysis output. Saleh performed the local terminal steps; the benchmark setup/run and associated observations are attributed to Feras. The student and reviewer must check the draft against the evidence before submission. No new official benchmark run or detection result is claimed here.

## Privacy review

Two delivery copies contain redacted path prefixes. They are not byte-identical raw originals. The unchanged originals are retained locally. See [privacy_review.md](privacy_review.md) for original and delivery SHA-256 values.
