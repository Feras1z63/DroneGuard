# DroneGuard A3 - Reproducible Setup

## 1. Environment

The approved desktop was used for the four official SITL
flights. Initial baseline analyses used different devices.
Independent GRYPHON and Single-log executions for all five
cases were subsequently completed on the approved desktop
on 2 December 2026.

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

The repository is publicly accessible.
Write access is restricted to authorized contributors.

Clone the repository using:

```bash
git clone https://github.com/Feras1z63/DroneGuard.git
```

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

The installation script creates:

- ~/DroneGuard-Reproduction/ardupilot
- ~/DroneGuard-Reproduction/gryphon
- ~/DroneGuard-Reproduction/venv-sitl
- ~/DroneGuard-Reproduction/venv-gryphon

The existing tested benchmark environment uses:

- Repository: ~/DroneGuard-A3
- ArduPilot: ~/ardupilot
- SITL environment: ~/venv-ardupilot
- GRYPHON: ~/DroneGuard-Lab/gryphon
- GRYPHON environment: ~/venv-gryphon

The commands below refer to the existing tested
environment. Adjust paths if using the installation
script. The two layouts are not interchangeable
without updating the corresponding paths.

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

[Mission Planner connection test](../baselines/mission_planner/connection_test.md)

### Verified telemetry log directory

The configured Mission Planner log directory was
independently verified on 2 December 2026:

```text
%USERPROFILE%\OneDrive\Documents\Mission Planner\logs
```

Observed SITL subdirectory:

```text
SITL\QUADROTOR\1
```

The local directory and existing TLOG files were
confirmed. One-to-one mapping between local sessions
and official repository logs was not established.

[Log path verification evidence](../results/A3-FZ-Final-Audit/Mission_Planner_Log_Path_Verification.md)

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

The patched map opened successfully during preliminary
testing.

On 2 December 2026, all five independent GRYPHON
executions completed with exit code 0 on the approved
desktop. Input SHA-256 hashes remained unchanged.

Complete terrain download remains unverified.

[Independent GRYPHON verification](../results/A3-FZ-Final-Audit/GRYPHON/)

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

Official TC1-TC4 flights and the separate synthetic TC5
baseline evaluation have been completed.

Independent approved-desktop verification:

- GRYPHON: 5/5 executions, exit code 0.
- Single-log: 5/5 results reproduced.
- Input hashes unchanged in both execution sets.
- TC2 and TC5 GRYPHON timelines are byte-identical.

Clean-system installation remains unverified.
Final report integration and reviewer approval remain
in progress.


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

GRYPHON_EXIT=${PIPESTATUS[0]}
printf '%s\n' "$GRYPHON_EXIT" > exit_status.txt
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

## 13. Independent Single-log Reproduction

The existing Single-log script checks altitude and
horizontal geofence compliance using onboard BIN data.

Example using the official TC2 input:

```bash
cd ~/DroneGuard-A3
source ~/venv-gryphon/bin/activate

RUN_DIR=$(mktemp -d "$HOME/DroneGuard-Lab/SingleLog-Repro-XXXXXX")

BIN="$HOME/DroneGuard-A3/flights/TC2-001/logs/00000002.BIN"

sha256sum "$BIN" > "$RUN_DIR/before.sha256"

python scripts/single_log_check.py "$BIN" \
    --csv "$RUN_DIR/results.csv" \
    2>&1 | tee "$RUN_DIR/execution.log"

SCRIPT_EXIT=${PIPESTATUS[0]}
printf '%s\n' "$SCRIPT_EXIT" > "$RUN_DIR/exit_status.txt"

sha256sum "$BIN" > "$RUN_DIR/after.sha256"

diff -u "$RUN_DIR/before.sha256" "$RUN_DIR/after.sha256"
```

Use a fresh output directory for each execution.

Expected TC2 result:

- Maximum recorded altitude: approximately 150.017 m.
- Altitude: Violation.
- Geofence: Compliant.
- Exit code: 0.
- Input SHA-256: unchanged.

Operating-time verification is not implemented.
The script does not establish input authenticity
or complete temporal coverage.

[Independent results for all five cases](../results/A3-FZ-Final-Audit/SingleLog/)

## 14. Final Evidence References

- [Official flight evidence](../flights/)
- [Consolidated results Rev7](../results/A3-MQ/A3_TC1-TC5_Results_Rev7.csv)
- [Official timestamp alignment](../results/A3-FZ-ALIGN-Official/)
- [Official flight and TC5 evidence guide](../flights/README.md)
- [TC1 integrity reconciliation](../results/A3-FZ-Final-Audit/TC1-001_Evidence_Integrity_Reconciliation.md)
- [Independent GRYPHON verification](../results/A3-FZ-Final-Audit/GRYPHON/)
- [Independent Single-log verification](../results/A3-FZ-Final-Audit/SingleLog/)

The documented TC1 full-file checksum mismatch remains
preserved. Original evidence must not be overwritten.
