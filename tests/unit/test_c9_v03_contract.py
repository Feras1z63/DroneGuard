import json
import hashlib
from pathlib import Path

import pytest
from referencing import Registry, Resource
from jsonschema import Draft202012Validator, FormatChecker
from droneguard.baselines import adapters as A

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "tests/fixtures/c9_a4_18_sm"


def validator():
    folder = ROOT / "interfaces/v0.3/schemas"
    registry = Registry()

    for p in folder.glob("*.json"):
        doc = json.loads(p.read_text())
        registry = registry.with_resource(
            doc["$id"], Resource.from_contents(doc)
        )

    return Draft202012Validator(
        json.loads(
            (folder / "baseline_result.schema.json").read_text()
        ),
        registry=registry,
        format_checker=FormatChecker()
    )


@pytest.fixture
def setup_run(tmp_path):
    log = tmp_path / "flight.BIN"
    log.write_bytes(b"synthetic test evidence")

    args = dict(
        run_id="F-20261208-190000",
        mission_id="SIM-A5",
        bin_path=log,
        provenance={"kind": "synthetic_example"}
    )

    return tmp_path, log, args


def test_operational_identifiers_and_schema(setup_run):
    folder, log, args = setup_run

    result = A.collect(folder, {
        "status": "executed",
        "altitude": "Violation",
        "geofence": "Compliant",
        "max_altitude_m": 132.3
    }, **args)["single_log_check"]["result"]

    validator().validate(result)

    assert result["run_id"] == "RUN-F-20261208-190000"
    assert result["mission_id"] == "MSN-SIM-A5"
    assert result["execution_status"] == "completed"
    assert result["inputs"][0]["sha256"] == hashlib.sha256(
        log.read_bytes()
    ).hexdigest()


def test_failed_execution_is_not_na(setup_run):
    folder, log, args = setup_run

    result = A.collect(folder, {
        "status": "execution_failed",
        "detail": "Synthetic execution failure"
    }, **args)["single_log_check"]

    assert result["execution_status"] == "failed"
    assert result["execution_reason"]
    assert "result" not in result


def test_missing_output_is_not_na(setup_run):
    folder, log, args = setup_run

    results = A.collect(folder, {
        "status": "not_available"
    }, **args)

    for result in results.values():
        assert result["execution_status"] == "unavailable"
        assert "result" not in result


def test_missing_provenance_is_rejected():
    raw = FIX / "single_log_tc5.csv"

    with pytest.raises(A.AdapterError):
        A.single_log(
            raw.read_text(),
            raw,
            run_id="RUN-TC5-001",
            mission_id="MSN-TC5-001",
            input_sha256="0" * 64
        )


@pytest.mark.parametrize("name,status", [
    ("single_log_check", "failed"),
    ("mission_planner", "unavailable"),
    ("gryphon", "unavailable"),
])
def test_execution_record_schema(setup_run, name, status):
    folder, log, args = setup_run

    results = A.collect(folder, {
        "status": "execution_failed",
        "detail": "Synthetic failure"
    }, **args)

    entry = results[name]
    record = entry["execution_record"]

    validator().validate(record)

    assert entry["export_status"] == "exported"
    assert record["execution_status"] == status
    assert record["execution_reason"]
    assert record["rule_outputs"] == []
    assert record["inputs"][0]["sha256"] == hashlib.sha256(
        log.read_bytes()
    ).hexdigest()

    saved = folder / "baselines" / entry["execution_record_path"]
    assert json.loads(saved.read_text()) == record


@pytest.mark.parametrize("name", [
    "single_log_check",
    "mission_planner",
    "gryphon",
])
def test_execution_export_without_input(setup_run, name):
    folder, log, args = setup_run

    results = A.collect(folder, {
        "status": "not_available"
    }, **dict(args, bin_path=None))

    entry = results[name]

    assert entry["export_status"] == "blocked"
    assert entry["export_reason"]
    assert "execution_record" not in entry
    assert not (folder / "baselines" /
                f"{name}.execution.json").exists()


def test_reanalysis_preserves_prior_status_record_without_reusing_it(setup_run):
    folder, log, args = setup_run
    original = A.collect(folder, {"status": "execution_failed"}, **args)
    directory = folder / "baselines"
    first_path = directory / original["single_log_check"]["execution_record_path"]
    first_bytes = first_path.read_bytes()
    history = set((directory / "executions").iterdir())

    blocked = A.collect(folder, {"status": "not_available"},
                        **dict(args, bin_path=None))["single_log_check"]
    assert blocked["export_status"] == "blocked"
    assert "execution_record_path" not in blocked
    assert set((directory / "executions").iterdir()) == history

    later = A.collect(folder, {"status": "not_available"}, **args)["single_log_check"]
    later_path = directory / later["execution_record_path"]
    assert later_path != first_path
    assert json.loads(later_path.read_text())["execution_status"] == "unavailable"
    assert first_path.read_bytes() == first_bytes
