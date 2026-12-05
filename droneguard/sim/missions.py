"""Predefined simulation missions (flight plans only).

Expected outcomes are NOT stored here: they belong to the evaluation layer and come from the
simulation reference truth. Steps: takeoff(alt), goto(north_m, east_m, alt_m), hold(seconds), land.
`sim_local_time` is the declared simulation clock (Asia/Riyadh) the scenario is designed for.
"""
SCENARIOS = {
    "normal": {"title": "Normal mission", "sim_local_time": "19:00",
               "steps": [("takeoff", 30), ("goto", 60, 0, 30), ("hold", 8), ("goto", 0, 0, 30), ("land",)]},
    # Take-off straight to 135 m (as A3 TC2 did): with the approved parameters ArduCopter stops a guided
    # climb 2 m below the fence, but a take-off target is not limited.
    "altitude_violation": {"title": "Altitude violation (take off to 135 m)", "sim_local_time": "19:00",
                           "steps": [("takeoff", 135), ("hold", 8), ("goto", 0, 0, 30), ("land",)]},
    "geofence_violation": {"title": "Geofence violation (170 m from Home)", "sim_local_time": "19:00",
                           "fence_crossing": True,
                           "steps": [("takeoff", 30), ("goto", 170, 0, 30), ("hold", 5), ("goto", 0, 0, 30), ("land",)]},
    "time_violation": {"title": "Operating-time violation (flight at 21:30)", "sim_local_time": "21:30",
                       "steps": [("takeoff", 30), ("goto", 60, 0, 30), ("hold", 8), ("goto", 0, 0, 30), ("land",)]},
    "multiple_violations": {"title": "Multiple violations (altitude, geofence, time)", "sim_local_time": "21:30", "fence_crossing": True,
                            "steps": [("takeoff", 135), ("hold", 5), ("goto", 170, 0, 60),
                                      ("hold", 5), ("goto", 0, 0, 30), ("land",)]},
}


def run_mission(vehicle, scenario_id: str, log) -> None:
    """Execute a flight plan with confirmation of every step; raises if a step cannot be confirmed."""
    plan = SCENARIOS[scenario_id]
    for step in plan["steps"]:
        log(f"mission step: {step}")
        if step[0] == "takeoff":
            vehicle.takeoff(step[1])
        elif step[0] == "goto":
            n0, e0 = vehicle.local()
            dist = ((step[1] - n0) ** 2 + (step[2] - e0) ** 2) ** 0.5
            climb = abs(step[3] - (vehicle.s["rel_alt"] or 0))
            vehicle.goto(step[1], step[2], step[3])
            vehicle.wait_arrived(dist / 4 + climb / 1.2 + 30)
        elif step[0] == "hold":
            vehicle.hold()
            import time
            time.sleep(step[1])
        elif step[0] == "land":
            vehicle.land()
