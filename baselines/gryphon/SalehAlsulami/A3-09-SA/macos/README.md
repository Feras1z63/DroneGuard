# DroneGuard A3 - GRYPHON Baseline

Task: A3-09-SA
Status: Preliminary testing on personal Mac

## 1. Tool Version

Repository:
https://github.com/emantas/gryphon_dft

Commit:
d42bbfd7cf96ab4c079471851e563ec4ff963529

## 2. Environment

- Operating system: macOS
- Python: 3.10.18
- Conda: 24.11.2
- Git: 2.39.2

Full system information is recorded in environment-info.txt.

## 3. Dependencies

- pymavlink: 2.4.50
- MAVProxy: 1.8.75
- numpy: 1.26.4
- matplotlib: 3.10.9
- wxPython: 4.2.3

All five package import tests passed.
pip check reported no broken requirements.

## 4. Installation

Prerequisites: Conda, Git and internet access.

From this directory, run:

    bash install.sh

The script creates a separate Conda environment,
clones GRYPHON, checks out the pinned commit,
and applies the compatibility patch.

The installer is intended for macOS with the
recorded architecture.

The script passed the syntax check.
A fresh installation has not been tested yet.

## 5. Compatibility Fix

File: mavflightview.py

Before:

    elevation=True,

After:

    elevation="SRTM3",

The change is stored in gryphon_compatibility.patch.
It addresses map compatibility.

## 6. Running GRYPHON

After a successful fresh installation:

    conda activate gryphon_a3_repro
    cd "$HOME/DroneGuard_gryphon_repro"

Copy an approved test log into the working directory
as test_flight.BIN. Do not modify the original log.

    shasum -a 256 test_flight.BIN > before.sha256
    python gryphon.py test_flight.BIN
    shasum -a 256 -c before.sha256

## 7. Observed Preliminary Results

- Execution pipeline exit status: 0
- GPS status extracted
- Altitude anomaly indicator: 5.98
- Timeline analysis file created
- Flight map displayed
- Post-analysis SHA-256 check: PASS

No explicit result was displayed for CMD execution
or CRC verification.

These results came from the preliminary sample log,
not the official team test cases.

## 8. Troubleshooting and Limitations

Add personal notes explaining:
- Why the base Conda environment was unsuitable.
- How activating gryphon_env solved the issue.
- Why a matching hash does not prove GPS accuracy.

The altitude anomaly indicator is not a confirmed
mission violation.

## 9. Remaining Work

- Test a fresh installation.
- Run GRYPHON on the shared benchmark laptop.
- Run the approved team test cases.
- Save and compare the actual baseline results.
- Obtain reviewer approval.

## 10. Supporting Files

- requirements.txt
- installed-packages-macos.txt
- environment-macos.yml
- environment-info.txt
- conda-packages-macos.txt
- gryphon_compatibility.patch
- install.sh

