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

Key generation and signing implementation
have not yet been verified.

The three required tools have been tested on the
same physical computer in preliminary experiments.

Formal baseline comparisons remain pending.
GRYPHON Python, wxPython and operating system
versions differ from the A2 environment.

## Reproduction Steps

1. Follow the environment setup instructions in setup/.
2. Start ArduPilot SITL using the documented configuration.
3. Connect Mission Planner to the simulation.
4. Record telemetry and collect onboard flight logs.
5. Run the documented baseline tests.
6. Save actual results and evidence references.

Detailed commands and dependencies will be added and verified during A3.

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
Implementation and experimental validation are in progress.

