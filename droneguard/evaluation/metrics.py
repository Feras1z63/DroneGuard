"""C10 - evaluation metrics. Denominators are fixed here, before any run:

  N    all scored (case, rule) instances of a variant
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
        rows = [i for i in instances if i["variant"] == variant and i["truth_breached"] is not None]
        nb = [i for i in rows if i["truth_breached"]]
        n0 = [i for i in rows if not i["truth_breached"]]
        count = lambda rs, o: sum(1 for i in rs if i["outcome"] == o)
        matrix = {("breached" if t else "not_breached"): {o: count([i for i in rows if i["truth_breached"] == t], o)
                                                         for o in OUTCOMES} for t in (True, False)}
        per_rule = {}
        for rule in ("altitude", "geofence", "operating_time"):
            rr = [i for i in rows if i["rule"] == rule]
            rb = [i for i in rr if i["truth_breached"]]
            per_rule[rule] = {"instances": len(rr), "false_compliance": rate(count(rb, "Compliant"), len(rb)),
                              "violation_detection": rate(count(rb, "Violation"), len(rb)),
                              "inconclusive": rate(count(rr, "Inconclusive"), len(rr))}
        out[variant] = {
            "instances": len(rows), "cases": len({i["case"] for i in rows}),
            "independent_parent_flights": len({i["parent"] for i in rows}),
            "false_compliance_rate": rate(count(nb, "Compliant"), len(nb)),
            "violation_detection_rate": rate(count(nb, "Violation"), len(nb)),
            "false_violation_rate": rate(count(n0, "Violation"), len(n0)),
            "inconclusive_decision_rate": rate(count(rows, "Inconclusive"), len(rows)),
            "decision_coverage": rate(count(rows, "Compliant") + count(rows, "Violation"), len(rows)),
            "insufficient_data": count(rows, "Insufficient data"), "confusion_matrix": matrix, "per_rule": per_rule}
    return out
