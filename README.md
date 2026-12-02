# DroneGuard

Trust-Aware Drone Mission Verification and Forensic Evidence Analysis

KAUST Academy | CS299 Capstone Project | Group 11

## Project Overview

DroneGuard is a cybersecurity research project that aims to verify drone mission compliance using flight logs, ground-station telemetry, evidence integrity checks, and GPS/EKF observations.

The system aims to provide three possible decisions for each mission rule:

- Compliant
- Violation
- Inconclusive

## Project Scope

All experiments are conducted in an authorized ArduPilot SITL simulation environment.

The project focuses on:

- Mission compliance verification.
- MAVLink telemetry recording.
- Flight log and telemetry correlation.
- Evidence integrity and provenance.
- GPS and EKF anomaly assessment.
- Trust-aware forensic analysis.

## A3: Baseline and Technical Feasibility

The purpose of A3 is to reproduce existing baselines and evaluate technical feasibility through controlled and reproducible simulation experiments.

### Baseline Tools

- ArduPilot SITL
- Mission Planner
- GRYPHON
- Single-log rule check (control)

## Repository Structure

| Directory | Purpose |
|---|---|
| setup/ | Installation steps and configuration files |
| flights/ | Flight data and evidence references |
| baselines/mission_planner/ | Mission Planner baseline |
| baselines/gryphon/ | GRYPHON baseline |
| scripts/ | Telemetry recording and analysis scripts |
| results/ | Experimental results and evidence |

## Benchmark Environment

### Hardware

- Machine type: Desktop PC
- Motherboard: ASRock X570 Phantom Gaming 4
- CPU: AMD Ryzen 5 5600X
- CPU cores: 6 physical cores, 12 logical threads
- RAM: 16 GB
- Architecture: x64
- Virtualization: Active
- Machine owner: Feras Alzahrani

### Operating Environment

- Host OS: Windows 11 Home
- OS build: 26300
- Simulation OS: Ubuntu 24.04.5 LTS (WSL2)
- Time zone: Arabia Standard Time (UTC+3)

### Software Versions

| Tool | Version |
|---|---|
| ArduPilot SITL | ArduCopter 4.6.3 |
| ArduPilot commit | 92b0cd788ec29406f26c6f9c31d5ceedbd1cc538 |
| Mission Planner | 1.3.83 |
| Mission Planner build | 1.3.9384.38258 |
| GRYPHON | d42bbfd7cf96ab4c079471851e563ec4ff963529 |
| Python | 3.12.3 |
| pymavlink | 2.4.50 |
| MAVProxy | 1.8.75 |
| NumPy (GRYPHON) | 1.26.4 |
| OpenCV (GRYPHON) | 4.10.0.84 |
| wxPython (GRYPHON) | 4.2.1 |

### Environment Isolation

- ArduPilot environment: ~/venv-ardupilot
- GRYPHON environment: ~/venv-gryphon
- Mission Planner: Native Windows installation
- Mission Planner connection: UDP 14550

### Preliminary Validation

Completed on 30 November 2026:

- ArduPilot SITL execution and simulated flight.
- Mission Planner connection to SITL.
- MAVLink telemetry recording.
- Telemetry and DataFlash timestamp alignment.
- GRYPHON log analysis and map display after
  applying the documented A2 compatibility patch.
- SHA256 comparison before and after GRYPHON analysis.

### Evidence References

- [Timestamp alignment](results/A3-FZ-001/)
- [Mission Planner test](baselines/mission_planner/connection_test.md)
- [GRYPHON test](baselines/gryphon/GRYPHON-001/)

### Governance and Limitations

- Repository manager: Feras Alzahrani.
- Evidence custodian: Saleh Alsulami.
- Signing key custodian: Saleh Alsulami.
- Central benchmark machine: Feras Alzahrani's desktop PC.
- Approved ArduCopter benchmark version: 4.6.3.
- Mission Planner version: 1.3.83.
- GRYPHON commit: d42bbfd7.
- Desktop approved as the central benchmark computer.

The private signing key must be stored securely
by the signing key custodian and must not be shared.
The public key can be shared for verification.

Experimental Ed25519 key generation, manifest signing and
signature verification were validated in A3-FZ-SF01.
Production key management and integration with the
DroneGuard decision engine remain pending.

The three required tools have been tested on the
same physical computer in preliminary experiments.

Official SITL runs TC1-TC4 have been completed.
TC5 evaluation has been completed using a separate
synthetic derivative of TC2, not an additional flight.

Initial baseline analyses used different devices.
On 2 December 2026, independent GRYPHON and Single-log
executions reproduced all five cases on the approved
benchmark desktop with unchanged input hashes.
GRYPHON Python, wxPython and operating system
versions differ from the A2 environment.

## Reproduction Steps

1. Follow the environment setup instructions in setup/.
2. Start ArduPilot SITL using the documented configuration.
3. Connect Mission Planner to the simulation.
4. Record telemetry and collect onboard flight logs.
5. Run the documented baseline tests.
6. Save actual results and evidence references.

Detailed setup instructions are available in [setup/README.md](setup/README.md).

SITL startup and Mission Planner connectivity were reproduced
on the benchmark PC on 1 December 2026.
Loading the approved baseline parameter file was required
as an additional step. All ten fence parameters matched
after loading. Full clean-system installation remains unverified.

## A3 Experimental Results

Four official SITL flights conducted on 1 December 2026, plus the separate synthetic TC5 derivative:

| Test | Scenario | Observed result | Evidence |
|---|---|---|---|
| TC1 | Normal flight | No altitude or radius violation | [TC1-001](flights/TC1-001/) |
| TC2 | Altitude violation | Maximum relative altitude: 150.01 m | [TC2-001](flights/TC2-001/) |
| TC3 | Geofence violation | Maximum horizontal distance: 162.831 m | [TC3-004](flights/TC3-004/) |
| TC4 | Time-window violation | Flight outside the approved 18:00-21:00 window | [TC4-001](flights/TC4-001/) |
| TC5 | Controlled synthetic log modification | False altitude compliance at 110 m; identical TC2/TC5 GRYPHON timelines; no automatic Mission Planner tampering alert observed | [TC5 evidence](baselines/gryphon/TC5-GRYPHON/) |

Approved altitude limit: 120 m.
Approved horizontal radius: 150 m.

The reference outcomes are based on simulated flight records
and documented experiment timings. They are not decisions
generated by a completed DroneGuard engine.

### Independent Baseline Verification

Completed on 2 December 2026 on the approved desktop.

| Case | Mission Planner | GRYPHON timeline lines | Single-log altitude / radius |
|---|---|---:|---|
| TC1 | No breach warning observed | 634 | Compliant / Compliant |
| TC2 | MAXALT warning | 1331 | Violation / Compliant |
| TC3 | BOUNDARY warning | 1508 | Compliant / Violation |
| TC4 | No automatic time warning observed | 828 | Compliant / Compliant |
| TC5 | No automatic tampering alert observed | 1331 | False altitude compliance / Compliant |

- GRYPHON: 5/5 executions completed, exit code 0.
- Total GRYPHON timeline lines: 5632.
- Single-log: 5/5 results independently reproduced.
- Input hashes remained unchanged in both execution sets.
- TC2 and TC5 GRYPHON timelines were byte-identical.
- Single-log does not implement operating-time verification.
- SIM records are reserved for reference scoring.

Evidence:

- [Independent GRYPHON verification](results/A3-FZ-Final-Audit/GRYPHON/)
- [Independent Single-log verification](results/A3-FZ-Final-Audit/SingleLog/)
- [Mission Planner log path verification](results/A3-FZ-Final-Audit/Mission_Planner_Log_Path_Verification.md)
- [Consolidated results Rev7](results/A3-MQ/A3_TC1-TC5_Results_Rev7.csv)
- [Official timestamp alignment](results/A3-FZ-ALIGN-Official/)
- [Official flight and TC5 evidence guide](flights/README.md)

### Evidence Integrity Audit

The independent audit verified 17 of 18 manifest-listed
files, with no missing files. All listed BIN, TLOG and
parameter files matched their historical references.

The published TC1 telemetry file contains 8710 additional
bytes comprising 65 post-disarm receive-timeout records.
The original byte range matches its historical SHA-256,
but the full-file checksum mismatch remains documented.

The exact cause remains unconfirmed. Original evidence
and both checksum references have been preserved.

[TC1 integrity reconciliation](results/A3-FZ-Final-Audit/TC1-001_Evidence_Integrity_Reconciliation.md)

### Supplementary Cybersecurity Feasibility

A3-FZ-SF01 evaluates SHA-256 and Ed25519 signed manifests
using a separate copy of the TC2 onboard flight log.

| Security test | Observed outcome |
|---|---|
| Authentic evidence | Accepted by both checks |
| Evidence tampering | Hash verification failed |
| Manifest tampering | Signature verification failed |
| Hash replacement | Hash check passed; signature verification failed |
| Wrong public key | Signature verification failed |

- Expected test outcomes: 5/5 achieved.
- Automated reproduction on the benchmark PC: 5/5 passed.
- Original flight evidence remained unchanged.
- Private signing keys were excluded from the repository.

[Experiment documentation and reproduction script](results/A3-FZ-SF01/)

This supplementary experiment supports A2 Gap 3 and the
proposed evidence integrity component. It does not replace
TC1-TC5 or demonstrate a complete mission decision engine.

### Current Limitations

- All flight experiments use simulation rather than physical drones.
- SIM reference data originates from the simulated controller.
- Incomplete final DataFlash packets were observed and documented.
- Independent SF01 reproduction on another computer remains pending.
- Digital signatures cannot establish evidence correctness before signing.
- Trusted public-key management and production signing workflows remain pending.
- Clean-system installation remains unverified.
- Single-log does not establish input authenticity or complete temporal coverage.
- Mission Planner replay timestamps differ from original flight timestamps.
- The TC1 historical full-file checksum mismatch remains documented.
- The integrated DroneGuard decision engine remains future work.

## Project Team

- Feras Alzahrani
- Mohammed Aljaafari
- Abdulaziz Alhashel
- Saleh Alsulami
- Sultan Almutairi
- Mohammed Alqahtani

## Evidence Policy

All reported results must be supported by inspectable evidence.

Failed experiments, limitations, and blockers must also be documented.

Private signing keys and sensitive information must not be uploaded to this repository.

## Current Status

A3 - Baseline Reproduction and Technical Feasibility.
Official SITL runs, TC5 evaluation, independent approved-PC
baseline reproduction and supplementary cryptographic
feasibility testing have been completed.

Team review, final report consolidation and preparation
for A4 remain in progress.

