"""Join saved V5 decisions to independent A5 evaluator tables after output capture."""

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


def sha256(data):
    return hashlib.sha256(data).hexdigest()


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
            continue
        data = (root / row["report_path"]).read_bytes()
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


def score_outputs(ground_truth, sufficiency, case_map, root):
    truth_keys = index_by(ground_truth, ("case_id", "rule_id"))
    support_keys = index_by(sufficiency, ("case_id", "rule_id"))
    mapping = index_by(case_map, ("case_id",))
    expected_cases = {(case_id,) for case_id, _ in support_keys}
    if not expected_cases or set(mapping) != expected_cases:
        raise ValueError("Case map must cover exactly the cases in the sufficiency ledger")
    if set(support_keys) != {(case_id, rule) for (case_id,) in expected_cases for rule in RULES}:
        raise ValueError("Each scheduled case must contain all three rule IDs")

    schedule, labels = [], []
    for (case_id, rule), support in support_keys.items():
        truth_id = support["truth_case_id"]
        ref = truth_keys.get((truth_id, rule))
        parent = support["parent_id"]
        if (
            not parent or ref is None or ref["parent_id"] != parent
            or mapping[(case_id,)]["parent_id"] != parent
            or truth_id != f"A5-{parent}"
        ):
            raise ValueError(f"Ground Truth parent or rule mismatch for {case_id}/{rule}")
        identity = {"case_id": case_id, "parent_id": parent, "rule_id": rule,
                    "rule": rule, "truth_case_id": truth_id}
        schedule.append({**identity, "supported": True})
        labels.append({**identity, "truth_breach": reference_label(ref["truth_breach"]),
                       "support_c": support_label(support["support_c"]),
                       "support_v": support_label(support["support_v"])})

    reports, hashes = read_reports(mapping, root)
    variants = {}
    for variant in VARIANTS:
        outputs, reasons = [], {}
        for case_id, rule in support_keys:
            decision = reports.get(case_id, {}).get(variant, {}).get("rules", {}).get(rule)
            if decision is None:
                continue
            outcome = decision["outcome"]
            if outcome not in OUTCOMES:
                raise ValueError(f"Unexpected outcome {outcome!r} for {case_id}/{variant}/{rule}")
            outputs.append({"case_id": case_id, "rule": rule, "outcome": OUTCOMES[outcome]})
            reasons[case_id, rule] = decision.get("reason_code")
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
    return {"variants": variants, "report_sha256": hashes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ground-truth", type=Path, required=True)
    parser.add_argument("--sufficiency", type=Path, required=True)
    parser.add_argument("--case-map", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        ground = args.ground_truth.read_bytes()
        support = args.sufficiency.read_bytes()
        mapping = args.case_map.read_bytes()
        result = score_outputs(
            read_table(ground, (*KEYS, "truth_breach"), {"Ground truth": "truth_breach"}),
            read_table(support, (*KEYS, "truth_case_id", "support_c", "support_v")),
            read_table(mapping, ("case_id", "parent_id", "v5_flight_id", "evidence_dir", "report_path")),
            args.case_map.parent,
        )
        result["evaluator_input_sha256"] = {"ground_truth": sha256(ground), "sufficiency": sha256(support),
                                             "case_map": sha256(mapping)}
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(result, stream, indent=2)
            stream.write("\n")
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
