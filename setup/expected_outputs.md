# DroneGuard A3 - Expected Outputs

## 1. ArduPilot SITL

Expected:
- SITL starts without a fatal error.
- MAVProxy receives vehicle heartbeats.
- Vehicle position and flight status are available.
- Flight logs are generated during the simulated flight.

## 2. Mission Planner

Expected:
- Connection through UDP port 14550.
- GPS position displayed on the map.
- Battery information and flight status displayed.

Observed:
The preliminary connection test was successful.

## 3. Telemetry Recorder

Expected:
- A new telemetry.jsonl file is created.
- HEARTBEAT messages are recorded.
- GLOBAL_POSITION_INT messages contain boot_ms,
  latitude, longitude and altitude.
- Ctrl+C closes the recording.

## 4. Timestamp Alignment

Input: A3-FZ-001 recorded flight.

Expected output files:
- alignment_summary.json
- matched_positions.csv

Observed reference results:
- Telemetry position records: 1547
- BIN position records: 2265
- Overlapping telemetry records: 1156
- Matched records: 881
- Unmatched within overlap: 275
- Records outside overlap: 391
- Overlap match rate: 76.211%
- Overall match rate: 56.949%
- Mean matched time difference: 25.019 ms
- Maximum matched time difference: 43.35 ms
- Maximum nearest difference within overlap: 34442.54 ms
- Matching tolerance: 150 ms

These values apply to the saved A3-FZ-001 flight.
New flights may produce different results.

A logging gap of approximately 68.90 seconds
was identified in the onboard position records.

Timestamp agreement does not prove physical
accuracy or evidence authenticity.

## 5. GRYPHON

Expected:
- Flight log extraction completes.
- An analysis file is generated.
- Flight modes and trajectory are displayed
  after applying the compatibility patch.

Observed:
- The original map initialization failed.
- The patched map opened successfully.
- The input BIN file hash remained unchanged.
- Complete terrain download was not verified.
- The session was stopped manually.

## 6. Validation Status

These outputs are based on preliminary tests
performed on 30 November 2026.

Formal baseline comparisons and clean installation
validation remain pending.

