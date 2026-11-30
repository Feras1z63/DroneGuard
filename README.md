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

- Machine type: Desktop PC
- Motherboard: ASRock X570 Phantom Gaming 4
- CPU: AMD Ryzen 5 5600X
- CPU cores: 6 physical cores, 12 logical threads
- RAM: 16 GB
- Operating system: Windows 11 Home
- OS build: 26300
- Architecture: x64
- Virtualization: Active
- Time zone: Arabia Standard Time (UTC+3)
- Machine owner: Feras Alzahrani
- Evidence custodian: Saleh Alsulami (pending confirmation)

The desktop PC is proposed as the centralized
benchmark environment for reproducible testing.
Team approval and tool validation are pending.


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

