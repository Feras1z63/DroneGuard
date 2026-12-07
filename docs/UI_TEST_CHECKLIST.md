# DroneGuard V5 - hands-on interface test (to be done by a person, in a browser)

Automated checks drive the HTTP API and a headless browser; they do not replace a person using the
interface. Use this list on the benchmark PC, tick each line and note anything unexpected.
Tester: ________  Date: ________  Build (`git rev-parse --short HEAD`): ________  Backend: SITL / Gazebo

## A. Start-up
| # | Do | Expect | OK? / note |
|---|---|---|---|
| A1 | Double-click the "DroneGuard V5" shortcut | No terminal window; the interface opens in the browser within ~10 s | |
| A2 | Look at the header | State IDLE; clocks running; "Shut down" button present | |
| A3 | Simulation card | Backend selector; the line under it says whether Gazebo is ready | |

## B. Manual flight (simulation clock 19:00)
| # | Do | Expect | OK? / note |
|---|---|---|---|
| B1 | Start simulation | INITIALIZING -> CONNECTING -> READY in under 2 min; "MAVLink link: ENABLED - incoming frames verified" | |
| B2 | Arm, Take off 30 m | ARMED -> TAKING_OFF -> IN_FLIGHT; altitude chart climbs to ~30 m | |
| B3 | Forward / Left / Right / Backward / Ascend / Descend | Track on the map moves the right way; "Confirmed by vehicle" line updates | |
| B4 | Go to N 60, E 0, altitude 30 | Track goes north ~60 m and stops | |
| B5 | Hold, then Return to Home, then Land | Mode changes shown; LANDING; after touchdown FINALIZING -> VERIFYING -> COMPLETED | |
| B6 | Verification & Decisions page | Opens by itself; three rule cards Compliant; all segments VERIFIED | |

## C. Alerts
| # | Do | Expect | OK? / note |
|---|---|---|---|
| C1 | New session; Take off to 135 m | Red ALTITUDE VIOLATION banner within ~1 s of crossing 120 m; one alert card (not one per sample); tick "alarm sound" to hear it | |
| C2 | Descend below 119 m | Alert becomes "resolved" with duration and peak | |
| C3 | Tick "Allow manual guided flight to cross the fence", new session, fly 170 m north | GEOFENCE VIOLATION alert; drone marker turns red outside the dashed circle | |
| C4 | Session with "Simulation clock 21:30", arm | OPERATING-TIME VIOLATION alert labelled "simulation clock" | |
| C5 | After each landing | Final decision matches: Violation for the breached rule; alert text says "provisional" | |

## D. Evidence Security page (during any flight)
| # | Do | Expect | OK? / note |
|---|---|---|---|
| D1 | Watch "Recording now" | Countdown from 60 s; committed blocks and bytes grow; block hash changes every ~2 s | |
| D2 | When the countdown reaches 0 | New row: checkpoint digest, Ed25519 signature, "receipt verified", "on_time" | |
| D3 | Click "inspect" on a row | Full SHA-256 values, previous checkpoint digest, receipt digest and server key | |
| D4 | Anywhere | No `Hash=0` / `Signature=1` style values | |

## E. Security Lab (tick "Security Lab session" before Start simulation; take off and hover)
| # | Do | Expect | OK? / note |
|---|---|---|---|
| E1 | In a normal (non-lab) session press any lab button | Refused with a message; nothing changes | |
| E2 | Modify committed bytes | Within ~1 s: SECURITY ALERT - EVIDENCE MODIFICATION DETECTED, "before checkpoint submission"; lab table shows PASSED and "Detected by: continuous commitment monitor" | |
| E3 | Delete a committed block (wait ~10 s into a segment) | EVIDENCE MODIFICATION DETECTED with "block ... was removed"; PASSED | |
| E4 | Delete the segment being recorded | EVIDENCE SEGMENT MISSING, before checkpoint; at the next checkpoint the segment shows "FAILED before submission" | |
| E5 | Disconnect checkpoint server; wait for the countdown to pass 0; Delete a segment awaiting its receipt; Reconnect | CHECKPOINT SERVER DISCONNECTED within ~5 s; then EVIDENCE SEGMENT MISSING "checkpoint signed awaiting receipt"; after reconnect the queued checkpoints get receipts marked after_reconnect | |
| E6 | Delete an anchored segment | EVIDENCE SEGMENT MISSING, "after checkpoint submission" | |
| E7 | Forge +100 m altitude step | Brief provisional ALTITUDE alert; no integrity alert; final decision for altitude is NOT Violation | |
| E8 | Land; Verification page | Affected segments FAILED_BEFORE_SUBMISSION / MISSING_EVIDENCE; rule cards explain what was excluded; no security alert was turned into a rule violation | |
| E9 | Offline case on a finished flight: "L0 - one altitude field ..." | Test outcome PASSED (HASH_MISMATCH); the original flight in Flight History is unchanged (Re-verify still VERIFIED) | |

## F. Evaluation and history
| # | Do | Expect | OK? / note |
|---|---|---|---|
| F1 | Evaluation page | Rates shown with numerator / denominator; "Live alert quality" card; scenario objective column | |
| F2 | Flight History: Open and "Re-verify (stored evidence)" | Report opens. Re-verification shows where the receipts came from (live server export, or signed receipts kept with the evidence if the server does not answer), is saved as a new file under `reports/reverification/`, and leaves the original report unchanged. A flight recorded before the session-end binding (P1) re-verifies with end UNBOUND and session incomplete; its segments keep their results | |
| F2b | Stop / reset after a completed flight | State IDLE; header shows no flight ID and no MAVLink status; the report on the Verification page is labelled as the stored report of the last completed flight | |
| F2c | Start simulation, then start an automated mission | Flight History shows the mission scenario, not "manual" | |
| F3 | Shut down | Page says DroneGuard has been shut down; `wsl.exe` no longer shows arducopter / python (Task Manager) | |

## G. Gazebo sessions
Use the table in `docs/GAZEBO_INTEGRATION.md` (G1-G12).
