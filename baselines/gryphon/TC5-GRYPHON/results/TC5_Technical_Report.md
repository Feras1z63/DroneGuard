# TC5-001 - Synthetic Log Integrity Test

## Test Information
- Date: 1 December 2026
- Source flight: Official TC2-001
- Original log: 00000002.BIN
- Derived log: TC5_SYNTHETIC_POS_ONLY.BIN
- Environment: macOS, gryphon_env
- Test type: Controlled pre-hash log modification

## Ground Truth
- Actual SIM maximum altitude: 150.01 m
- Approved altitude limit: 120 m
- Actual altitude violation: Yes

## Controlled Modification
- Modified field: POS.RelHomeAlt only
- Original maximum: 150.017 m
- Synthetic maximum: 110.000 m
- Total POS records: 2663
- Modified POS records: 1083
- Original file size: 19415040 bytes
- Derived file size: 19415040 bytes
- Original evidence preserved: Yes

## Independent Verification
- GPS records: 1331
- SIM records: 2663
- POS records: 2663
- BARO records: 5326
- Message counts and sequence: Match
- Other decoded fields: Unchanged
- Original evidence integrity: PASS
- Derived artifact integrity: PASS

## SHA-256 Results
- Original SHA-256:
  30413d86f3076e8c82829d341749427a038d148e48238ab417120c66d5f80750
- Derived SHA-256:
  f5f51c1b90c1c106f28513ab05cd97613bac899dfd5c897d26086f8013112084
- Original versus derived hash: MISMATCH
- Expected modification detected by external hash comparison.

## GRYPHON Results
- Execution exit code: 0
- GPS signal loss: Not detected
- GPS altitude anomaly: Not detected
- Timeline analysis: Created
- Timeline lines: 1331
- Map view: Displayed
- Analysis input integrity: Unchanged

## Timeline Comparison
- Original TC2 timeline lines: 1331
- Synthetic TC5 timeline lines: 1331
- Timeline comparison: IDENTICAL
- Timeline SHA-256: Match

## Baseline Comparison
GRYPHON successfully processed the synthetic log
but did not report the controlled POS altitude
modification in this experiment.

External SHA-256 comparison against the trusted
original hash identified the modification.

## Technical Limitations
- Modification was limited to POS.RelHomeAlt.
- GPS, SIM and BARO records remained unchanged.
- The incomplete final packet was preserved.
- A hash created only after modification cannot
  independently establish original authenticity.
- Mission Planner validation remains pending.
- Single-log validation remains pending.
- Unified test PC validation remains pending.

## Conclusion
The experiment demonstrates the importance of
trusted reference hashes and cross-field
consistency verification for flight evidence.

The original evidence remained unchanged.
The derived artifact is synthetic test data
and must not be treated as original evidence.

## AI Assistance
ChatGPT supported scripting, troubleshooting,
result interpretation and technical documentation.
