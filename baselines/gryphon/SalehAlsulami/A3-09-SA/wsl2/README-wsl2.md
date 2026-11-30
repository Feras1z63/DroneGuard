# DroneGuard A3 - GRYPHON WSL2 Setup

Task: A3-09-SA
Status: Documented; pending final review.

## 1. Benchmark Environment

The team confirmed Feras's PC as the official
benchmark computer.

- OS: Ubuntu 24.04.5 LTS (WSL2)
- Python: 3.12.3
- wxPython: 4.2.1

## 2. GRYPHON Version

Repository:
https://github.com/emantas/gryphon_dft

Commit:
d42bbfd7cf96ab4c079471851e563ec4ff963529

## 3. Actual Installation Commands

Commands reported by Feras:

    sudo apt install python3-wxgtk4.0 libgtk-3-dev

    /usr/bin/python3 -m venv --system-site-packages ~/venv-gryphon

    source ~/venv-gryphon/bin/activate

    python -m pip install numpy==1.26.4 opencv-python==4.10.0.84 pymavlink==2.4.50 MAVProxy==1.8.75 GitPython==3.2.1 termcolor==3.3.0

The virtual environment uses system packages
to access the Ubuntu wxPython installation.

Matplotlib 3.11.2 was observed in environment.txt.
It was not explicitly listed in the reported
installation command.

The consolidated requirements file has not
been tested in a fresh WSL2 installation.

## 4. Compatibility Patch

File: mavflightview.py

Original:

    elevation=True,

Patched:

    elevation="SRTM3",

The original value caused a Boolean/String
compatibility error during map initialization.

Existing team patch:
https://github.com/Feras1z63/DroneGuard/blob/main/baselines/gryphon/GRYPHON-001/compatibility.patch

Supplementary local macOS patch copy:
../macos/gryphon_compatibility.patch

## 5. Actual Execution Command

Reported by Feras:

    cd ~/DroneGuard-Lab/GRYPHON-001
    source ~/venv-gryphon/bin/activate
    python -u ~/DroneGuard-Lab/gryphon/gryphon.py 00000001.BIN 2>&1 | tee execution_after_patch.log

## 6. Preliminary Results

Input flight: A3-FZ-001
Execution performed by Feras.

- Log extraction completed.
- Timeline analysis file generated.
- Map displayed after applying the patch.
- No traceback observed in the patched log.
- Input SHA-256 reportedly remained unchanged.

## 7. Evidence Integrity

SHA-256 reported before and after analysis:

21ab1a3e6d9f165f4cf12a82a4787267ec06ffc2f533033ab505e7560375d100

The original hash is recorded in environment.txt.
The matching post-analysis hash was confirmed
by Feras but has not been independently verified.

## 8. Known Limitations

- Original source failed during map initialization.
- Complete terrain download was not verified.
- The patched session was stopped manually.
- Normal automatic termination was not verified.
- No reported anomaly does not establish compliance.
- Matching hashes do not establish pre-hash authenticity.
- Official comparative test cases remain pending.

## 9. Supporting Evidence

https://github.com/Feras1z63/DroneGuard/tree/main/baselines/gryphon/GRYPHON-001

https://github.com/Feras1z63/DroneGuard/tree/main/setup

## 10. Documentation Notes

This documentation uses team execution evidence,
Feras's confirmation and AI-assisted technical guidance.
Final technical review and approval are required.

