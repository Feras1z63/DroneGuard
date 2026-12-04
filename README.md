# DroneGuard

CS299 capstone project — Group 11

DroneGuard aims to verify drone mission compliance using flight evidence and evidence-specific trust checks. Current code supports telemetry collection, timestamp alignment, a single-log altitude/geofence baseline, and draft interface validation. The integrated decision engine and continuous integrity features are not implemented here.

## Setup

Use Ubuntu/WSL2 and Python 3.12. The existing installation script prepares ArduPilot SITL and an optional separate GRYPHON baseline environment.

```bash
bash setup/install.sh sitl
# Optional baseline:
bash setup/install.sh gryphon
```

The full clean-system installation has not been verified. The default installation directory is `~/DroneGuard-Reproduction`. If using an existing installation, adjust the paths.

## Record a simulated flight

From the repository root, in separate terminals:

```bash
source ~/DroneGuard-Reproduction/venv-sitl/bin/activate
python ~/DroneGuard-Reproduction/ardupilot/Tools/autotest/sim_vehicle.py -v ArduCopter --no-rebuild --out=127.0.0.1:14551
```

At the MAVProxy prompt, load the approved configuration using the absolute repository path:

```text
param load /absolute/path/to/DroneGuard/DroneGuard_Baseline_4.6.3.param
param show FENCE*
```

Verify the configured fence altitude (120 m) and radius (150 m). Mission Planner can connect via UDP 14550 if the simulator output is configured accordingly.

```bash
source ~/DroneGuard-Reproduction/venv-sitl/bin/activate
python scripts/record_telemetry.py telemetry.jsonl
```

Use a new output file for each run. Stop the recorder with Ctrl+C after the flight.

## Analyze collected evidence

```bash
python scripts/single_log_check.py flight.BIN --csv rule_results.csv
python scripts/align_timestamps.py telemetry.jsonl flight.BIN alignment_output --tolerance-ms 150
python scripts/a3_file_manifest.py RUN001 manifest.csv flight.BIN telemetry.jsonl
```

Supply your own collected flight files. The single-log checker is a baseline, not a trust-aware mission decision engine. Timestamp alignment uses a provisional zero-offset assumption and 150 ms tolerance.

## Interface contracts

Draft v0.3 schemas, examples and validation code remain under `results/A4-FZ/interfaces/v0.3/` to preserve their existing paths. To regenerate the draft contracts in an appropriate Python environment:

```bash
python -m pip install jsonschema==4.23.0
python results/A4-FZ/interfaces/v0.3/build_interfaces.py
```

## Research archive

Historical experiment data, tests, reports and design revisions are preserved in the original repository snapshot at commit `937a23110919da124ce3867dd062c660a2ecde5f`:

https://github.com/Feras1z63/DroneGuard/tree/937a23110919da124ce3867dd062c660a2ecde5f

Keep original flight evidence unchanged. Do not commit private signing keys.
