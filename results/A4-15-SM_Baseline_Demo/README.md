# A4-15-SM — Recorded Baseline Demonstration

## Objective
Reproduce the approved A3 baseline findings using
the original TC2 log and the synthetic TC5 log.

Date: 3 December 2026
Reference: a3-submission

## 1. Mission Planner

Version: 1.3.83

Procedure:
- Open TC5_SYNTHETIC_POS_ONLY.BIN.
- Filter POS messages.
- Plot RelHomeAlt and RelOriginAlt.
- Review retained fence warnings.

Results:
- Modified relative home altitude: 110 m.
- Relative origin altitude: approximately 150 m.
- Original altitude fence warnings remain.
- No automatic tampering alert was observed.

The two altitude fields use different reference
points. Their difference alone does not prove tampering.

## 2. GRYPHON

Commands:

python gryphon.py ~/A4-GRYPHON/TC2/TC2_ORIGINAL.BIN

python gryphon.py ~/A4-GRYPHON/TC5/TC5_SYNTHETIC_POS_ONLY.BIN

sha256sum *.BIN.analysis

wc -l *.BIN.analysis

cmp -s *TC2*.analysis *TC5*.analysis

Results:
- Different input SHA-256 hashes.
- Identical output SHA-256 hashes.
- Both timelines contain 1331 lines.
- Byte-identical timeline contents.
- Input hashes remained unchanged after analysis.

GRYPHON did not distinguish the tested synthetic
modification through its generated timelines.

## 3. Single-Log Rule Check

Altitude limit: 120 m.

Commands:

python single_log_check.py TC2_ORIGINAL.BIN --csv TC2_results.csv

python single_log_check.py TC5_SYNTHETIC_POS_ONLY.BIN --csv TC5_results.csv

Results:
- TC2: 150.02 m — Violation.
- TC5: 110.0 m — Compliant.
- TC5 produces false altitude compliance.

## 4. Evidence

Video/
- 01_TC5_Mission_Planner_Demo.mp4
- 02_TC5_GRYPHON_Demo.mp4
- 03_TC5_SingleLog_Demo.mp4

Mission_Planner/
- Altitude comparison screenshot.

GRYPHON/
- Generated analysis files.
- timeline_comparison.txt

Single_Log/
- Generated CSV results.

## 5. Conclusion

The three baseline demonstrations reproduce
the approved A3 findings.

These findings motivate trust-aware mission
verification and cross-source evidence analysis
in DroneGuard.

## 6. Limitations

Results are limited to the tested scenario.
Identical forensic outputs do not establish
input authenticity.

The A3 baseline code and original evidence
were not intentionally modified.
No additional simulation flights were conducted.

Team review and final acceptance remain pending.
