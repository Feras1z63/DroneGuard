# Independent Single-log Baseline Verification

## Environment

- Date: 2 December 2026, 14:03 UTC+3
- Auditor: Feras Alzahrani
- Platform: Approved benchmark desktop, Ubuntu WSL2
- Python: 3.12.3
- pymavlink: 2.4.50
- Source commit: 9da4db8767ad1b1228773a0da0b267a6d2abd0ce

Script: scripts/single_log_check.py

Script SHA-256:
0819bbe855379e42375ba72cf8860832e02f110447b0b09633da7ca64def9407

## Independent Results

| Case | Maximum altitude (m) | Altitude | Geofence |
|---|---:|---|---|
| TC1 | 30.005676 | Compliant | Compliant |
| TC2 | 150.017242 | Violation | Compliant |
| TC3 | 30.014824 | Compliant | Violation |
| TC4 | 30.012760 | Compliant | Compliant |
| TC5 | 110.000000 | Compliant | Compliant |

All five executions completed successfully.
All five results agree with Team Results Rev4.

## TC5 Input Verification

Official synthetic artifact:
TC5_SYNTHETIC_POS_ONLY.BIN

SHA-256:
f5f51c1b90c1c106f28513ab05cd97613bac899dfd5c897d26086f8013112084

The input hash matches Saleh's recorded reference.

TC5 returned an altitude-compliant result despite
the source flight having an altitude violation.

This demonstrates a false compliance outcome for
the single-log altitude rule under the tested
synthetic modification scenario.

## Evidence Preservation

All five input BIN file hashes were unchanged
before and after execution.

- before.sha256
- after.sha256
- Individual execution logs
- Individual CSV outputs

## Limitations

- Operating-time verification is not implemented.
- Complete temporal coverage is not established.
- Input authenticity is not established by the
  single-log rule checker.
- This independent execution establishes the
  input identity for this reproduction, not
  retrospectively for earlier executions.

## Conclusion

Independent reproduction: PASS (5/5 cases).
Input evidence preservation: PASS (5/5 files).
Agreement with reported baseline results: PASS.

Final reviewer approval remains pending.
