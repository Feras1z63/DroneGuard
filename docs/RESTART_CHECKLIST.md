# Restart checklist (Semester 2)

For a team member who restarts the project without the benchmark PC and without anyone's personal
files. Tick each line; write the actual output next to it. Fields in [brackets] are **pending** and
must be filled in by the team before the Semester 1 hand-in.

## 1. What you need

- [ ] Ubuntu 24.04, natively or under WSL2, with Python 3.12 or 3.13 and `python3-venv`.
- [ ] ArduPilot ArduCopter 4.6.3 (`92b0cd78`) built for SITL. `bash setup/install.sh sitl` builds it
      under `~/DroneGuard-Reproduction/ardupilot`.
- [ ] Read access to the repository. No credentials, tokens or accounts are needed to run V5.
- [ ] Optional: Gazebo Harmonic and `ardupilot_gazebo` (`docs/GAZEBO_INTEGRATION.md`).

## 2. Get the frozen build

- [ ] `git clone <repository> && cd DroneGuard && git checkout [release tag: pending]`
- [ ] `git rev-parse HEAD 'HEAD^{tree}'` gives commit [pending] and tree [pending].
- [ ] `git status --short` prints nothing.

## 3. Build the environment with new test keys

- [ ] `export DG_HOME=~/dg-restart/DroneGuard-V5-Data` (a folder that does not exist yet).
- [ ] `bash scripts/setup_v5_env.sh`
- [ ] `.venv/bin/python -m pytest tests/unit -q` prints `317 passed` on candidate 1da62bf.
- [ ] `(cd tools/rev7_scorer && python3 -m unittest)` prints `Ran 32 tests` and `OK`.

Keys are test keys and are created by the setup step. No key is in the repository, and no key from
Semester 1 is needed. Flights recorded with other keys cannot be verified in a new data home.

## 4. One flight

- [ ] `.venv/bin/python tests/integration/run_experiments.py clean:normal`
- [ ] The `RESULT` line shows `"state": "COMPLETED"` and `"objective": "ACHIEVED"`.
- [ ] The report of the flight names the tree from step 2 in `flight.software.droneguard_build.git_tree`
      with `git_dirty: false`.

## 5. Read before changing anything

- [ ] `README.md`, `docs/V5_GUIDE.md`
- [ ] `docs/KNOWN_LIMITATIONS.md`
- [ ] `docs/INTERFACES_V0.4_A5_ADDENDUM.md`, `docs/VARIANT_COMPARISON_B0_B3.md`,
      `docs/HOME_REFERENCE_TOLERANCES.md`
- [ ] `OWNERSHIP.md`, `THIRD_PARTY.md`

## 6. What is not in the repository

| Item | Where | State |
|---|---|---|
| Evaluation protocol Rev7 with the 6 December addendum | branch `a4-mq-rev7-final-sync` and the team Drive | Not in the release branch |
| A3 and A4 reports, baselines and flight logs | `main`, tag `a3-submission`, A3 and A4 branches | |
| Semester 1 flight evidence and data homes | [location: pending] | Retention and deletion rule: [pending] |
| Sealed ground-truth and evidence-sufficiency labels | [custodian: pending] | |
| Freeze decision record with approvals | [location: pending] | |
| Remaining unmerged A5 contributions from SA, AH and MQ | [branches: pending] | |

## 7. Open at the end of Semester 1

- [ ] Open findings and protocol differences: `docs/KNOWN_LIMITATIONS.md`.
- [ ] Project licence: not assigned (`THIRD_PARTY.md`).
- [ ] Semester 2 backlog and risk register: [location: pending].
- [ ] Contacts: [names and addresses: pending].
- [ ] Permissions and expiry dates (repository access, shared drive, benchmark PC booking): [pending].


## Additional development validation

Install test dependencies and ensure Node.js is available.

    .venv/bin/python -m pip install -r requirements-v5-sm-test.txt
    .venv/bin/python -m pip check
    .venv/bin/python -m pytest tests/unit -q
    .venv/bin/python -m pytest tools/rev7_scorer -q
    node --test tests/unit/test_c8_ui.cjs

Reference candidate: 1da62bf.
Expected: 317 V5 tests, 44 Rev7/C9 tests, 10 UI checks.
Validated with Python 3.12.3 and Node.js 18.19.1.
