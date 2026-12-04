# DroneGuard

CS299 — Group 11. Drone mission verification using flight evidence.

## Setup (Ubuntu / WSL2)

```bash
bash setup/install.sh sitl
source ~/DroneGuard-Reproduction/venv-sitl/bin/activate
```

## Run

Start SITL in a separate terminal with the virtual environment active:

```bash
python ~/DroneGuard-Reproduction/ardupilot/Tools/autotest/sim_vehicle.py -v ArduCopter --no-rebuild --out=127.0.0.1:14551
```

At the MAVProxy prompt, load the configuration using its absolute path:

```text
param load /absolute/path/to/DroneGuard/DroneGuard_Baseline_4.6.3.param
param show FENCE*
```

Verify the configured altitude limit (120 m) and radius (150 m).

From the repository root, with the virtual environment active:

```bash
python scripts/record_telemetry.py telemetry.jsonl
```

Stop with Ctrl+C. Use a new recording filename for each flight.

## Analyze

Supply collected flight files:

```bash
python scripts/single_log_check.py flight.BIN --csv rule_results.csv
python scripts/align_timestamps.py telemetry.jsonl flight.BIN alignment_output
python scripts/a3_file_manifest.py RUN001 manifest.csv flight.BIN telemetry.jsonl
```

Optional GRYPHON baseline:

```bash
bash setup/install.sh gryphon
git -C ~/DroneGuard-Reproduction/gryphon apply "$PWD/setup/gryphon.patch"
```

Draft interface schemas and semantic checks are in `interfaces/v0.3/`. The integrated decision engine and live integrity features are not implemented yet. Alignment assumes zero clock offset; the single-log checker is only a baseline. Clean-system installation remains unverified.

Keep original evidence unchanged and private keys outside Git. Historical research materials: https://github.com/Feras1z63/DroneGuard/tree/937a23110919da124ce3867dd062c660a2ecde5f
