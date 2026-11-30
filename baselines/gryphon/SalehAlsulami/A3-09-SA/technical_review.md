# A3-09-SA — Technical review

**Prepared:** 1 December 2026 | **Status:** Draft for review

## 1. Benchmark environment and provenance

The team uses one benchmark PC (AMD Ryzen 5 5600X, 16 GB RAM, Windows 11 Home build 26300, Ubuntu 24.04.5 LTS on WSL2). Python 3.12.3 and system wxPython 4.2.1 were recorded. ArduCopter 4.6.3 and Mission Planner 1.3.83 (build 1.3.9384.38258) are team baseline context. All flights are simulated with ArduPilot SITL. Sources: `setup/README.md`, `setup/versions.txt`, Feras's confirmation. The benchmark setup and preliminary run are Feras's work, not Saleh's personal execution.

## 2. Installation and dependencies

GRYPHON was pinned to `d42bbfd7cf96ab4c079471851e563ec4ff963529`. Feras reported using the following commands (typographic dashes normalized for Bash):

```bash
sudo apt install python3-wxgtk4.0 libgtk-3-dev
/usr/bin/python3 -m venv --system-site-packages ~/venv-gryphon
source ~/venv-gryphon/bin/activate
python -m pip install numpy==1.26.4 opencv-python==4.10.0.84 pymavlink==2.4.50 MAVProxy==1.8.75 GitPython==3.2.1 termcolor==3.3.0
```

The six versions match `setup/requirements-gryphon.txt`. The system package snapshot records `libgtk-3-dev:amd64 3.24.41-4ubuntu1.3` and `python3-wxgtk4.0 4.2.1+dfsg-3build2`. The environment snapshot records Matplotlib 3.11.2 and wxPython 4.2.1 as well as the six directly installed packages. Matplotlib was not listed explicitly in Feras's install command. The environment snapshot includes Ubuntu system packages and is not a complete validated pip lockfile.

The team installer uses `~/DroneGuard-Reproduction` by default (overridable via `DRONEGUARD_LAB_DIR`), whereas its documented reproduction commands use the existing `~/DroneGuard-Lab/gryphon` and `~/venv-gryphon`. These are distinct setups; adjust paths for the new installation rather than assuming the existing paths apply. Full fresh WSL2 installation has not been validated.

## 3. Compatibility failure and preliminary benchmark execution

The original map initialization failed with `AttributeError: 'bool' object has no attribute 'lower'` followed by a map-not-ready exception. The one-line change in `mavflightview.py` replaces `elevation=True` with `elevation="SRTM3"`. The patch is recorded in the team repository. This is a compatibility change, not evidence of a change to anomaly detection.

Feras reported the patched execution command:

```bash
cd ~/DroneGuard-Lab/GRYPHON-001
source ~/venv-gryphon/bin/activate
python -u ~/DroneGuard-Lab/gryphon/gryphon.py 00000001.BIN 2>&1 | tee execution_after_patch.log
```

For A3-FZ-001, extraction and timeline generation completed; the map opened and GUIDED/LAND modes were displayed according to the team README. No GPS signal loss or GPS altitude anomaly was reported in the captured output. The patched session was stopped manually. No traceback is visible in the captured patched log. Normal process termination and full terrain download were not verified. Stage headings for command extraction and CRC verification alone are not proof that checks passed.

Feras reported the same input SHA-256 before and after analysis:

`21ab1a3e6d9f165f4cf12a82a4787267ec06ffc2f533033ab505e7560375d100`

The original BIN and separate raw before/after hash outputs were not provided for this review, so the match is team-reported rather than independently recomputed. Hash equality cannot establish accuracy or authenticity before hashing.

## 4. Saleh's supplementary macOS work

| Check | Observation | Evidence reference |
|---|---|---|
| Environment | Python 3.10.18; pymavlink 2.4.50; MAVProxy 1.8.75; NumPy 1.26.4; Matplotlib 3.10.9; wxPython 4.2.3 | P03d, P03e, P04 |
| Workspace | Pinned source, copied patch, sample log verified | P05 |
| Preliminary run | Timeline created, map displayed, pipeline status 0, input hash check OK | P06a-c, P06b |
| Installer | Bash syntax check passed; package manifests created | P07b-check, P07d |
| Fresh Conda environment | Installation exit status 0; Python 3.10.18; pip check passed | P07e |
| Packaging | 11 setup file hash checks passed; 19 files copied into staging | P10a, P10c |

The local preliminary flight is a separate sample and is not A3-FZ-001 or a formal test case. The local output reported an altitude anomaly value of 5.98; the reference and unit were not independently established. The fresh environment has not yet been used for a verified end-to-end run. The screenshots support these observations; raw local output files still require a final content and privacy review before upload. Differences in OS, Python and wxPython mean these macOS results cannot validate the WSL2 clean install.

## 5. Static review of the team installer

An AI-assisted `bash -n` check of the uploaded `setup/install.sh` returned success; no installation was executed during this review. The installer separates SITL and GRYPHON, uses pinned source commits and `set -euo pipefail`, installs system packages and creates a virtual environment with system package access. It instructs the user to apply the patch manually. It does not run import checks, `pip check`, a GRYPHON smoke test or a post-install version verification; it does not handle an existing nonempty clone directory explicitly. These are validation/operational limitations, not demonstrated installation failures. The team README provides manual patch and reproduction steps.

Recommended supplementary checks (not executed on WSL2 by Saleh): use a new installation directory; record `git rev-parse HEAD`, check/apply the patch once, record `python --version` and `python -m pip check`, verify imports, and run GRYPHON against a separate copy of the approved input while saving stdout/stderr, actual process status and raw before/after hashes. For piped execution in Bash, capture the Python process status rather than assuming `tee` success establishes GRYPHON success; explicitly record manual interruption if used.

## 6. Timeline and repeatability review

The uploaded GRYPHON analysis output was inspected programmatically with AI assistance. There were 1,134 rows, 477 unique full rows, 657 excess exact duplicates (all consecutive repetitions), one 68-second timestamp gap, and no backwards timestamp steps. All rows contain a literal `None` field and an empty trailing field; their meaning is unverified. The team independently reported an approximately 68.90-second gap in onboard position records. The two observations are consistent in duration, but the original BIN and matching endpoints must be compared before treating them as the same event. See `log_consistency_review.txt`.

The team's `setup/reproduction_test.txt` reports a successful repeat of timestamp alignment, not a GRYPHON reinstall: JSON value equality PASS, recorded CSV hash equality PASS, 881 matched records, 150 ms tolerance, maximum matched time difference 43.35 ms. The two reported JSON hashes differ; the team attributes this to `150` versus `150.0`. Underlying JSON and CSV files were not independently hashed for this review. These preliminary figures are not new evaluation metrics or formal comparative results.

## 7. Completion and limitations

The benchmark version, direct requirements, system packages, actual commands, compatibility failure, patch and preliminary evidence are documented. Fresh WSL2 installation, fresh macOS end-to-end execution, independent benchmark BIN hash verification, full terrain loading and normal WSL2 termination remain unverified. Official comparison runs are outside this setup review. The team needs to approve the package, link its contribution commit and terminal evidence, and record reviewer approval (Sultan Almutairi). Do not replace the team installer or requirements based only on this review.

## 8. Source and evidence index

- Team: `baselines/gryphon/GRYPHON-001/{README.md,environment.txt,compatibility.patch,execution_before_patch.log,execution_after_patch.log,00000001.BIN.analysis}` (R01–R06; screenshots and supplied analysis output).
- Team: `setup/{README.md,requirements-gryphon.txt,system-packages.txt,versions.txt,environment-gryphon.txt,install.sh,reproduction_test.txt,expected_outputs.md}` (R08–R15; supplied files).
- Feras's confirmation of benchmark PC, actual commands, input hash and manual termination, supplied by Saleh in chat.
- Personal screenshots and local outputs listed in section 4. All evidence IDs refer to the local evidence archive; selected files will be copied only after privacy review.
- Task scope: team A3 Tracker, task A3-09-SA.

AI-assisted drafting and static/programmatic review are disclosed in the package README. Student validation and reviewer approval are pending.
