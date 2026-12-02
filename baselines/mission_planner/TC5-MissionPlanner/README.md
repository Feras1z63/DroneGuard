# TC5 – Mission Planner Baseline Evaluation

## 1. Objective

Evaluate Mission Planner's ability to identify modifications in recorded flight logs and support forensic evidence review.

## 2. Test Environment

- Mission Planner: v1.3.83
- Approved benchmark ArduCopter SITL: v4.6.3
- Analysis method: Offline flight log review
- Modified log: `TC5_SYNTHETIC_POS_ONLY.BIN`
- Reference telemetry: `mav (4).tlog`
- Integrity verification: SHA-256

## 3. Observed Results

- Mission Planner successfully loaded the modified BIN log.
- The modified `POS.RelHomeAlt` field displayed 110 m.
- `POS.RelOriginAlt` reached approximately 150 m in the inspected samples.
- The reference TLOG displayed approximately 150 m and a maximum-altitude fence breach warning.
- The modified BIN retained two recorded `Max Alt fence breached` messages.
- No automatic log tampering alert was observed.

## 4. Evidence

| ID | Evidence file | Observation |
|---|---|---|
| E01 | TC5-01-BIN-Loaded.png | Successful BIN loading |
| E02 | TC5-02-Altitude-Inconsistency.png | Modified altitude of 110 m |
| E03 | TC5-03-Peak-Altitude-Comparison.png | Differences between altitude fields |
| E04 | TC5-04-Original-TLOG-Altitude-Breach.png | Reference telemetry and fence warning |
| E05 | TC5-05-Retained-Fence-Messages.png | Retained fence breach messages |
| E06 | TC5_SHA256_After.png | Post-test hash verification |

## 5. Integrity Verification

Both post-test SHA-256 hashes matched the recorded repository references.

**Modified BIN:**

`F5F51C1B90C1C106F28513AB05CD97613BAC899DFD5C897D26086F8013112084`

**Reference TLOG:**

`BE5AB8339DD0943805AA90D3E5244AE6EC16929A9BC52F6321D39E91F7086F1B`

Reference evidence:

- [BIN reference hash](../../gryphon/TC5-GRYPHON/gryphon-results/before.sha256)
- [TLOG reference manifest](../../../flights/TC2-001/manifest.csv)
- [Post-test hashes](TC5_SHA256_After.png)

## 6. Limitations

- Altitude fields may use different reference frames; numerical differences alone do not establish tampering.
- Hash matching verifies integrity relative to recorded references, not authenticity before hashing.
- The BIN was synthetically modified before its reference hash was recorded.
- Findings are limited to the tested scenario and inspected samples.

## 7. Conclusion

Mission Planner successfully loaded the modified flight log, displayed the modified altitude, and retained recorded fence warnings. Manual forensic review was possible, but no automatic log tampering alert was observed in this test.

Both reviewed files matched their repository hash references.

These findings support DroneGuard's proposed trust-aware verification and evidence-based analysis.
