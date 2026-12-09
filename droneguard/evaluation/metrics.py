"""C10 - evaluation metrics. Denominators are fixed here, before any run:

  N    all supplied (case, rule) instances of a variant; not a frozen schedule
  N_B  instances whose reference truth is "rule breached";  N_0 = instances with no breach
  False Compliance Rate    (M3) = truth breached and outcome Compliant        / N_B
  Violation Detection Rate      = truth breached and outcome Violation        / N_B
  False Violation Rate     (M4) = truth not breached and outcome Violation    / N_0
  Inconclusive Decision Rate (M5) = outcome Inconclusive                      / N
  Decision Coverage        (M6) = outcome Compliant or Violation              / N
"Insufficient data" and "N/A" are reported separately and are never counted as Compliant or
as Inconclusive. A zero denominator is reported as null (N/A). Derived cases stay with their
parent flight and are not independent samples.
"""
from __future__ import annotations

OUTCOMES = ("Compliant", "Violation", "Inconclusive", "Insufficient data", "N/A")


def rate(num: int, den: int) -> dict:
    return {"numerator": num, "denominator": den, "value": round(num / den, 4) if den else None}


def score(instances: list[dict]) -> dict:
    """instances: {case, parent, kind, variant, rule, truth_breached (bool), outcome}."""
    out = {}
    for variant in sorted({i["variant"] for i in instances}):
        rows = [i for i in instances if i["variant"] == variant]
        nb = [i for i in rows if i["truth_breached"] is True]
        n0 = [i for i in rows if i["truth_breached"] is False]
        count = lambda rs, o: sum(1 for i in rs if i["outcome"] == o)
        matrix = {("breached" if t else "not_breached"): {o: count([i for i in rows if i["truth_breached"] == t], o)
                                                         for o in OUTCOMES} for t in (True, False)}
        per_rule = {}
        for rule in ("altitude", "geofence", "operating_time"):
            rr = [i for i in rows if i["rule"] == rule]
            rb = [i for i in rr if i["truth_breached"] is True]
            per_rule[rule] = {"instances": len(rr), "false_compliance": rate(count(rb, "Compliant"), len(rb)),
                              "violation_detection": rate(count(rb, "Violation"), len(rb)),
                              "inconclusive": rate(count(rr, "Inconclusive"), len(rr))}
        out[variant] = {
            "instances": len(rows), "truth_unknown": len(rows) - len(nb) - len(n0), "cases": len({i["case"] for i in rows}),
            "independent_parent_flights": len({i["parent"] for i in rows}),
            "false_compliance_rate": rate(count(nb, "Compliant"), len(nb)),
            "violation_detection_rate": rate(count(nb, "Violation"), len(nb)),
            "false_violation_rate": rate(count(n0, "Violation"), len(n0)),
            "inconclusive_decision_rate": rate(count(rows, "Inconclusive"), len(rows)),
            "decision_coverage": rate(count(rows, "Compliant") + count(rows, "Violation"), len(rows)),
            "insufficient_data": count(rows, "Insufficient data"), "confusion_matrix": matrix, "per_rule": per_rule}
    return out


# ---------------------------------------------------------------- alert quality (live alerts)
def alert_quality(flights: list[dict], consequences: dict) -> dict:
    """False-alarm and miss counts of the live alerts, with fixed denominators.

    flights: {flight_id, lab_mode, truth {rule: bool}, rule_alerts [..], security_alerts [..],
              injections [{action, injected_utc_ms}], monitor_cycles, recording_ms, forged (bool)}

    Security alerts
      clean flight        a flight not started in Security Lab mode: nothing was injected, so every
                          security alert in it is a false alarm.
                          False alarms per clean flight, and per commitment-monitor cycle (each cycle
                          re-verifies every committed segment once).
      lab flight          an alert is attributed when an injection made before it can cause that alert
                          type (table lab.inject.CONSEQUENCES); otherwise it is unattributed and
                          counted as a false alarm.
    Rule alerts (provisional live alerts), per (flight, rule) instance with reference truth
      false alert         alert raised for a rule the reference says was not breached   / instances not breached
      missed alert        no alert for a rule the reference says was breached           / instances breached
      Flights whose telemetry was forged or blacked out before the collector are listed separately:
      a live alert computed from forged telemetry is expected to be wrong and is not a monitor fault.
    """
    clean = [f for f in flights if not f["lab_mode"]]
    lab = [f for f in flights if f["lab_mode"]]
    raised = lambda f: [a for a in f["security_alerts"] if a.get("status") != "resolved"]
    false_clean = [dict(flight_id=f["flight_id"], alert=a["alert"], detail=a.get("detail")) for f in clean for a in raised(f)]
    attributed, unattributed = 0, []
    for f in lab:
        for a in raised(f):
            t = a.get("t_utc_ms") or a.get("detected_utc_ms") or 0
            if any(i["injected_utc_ms"] <= t and a["alert"] in consequences.get(i["action"], ()) for i in f["injections"]):
                attributed += 1
            else:
                unattributed.append(dict(flight_id=f["flight_id"], alert=a["alert"], detail=a.get("detail")))
    cycles = sum(f.get("monitor_cycles") or 0 for f in clean)
    minutes = sum(f.get("recording_ms") or 0 for f in clean) / 60000
    out = {"security": {
        "clean_flights": len(clean), "clean_recording_minutes": round(minutes, 1), "clean_monitor_cycles": cycles,
        "false_alarms_in_clean_flights": len(false_clean), "false_alarm_list": false_clean,
        "false_alarms_per_clean_flight": rate(len(false_clean), len(clean)),
        "false_alarms_per_monitor_cycle": rate(len(false_clean), cycles),
        "lab_flights": len(lab), "lab_alerts_attributed_to_an_injection": attributed,
        "lab_alerts_unattributed": len(unattributed), "lab_unattributed_list": unattributed}}
    rows = {"undisturbed": {"nb": 0, "n0": 0, "false": [], "missed": []},
            "telemetry_disturbed_before_collector": {"nb": 0, "n0": 0, "false": [], "missed": []}}
    for f in flights:
        bucket = rows["telemetry_disturbed_before_collector" if f.get("forged") else "undisturbed"]
        alerted = {a["rule"] for a in f["rule_alerts"]}
        for rule, breached in (f["truth"] or {}).items():
            if breached is None:
                continue
            if breached:
                bucket["nb"] += 1
                if rule not in alerted:
                    bucket["missed"].append(f"{f['flight_id']}:{rule}")
            else:
                bucket["n0"] += 1
                if rule in alerted:
                    bucket["false"].append(f"{f['flight_id']}:{rule}")
    out["rule"] = {k: {"false_alert_rate": rate(len(v["false"]), v["n0"]), "missed_alert_rate": rate(len(v["missed"]), v["nb"]),
                       "false_alerts": v["false"], "missed_alerts": v["missed"]} for k, v in rows.items()}
    return out
