"""Draft semantic checks for DroneGuard A4.

Run only after structural validation.
These checks do not verify signatures, actual
file hashes, physical truth or evidence eligibility.
"""

from datetime import datetime

RULES = {"altitude", "geofence", "operating_time"}

CONCLUSIVE = {"compliant", "violation"}


def validate_bundle(doc):
    issues = []
    seen = set()

    for source in doc["sources"]:
        sid = source["source_id"]

        run_id, suffix = sid.split(":", 1)

        if run_id != doc["run_id"]:
            issues.append("SOURCE_RUN_MISMATCH")

        if sid in seen:
            issues.append("DUPLICATE_SOURCE_ID")

        seen.add(sid)

        source_type = suffix.split("-", 1)[0]

        if source_type != source["source_type"]:
            issues.append("SOURCE_TYPE_MISMATCH")

    return issues


def validate_decision(doc):
    issues = []

    results = doc["rule_results"]

    ids = [r["rule_id"] for r in results]

    if len(ids) != len(set(ids)):
        issues.append("DUPLICATE_RULE_RESULT")

    if set(ids) != RULES:
        issues.append("RULE_SET_MISMATCH")

    if doc["variant"] == "full":
        for rule in results:

            if rule["outcome"] not in CONCLUSIVE:
                continue

            states = rule["required_states"]

            if not states:
                issues.append("REQUIRED_STATES_EMPTY")

            elif any(
                s["status"] != "satisfied"
                for s in states
            ):
                issues.append("REQUIRED_STATE_UNSATISFIED")

    if doc["mission_result"]["outcome"] == "compliant":
        if any(
            r["outcome"] != "compliant"
            for r in results
        ):
            issues.append("MISSION_COMPLIANCE_CONFLICT")

    return issues


def validate_trust_state(doc):
    issues = []

    for state in doc["states"]:
        scope = state["scope"]

        if (
            state["status"] == "satisfied"
            and scope["kind"] == "unknown"
        ):
            issues.append("SATISFIED_WITH_UNKNOWN_SCOPE")

        indexes = scope.get("record_index_range")

        if indexes and indexes[0] > indexes[1]:
            issues.append("REVERSED_RECORD_RANGE")

        start = scope.get("from_utc")
        end = scope.get("to_utc")

        if start and end:
            if datetime.fromisoformat(start) > datetime.fromisoformat(end):
                issues.append("REVERSED_TIME_RANGE")

    return issues
