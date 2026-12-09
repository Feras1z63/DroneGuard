import pytest

from test_c9_case_adapter import report
from run_c9_cases import capture, score, save, load, sha


@pytest.fixture
def setup_cases(tmp_path):
    root = tmp_path
    schedule = []
    bindings = []

    for case, evidence in [
        ("SYN-001", "F-001"),
        ("SYN-002", "F-001__derived"),
    ]:
        path = root / f"{case}.json"
        save(path, report(evidence))

        bindings.append({
            "case_id": case,
            "parent_id": "SYN-PARENT",
            "flight_id": "F-001",
            "evidence_dir": evidence,
            "report_path": path.name,
            "report_sha256": sha(path),
        })

        for rule in ("altitude", "geofence", "operating_time"):
            schedule.append({
                "case_id": case,
                "parent_id": "SYN-PARENT",
                "rule": rule,
                "supported": rule != "operating_time",
            })

    save(root / "schedule.json", schedule)
    save(root / "bindings.json", bindings)

    return root


def test_capture_and_score(setup_cases):
    r = setup_cases

    capture(
        r / "schedule.json",
        r / "bindings.json",
        r / "capture.json",
    )

    captured = load(r / "capture.json")
    outputs = captured["outputs"]

    assert len(outputs) == 4
    assert len({x["case_id"] for x in outputs}) == 2
    assert len({x["parent_id"] for x in outputs}) == 1
    assert len({x["result_id"] for x in outputs}) == 1

    labels = [
        dict(case_id=x["case_id"], rule=x["rule"],
             truth_breach=False,
             support_c=True, support_v=True)
        for x in load(r / "schedule.json")
    ]

    save(r / "labels.json", labels)

    score(
        r / "schedule.json", r / "capture.json",
        r / "labels.json", r / "score.json",
        sha(r / "capture.json"),
    )

    result = load(r / "score.json")
    assert result["N"] == 6
    assert result["counts"] == dict(
        C=2, V=2, I=0, D=0, NA=2, E=0
    )


@pytest.mark.parametrize("problem", [
    "wrong_hash", "missing_hash", "wrong_parent", "duplicate_binding"
])
def test_invalid_capture(setup_cases, problem):
    r = setup_cases
    bindings = load(r / "bindings.json")

    if problem == "wrong_hash":
        bindings[0]["report_sha256"] = "0" * 64
    elif problem == "missing_hash":
        bindings[0].pop("report_sha256")
    elif problem == "wrong_parent":
        bindings[0]["parent_id"] = "WRONG"
    else:
        bindings.append(bindings[0].copy())

    save(r / "invalid.json", bindings)

    with pytest.raises(ValueError):
        capture(
            r / "schedule.json",
            r / "invalid.json",
            r / "capture.json",
        )

    assert not (r / "capture.json").exists()


def test_missing_scheduled_report_remains_in_denominator(setup_cases):
    r = setup_cases
    bindings = load(r / "bindings.json")
    bindings[1]["report_path"] = "never-recorded.json"
    bindings[1].pop("report_sha256")
    save(r / "incomplete.json", bindings)

    capture(r / "schedule.json", r / "incomplete.json", r / "capture.json")

    captured = load(r / "capture.json")
    assert captured["evidence"][1] == {
        "case_id": "SYN-002", "parent_id": "SYN-PARENT",
        "status": "missing_report", "output_count": 0,
    }
    assert len(captured["outputs"]) == 2
    labels = [
        dict(case_id=row["case_id"], rule=row["rule"], truth_breach=False,
             support_c=True, support_v=True)
        for row in load(r / "schedule.json")
    ]
    save(r / "labels.json", labels)

    score(r / "schedule.json", r / "capture.json", r / "labels.json",
          r / "score.json", sha(r / "capture.json"))

    result = load(r / "score.json")
    assert result["N"] == 6
    assert result["counts"] == dict(C=1, V=1, I=0, D=0, NA=2, E=2)


def test_missing_support_rejected(setup_cases):
    r = setup_cases

    capture(
        r / "schedule.json", r / "bindings.json",
        r / "capture.json"
    )

    labels = [
        dict(case_id=x["case_id"], rule=x["rule"],
             truth_breach="unknown",
             support_c="unknown", support_v="unknown")
        for x in load(r / "schedule.json")
    ]

    save(r / "labels.json", labels)

    with pytest.raises(ValueError, match="M7 invalid"):
        score(
            r / "schedule.json", r / "capture.json",
            r / "labels.json", r / "score.json",
            sha(r / "capture.json"),
        )

    assert not (r / "score.json").exists()


def test_pinned_schedule_required_when_capturing(setup_cases):
    r = setup_cases
    with pytest.raises(ValueError, match="Frozen schedule hash mismatch"):
        capture(r / "schedule.json", r / "bindings.json", r / "capture.json", schedule_sha="0" * 64)
    assert not (r / "capture.json").exists()


def test_rejects_wrong_schedule_before_opening_labels(setup_cases):
    r = setup_cases
    schedule = r / "schedule.json"
    captured = r / "capture.json"
    capture(schedule, r / "bindings.json", captured, schedule_sha=sha(schedule))
    with pytest.raises(ValueError, match="approved schedule hash"):
        score(schedule, captured, r / "absent-labels.json", r / "score.json", sha(captured),
              schedule_sha="0" * 64, labels_sha="0" * 64)
    assert not (r / "score.json").exists()


def test_rejects_changed_sealed_labels(setup_cases):
    r = setup_cases
    schedule = r / "schedule.json"
    captured = r / "capture.json"
    labels = r / "labels.json"
    capture(schedule, r / "bindings.json", captured, schedule_sha=sha(schedule))
    save(labels, [])
    earlier_hash = sha(labels)
    labels.write_bytes(labels.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Sealed labels hash mismatch"):
        score(schedule, captured, labels, r / "score.json", sha(captured),
              schedule_sha=sha(schedule), labels_sha=earlier_hash)
    assert not (r / "score.json").exists()
