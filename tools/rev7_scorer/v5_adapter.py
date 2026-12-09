"""Capture verified V5 decisions, then score against independent A5 labels."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

from rev7_metrics import RULES, join_schedule, score_rules, truth


VARIANTS = ("B0", "B1", "B2", "B3")
OUTCOMES = {
    "Compliant": "C",
    "Violation": "V",
    "Inconclusive": "I",
    "Insufficient data": "D",
    "Execution failure": "E",
}
KEYS = ("case_id", "parent_id", "rule_id")
CASE_MAP_FIELDS = ("case_id", "parent_id", "v5_flight_id", "evidence_dir",
                   "report_path", "report_sha256")
CAPTURE_SCHEMA = "droneguard.rev7.v5_capture/1"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_verified(path, expected_digest, description):
    data = path.read_bytes()
    digest = sha256(data)
    if digest != expected_digest.lower():
        raise ValueError(f"{description} SHA-256 missing or mismatched")
    return data


def read_table(data, required, aliases=None):
    """Find the canonical header, including below the Rule Labels sheet preamble."""
    aliases = aliases or {}
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    for values in reader:
        header = [aliases.get(value.strip(), value.strip()) for value in values]
        if set(required).issubset(header):
            if any(header.count(name) != 1 for name in required):
                raise ValueError("Duplicate required column")
            columns = {name: header.index(name) for name in required}
            break
    else:
        raise ValueError(f"Missing required columns: {', '.join(required)}")

    rows = []
    for values in reader:
        row = {name: values[index].strip() if index < len(values) else "" for name, index in columns.items()}
        if any(row.values()):
            rows.append(row)
    return rows


def index_by(rows, fields):
    indexed = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if not all(key) or key in indexed:
            raise ValueError(f"Missing or duplicate key: {key}")
        indexed[key] = row
    return indexed


def reference_label(value):
    values = {"breach": "true", "no breach": "false"}
    token = value.lower()
    return truth(values.get(token, token))


def support_label(value):
    return truth(value.lower() or "unknown")


def read_reports(mapping, root):
    reports, hashes, evidence_dirs = {}, {}, set()
    for (case_id,), row in mapping.items():
        parent = mapping.get((f"A5-{row['parent_id']}",))
        if parent is None or (row["report_path"] and row["v5_flight_id"] != parent["v5_flight_id"]):
            raise ValueError(f"V5 parent flight ID mismatch for {case_id}")
        if not row["report_path"]:
            if row["report_sha256"]:
                raise ValueError(f"Report SHA-256 supplied without a report for {case_id}")
            continue
        data = read_verified(root / row["report_path"], row["report_sha256"], f"V5 report for {case_id}")
        report = json.loads(data)
        identity = (row["v5_flight_id"], row["evidence_dir"])
        if not all(identity) or identity != (report.get("flight_id"), report.get("evidence_dir")):
            raise ValueError(f"V5 report identity mismatch for {case_id}")
        if identity in evidence_dirs:
            raise ValueError(f"V5 evidence directory reused for {case_id}")
        if report.get("schema") != "droneguard.flight_report/0.4.0-a5":
            raise ValueError(f"Unexpected V5 report schema for {case_id}")
        evidence_dirs.add(identity)
        reports[case_id] = report["decisions"]
        hashes[case_id] = sha256(data)
    return reports, hashes


def read_schedule(path, expected_digest):
    rows = read_table(read_verified(path, expected_digest, "Frozen schedule"), KEYS)
    scheduled = index_by(rows, ("case_id", "rule_id"))
    parents = {}
    for row in rows:
        case, parent = row["case_id"], row["parent_id"]
        if not parent or parents.setdefault(case, parent) != parent:
            raise ValueError(f"Missing or inconsistent scheduled parent for {case}")
    if not parents or set(scheduled) != {(case, rule) for case in parents for rule in RULES}:
        raise ValueError("Each scheduled case must contain all three rule IDs")
    for case, parent in parents.items():
        if parents.get(f"A5-{parent}") != parent:
            raise ValueError(f"Missing primary case in frozen schedule for {case}")
    return [
        {**row, "rule": row["rule_id"], "truth_case_id": f"A5-{row['parent_id']}", "supported": True}
        for row in rows
    ], parents


def capture(schedule_path, schedule_sha, case_map_path, out_path):
    schedule, parents = read_schedule(schedule_path, schedule_sha)
    case_map = case_map_path.read_bytes()
    mapping = index_by(read_table(case_map, CASE_MAP_FIELDS), ("case_id",))
    if {(case,): parent for case, parent in parents.items()} != {
        key: row["parent_id"] for key, row in mapping.items()
    }:
        raise ValueError("Case map must match the frozen cases and parents")

    reports, hashes = read_reports(mapping, case_map_path.parent)
    variants = {}
    for variant in VARIANTS:
        outputs = []
        for row in schedule:
            case_id, rule = row["case_id"], row["rule_id"]
            decision = reports.get(case_id, {}).get(variant, {}).get("rules", {}).get(rule)
            if decision is None:
                continue
            outcome = decision["outcome"]
            if outcome not in OUTCOMES:
                raise ValueError(f"Unexpected outcome {outcome!r} for {case_id}/{variant}/{rule}")
            outputs.append({"case_id": case_id, "rule": rule, "outcome": OUTCOMES[outcome],
                            "reason_code": decision.get("reason_code")})
        variants[variant] = outputs

    return save(out_path, {"schema": CAPTURE_SCHEMA, "schedule_sha256": schedule_sha.lower(),
                           "case_map_sha256": sha256(case_map), "report_sha256": hashes,
                           "outputs": variants})


def score(schedule_path, schedule_sha, capture_path, capture_sha, truth_path, support_path, out_path):
    schedule, _ = read_schedule(schedule_path, schedule_sha)
    captured = json.loads(read_verified(capture_path, capture_sha, "Captured output"))
    if captured["schema"] != CAPTURE_SCHEMA or captured["schedule_sha256"] != schedule_sha.lower():
        raise ValueError("Captured output does not match the frozen schedule")
    if set(captured["outputs"]) != set(VARIANTS):
        raise ValueError("Captured output must cover B0–B3")

    truth_bytes = truth_path.read_bytes()
    support_bytes = support_path.read_bytes()
    truth_keys = index_by(read_table(truth_bytes, (*KEYS, "truth_breach"), {"Ground truth": "truth_breach"}),
                          ("case_id", "rule_id"))
    support_keys = index_by(read_table(support_bytes, (*KEYS, "truth_case_id", "support_c", "support_v")),
                            ("case_id", "rule_id"))
    if set(support_keys) != {(row["case_id"], row["rule_id"]) for row in schedule}:
        raise ValueError("Evidence sufficiency must match the frozen case and rule keys")
    if set(truth_keys) != {(row["truth_case_id"], row["rule_id"]) for row in schedule}:
        raise ValueError("Ground Truth must match the frozen primary case and rule keys")

    labels = []
    for row in schedule:
        case_id, parent, rule, truth_id = (row[name] for name in (*KEYS, "truth_case_id"))
        support = support_keys[case_id, rule]
        ref = truth_keys[truth_id, rule]
        if support["truth_case_id"] != truth_id or support["parent_id"] != parent or ref["parent_id"] != parent:
            raise ValueError(f"Ground Truth parent or rule mismatch for {case_id}/{rule}")
        labels.append({**row, "truth_breach": reference_label(ref["truth_breach"]),
                       "support_c": support_label(support["support_c"]),
                       "support_v": support_label(support["support_v"])})

    hashes = captured["report_sha256"]
    variants = {}
    for variant, outputs in captured["outputs"].items():
        reasons = {(row["case_id"], row["rule"]): row["reason_code"] for row in outputs}
        joined = join_schedule(schedule, outputs, labels)
        variants[variant] = {
            "metrics": score_rules(joined),
            "per_rule": {rule: score_rules([row for row in joined if row["rule"] == rule]) for rule in RULES},
            "decisions": [
                {name: row[name] for name in (*KEYS, "truth_case_id", "outcome")} | {
                    "reason_code": reasons.get((row["case_id"], row["rule_id"])),
                    "report_sha256": hashes.get(row["case_id"]),
                }
                for row in joined
            ],
        }
    result = {
        "variants": variants,
        "report_sha256": hashes,
        "evaluator_input_sha256": {"schedule": schedule_sha.lower(), "capture": capture_sha.lower(),
                                   "case_map": captured["case_map_sha256"], "ground_truth": sha256(truth_bytes),
                                   "sufficiency": sha256(support_bytes)},
    }
    save(out_path, result)
    return result


def save(path, value):
    data = (json.dumps(value, indent=2) + "\n").encode("utf-8")
    with path.open("xb") as stream:
        stream.write(data)
    return sha256(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    capture_args = commands.add_parser("capture")
    score_args = commands.add_parser("score")
    for command in (capture_args, score_args):
        command.add_argument("--schedule", type=Path, required=True)
        command.add_argument("--schedule-sha256", required=True)
        command.add_argument("--out", type=Path, required=True)
    capture_args.add_argument("--case-map", type=Path, required=True)
    score_args.add_argument("--capture", type=Path, required=True)
    score_args.add_argument("--capture-sha256", required=True)
    score_args.add_argument("--ground-truth", type=Path, required=True)
    score_args.add_argument("--sufficiency", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "capture":
            print(capture(args.schedule, args.schedule_sha256, args.case_map, args.out))
        else:
            score(args.schedule, args.schedule_sha256, args.capture, args.capture_sha256,
                  args.ground_truth, args.sufficiency, args.out)
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
