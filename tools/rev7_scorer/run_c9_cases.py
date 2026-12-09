"""C9 evaluation runner.
AI-assisted implementation for SM integration review.
Capture baseline outputs before opening evaluator labels.
"""

import argparse
import hashlib
import json
from pathlib import Path

from c9_case_adapter import single_log_outputs
from rev7_metrics import join_schedule, score_rules


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_hashed(path, *, expected_digest=None, mismatch=None):
    data = Path(path).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if mismatch is not None and (
        not isinstance(expected_digest, str) or digest != expected_digest.lower()
    ):
        raise ValueError(mismatch)
    return json.loads(data.decode("utf-8-sig")), digest


def save(path, data):
    with Path(path).open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def capture(schedule_path, bindings_path, output_path, *, schedule_sha=None):
    schedule, schedule_digest = load_hashed(
        schedule_path, expected_digest=schedule_sha,
        mismatch="Frozen schedule hash mismatch" if schedule_sha is not None else None,
    )
    bindings, bindings_digest = load_hashed(bindings_path)

    expected = set()
    parents = {}

    for row in schedule:
        case = row["case_id"]
        rule = row["rule"]
        key = (case, rule)

        if key in expected:
            raise ValueError("Duplicate scheduled key")

        if rule not in ("altitude", "geofence", "operating_time"):
            raise ValueError("Unexpected rule")

        if row["supported"] is not (rule != "operating_time"):
            raise ValueError("Incorrect Single-Log applicability")

        if parents.setdefault(case, row["parent_id"]) != row["parent_id"]:
            raise ValueError("Inconsistent parent identity")

        expected.add(key)

    for case in parents:
        if {r for c, r in expected if c == case} != {
            "altitude", "geofence", "operating_time"
        }:
            raise ValueError("Incomplete case schedule")

    ids = [b["case_id"] for b in bindings]

    if len(ids) != len(set(ids)) or set(ids) != set(parents):
        raise ValueError("Missing or duplicate case binding")

    outputs = []
    evidence = []
    seen_reports = set()

    for binding in bindings:
        case = binding["case_id"]

        if binding["parent_id"] != parents[case]:
            raise ValueError("Parent binding mismatch")

        path = Path(bindings_path).resolve().parent / binding["report_path"]
        try:
            report, digest = load_hashed(
                path, expected_digest=binding.get("report_sha256"),
                mismatch="Report hash missing or mismatched",
            )
        except FileNotFoundError:
            evidence.append({
                "case_id": case,
                "parent_id": binding["parent_id"],
                "status": "missing_report",
                "output_count": 0,
            })
            continue

        identity = (report["flight_id"], report["evidence_dir"])

        if identity in seen_reports:
            raise ValueError("Duplicate report identity")

        seen_reports.add(identity)

        rows = single_log_outputs(report, binding)
        outputs.extend(rows)

        evidence.append({
            "case_id": case,
            "parent_id": binding["parent_id"],
            "report_sha256": digest,
            "output_count": len(rows),
        })

    save(output_path, {
        "method": "single_log_check",
        "schedule_sha256": schedule_digest,
        "bindings_sha256": bindings_digest,
        "evidence": evidence,
        "outputs": outputs,
    })

    print(f"PASS: Captured {len(outputs)} outputs from {len(bindings)} cases")


def score(schedule_path, capture_path, labels_path, output_path, capture_sha, *, schedule_sha=None, labels_sha=None):
    captured, _ = load_hashed(
        capture_path, expected_digest=capture_sha, mismatch="Captured output hash mismatch"
    )
    if schedule_sha is not None and schedule_sha.lower() != captured["schedule_sha256"]:
        raise ValueError("Captured output does not match the approved schedule hash")
    schedule, _ = load_hashed(
        schedule_path, expected_digest=schedule_sha or captured["schedule_sha256"],
        mismatch="Schedule changed after capture",
    )

    labels, _ = load_hashed(labels_path, expected_digest=labels_sha,
                            mismatch="Sealed labels hash mismatch" if labels_sha is not None else None)
    joined = join_schedule(
        schedule,
        captured["outputs"],
        labels,
    )

    save(output_path, score_rules(joined))
    print("PASS: Rev7 scoring completed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    c = sub.add_parser("capture")
    for field in ("schedule", "bindings", "output"):
        c.add_argument(field)
    c.add_argument("--schedule-sha256", required=True)

    s = sub.add_parser("score")
    for field in ("schedule", "capture", "labels", "output", "capture_sha"):
        s.add_argument(field)
    s.add_argument("--schedule-sha256", required=True)
    s.add_argument("--labels-sha256", required=True)

    args = parser.parse_args()

    if args.command == "capture":
        capture(args.schedule, args.bindings, args.output, schedule_sha=args.schedule_sha256)
    else:
        score(
            args.schedule, args.capture, args.labels,
            args.output, args.capture_sha, schedule_sha=args.schedule_sha256,
            labels_sha=args.labels_sha256,
        )
