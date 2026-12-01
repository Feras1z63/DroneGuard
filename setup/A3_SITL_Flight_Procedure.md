# DroneGuard A3 SITL flight procedure

Use Feras's benchmark PC and ArduCopter 4.6.3 (92b0cd78). Use the frozen test-case table and record the exact baseline parameter commit loaded. Before each simulated flight, confirm the Home coordinates and altitude, connect Mission Planner, and start a separate telemetry recording.

## TC1 Normal flight
Between 18:00 and 21:00 Riyadh time, arm in Guided, take off, and hold at a low altitude such as 30 m over Home. Stay inside the approved 150 m radius and below the 120 m ceiling. Land, wait for disarm, and save both logs.

## TC2 Altitude breach
Between 18:00 and 21:00 Riyadh time, use the approved test configuration in SITL. Arm in Guided, take off over Home toward the 150 m target in the case table, keep horizontal displacement within the fence radius, then land and disarm. Record the observed alert and verify the crossing using SIM.

## TC3 Geofence breach
Between 18:00 and 21:00 Riyadh time, arm in Guided and take off to a height below 120 m. Use an approved waypoint outside the 150 m Home radius in SITL. Once SIM records the crossing, return inside the boundary, land, and disarm. Record the observed alert.

## TC4 Time-window breach
After 21:00 Riyadh time, arm in Guided and fly the same low hover as TC1. Keep altitude and distance inside the approved bounds. Land and disarm. Record takeoff and landing using the test clock and capture the time zone. SIM TimeUS is boot-relative.

## TC5 Evidence handoff
Use the approved TC2 source records. Preserve the originals and their hashes. Record the source and derived artifacts separately in the manifest when Saleh provides them.

## After each flight
Close the telemetry recording and let the simulator flush the onboard log. Save the .BIN and .tlog under the case ID and record each original filename, size and SHA-256. Record Home from that flight before running a3_sim_ground_truth.py. Use a3_file_manifest.py with the case ID, a new CSV output path and the input log paths. Keep the SIM results separate from the baseline inputs.
