# Known limitations and open findings

State described: commit `337032a`, 9 December 2026. Development status; nothing here is a result of
the held-out pilot. Items marked **pending** wait for a team decision or a test that has not been run.

## Limits of what the system can show

1. **Simulated trust boundary.** The checkpoint server is a second process on the same machine as
   the recorder. Whoever controls that machine controls both keys. The receipts demonstrate the
   protocol; they do not give independence from the operator.
2. **Receipt time is not capture time.** A receipt proves that a digest existed at the server when
   it was received.
3. **The onboard log is first committed after disarm.** Changes to it before that commitment are not
   detectable. When telemetry is damaged, decisions can rest on the onboard log alone.
4. **Data falsified before the collector is committed as received.** The same holds for whoever
   holds the collector key.
5. **One simulated flight controller.** Telemetry and onboard log come from the same source.
   Agreement between them shows consistent recording, not physical truth.
6. **Simulation only.** No real aircraft, no real radio link.

## Open findings in this commit

| ID | Finding | Effect | State |
|---|---|---|---|
| DG-AUD-02 | C4 builds the path of a segment from the `segment_id` in the signed checkpoint without checking that it stays inside the flight folder (`droneguard/integrity/verify.py`). | A checkpoint signed with the collector key can make the verifier read and hash a file outside the flight folder. Needs the collector key. | Open. A fix by SA is reported; not merged. |
| R12 | An invalid session grant is reported as a finding but does not invalidate later checkpoints one by one. | Segment results can stay VERIFIED while the session is not complete. | Open, Semester 2. |
| — | Flight identifiers have one-second resolution. | A start that fails in the same second as the next start collides. | Open; wait one second after a failed start. |
| — | Native Windows paths. | Reported by SM: `UNEXPECTED_EVIDENCE` caused by path separators on native Windows. Not reproduced here. Supported platform is Ubuntu 24.04, natively or under WSL2. | Open, **pending** verification. |
| — | Live clock-reference alert under load. | On a slow headless machine two `CLOCK_REFERENCE_UNAVAILABLE` alerts appeared on a clean Gazebo flight and cleared within about 120 ms. Not seen on the benchmark PC. | Observation; no change. |

## Differences from the evaluation protocol (Rev7)

All **pending** a recorded team decision. Described in full in the team's freeze decision sheet.

| # | Protocol | This commit |
|---|---|---|
| M1 | Receipt gate off in the core variants; anchoring compared separately. | Verified receipts are part of the integrity control in B1 and B3; B3 collection time needs on-time anchoring. |
| M2 | A missing trusted reference gives integrity Unknown. | Any segment that is not VERIFIED, including a missing receipt, gives integrity Failed and `INTEGRITY_FAILED`. |
| M3 | B2 is Inconclusive when the cross-log comparison cannot be made. | B2 decides from the available source. |
| M4 | Position-gap candidate 750 ms. | 750 ms inside the armed interval, 1500 ms at its two edges. |
| M5 | Compliant requires reconciled closure. | B3 requires coverage of the armed period; it does not require a verified session end for the rule decisions. |
| M6 | Finding names such as `SEGMENT_MODIFIED`, `SEGMENT_MISSING`. | `HASH_MISMATCH`, `MISSING_EVIDENCE` and the other codes in `interfaces/v0.4.0-a5/`. |
| M7 | Metrics over all scheduled instances; unsupported conclusive decisions (M7) is the primary metric. | `droneguard/evaluation/metrics.py` and the Evaluation view drop instances with unknown truth and have no M7. Development use only. |
| M8 | Sensor cross-check inside the onboard log is not assigned to a variant. | Runs with the cross-log control (B2, B3), altitude rule only. |
| M9 | — | Added on 8 December and not in Rev7: Home tolerances 1000 mm and 500 mm, reason code `HOME_REFERENCE_MISMATCH`, signing required by default. Near a window boundary (60 s) the time rule returns Inconclusive with `TIME_PRECISION`. |

## Evaluation and evidence

- Offline V5 adapter integrated at `083be0c`. Final validation pending.
- Independent ground-truth and evidence-sufficiency labels: **pending**.
- A real-clock flight inside the permitted window 18:00–21:00: **pending**. Outside the window the
  time rule was observed to give Violation.
- Live MAVLink signing tests MS1–MS4 on the recorder link: **pending**.
- Clean-clone reproduction was done on the machine that already had ArduPilot SITL. Reproduction by
  a second person on another machine: **pending**.
- Thresholds in the signed mission policy are provisional until the team freeze. The 3000 ms clock
  coverage limit is a constant in the code, not a signed policy value.
- `interfaces/v0.4.0-a5/` was written from the documents this code emits and has not been compared
  with the A4 interface package. **Pending.**
- The secret scan with Gitleaks reads added text lines of commits. Binary files (flight logs) are
  outside it and were checked separately by pattern search only.

## Additional Review — 9 December 2026

- Git history contains 208 commits, including 10 merges.
- 162 non-merge commits add text lines, matching the
  reported Gitleaks scan count.
- Matching counts support the scope explanation but do
  not prove complete security coverage.
- Binary files remain outside the text scan.
- Independent security approval remains pending.
- MQ confirmed 17/17 standalone scorer tests passed.
- Offline adapter integrated; final validation pending.

Supporting evidence:
A5_FZ_107_Gitleaks_Text_Scope.txt

## Independent intake manifest signing

The A3 file manifest records file names, sizes and
SHA-256 digests, but does not independently sign
or verify the intake manifest.

Signed checkpoints and server receipts are separate
implemented mechanisms and must not be confused
with independent intake manifest signing.
