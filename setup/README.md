# DroneGuard A3 - Reproducible Setup

## 1. Environment

We use one computer for our baseline tests.

- CPU: AMD Ryzen 5 5600X
- RAM: 16 GB
- Host: Windows 11 Home, build 26300
- Linux: Ubuntu 24.04.5 LTS (WSL2)
- Python: 3.12.3

All flight tests use ArduPilot SITL.
No physical drones are used.

## 2. Repository

Repository URL:

https://github.com/Feras1z63/DroneGuard

Team members must accept their GitHub invitations
before cloning the private repository.

## 3. Installation

The installation script prepares separate environments
for SITL and GRYPHON.

From the repository root:

```bash
bash setup/install.sh sitl
bash setup/install.sh gryphon
```

The default installation directory is:

~/DroneGuard-Reproduction

The script passed a Bash syntax check.
A complete installation on a clean system is pending.

The environment files record the packages installed
during our preliminary tests.

Do not install directly from the environment snapshot
files because they include Ubuntu system packages.

## 4. Start ArduPilot SITL

The following commands use our existing tested setup.

```bash
source ~/venv-ardupilot/bin/activate

mkdir -p ~/DroneGuard-Lab/Reproduction-001
cd ~/DroneGuard-Lab/Reproduction-001

python3 ~/ardupilot/Tools/autotest/sim_vehicle.py \
    -v ArduCopter --no-rebuild \
    --out=127.0.0.1:14551
```

Use a new directory for each flight to avoid changing
previous evidence.

### Load the approved A3 parameters

After SITL starts and MAVProxy connects, run the following at the MAVProxy prompt. Replace `/path/to/DroneGuard` with the absolute path to your repository checkout.

```text
param load /path/to/DroneGuard/DroneGuard_Baseline_4.6.3.param
```

Before recording a test run, verify the loaded fence settings with `param show FENCE*`. Check that `FENCE_ENABLE` is `1`, `FENCE_ACTION` is `0`, `FENCE_ALT_MAX` is `120`, `FENCE_RADIUS` is `150`, and `FENCE_TYPE` is `7`. Save a fresh parameter export from the running SITL session and compare it with the approved file. Record the `HOME_POSITION` reported by Mission Planner for the run.

## 5. Connect Mission Planner

Install Mission Planner 1.3.83 on Windows.

Select UDP, use port 14550, and click Connect.

Check that the flight status, battery information,
and GPS position are displayed.

The Windows host address may differ between WSL2
installations. Check MAVProxy outputs if the
connection fails.

Preliminary test evidence:

../baselines/mission_planner/connection_test.md

## 6. Record Telemetry

Open another Ubuntu terminal.

```bash
source ~/venv-ardupilot/bin/activate

python ~/DroneGuard-A3/scripts/record_telemetry.py \
    ~/DroneGuard-Lab/Reproduction-001/telemetry.jsonl
```

The recorder receives MAVLink messages on UDP 14551.

Run the planned simulated flight and stop the recorder
with Ctrl+C after the flight.

The recorder creates a new file and does not overwrite
an existing telemetry file.

## 7. Reproduce Timestamp Alignment

The existing A3-FZ-001 flight is used to reproduce
our preliminary timestamp alignment result.

```bash
cd ~/DroneGuard-A3

source ~/venv-ardupilot/bin/activate

python scripts/align_timestamps.py \
    flights/A3-FZ-001/telemetry.jsonl \
    flights/A3-FZ-001/logs/00000001.BIN \
    ~/DroneGuard-Lab/Alignment-Reproduction-001 \
    --tolerance-ms 150
```

The script compares MAVLink time_boot_ms with
DataFlash POS.TimeUS converted to milliseconds.

The 150 ms tolerance is provisional.
No clock offset is applied.

The script currently contains experiment-specific
metadata for A3-FZ-001 and ArduCopter 4.6.3.

## 8. GRYPHON

GRYPHON is pinned to the following commit:

d42bbfd7cf96ab4c079471851e563ec4ff963529

We use a separate Python environment for GRYPHON.

The original map initialization failed in our tests.
We applied a compatibility patch that changes
elevation=True to elevation="SRTM3".

The patch and execution evidence are stored in:

../baselines/gryphon/GRYPHON-001/

Always analyze a copy of the original BIN file.

The patched map opened successfully, but complete
terrain download and normal process termination
were not verified.

## 9. Evidence Handling

Keep original flight logs unchanged.
Store outputs in separate experiment directories.

Record the tool versions, parameters and test ID
for each experiment.

Use SHA-256 to check whether collected files change.

Matching hashes do not prove that the original
flight data was accurate or authentic.

## 10. Current Status

SITL, Mission Planner, telemetry recording,
timestamp alignment and patched GRYPHON were
tested in the preliminary environment.

Clean installation validation and formal baseline
comparisons are still pending.


## 11. GRYPHON Reproduction Commands

The following commands use our existing tested
GRYPHON installation and Python environment.

First, check the source version and patch:

```bash
git -C ~/DroneGuard-Lab/gryphon rev-parse HEAD
git -C ~/DroneGuard-Lab/gryphon diff -- mavflightview.py
```

For a fresh checkout of the pinned GRYPHON commit,
apply the compatibility patch once:

```bash
git -C ~/DroneGuard-Lab/gryphon apply \
    ~/DroneGuard-A3/baselines/gryphon/GRYPHON-001/compatibility.patch
```

Do not apply the patch again if it is already applied.

Create a separate directory and copy the flight log:

```bash
RUN_DIR=$(mktemp -d "$HOME/DroneGuard-Lab/GRYPHON-Repro-XXXXXX")

cp ~/DroneGuard-A3/flights/A3-FZ-001/logs/00000001.BIN \
    "$RUN_DIR/"

cd "$RUN_DIR"

source ~/venv-gryphon/bin/activate

sha256sum 00000001.BIN > sha256_before.txt

python -u ~/DroneGuard-Lab/gryphon/gryphon.py \
    00000001.BIN 2>&1 | tee execution.log
```

After the map appears, close the session and run:

```bash
sha256sum 00000001.BIN > sha256_after.txt

diff -u sha256_before.txt sha256_after.txt

ls -lh
```

Expected outputs:
- 00000001.BIN.analysis
- execution.log
- sha256_before.txt
- sha256_after.txt
- Flight map window

The input file hash should remain unchanged.
The map requires a working graphical environment.
Map and terrain downloads may require internet access.

## 12. Reproduction Test Result

On 30 November 2026, we repeated the timestamp
alignment analysis using the saved A3-FZ-001 flight.

- JSON value comparison: PASS
- CSV SHA-256 comparison: PASS
- Matched records: 881
- Overlap match rate: 76.211%
- Maximum matched time difference: 43.35 ms

The JSON file hashes differed because the original
tolerance was stored as 150 and the repeated test
stored it as 150.0. The numerical values were equal.

The original results were not modified.

Full test evidence: reproduction_test.txt

This test confirms repeatability of the saved-flight
analysis in the existing environment. Clean installation
validation is still pending.

