# TC1 – GRYPHON Analysis

## Objective

Analyze the official TC1 flight log using GRYPHON and assess its reported findings.

## Configuration

- Input: 00000002.BIN
- Operator: Sultan Almutairi
- Environment: Ubuntu 24.04.2 LTS (WSL2)
- Python: 3.12.3
- GRYPHON commit: d42bbfd7cf96ab4c079471851e563ec4ff963529
- Compatibility patch: elevation="SRTM3"

## Supplementary Environment Verification

Hardware and current operating environment were verified on 2 December 2026 using PowerShell.

| Component | Verified information |
|---|---|
| Manufacturer | HP |
| Computer model | HP ENVY x360 2-in-1 Laptop 13-bf0xxx |
| Host operating system | Microsoft Windows 11 Home |
| Current OS version | 10.0.26300 |
| Virtualization environment | WSL2 |
| Linux distribution | Ubuntu |
| Current Windows timezone | Arab Standard Time (UTC+3) |
| Current WSL timezone offset | +0300 |

The initial TC1 analysis was conducted on Sultan's personal laptop, not the approved benchmark desktop.

The current timezone configuration is consistent with Riyadh time. However, the historical timezone configuration at the time of the initial execution was not independently verified.

## Observed Results

| Check | Result |
|---|---|
| Log extraction | Successful |
| Timeline analysis | Generated |
| Map visualization | Successful |
| Flight modes | GUIDED, LAND |
| GPS signal loss | Not detected |
| GPS altitude anomaly | Not detected |
| SHA-256 integrity check | Unchanged |
| Mission compliance decision | N/A |
| Terrain download | Failed |

## Evidence Integrity

The SHA-256 hashes calculated before and after analysis were identical.

## Independent Benchmark Verification

On 2 December 2026, Feras independently executed GRYPHON on all five official test cases using the approved benchmark desktop.

TC1 produced 634 timeline lines, exit status 0, and unchanged input SHA-256 hashes.

This independent execution addresses the previous benchmark validation requirement without replacing the initial execution evidence.

## Limitations

- SRTM3 terrain download failed during the initial execution due to a UTF-8 decoding error.
- The absence of detected anomalies does not establish mission compliance or log authenticity.
- The initial execution was performed on a separate computer.
- Historical timezone configuration remains independently unverified.
- Current environment verification does not constitute a new GRYPHON execution.

## Evidence Files

- [Analysis output](00000002.BIN.analysis)
- [Execution log](execution_TC1.log)
- [SHA-256 before](sha256_before.txt)
- [SHA-256 after](sha256_after.txt)
- [Map visualization](TC1-GRYPHON-Map.png)
- [Hardware and timezone verification](TC1_Gryphon_Environment_Verification.png)
- [Independent benchmark verification](https://github.com/Feras1z63/DroneGuard/tree/13929ad/results/A3-FZ-Final-Audit/GRYPHON)

## Documentation Correction

Updated on 2 December 2026 to document the initial execution environment and the subsequent independent benchmark verification.

Original execution outputs and recorded hashes remain unchanged.
