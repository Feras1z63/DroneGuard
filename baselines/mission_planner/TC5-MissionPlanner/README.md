# TC5 – Mission Planner Baseline Evaluation

## 1. Objective

Evaluate Mission Planner's ability to identify unauthorized modifications in a recorded flight log and support forensic evidence review.

## 2. Test Environment

- Mission Planner: v1.3.83
- ArduCopter SITL: v4.6.3
- Modified log: `TC5_SYNTHETIC_POS_ONLY.BIN`
- Reference telemetry log: `mav (4).tlog`
- Integrity verification: SHA-256

## 3. Observed Results

- Mission Planner successfully loaded the modified BIN log.
- The modified `POS.RelHomeAlt` field displayed 110 m.
- Other altitude fields retained different values, with `POS.RelOriginAlt` reaching approximately 150 m in the inspected samples.
- The reference TLOG displayed an altitude of approximately 150 m and a maximum-altitude fence breach warning.
- The modified BIN retained two recorded `Max Alt fence breached` messages.
- No automatic log tampering alert was observed during this test.

## 4. Evidence

| ID | Evidence file | Observation |
|---|---|---|
| E01 | TC5-01-BIN-Loaded.png | Successful BIN loading |
| E02 | TC5-02-Altitude-Inconsistency.png | Modified altitude of 110 m |
| E03 | TC5-03-Peak-Altitude-Comparison.png | Differences between altitude fields |
| E04 | TC5-04-Original-TLOG-Altitude-Breach.png | Reference telemetry and fence warning |
| E05 | TC5-05-Retained-Fence-Messages.png | Retained fence breach messages |
| E06 | TC5_SHA256_After.png | Post-test integrity verification |

## 5. Integrity Verification

The post-test SHA-256 hash of the modified BIN matched the
