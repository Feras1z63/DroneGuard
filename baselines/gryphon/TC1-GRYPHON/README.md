# TC1 – GRYPHON Analysis

## Objective
Analyze the official TC1 flight log using GRYPHON and assess its reported findings.

## Configuration
- Input: 00000002.BIN
- Environment: Ubuntu 24.04.2 LTS (WSL2)
- Python: 3.12.3
- GRYPHON commit: d42bbfd7cf96ab4c079471851e563ec4ff963529
- Compatibility patch: elevation="SRTM3"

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

## Limitations

- SRTM3 terrain download failed due to a UTF-8 decoding error.
- The absence of detected anomalies does not establish mission compliance or log authenticity.
- Analysis was reproduced on a separate computer using the team's GRYPHON configuration. Official benchmark confirmation remains pending.

## Evidence Files

- 00000002.BIN.analysis
- execution_TC1.log
- sha256_before.txt
- sha256_after.txt
- TC1-GRYPHON-Map.png