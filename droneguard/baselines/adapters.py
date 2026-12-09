"""C9 - baseline adapters: translate the existing outputs of Mission Planner, GRYPHON and the A3
single-log checker into one file-based `droneguard.baseline_result` document per baseline and run.

This implements the adapter contract of the team's C9 specification (A4-18-SM, commit d0eab03;
schema `droneguard.baseline_result` 0.1.0-draft). The contract is followed, not extended:

  * an adapter is not a detector, a rule engine or a trust assessor. It never recomputes a
    threshold, never repairs missing evidence and never turns a warning or an observation into a
    mission decision;
  * `decision` rows exist only for the single-log checker's native verdicts
    (Compliant -> compliant, Violation -> violation, Insufficient data -> insufficient_data);
    "insufficient data" is never mapped to DroneGuard's Inconclusive;
  * Mission Planner and GRYPHON give `observation` / `warning` rows only, plus an explicitly
    adapter-generated `not_applicable` row per rule (capability absent, not a verdict);
  * every row keeps the original native text and points at the preserved raw artifact and its
    SHA-256; the input log's SHA-256 is recorded;
  * a missing or unparsable baseline output is reported as an unavailable execution
    (status `not_executed` / `failed`) and never as N/A or as a decision.

Mission Planner and GRYPHON are interactive tools: their outputs are produced by running them on
the flight's onboard log (see docs/V5_GUIDE.md) and are *ingested* here:
  <flight>/baselines/gryphon/<log>.BIN.analysis          GRYPHON's tab-separated timeline, unchanged
  <flight>/baselines/mission_planner/transcription.json  documented manual transcription
      {"kind": "...", "readings": [{"field": "POS.RelHomeAlt", "value": "110 m"}, ...],
       "recorded_warning": "Max Alt fence breached" | null, "note": "...", "screenshot": "file.png"}
This module reads no simulator truth and imports nothing from droneguard.evaluation.
"""
from __future__ import annotations

import hashlib
import csv
import io
import json
import time
from pathlib import Path
from uuid import uuid4

from ..core.canonical import file_sha256
from ..integrity.checkpoint import atomic_write

SCHEMA, SCHEMA_VERSION, ADAPTER_VERSION = "droneguard.baseline_result", "0.3.0-draft", "0.5.0a1"
RULES = ("altitude", "geofence", "operating_time")
NATIVE = {"Compliant": "compliant", "Violation": "violation", "Insufficient data": "insufficient_data"}
CSV_HEADER = ["file", "home_lat", "home_lon", "max_altitude_m", "altitude_result", "geofence_result", "result_source"]
NA_TEXT = "Adapter capability note: formal rule decision not provided."
NA_NOTE = "Adapter-generated, not a native tool message; capability absent in tested configuration, not Inconclusive."


# Reference-frame remarks for fields the specification's fixtures name (kept with the reading, never used to decide).
FIELD_NOTES = {"POS.RelHomeAlt": ".", "POS.RelOriginAlt": "; different reference frame."}


class AdapterError(ValueError):
    """The baseline output cannot be normalised (parse error, unknown vocabulary, missing artifact)."""


def _artifact(path: Path, root: Path | None) -> dict:
    sha, _ = file_sha256(path)
    try:
        rel = str(path.relative_to(root)) if root else path.name
    except ValueError:
        rel = path.name
    return {"path": rel, "sha256": sha}


def _na(rule: str) -> dict:
    return {"rule_id": rule, "output_kind": "not_applicable", "original_output": NA_TEXT, "note": NA_NOTE}


def _doc(name, version, configuration, run_id, mission_id, inputs, rows, provenance) -> dict:
    if not provenance or provenance.get("kind") not in ("synthetic_example", "experiment_result"):
        raise AdapterError("Explicit valid data provenance is required")
    if not run_id or not mission_id:
        raise AdapterError("Required mission or run identifier unavailable")
    doc = {"schema": SCHEMA, "schema_version": SCHEMA_VERSION, "data_provenance": provenance,
           "result_id": "BSL-" + hashlib.sha256(f"{run_id}:{name}".encode()).hexdigest()[:32], "mission_id": mission_id, "run_id": run_id,
           "baseline": {"name": name, "version": version, "configuration": configuration},
           "inputs": inputs, "produced_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "adapter_version": ADAPTER_VERSION, "execution_status": "completed", "rule_outputs": rows}
    check(doc)
    return doc


def check(doc: dict) -> None:
    """Semantic invariants of the C9 contract (the checks of A4-18-SM check_fixtures.py that apply to real runs)."""
    if not doc.get("inputs"):
        raise AdapterError("missing input provenance")
    for row in doc["rule_outputs"]:
        if row["rule_id"] not in RULES:
            raise AdapterError(f"unknown rule {row['rule_id']}")
        kind = row["output_kind"]
        if kind not in ("warning", "observation", "decision", "not_applicable"):
            raise AdapterError(f"unknown output kind {kind}")
        if kind == "decision":
            if doc["baseline"]["name"] != "single_log_check":
                raise AdapterError("only the single-log checker has a native decision")
            if row["original_output"] not in NATIVE or NATIVE[row["original_output"]] != row.get("baseline_decision"):
                raise AdapterError(f"invalid native decision mapping: {row['original_output']!r}")
        elif "baseline_decision" in row:
            raise AdapterError(f"a {kind} row must not carry a verdict")
    if {r["rule_id"] for r in doc["rule_outputs"]} != set(RULES):
        raise AdapterError("every rule needs at least one row (a decision, an observation or an explicit N/A)")


def _inputs(run_id: str, bin_path: Path | None, sha: str | None = None) -> list:
    if sha is None:
        if bin_path is None or not Path(bin_path).is_file():
            raise AdapterError("input log not available: its hash cannot be recorded")
        sha = file_sha256(bin_path)[0]
    return [{"source_id": f"{run_id}:bin", "sha256": sha}]


def single_log(csv_text: str, artifact: Path, *, run_id: str, mission_id: str, bin_path: Path | None = None,
               input_sha256: str | None = None, root: Path | None = None, provenance: dict | None = None) -> dict:
    """Normalise one row of the A3 checker's CSV (exact header, native vocabulary, no recalculation)."""
    rows = list(csv.reader(io.StringIO(csv_text)))
    if not rows or rows[0] != CSV_HEADER:
        raise AdapterError("unexpected single-log CSV header")
    if len(rows) != 2:
        raise AdapterError("expected exactly one result row for this run")
    native = dict(zip(CSV_HEADER, rows[1]))
    art, out = _artifact(artifact, root), []
    if native["max_altitude_m"]:
        out.append({"rule_id": "altitude", "output_kind": "observation", "original_output": native["max_altitude_m"],
                    "note": "Native CSV max_altitude_m; meters.", "artifact": art})
    for rule, key in (("altitude", "altitude_result"), ("geofence", "geofence_result")):
        if native[key] not in NATIVE:
            raise AdapterError(f"unknown native verdict {native[key]!r}")
        out.append({"rule_id": rule, "output_kind": "decision", "original_output": native[key],
                    "baseline_decision": NATIVE[native[key]], "artifact": art})
    out.append(_na("operating_time"))
    return _doc("single_log_check", "a3-submission", "A3 unchanged: 120 m altitude / 150 m geofence", run_id,
                mission_id, _inputs(run_id, bin_path, input_sha256), out,
                provenance)


def gryphon(analysis: Path, *, run_id: str, mission_id: str, bin_path: Path | None = None,
            input_sha256: str | None = None, version: str = "d42bbfd7cf96ab4c079471851e563ec4ff963529",
            root: Path | None = None, provenance: dict | None = None) -> dict:
    """Ingest GRYPHON's `.BIN.analysis` timeline as raw forensic records; no column or UTC interpretation."""
    try:
        lines = Path(analysis).read_text(errors="strict").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        raise AdapterError(f"GRYPHON timeline not readable: {error}")
    if not lines:
        raise AdapterError("GRYPHON timeline is empty")
    art = _artifact(Path(analysis), root)
    note = ("Raw forensic timeline record associated with the altitude test context only; no column/UTC "
            "interpretation or rule verdict. General observation scope is a draft review item.")
    out = [{"rule_id": "altitude", "output_kind": "observation", "original_output": lines[0], "note": note, "artifact": art}]
    if len(lines) > 1:
        out.append({"rule_id": "altitude", "output_kind": "observation", "original_output": lines[-1],
                    "note": f"Last of {len(lines)} timeline records. " + note, "artifact": art})
    out += [_na(rule) for rule in RULES]
    return _doc("gryphon", version, "A3 compatibility-patched configuration", run_id, mission_id,
                _inputs(run_id, bin_path, input_sha256), out,
                dict(provenance, note=(provenance.get("note", "") + f" Timeline records: {len(lines)}").strip()) if provenance else None)


def mission_planner(transcription: Path, *, run_id: str, mission_id: str, bin_path: Path | None = None,
                    input_sha256: str | None = None, version: str = "1.3.83", root: Path | None = None,
                    provenance: dict | None = None) -> dict:
    """Ingest a documented manual transcription of a Mission Planner log review (readings and logged warning)."""
    try:
        raw = json.loads(Path(transcription).read_text())
        readings = [(r["field"], r["value"]) for r in raw["readings"]]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise AdapterError(f"Mission Planner transcription not usable: {error}")
    art = _artifact(Path(transcription), root)
    out = [{"rule_id": "altitude", "output_kind": "observation", "original_output": value,
            "note": f"Manual transcription: {field}" + FIELD_NOTES.get(field, "."), "artifact": art}
           for field, value in readings]
    if raw.get("recorded_warning"):
        out.append({"rule_id": "altitude", "output_kind": "warning", "original_output": raw["recorded_warning"],
                    "note": "Retained recorded warning, not newly detected tampering.", "artifact": art})
    out += [_na(rule) for rule in RULES]
    return _doc("mission_planner", version, "A3 offline DataFlash log review", run_id, mission_id,
                _inputs(run_id, bin_path, input_sha256), out,
                dict(provenance, note=(provenance.get("note", "") + " " + json.dumps({"transcription_kind": raw.get("kind"), "screenshot": raw.get("screenshot")})).strip()) if provenance else None)



def _contract_id(value, prefix):
    import re
    if not value or value == "unknown":
        return None
    value = str(value)
    candidate = value if value.startswith(prefix) else prefix + value
    if re.fullmatch(re.escape(prefix) + r"[A-Za-z0-9-]{3,40}", candidate):
        return candidate
    return prefix + hashlib.sha256(value.encode()).hexdigest()[:32]


def collect(flight_dir, a3_result: dict, *, run_id: str, mission_id: str, bin_path, provenance: dict) -> dict:
    """All three baselines for one flight. Writes <flight>/baselines/<name>.json for those that exist."""
    native_ids = {"run_id": run_id, "mission_id": mission_id}
    provenance = dict(provenance)
    provenance["note"] = (
        provenance.get("note", "") +
        " Native identifiers: " + json.dumps(native_ids)
    ).strip()
    run_id = _contract_id(run_id, "RUN-")
    mission_id = _contract_id(mission_id, "MSN-")
    d = Path(flight_dir) / "baselines"
    d.mkdir(parents=True, exist_ok=True)
    out = {}

    def execution_record(name, status, reason):
        reason = str(reason) or status
        entry = {
            "status": "failed" if status == "failed" else "not_executed",
            "execution_status": status,
            "execution_reason": reason,
            "detail": reason,
        }

        metadata = {
            "single_log_check": (
                "a3-submission",
                "A3 unchanged: 120 m altitude / 150 m geofence"
            ),
            "mission_planner": (
                "1.3.83", "A3 offline DataFlash log review"
            ),
            "gryphon": (
                "d42bbfd7cf96ab4c079471851e563ec4ff963529",
                "A3 compatibility-patched configuration"
            ),
        }

        try:
            if not run_id or not mission_id:
                raise AdapterError("Required identifiers unavailable")

            inputs = _inputs(run_id, bin_path)
            version, configuration = metadata[name]

            record = {
                "schema": SCHEMA,
                "schema_version": SCHEMA_VERSION,
                "data_provenance": dict(
                    provenance,
                    note=provenance.get("note", "") +
                    " Available intended input; execution not completed."
                ),
                "result_id": "BSL-" + hashlib.sha256(
                    f"{run_id}:{name}".encode()
                ).hexdigest()[:32],
                "mission_id": mission_id,
                "run_id": run_id,
                "baseline": {
                    "name": name,
                    "version": version,
                    "configuration": configuration,
                },
                "inputs": inputs,
                "produced_at_utc": time.strftime(
                    "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
                ),
                "adapter_version": ADAPTER_VERSION,
                "execution_status": status,
                "execution_reason": reason,
                "rule_outputs": [],
            }

            # The current report points to its own record; earlier records remain evidence.
            target = d / "executions" / f"{uuid4().hex}.json"
            atomic_write(target, record)
            entry["execution_record"] = record
            entry["execution_record_path"] = target.relative_to(d).as_posix()
            entry["export_status"] = "exported"

        except (AdapterError, OSError) as error:
            entry["export_status"] = "blocked"
            entry["export_reason"] = str(error)

        return entry

    def run(name, fn, missing):
        try:
            doc = fn()
            if doc is None:
                out[name] = execution_record(name, "unavailable", missing)
                return
            (d / f"{name}.json").write_text(json.dumps(doc, indent=1))
            out[name] = {"status": "ingested", "execution_status": "completed", "result": doc}
        except (AdapterError, OSError) as error:
            out[name] = execution_record(name, "failed", str(error))

    def single():
        if a3_result.get("status") == "execution_failed":
            raise AdapterError(a3_result.get("detail") or "Single-log execution failed")
        if a3_result.get("status") != "executed":
            return None
        row = [Path(bin_path).name, "", "", repr(a3_result["max_altitude_m"]) if a3_result.get("max_altitude_m") is not None else "",
               a3_result["altitude"], a3_result["geofence"], "single_log_check.py (BIN)"]
        text = io.StringIO()
        writer = csv.writer(text, lineterminator="\n")
        writer.writerow(CSV_HEADER)
        writer.writerow(row)
        raw = d / "single_log_check.csv"
        raw.write_text(text.getvalue())
        return single_log(text.getvalue(), raw, run_id=run_id, mission_id=mission_id, bin_path=bin_path, root=Path(flight_dir), provenance=provenance)

    def gry():
        files = sorted((d / "gryphon").glob("*.analysis"))
        return gryphon(files[0], run_id=run_id, mission_id=mission_id, bin_path=bin_path, root=Path(flight_dir), provenance=provenance) if files else None

    def mp():
        f = d / "mission_planner" / "transcription.json"
        return mission_planner(f, run_id=run_id, mission_id=mission_id, bin_path=bin_path, root=Path(flight_dir), provenance=provenance) if f.is_file() else None

    run("single_log_check", single, a3_result.get("detail") or "No single-log output available")
    run("gryphon", gry, "no GRYPHON output for this flight: run GRYPHON on the onboard log and place its "
                        ".BIN.analysis file in baselines/gryphon/")
    run("mission_planner", mp, "no Mission Planner transcription for this flight: review the log in Mission Planner and "
                               "save baselines/mission_planner/transcription.json")
    return out
