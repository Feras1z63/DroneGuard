# A3 - Supplementary Technical Verification

Date: 2 December 2026

## 1. Execution Environment

TC2-TC5 were executed on a MacBook Pro
(MacBookPro14,2), Intel Core i7-7567U,
16 GB RAM, x86_64, macOS 13.7.8.

Environment verification on 2 December 2026:
- Conda: gryphon_env
- Python: 3.10.18
- Timezone: Asia/Riyadh (UTC+3)
- Dependency check: PASS

TC1 was reproduced by Sultan on WSL2.
His exact hardware and historical timezone
configuration remain subject to confirmation.

Feras independently reproduced TC1-TC5 on
the approved benchmark desktop using Ubuntu
WSL2 and Python 3.12.3 on 2 December 2026.

All five GRYPHON executions returned exit code 0.
All timeline line counts were reproduced, and
all input SHA-256 hashes remained unchanged.

## 2. Timestamp Verification

GRYPHON uses time.localtime() when formatting
message timestamps. The generated text does
not explicitly include the timezone offset.

The recorded timeline boundaries are consistent
with the team's Riyadh-time flight evidence.

| Case | Arm-Disarm (Riyadh) | GRYPHON Timeline |
|---|---|---|
| TC1 | 18:06:36-18:08:27 | 18:06:35-18:08:41 |
| TC2 | 18:34:58-18:39:09 | 18:34:56-18:39:22 |
| TC3 | 19:55:06-19:59:52 | 19:55:05-20:00:06 |
| TC4 | 21:46:48-21:49:19 | 21:46:46-21:49:32 |
| TC5 | Derived from TC2 | 18:34:56-18:39:22 |

TC4 arm-state times are based on TLOG receiver
timestamps at heartbeat resolution.

Timeline coverage is not airborne duration.
Original flight times and replay session times
must be reported separately.

## 3. TC1 Manifest Discrepancy

Source repository commit: ed9ba1e.

Recorded telemetry size: 11,954,634 bytes.
Published telemetry size: 11,963,344 bytes.
Additional bytes: 8,710.

The original prefix matches the recorded SHA-256.
The full published file does not match it.

The additional data contains 65 valid JSON
records, all classified as receive_timeout.

Recorded additional timestamps in Riyadh time:
18:13:30.314505 to 18:15:38.458939.

These timestamps are after the documented
TC1 disarming time.

The official TC1 evaluation BIN matches
its recorded size and SHA-256.

Both telemetry hashes and the BIN hash are
documented in the verification output.

No intentional tampering is inferred.
The reason for continued logging requires
confirmation from the team.

The original manifest and flight evidence
were not modified.

## 4. TC5 Evidence and Evaluation

TC5 is a separate synthetic copy of TC2-001.
Only POS.RelHomeAlt was modified.

Modified records: 1,083 of 2,663.
Original recorded maximum: 150.017 m.
Synthetic recorded maximum: 110.000 m.

GPS, SIM and BARO records remained unchanged.

SIM ground truth is an evaluation reference,
not an input to the baseline compliance decision.

GRYPHON generated identical TC2 and TC5 timelines.
The controlled modification was not reported.

External comparison with the recorded original
SHA-256 detected the modification.

## TC5 Team Results Update

Mission Planner observations and Single-log
results are documented in Team Results Rev7.

Mission Planner reported forensic observations
but no automatic tampering alert.

Single-log reported an altitude of 110.0 m
and a Compliant result. Input SHA-256
was verified in the independent reproduction.

Official TC5 input SHA-256:

f5f51c1b90c1c106f28513ab05cd97613bac899dfd5c897d26086f8013112084

The earlier execution input hash remains
unconfirmed. The independent Single-log run
reproduced the altitude-compliant result.

Sources:
- [Team Results Rev7](../A3-MQ/A3_TC1-TC5_Results_Rev7.csv)
- [Mission Planner Evidence](../../baselines/mission_planner/TC5-MissionPlanner/)
- [Single-log Result](../../flights/TC5_SYNTHETIC_POS_ONLY_results.csv)

## Independent Verification Status

- GRYPHON approved-PC reproduction: PASS (5/5).
- Single-log approved-PC reproduction: PASS (5/5).
- Input evidence preservation: PASS for both tools.
- TC2 and TC5 GRYPHON timelines: byte-identical.
- Official TC5 Single-log input identity: verified.
- TC1 integrity findings: independently confirmed.

Sources:

- [GRYPHON verification](https://github.com/Feras1z63/DroneGuard/tree/13929ad/results/A3-FZ-Final-Audit/GRYPHON)
- [Single-log verification](https://github.com/Feras1z63/DroneGuard/tree/13929ad/results/A3-FZ-Final-Audit/SingleLog)
- [TC1 integrity reconciliation](https://github.com/Feras1z63/DroneGuard/tree/13929ad/results/A3-FZ-Final-Audit/TC1-001_Evidence_Integrity_Reconciliation.md)

## 5. Remaining Validation

- TC1 initial execution hardware and timezone confirmation.
- Earlier TC5 Single-log input hash remains unconfirmed.
- Remaining team acknowledgement of the TC1 reconciliation.
- Final reviewer approval.

This supplementary package preserves the
previous reports, original logs and manifests.
