# A3-FZ - Official Flight Timestamp Alignment

## Objective

Verify timestamp alignment between recorded MAVLink
GLOBAL_POSITION_INT telemetry and onboard POS records
for the four official A3 SITL flights.

## Environment

- Date: 2 December 2026
- Operator: Feras Alzahrani
- Platform: Approved benchmark desktop, Ubuntu WSL2
- ArduCopter: 4.6.3
- Python: 3.12.3
- Tolerance: 150 ms
- Clock offset applied: 0 ms

## Results

| Case | Telemetry records | Overlapping records | Matched | Unmatched within overlap | Max time difference (ms) | Max MSL difference (m) |
|---|---:|---:|---:|---:|---:|---:|
| TC1-001 | 1988 | 468 | 468 | 0 | 30.481 | 0.080027 |
| TC2-001 | 3159 | 935 | 935 | 0 | 35.764 | 0.090037 |
| TC3-004 | 1941 | 1086 | 1086 | 0 | 32.364 | 0.090042 |
| TC4-001 | 1899 | 592 | 592 | 0 | 39.108 | 0.099963 |
| Total | 8987 | 3081 | 3081 | 0 | 39.108 | 0.099963 |

All telemetry position records within the overlapping
time ranges matched an onboard POS record within 150 ms.

The largest observed time difference was 39.108 ms.
The largest observed MSL altitude difference was
0.099963 m.

## Reproduction

The existing scripts/align_timestamps.py was used
without modification.

From the repository root:

```bash
for c in TC1-001:00000002 TC2-001:00000002 TC3-004:00000002 TC4-001:00000001; do
    f="${c%%:*}"
    b="${c##*:}"
    python scripts/align_timestamps.py \
        "flights/$f/telemetry.jsonl" \
        "flights/$f/logs/$b.BIN" \
        "results/A3-FZ-ALIGN-Official/$f" \
        --tolerance-ms 150
done
```

Each case directory contains the original generated
alignment_summary.json and matched_positions.csv.

The script has hardcoded metadata fields:
test_id = A3-FZ-001 and test_status = preliminary.

These fields are retained in the unmodified outputs.
The directory names and input paths identify the
actual official flights evaluated in this experiment.

## Evidence Integrity

All eight input file SHA-256 hashes were unchanged
before and after execution.

The previously documented TC1 telemetry manifest
discrepancy remains recorded separately.
This experiment does not resolve that historical
full-file hash mismatch.

See:
../A3-FZ-Final-Audit/TC1-001_Evidence_Integrity_Reconciliation.md

## Limitations

- Both records originate from the same flight controller.
- Timestamp agreement does not prove clock synchronization.
- Matching is limited to overlapping time ranges.
- Nearest-record matching does not establish one-to-one correspondence.
- Full flight evidence coverage is not established.
- Altitude agreement does not establish physical accuracy.
- No new simulation flights were conducted.

## Conclusion

Timestamp alignment feasibility: PASS for 4/4 cases.
Overlapping records matched: 3081/3081.
Input evidence preservation: PASS for 8/8 files.

These results support cross-log comparison feasibility,
not independent evidence authenticity or complete
mission verification.
