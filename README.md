# DroneGuard

CS299, Group 11. UAV digital-evidence integrity and trust-aware mission-compliance verification,
in ArduPilot SITL simulation.

This branch holds **DroneGuard V5**: live recording of a simulated flight over a signed MAVLink
link, hash-chained and signed checkpoints every 60 s, receipts from a checkpoint server,
post-flight verification (C4), trust states and rule decisions (C5–C7), baselines, a Security Lab
and a web interface. The A3 command-line scripts are still here (last section).

Read this first:

- Simulation only. No real UAV hardware. All keys are generated test keys.
- The checkpoint server runs as a second process on the same machine. That is a simulated trust
  boundary, not an independent one.
- A receipt proves that a digest existed at the server at receipt time. It does not prove when the
  data was collected.
- Flights recorded with this repository so far are development flights. They are not the held-out
  pilot of the evaluation protocol. Thresholds are provisional until the team freeze.
- V5 has mixed human and AI authorship, and the exact line-by-line split was not recorded. Who
  committed what, and what is known about AI assistance, is in `OWNERSHIP.md`.

## 1. Requirements

| Item | Version | Notes |
|---|---|---|
| OS | Ubuntu 24.04, natively or under WSL2 | |
| Python | 3.12 (Ubuntu 24.04 default) or 3.13, with `python3-venv` | Flights were run on both |
| ArduPilot | ArduCopter 4.6.3, commit `92b0cd78`, built for SITL | Expected at `~/ardupilot`; set `DG_ARDUPILOT` if it is elsewhere. The binary used is `<ardupilot>/build/sitl/bin/arducopter` |
| Python packages | pinned in `requirements-v5.txt` | fastapi 0.165.2, uvicorn 0.55.0, cryptography 51.0.1, pymavlink 2.4.50, pillow 13.0.0, pytest 9.2.0, httpx 0.29.0 |
| Gazebo (optional) | Gazebo Harmonic, `ardupilot_gazebo` at `f116b035` | Only for the 3D backend with camera and video evidence: `docs/GAZEBO_INTEGRATION.md` |

No Node.js, Docker or MAVProxy is needed. The application starts and stops ArduPilot SITL (and
Gazebo) itself.

If ArduPilot is not built yet, `bash setup/install.sh sitl` clones and builds the pinned commit under
`~/DroneGuard-Reproduction/ardupilot`; then use `export DG_ARDUPILOT=~/DroneGuard-Reproduction/ardupilot`.

## 2. Install

```bash
git clone <repository> ~/DroneGuard-V5
cd ~/DroneGuard-V5
git checkout <V5 branch or release tag>
bash scripts/setup_v5_env.sh
```

The setup script creates `.venv` inside the checkout, installs the pinned packages, and provisions
two folders next to each other:

| Folder | Default | Content |
|---|---|---|
| Data home | `~/DroneGuard-V5-Data` (`DG_HOME`) | `config.json`, test keys, trust store, evidence, lab cases, logs |
| Server home | `~/DroneGuard-V5-Server` (`DG_SERVER_HOME`) | the checkpoint server's own key, trust store and `checkpoints.sqlite` |

Expected output (key IDs differ on every machine):

```text
provisioning: {'provisioned': True, 'custodian': 'ed25519:…', 'collector': 'ed25519:…', 'server': 'ed25519:…', 'key_class': 'test'}
data folder : /home/<user>/DroneGuard-V5-Data
SITL binary : /home/<user>/ardupilot/build/sitl/bin/arducopter (found)
Setup complete. Start DroneGuard with ./launch.sh
```

If the last line but one says `(NOT FOUND - set DG_ARDUPILOT)`, fix the ArduPilot path before
starting. Private keys stay in the two home folders, outside the repository. Never commit them.

## 3. Check the installation

```bash
.venv/bin/python -m pytest tests/unit -q
```

Expected: `317 passed` (one deprecation warning from the test client is normal). No simulator is
needed, and the tests use temporary folders and temporary keys only.

## 4. Start

```bash
./launch.sh
```

Open http://localhost:8000 (under WSL the browser opens by itself; `DG_NO_BROWSER=1` prevents that).
The launcher starts the interface, and the interface starts the checkpoint server as a separate
process. The log is `<data home>/app.log`. On Windows, `DroneGuard.bat` or the shortcut made by
`scripts/windows/Create-DroneGuard-Shortcut.ps1` does the same without a terminal. Stop everything
with "Shut down" in the interface.

In the interface:

1. **Start simulation** (backend SITL or Gazebo, simulation clock or real time). State becomes READY.
2. Fly manually, or pick a scenario and press the mission button.
3. Watch live alerts, the open segment, checkpoints and receipts.
4. After landing and disarm the evidence is finalized, verified and decided automatically.
5. **Verification & Decisions** shows the report; **Flight History** lists every stored flight.
6. **Stop / reset** ends the session. A report that stays on screen is then labelled as the stored
   report of the last completed flight.

## 5. One reproducible flight without the interface

```bash
.venv/bin/python tests/integration/run_experiments.py clean:normal
```

This starts the checkpoint server and SITL, flies the automated "normal" mission in real time with
60 s checkpoints (two to four minutes) and prints one `RESULT {...}` line. Expected in that line:
`"state": "COMPLETED"`, `"objective": "ACHIEVED"`, `"security_alerts": []`.

Then read the stored report of the newest flight:

```bash
.venv/bin/python - <<'EOF'
import glob, json, os
home = os.path.expanduser(os.environ.get("DG_HOME", "~/DroneGuard-V5-Data"))
d = sorted(glob.glob(home + "/evidence/flights/F-*"))[-1]
r = json.load(open(d + "/reports/flight_report.json")); v = r["verification"]
print(os.path.basename(d), v["summary"]["evidence_integrity"], f'{v["summary"]["verified"]}/{v["summary"]["segments"]}',
      "| end", v["session"]["end"], "| complete", v["session"]["complete"],
      "|", {k: x["outcome"] for k, x in r["decisions"]["B3"]["rules"].items()})
EOF
```

Expected (flight ID and segment count vary with the date and the flight time):

```text
F-YYYYMMDD-HHMMSS VERIFIED 4/4 | end VERIFIED | complete True | {'altitude': 'Compliant', 'geofence': 'Compliant', 'operating_time': 'Compliant'}
```

Anything else is a failed reproduction: keep `<data home>/app.log`, the `RESULT` line and the flight
folder, and report them as they are.

## 6. Clean-clone reproduction

Use a fresh checkout **and fresh home folders**. `config.json` in the data home stores absolute
paths to the parameter files of the checkout that created it, and the keys in the two homes belong
together, so do not point a new checkout at an old data home.

```bash
git clone <repository> ~/dg-repro/DroneGuard-V5 && cd ~/dg-repro/DroneGuard-V5
git checkout <V5 branch or release tag>
git rev-parse HEAD HEAD^{tree}                      # record both in the reproduction log
export DG_HOME=~/dg-repro/DroneGuard-V5-Data        # DG_SERVER_HOME defaults to the folder next to it
bash scripts/setup_v5_env.sh                        # section 2
.venv/bin/python -m pytest tests/unit -q            # section 3: 317 passed
.venv/bin/python tests/integration/run_experiments.py clean:normal    # section 5
```

Keep `DG_HOME` exported in every later command of the reproduction, including `./launch.sh`.
A reproduction is complete when sections 3 and 5 give the expected output on the clean checkout.
Flights from another data home cannot be verified here: this home has its own test keys.

This procedure does not install ArduPilot SITL (section 1). A reproduction on a machine that already
has SITL shows that the Python environment, the test keys and the two home folders come from the
repository alone. It does not show that a second person can repeat it on another machine. Record
which of the two was done.

## 7. Configuration

Settings are read from `<data home>/config.json`; environment variables override them.

| Variable | Setting | Default |
|---|---|---|
| `DG_HOME` | data home | `~/DroneGuard-V5-Data` |
| `DG_SERVER_HOME` | checkpoint server home | `DroneGuard-V5-Server` next to the data home |
| `DG_ARDUPILOT` | ArduPilot checkout | `~/ardupilot` |
| `DG_APP_PORT` | interface port | 8000 |
| `DG_SERVER_PORT` | checkpoint server port | 8787 |
| `DG_INTERVAL_S` | checkpoint interval in seconds | 60 |
| `DG_SPEEDUP` | SITL speed-up | 1 |
| `DG_BACKEND` | default backend, `sitl` or `gazebo` | `sitl` |
| `DG_GAZEBO_DIR`, `DG_GZ_CMD`, `DG_GZ_PYTHON`, `DG_GZ_WORLD`, `DG_CAMERA_TOPIC`, `DG_GZ_GUI`, `DG_GZ_HEADLESS`, `DG_GZ_ENV` | Gazebo backend | see `docs/GAZEBO_INTEGRATION.md` |
| `DG_NO_BROWSER` | do not open a browser from `launch.sh` | unset |

Other `config.json` keys: `mavlink_signing` (true), `home_location` (`-35.363261,149.165230,584,353`),
`block_interval_ms` (2000), `monitor_interval_ms` (1000), ports `control_port` 5760 and
`recorder_port` 5762, `param_file` (`DroneGuard_Baseline_4.6.3.param`) and the overlay files in
`configurations/`. The approved baseline parameter file is never edited; overlays are passed to SITL
after it and are recorded in each flight's `sitl_command`.

Mission rules (signed by the custodian test key): altitude at most 120 m above Home, distance from
Home at most 150 m, armed period inside 18:00–21:00 Asia/Riyadh.

What the custodian signs for each run, besides the policy hash and the clock declaration:

- **MAVLink signing requirement.** Signing is required unless the run authorisation says
  `not_required`. With `mavlink_signing` true (the default) a run does not start without a
  provisioned signing secret. Unsigned files are never consulted for this.
- **Authorised Home.** `home_location` is the launch point; altitude and distance are measured from
  it, and a source reporting another Home (beyond 1000 mm horizontally or 500 mm vertically) is not
  eligible for the geofence or the altitude rule respectively: `docs/HOME_REFERENCE_TOLERANCES.md`.
  A flight used as an official evaluation flight must have been authorised with a Home; flights
  recorded by earlier builds are labelled `observed_legacy`.
- **Build.** The repository commit and tree of the recording software (`software.droneguard_build`
  in `metadata/flight.json`, `software` in the run authorisation). Compare the tree: commit hashes
  differ between machines after `git am`.

## 8. What a flight leaves behind

`<data home>/evidence/flights/<flight_id>/`:

| Path | Content |
|---|---|
| `raw/telemetry/seg_NNNNNN.jsonl` | received MAVLink frames, one per line; read-only after the flight |
| `raw/onboard/*.BIN` | onboard log, copied and hashed after disarm |
| `raw/video/`, `raw/clock/` | Gazebo backend only: Motion-JPEG segments and Gazebo clock samples |
| `checkpoints/cp_NNNNNN.json` | collector-signed checkpoints |
| `receipts/rc_NNNNNN.json`, `receipts/session_end.json` | server-signed receipts |
| `metadata/` | signed: mission rules, collector enrolment, run authorisation, session grant, session-end request. Unsigned and descriptive only: `flight.json`, `recording_session.json` |
| `verification/anchoring_verification.json` | C4 result written at finalization |
| `decisions/decision_B0…B3.json` | rule decisions per variant |
| `reports/flight_report.json` | the report written at finalization; never replaced |
| `reports/reverification/` | one new file per later re-verification |

Result vocabulary, the decision table and what is hashed and signed: `docs/V5_GUIDE.md`.
Fields and codes for consumers of these documents: `docs/INTERFACES_V0.4_A5_ADDENDUM.md`; schemas
and a checker: `interfaces/v0.4.0-a5/`. What differs between the decision variants B0–B3:
`docs/VARIANT_COMPARISON_B0_B3.md`.

**Re-verification.** "Re-verify (stored evidence)" in Flight History runs C4–C7 again. It uses the
checkpoint server's export when the server answers, otherwise the signed receipts kept with the
evidence, and says which. Flights recorded before the session-end binding was added re-verify with
`end = UNBOUND` and an incomplete session; their segments keep their results.

## 9. Tests

```bash
.venv/bin/python -m pytest tests/unit -q                                   # 317 tests, no simulator
.venv/bin/python tests/integration/run_scenarios.py normal altitude_violation --interval 60
.venv/bin/python tests/integration/run_experiments.py E-DEL E-TIME E-COV E-QUAL E-CONS E-CONS-HIDE clean:normal
.venv/bin/python tests/integration/mavlink_signing_live.py --out signing.json
.venv/bin/python tests/integration/monitor_race.py --seconds 60
.venv/bin/python tests/integration/gazebo_smoke.py --hover 75             # Gazebo backend
.venv/bin/python tests/integration/collect_results.py --out evaluation.json   # offline, nothing is flown
```

The integration runners need the SITL binary and fly in real time (2 to 7 minutes per flight).
Hands-on interface checklist: `docs/UI_TEST_CHECKLIST.md`.

The Rev7 scorer candidate is separate from the V5 suite and needs only the Python standard library:

```bash
cd tools/rev7_scorer
python3 -m unittest -v                                               # 32 unittest tests expected
python3 rev7_metrics.py fixture.csv --out /tmp/fixture_output.json
cmp /tmp/fixture_output.json fixture_output.json && echo MATCH
```

Offline V5 adapter integrated and development-tested: 44/44 Rev7/C9 tests passed on candidate 1da62bf. Final joint validation remains pending. See: `tools/rev7_scorer/README.md`.

## 10. Repository map

| Component | Code |
|---|---|
| C1 recorder, continuous commitment | `droneguard/collection/` |
| C2 checkpoints, C4 verification, preserved receipts | `droneguard/integrity/` |
| Checkpoint server | `droneguard/server/app.py` |
| C5, C6 trust states; clock evidence | `droneguard/trust/` |
| C7 decisions, variants B0–B3 | `droneguard/decisions/engine.py` |
| C8 interface and API | `droneguard/app/main.py`, `droneguard/ui/` |
| C9 baselines | `droneguard/baselines/`, `scripts/single_log_check.py` |
| C10 evaluation | `droneguard/evaluation/` |
| Orchestration, missions, SITL, Gazebo | `droneguard/app/orchestrator.py`, `droneguard/sim/` |
| Live monitoring | `droneguard/live/monitor.py` |
| Security Lab | `droneguard/lab/` |
| Video evidence | `droneguard/video/` |
| Interface contracts and schemas | `interfaces/v0.3/`, `interfaces/v0.4.0-a5/` |
| Rev7 scorer and offline V5 adapter | `tools/rev7_scorer/` |

| Record | File |
|---|---|
| Ownership and AI disclosure | `OWNERSHIP.md` |
| Third-party software, licences, project licence status | `THIRD_PARTY.md` |
| Known limitations and open findings | `docs/KNOWN_LIMITATIONS.md` |
| Restart checklist for Semester 2 | `docs/RESTART_CHECKLIST.md` |

## 11. Rules for working in this repository

- Keep original evidence unchanged. Experiments that alter evidence work on copies in
  `<data home>/lab/` or in Security Lab sessions only.
- Keep private keys, MAVLink secrets and the two home folders out of Git (`.gitignore` covers the
  defaults; check before every commit).
- Do not change the approved baseline parameters or the thresholds in the signed mission rules
  without team approval.
- Report a failed or pending test as failed or pending.

## 12. A3 command-line scripts

The A3 workflow still works and is used as the single-log baseline.

```bash
bash setup/install.sh sitl
source ~/DroneGuard-Reproduction/venv-sitl/bin/activate
python ~/DroneGuard-Reproduction/ardupilot/Tools/autotest/sim_vehicle.py -v ArduCopter --no-rebuild --out=127.0.0.1:14551
```

At the MAVProxy prompt: `param load /absolute/path/to/DroneGuard/DroneGuard_Baseline_4.6.3.param`,
then `param show FENCE*` (altitude limit 120 m, radius 150 m). From the repository root:

```bash
python scripts/record_telemetry.py telemetry.jsonl          # Ctrl+C to stop; new file name per flight
python scripts/single_log_check.py flight.BIN --csv rule_results.csv
python scripts/align_timestamps.py telemetry.jsonl flight.BIN alignment_output
python scripts/a3_file_manifest.py RUN001 manifest.csv flight.BIN telemetry.jsonl
```

Optional GRYPHON baseline: `bash setup/install.sh gryphon`, then
`git -C ~/DroneGuard-Reproduction/gryphon apply "$PWD/setup/gryphon.patch"`.

The interface schemas of A3 are in `interfaces/v0.3/`. Historical research material:
https://github.com/Feras1z63/DroneGuard/tree/937a23110919da124ce3867dd062c660a2ecde5f


## Additional development validation

Install test dependencies and ensure Node.js is available.

    .venv/bin/python -m pip install -r requirements-v5-sm-test.txt
    .venv/bin/python -m pip check
    PYTHONPATH="$PWD/tests/unit:$PWD" .venv/bin/python -m pytest tests/unit -q
    .venv/bin/python -m pytest tools/rev7_scorer tests/test_mq_legacy_unknown.py -q
    node --test tests/unit/test_c8_ui.cjs

Historical validation on 1da62bf:
317 V5 tests, 44 Rev7/C9 tests and 10 UI checks passed.

Subsequent targeted validation:
- 8469993: 61 shared C10/scorer tests passed.
- 9a113e5: 53 SA security tests passed.

These are development results from different commits.
Final combined regression remains pending.
Validated with Python 3.12.3 and Node.js 18.19.1.
