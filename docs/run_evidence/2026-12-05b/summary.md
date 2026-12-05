# Run evidence - 5 December 2026, increment 2 (development workspace)

Everything below was executed; nothing is estimated. Environment: cloud Linux workspace, 2 CPU cores,
no GPU; ArduCopter 4.6.3 SITL (commit 92b0cd78), real time (`--speedup 1`), 60 s checkpoints,
MAVLink 2 signing on. Code: branch `v5-dev` (local, not pushed).
**These are development runs on development data. They are not the independent pilot of the approved
evaluation protocol and must not be reported as research results.** Thresholds are provisional.

Files here: `experiments.jsonl` (one line per experiment flight), `evaluation.json` (all metrics, cases,
alert quality, overhead), `mavlink_signing_live.json`, `monitor_race.json`, `gazebo_smoke.json`,
`unit_tests.txt`, screenshots.

## 1. The RECORDING_TRUNCATED alert in flight F-20261205-164332 was a false positive

| Time (Riyadh) | Event |
|---|---|
| 16:43:37.710 | recording started |
| 16:43:45.714 | alert: `seg_000001` "file has 105837 bytes, 106065 were committed" |
| 16:44:37.719 | `seg_000001` finalized: 879,110 bytes, SHA-256 `f6b89de4c6a60fb0...`; receipt verified 10 ms later |
| 16:45:24.265 | first lab injection of that flight (on `seg_000002`) |

Nothing had been removed: the file went on growing to 879,110 bytes and C4 found it identical to its anchored
digest. Cause: the monitor read the file size first and the committed end second; the writer committed a block
(end 106,065) in between, so a stale size (105,837) was compared with a newer commitment. Fix: snapshot the
commitments first, then read the size (the writer only appends, so the size can then never be smaller unless
bytes were removed).

Reproduction (`tests/integration/monitor_race.py`, 90 s, 100 records/s, 2 s blocks, nothing removed):
old ordering 39 false truncations in 1,290,875 checks (45 block commits); fixed ordering 0 findings in 55,731
checks. Regression tests: `test_monitor_never_reports_a_recording_that_is_only_growing`,
`test_old_size_then_commitment_ordering_produces_false_truncation_and_the_fix_does_not`.

## 2. Deletion of committed evidence, before and after the checkpoint (flight F-20261205-174617, E-DEL)

| Injection | Finding raised by the detector | Phase | Latency | C4 after landing |
|---|---|---|---|---|
| committed block cut out of the open `seg_000002` | EVIDENCE_MODIFICATION_DETECTED, change `block_removed` | before checkpoint submission | 846 ms | FAILED_BEFORE_SUBMISSION |
| open `seg_000003` deleted | EVIDENCE_SEGMENT_MISSING | before checkpoint submission | 884 ms | FAILED_BEFORE_SUBMISSION |
| `seg_000005` deleted while its signed checkpoint was queued (server disconnected) | EVIDENCE_SEGMENT_MISSING | checkpoint signed, awaiting receipt | 246 ms | MISSING_EVIDENCE |
| anchored `seg_000004` deleted | EVIDENCE_SEGMENT_MISSING | after checkpoint submission | 181 ms | MISSING_EVIDENCE |
| checkpoint server disconnected | CHECKPOINT_SERVER_DISCONNECTED | - | 1,733 ms | - |

The two pre-submission cases also raised HASH_MISMATCH from the pre-submission re-hash, and their segments were
listed as `failed_before_submission` in the signed checkpoint. All five automated test outcomes: PASSED.
Final B3 decisions stayed Compliant on the remaining eligible evidence: no security alert became a rule violation.

## 3. Live alert quality

| Measure | Result |
|---|---|
| Security alerts in clean flights, current build | 0 in 8 flights (20.9 min recorded, 1,256 monitor cycles) |
| Security alerts in clean flights, all 16 stored (both builds) | 0 (46.9 min, 2,816 cycles) |
| Security alerts in Security Lab flights (9 flights) | 17 attributed to an injection made before them; 3 unattributed: the false positive of section 1 (old build) and the two Gazebo clock alerts explained below |
| Rule alerts, telemetry undisturbed | false 0/44 (flight, rule) instances without a breach; missed 0/16 with a breach |
| Rule alerts, telemetry forged / blacked out / clock tampered before the collector | false 2/12, missed 3/3 - expected: a live alert can only see the stream it is given; the final decisions are in section 5 |

The two Gazebo flights (section 7) each raised TIMESTAMP_INCONSISTENCY with no injection: the simulation ran at
about 0.57 of real time on this GPU-less machine, so the vehicle clock really did fall behind. The metric lists
them as unattributed; they are true detections of a slow simulation, not monitor errors.

## 4. Scenario objectives (judged from reference truth, not from the scenario name)

21 scenario flights: 19 ACHIEVED, 2 NOT_ACHIEVED - the two first-plan flights of the earlier increment:
F-20261205-161959 "altitude_violation" peaked at 118.5 m (no breach) and F-20261205-163009
"multiple_violations" breached neither altitude nor geofence. Both are now labelled NOT_ACHIEVED in the
Evaluation page and are scored by what actually happened. All 7 clean scenario flights of this increment achieved
their objective (peaks: altitude 132.4 / 132.3 m, geofence 174.9 / 176.4 m).

## 5. What the timing, coverage, quality and consistency checks add (B1 integrity-only vs B3)

| Experiment (flight) | What was done | Truth | B0 | B1 | B2 | B3 |
|---|---|---|---|---|---|---|
| E-TIME (F-175228) | vehicle clock started at 19:00, authorised clock 21:30 | R3 breached | Compliant (false) | Compliant (false) | Compliant (false) | Inconclusive - collection time Failed |
| E-COV + onboard log missing (copy of F-175451) | telemetry blacked out while above 120 m; onboard log absent | R1 breached | Insufficient data | Compliant (false) | Compliant (false) | Inconclusive - COVERAGE_INSUFFICIENT |
| E-QUAL (F-173805) | +100 m altitude step for 0.5 s forged before the collector (validly signed) | no breach | Compliant | Violation (false) | Violation (false) | Compliant - the stepped samples were rejected as implausible |
| E-CONS (F-175816) | plausible +100 m altitude ramp forged before the collector | no breach | Compliant | Violation (false) | Inconclusive | Inconclusive - SOURCE_CONFLICT |
| E-CONS-HIDE (F-180040) | telemetry altitude lowered 40 m during a real breach | R1 breached | Violation | Violation | Inconclusive | Inconclusive - SOURCE_CONFLICT |

In every one of these, all hashes, signatures and receipts verified: integrity alone could not tell them apart.
E-CONS-HIDE is the cost side: the consistency rule turned a detection that B1 made into Inconclusive.

All stored development data (25 live flights + 12 derived cases = 37 cases; 111 rule instances per variant):

| Variant | False compliance | Violation detection | False violation | Inconclusive | Decision coverage |
|---|---|---|---|---|---|
| A3 single-log (2 rules) | 3/19 | 16/19 | 0/51 | 0/70 | 70/70 |
| B0 rule-only | 4/28 | 21/28 | 0/83 | 3/111 | 102/111 |
| B1 integrity-only | 2/28 | 23/28 | 2/83 | 9/111 | 102/111 |
| B2 cross-log-only | 3/28 | 22/28 | 1/83 | 6/111 | 105/111 |
| B3 DroneGuard | 0/28 | 22/28 | 0/83 | 19/111 | 92/111 |

Five of B3's 19 Inconclusive results are the operating-time rule in the two Gazebo flights and their three
derived video cases (slow simulation here, section 7). Derived cases share a parent flight and are not
independent samples; the experiments were designed by the developer of the checks, which is why an independent
pilot is required before any of this is called a result.

Overhead, 94 checkpoints (medians): pre-submission hash 0.94 ms for about 0.98 MB, Ed25519 signing 0.17 ms,
submit-to-receipt round trip 4.6 ms, receipt verification 0.18 ms, checkpoint 1,441 bytes. Live rule alert
latency 97-105 ms (n = 18). Landing to final decision 18.8-29.1 s, median 19.5 s (n = 25).

## 6. MAVLink 2 signing on the live links (`mavlink_signing_live.json`, 11/11 cases as expected)

Accepted = the heartbeat on the independent control link shows the requested mode; rejected = no mode change and
no COMMAND_ACK in any of 3 attempts.

| Case | SERIAL2 (5763) | SERIAL1 evidence link (5762) |
|---|---|---|
| unsigned command | rejected | rejected |
| signed with a wrong key | rejected | rejected |
| signed with the provisioned key | accepted (50 ms) | accepted (50 ms) |
| exact replay of the accepted frame | rejected | - |
| valid key, timestamp older than the stream's last | rejected | - |
| valid key, new link id, timestamp 5 min old | rejected | - |
| valid signed command after the rejections | accepted | - |
| unsigned command on SERIAL0 (control link, MAVLink channel 0) | accepted - ArduPilot always trusts channel 0 | |

Telemetry before signing was set up: 150 and 6 frames, all unsigned. Afterwards: 4,127 valid on the evidence link.
Frames that did not verify afterwards: on SERIAL2, 28 unsigned HEARTBEATs from system 255 - the application's own
unsigned control-link heartbeat, forwarded by ArduPilot's routing; on the evidence link one such heartbeat and one
unsigned vehicle frame at connection. The recorder classifies every frame, and B1/B3 use only `valid` ones.
Limits confirmed: the control link is not protected by signing; signing is a shared secret, not Ed25519, no encryption.

## 7. Gazebo backend, run here with Gazebo Harmonic 8.10 (conda-forge build), unchanged ArduPilotPlugin, headless software rendering

| Check | Result |
|---|---|
| Start through the application (Gazebo server, SITL `--model JSON`, signing, recorder, camera bridge) | READY after 71 s; "ENABLED - incoming frames verified" |
| Camera topic | found automatically: `/world/iris_runway/model/iris_with_gimbal/model/gimbal/link/pitch_link/sensor/camera/image`, 640x480 |
| Flight F-20261205-183033 | arm, take off to 10 m, hover, land; COMPLETED |
| Video evidence | 4 video segments (4.4-8.0 MB), each in the same signed checkpoint as its telemetry segment, receipts on_time |
| Lab: one byte changed in the open video segment | EVIDENCE_MODIFICATION_DETECTED (video) after 428 ms, before checkpoint; segment `failed_before_submission`; C4 FAILED_BEFORE_SUBMISSION; other 3 video segments VERIFIED |
| Offline video cases on that flight | one frame cut out -> HASH_MISMATCH; one byte changed -> HASH_MISMATCH; segment deleted -> MISSING_EVIDENCE (all PASSED) |
| Monitor cost with video | 225 cycles, longest 20.9 ms |
| Interface-driven session F-20261205-183606 (HTTP API + headless browser) | live camera picture in the Camera card (`ui_gazebo_live_flight.png`), no console errors; video 3/4 verified after a lab change; "Shut down" left no process behind |
| Recorded frame | `gazebo_recorded_frame_847.jpg` - a real render (runway, horizon), frame comment carries index and simulation time |

Not verified here, to be checked on the benchmark PC: the Gazebo 3D window, GPU rendering (D3D12), the OSRF
packages and `scripts/setup_gazebo_harmonic.sh`, real-time factor (here about 0.57, which is why R3 is
Inconclusive in these two flights), `--start-time` at 21:30 with the JSON model, the Windows shortcut.

## 8. Unit tests

48 passed (`unit_tests.txt`): 23 from increment 1 plus pre-submission deletion, lab isolation guards, the
no-alert-emission check of lab code, the pre-collector tap, clock monitor, plausibility, scenario objectives,
alert quality, video evidence (5) and C9 adapters against the A4-18-SM fixtures (5).
