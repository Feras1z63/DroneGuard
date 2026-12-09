"""Map C9 report outputs to explicitly scheduled Rev7 cases.

AI-assisted implementation for SM integration review.
Does not access evaluator truth or support labels.
"""

DECISIONS = {
    "compliant": "C",
    "violation": "V",
    "insufficient_data": "D",
}

SUPPORTED_RULES = {"altitude", "geofence"}


def single_log_outputs(report, binding):
    required = (
        "case_id", "parent_id", "flight_id", "evidence_dir"
    )

    for field in required:
        if not isinstance(binding.get(field), str) or not binding[field].strip():
            raise ValueError(f"Missing case binding: {field}")

    for field in ("flight_id", "evidence_dir"):
        if report.get(field) != binding[field]:
            raise ValueError(f"Report binding mismatch: {field}")

    entry = (
        report.get("baselines", {})
        .get("c9", {})
        .get("single_log_check")
    )

    if not entry:
        return []

    status = entry.get("execution_status")

    if status in ("failed", "unavailable"):
        if "result" in entry:
            raise ValueError("Unexpected result for unsuccessful execution")
        return []

    if status != "completed":
        raise ValueError("Unknown execution status")

    result = entry["result"]

    if result["baseline"]["name"] != "single_log_check":
        raise ValueError("Unexpected baseline")

    rows = []
    seen = set()

    for row in result["rule_outputs"]:
        kind = row["output_kind"]
        rule = row.get("rule_id")

        if kind == "not_applicable" and rule in SUPPORTED_RULES:
            raise ValueError("Unexpected NA for supported rule")

        if kind != "decision":
            continue

        if rule not in SUPPORTED_RULES or rule in seen:
            raise ValueError("Invalid or duplicate decision rule")

        seen.add(rule)

        rows.append({
            "case_id": binding["case_id"],
            "parent_id": binding["parent_id"],
            "rule": rule,
            "outcome": DECISIONS[row["baseline_decision"]],
            "run_id": result["run_id"],
            "result_id": result["result_id"],
        })

    return rows
