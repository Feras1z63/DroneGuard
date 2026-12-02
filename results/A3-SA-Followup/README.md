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
results are documented in Team Results Rev3.

Mission Planner reported forensic observations
but no automatic tampering alert.

Single-log reported an altitude of 110.0 m
and a Compliant result. Input SHA-256
confirmation remains outstanding.

Sources:
- [Team Results Rev3](../A3-MQ/A3_TC1-TC5_Results_Rev3.csv)
- [Mission Planner Evidence](../../baselines/mission_planner/TC5-MissionPlanner/)
- [Single-log Result](../../flights/TC5_SYNTHETIC_POS_ONLY_results.csv)

## 5. Remaining Validation

- Unified test PC validation.
- TC1 hardware and timezone confirmation.
- TC5 Mission Planner observations documented.
- TC5 Single-log result documented; input SHA-256
  confirmation remains pending.
- Team agreement on the TC1 manifest annotation.
- Final reviewer approval.

This supplementary package preserves the
previous reports, original logs and manifests.
