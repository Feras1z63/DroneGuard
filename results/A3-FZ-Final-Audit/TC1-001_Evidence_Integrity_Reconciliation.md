# TC1-001 Evidence Integrity Reconciliation

## 1. Audit Information

- Date: 2 December 2026
- Auditor: Feras Alzahrani
- Environment: Approved benchmark desktop, Ubuntu WSL2
- Source commit: da90112cfa7af52f70ca37f57d1b17c7b0002bf7
- Method: Independent SHA-256 and byte-level verification

## 2. Official Flight Evidence Audit

All 18 files listed in the TC1-TC4 flight manifests were checked.

- Matching size and SHA-256: 17/18
- Full-file mismatch: 1/18
- Missing files: 0/18

The only mismatch was TC1-001/telemetry.jsonl.

All listed BIN, TLOG and parameter files matched their
historical manifest references.

## 3. TC1 Telemetry Reconciliation

| Property | Historical reference | Published file |
|---|---:|---:|
| Size (bytes) | 11954634 | 11963344 |
| Additional bytes | 0 | 8710 |

Historical SHA-256:

96639c6a564a785545198d4d537ad73bed14a74ec5108fa58007190d75008c23

Published SHA-256:

8aadd25aa79b36ece2f703d0c6540e4e47e6ece6b38c7b4b817de095024efc02

The first 11954634 bytes of the published file match
the historical SHA-256 exactly.

The original prefix ends with a newline.

The additional 8710 bytes contain 65 valid JSON records.
All 65 records have kind=receive_timeout.

No additional record types were observed.

## 4. Timestamp Verification

Official TC1 disarming time:
1 December 2026, 18:08:27 UTC+3.

Additional records:
- First: 18:13:30.314505 UTC+3
- Last: 18:15:38.458939 UTC+3

All additional records occurred after the documented
disarming time.

The exact cause of continued logging and the timing
of historical manifest generation remain unconfirmed.

## 5. Assessment

- Historical full-file checksum comparison: FAIL.
- Historical original-prefix verification: PASS.
- Official TC1 BIN integrity: PASS.
- Additional record classification: PASS.
- Independent reproduction of Saleh's TC1 findings: PASS.

The discrepancy is consistent with additional timeout
records following the original byte range.

The audit found no changes within the original
hashed byte range. It does not establish authenticity
before the historical hash was generated.

The full-file mismatch remains explicitly documented.

## 6. Evidence Preservation

The original manifest and published telemetry file
are retained unchanged.

Both historical and current SHA-256 references are
preserved for traceability.

This reconciliation does not replace the historical
manifest or modify the original evidence.

No repeat flight is required solely to investigate
this discrepancy.

## 7. Supporting Evidence

- [Independent flight manifest audit](01_manifest_audit.txt)
- [Detailed TC1 verification](02_tc1_detail.txt)
- [Historical TC1 manifest](../../flights/TC1-001/manifest.csv)
- [Saleh's supplementary verification](../A3-SA-Followup/README.md)
- [Saleh's verification output](../A3-SA-Followup/evidence/TC1_manifest_verification.txt)
- [TC1 ground truth](../TC1-001_Ground_Truth_and_Time_Evidence.md)

## 8. Review Status

Independent technical verification completed.

Team acknowledgement and final report integration
remain pending.
