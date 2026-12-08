"""Generates the interface schemas of DroneGuard V5 (documents with schema version 0.4.0-a5).

Every enumeration is taken from the constant in the code that produces the value, so the schemas
cannot drift from the implementation; tests/unit/test_interface_schemas.py fails if the files in
schemas/ differ from what this script generates.

    .venv/bin/python interfaces/v0.4.0-a5/build_schemas.py          # rewrite schemas/
    .venv/bin/python interfaces/v0.4.0-a5/build_schemas.py --check  # exit 1 if they are out of date
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from droneguard.core.policy import HOME_KEYS                                 # noqa: E402
from droneguard.decisions.engine import OUTCOMES, REASON_CODES, VARIANTS     # noqa: E402
from droneguard.integrity.preserved import BASIS                             # noqa: E402
from droneguard.integrity.verify import END_STATES, FINDING_CODES, RESULTS   # noqa: E402
from droneguard.server.app import REJECTION_CODES                            # noqa: E402

DRAFT = "https://json-schema.org/draft/2020-12/schema"
STR, INT, BOOL = {"type": "string"}, {"type": "integer"}, {"type": "boolean"}
NSTR, NINT, NBOOL = {"type": ["string", "null"]}, {"type": ["integer", "null"]}, {"type": ["boolean", "null"]}
TRUST = ["Satisfied", "Failed", "Unknown"]
ANCHORING = ["on_time", "late", "after_reconnect", "unanchored"]
KEY_CHECK = ["VALID", "INVALID_SIGNATURE", "REVOKED_KEY", "UNKNOWN_SIGNER", "WRONG_ROLE", "MISSING", "UNKNOWN"]
CHAIN = ["VERIFIED", "BROKEN_CHAIN", "REPLAY_DETECTED", "UNKNOWN"]
RECEIPT_STATE = ["VERIFIED", "MISSING_RECEIPT", "INVALID_RECEIPT"]
SOURCES = ["telemetry", "onboard_bin"]


def enum(*values):
    return {"enum": list(values)}


def obj(required: dict, optional: dict | None = None, closed: bool = False, **extra) -> dict:
    out = {"type": "object", "required": sorted(required), "properties": {**required, **(optional or {})}}
    if closed:
        out["additionalProperties"] = False
    return {**out, **extra}


def signed(payload: dict) -> dict:
    """Envelope {"payload", "signature": {"alg", "key_id", "value"}}."""
    return obj({"payload": payload, "signature": obj({"alg": enum("Ed25519"), "key_id": STR, "value": STR})})


HOME = obj({k: INT for k in HOME_KEYS}, closed=True,
           description="P5. Authorised Home and the tolerances for comparing a source's reported Home with it.")
SOFTWARE = obj({"droneguard_version": STR, "git_commit": NSTR, "git_tree": NSTR, "git_dirty": NBOOL, "source": STR},
               description="Build identity of the recording software; compare git_tree, not git_commit.")
BUILD = obj({**SOFTWARE["properties"], "git_dirty_paths": {"type": "array", "items": STR}})
EVIDENCE_LINK = obj({"mavlink_signing": enum("required", "not_required")}, closed=True,
                    description="P4. Absent in authorisations issued before P4: signing is then required.")
CLOCK = obj({"mode": enum("real", "simulation"), "declared_offset_s": INT},
            {"reference": enum("gazebo"), "simulation_start_utc_ms": INT})

RUN_AUTHORISATION = obj(
    {"type": {"const": "run_authorisation"}, "flight_id": STR, "mission_id": STR, "policy_hash": STR,
     "collector_key_id": STR, "clock": CLOCK, "issued_utc_ms": INT},
    {"evidence_link": EVIDENCE_LINK, "home": HOME, "software": SOFTWARE})

GRANT = obj({"type": {"const": "session_grant"}, "flight_id": STR, "session_id": STR, "nonce": STR,
             "request_digest": STR, "server_key_id": STR, "server_received_utc_ms": INT})
CHECKPOINT = obj({"type": {"const": "checkpoint"}, "flight_id": STR, "session_id": STR, "seq": INT, "policy_hash": STR,
                  "prev_checkpoint_digest": STR, "final": BOOL, "segments": {"type": "array"},
                  "anchor_link": obj({"type": enum("receipt", "none")}, {"digest": STR, "nonce": STR})})
RECEIPT = obj({"type": {"const": "receipt"}, "flight_id": STR, "session_id": STR, "seq": INT, "checkpoint_digest": STR,
               "prev_receipt_digest": STR, "next_nonce": STR, "server_received_utc_ms": INT,
               "anchoring_status": enum("on_time", "late", "after_reconnect"), "server_key_id": STR},
              {"gap_ms": NINT})
END_REQUEST = obj({"type": {"const": "session_end"}, "flight_id": STR, "session_id": STR, "last_seq": INT,
                   "last_checkpoint_digest": STR, "created_utc_ms": INT}, {"end_reason": STR})
END_RECEIPT = obj({"type": {"const": "session_end_receipt"}, "flight_id": STR, "session_id": STR, "last_seq": INT,
                   "end_digest": STR, "server_received_utc_ms": INT, "server_key_id": STR},
                  {"last_checkpoint_digest": {**STR, "description": "P1. Absent in receipts issued before P1."}})
REJECTION = obj({"code": enum(*REJECTION_CODES)}, {"detail": NSTR, "received_ms": INT})
SERVER_EXPORT = obj(
    {"session_id": STR, "flight_id": STR, "grant": signed(GRANT),
     "checkpoints": {"type": "array", "items": obj({"seq": INT, "checkpoint": signed(CHECKPOINT), "receipt": signed(RECEIPT)})},
     "rejections": {"type": "array", "items": REJECTION}, "incidents": {"type": "array"},
     "end": {"anyOf": [{"type": "null"}, signed(END_RECEIPT)]}},
    {"authorised_policy_hash": NSTR, "end_request": {"anyOf": [{"type": "null"}, signed(END_REQUEST)]},
     "source": {"const": "preserved_local", "description": "D9. Present only in an export rebuilt from preserved files."}})

FINDING = obj({"code": enum(*sorted(set(FINDING_CODES) | set(REJECTION_CODES) | set(RESULTS)))})
VERIFICATION = obj(
    {"schema": {"const": "droneguard.anchoring_verification/0.4.0-a5"}, "flight_id": STR, "verified_utc_ms": INT,
     "policy": obj({"signature": STR, "run_authorisation": STR, "bound_to_run": BOOL, "policy_hash": NSTR,
                    "clock": {"anyOf": [{"type": "null"}, CLOCK]}},
                   {"evidence_link": {"anyOf": [{"type": "null"}, EVIDENCE_LINK]},
                    "home": {"anyOf": [{"type": "null"}, HOME]},
                    "software": {"anyOf": [{"type": "null"}, SOFTWARE]}}),
     "session": obj({"end": enum(*END_STATES), "complete": BOOL, "grant": STR, "session_id": NSTR,
                     "server_export": enum("available", "unavailable", "not consulted"),
                     "receipt_source": enum(*BASIS), "missing_checkpoints": {"type": "array", "items": INT},
                     "end_checks": {"type": "object", "patternProperties": {".*": NBOOL}, "description": "P1."},
                     "terminal_checkpoint": obj({"seq": NINT, "digest": NSTR, "final": BOOL})},
                    {"collector_enrolment": enum(*KEY_CHECK), "checkpoints_anchored": INT, "incidents": INT,
                     "server_rejections": {"type": "array", "items": REJECTION}}),
     "chain": {"type": "object", "patternProperties": {".*": obj(
         {"seq": INT, "signature": enum(*KEY_CHECK), "chain": enum(*CHAIN),
          "receipt": enum(*RECEIPT_STATE), "anchoring": enum(*ANCHORING),
          "policy": {**enum("VERIFIED", "POLICY_MISMATCH", "UNKNOWN"), "description": "P2."},
          "anchor_link": {**enum("VERIFIED", "NONE_AFTER_RECONNECT", "BAD_RECEIPT_LINK", "UNKNOWN"),
                          "description": "P3."}},
         {"checkpoint_digest": NSTR, "server_received_utc_ms": NINT, "gap_ms": NINT})}},
     "segments": {"type": "array", "items": obj(
         {"segment_id": STR, "source": STR, "result": enum(*RESULTS), "anchoring": enum(*ANCHORING)},
         {"checkpoint_seq": NINT, "segment_seq": NINT, "expected_sha256": NSTR, "recomputed_sha256": NSTR,
          "expected_size": NINT, "actual_size": NINT, "start_utc_ms": NINT, "end_utc_ms": NINT,
          "server_received_utc_ms": NINT, "first_committed": NSTR, "signature": enum(*KEY_CHECK),
          "receipt": enum(*RECEIPT_STATE), "chain": enum(*CHAIN),
          "hash_comparison": enum("MATCH", "MISMATCH", "MISSING", "ERROR"), "explanation": STR})},
     "findings": {"type": "array", "items": FINDING},
     "summary": obj({"basis": enum(*BASIS.values()), "segments": INT, "verified": INT, "not_verified": INT,
                     "evidence_integrity": enum("VERIFIED", "FAILED", "INCOMPLETE")})})

STATE = obj({"state": enum(*TRUST), "reason": STR})
COVERAGE = obj({"state": enum(*TRUST), "reason": STR},
               {"coverage_permille": NINT, "gap_count": INT, "gaps": {"type": "array"}, "armed_duration_ms": NINT})
PER_SOURCE = lambda item: obj({}, {name: item for name in SOURCES}, closed=True)    # noqa: E731
HOME_REFERENCE = obj({"state": enum(*TRUST), "reason": STR, "horizontal_ok": NBOOL, "vertical_ok": NBOOL},
                     {"horizontal_error_mm": NINT, "vertical_error_mm": NINT, "horizontal_tolerance_mm": INT,
                      "vertical_tolerance_mm": INT})
SOURCE_TRUST = obj({"present": BOOL, "home_reference": HOME_REFERENCE},
                   {"integrity": STATE, "collection_time": STATE, "measurement_quality_altitude": STATE,
                    "measurement_quality_position": STATE,
                    "signature_requirement": obj({"required": BOOL, "applied": BOOL,
                                                  "source": enum("run_authorisation", "default_required")}, closed=True),
                    "clock_coverage": COVERAGE, "counts": {"type": "object", "patternProperties": {".*": INT}},
                    "notes": {"type": "array", "items": STR}, "armed_period": {"type": ["object", "null"]},
                    "observed_clock_offset_ms": NINT, "declared_clock_offset_ms": NINT})
EXCLUDED = {"type": "array", "items": obj({"source": STR, "why": STR})}
RULE = obj({"outcome": enum(*OUTCOMES), "reason_code": enum(*REASON_CODES), "reason": STR},
           {"sources_used": {"type": "array", "items": enum(*SOURCES)}, "sources_excluded": EXCLUDED,
            "center_source": {**enum("run_authorisation", "observed_legacy"), "description": "P5. Geofence only."},
            "reference_source": {**enum("run_authorisation", "observed_legacy"), "description": "P5. Altitude only."},
            "rule_definition": STR, "limit_mm": INT, "margin_mm": INT, "max_measured_mm": PER_SOURCE(NINT),
            "coverage": PER_SOURCE(COVERAGE), "violation_interval": {"type": "object"},
            "armed_interval_utc_ms": {"type": "object"}, "measured": {"type": "object"}, "clock": STR})
DECISION = obj(
    {"schema": {"const": "droneguard.decision/0.4.0-a5"}, "flight_id": STR, "variant": enum(*VARIANTS),
     "variant_label": STR, "policy_hash": STR, "mission": enum(*OUTCOMES),
     "rules": obj({"altitude": RULE, "geofence": RULE, "operating_time": RULE}, closed=True),
     "alerts": {"type": "array", "items": STR}},
    {"trust_state": obj({}, {"telemetry": SOURCE_TRUST, "onboard_bin": SOURCE_TRUST, "clock": STATE,
                             "cross_source": obj({"altitude": enum(*TRUST), "position": enum(*TRUST)},
                                                 {"pairs": INT, "max_altitude_diff_mm": NINT, "max_position_diff_mm": NINT,
                                                  "altitude_pairs_beyond_tolerance": INT,
                                                  "position_pairs_beyond_tolerance": INT, "note": STR})}),
     "home_reference": obj({"source": enum("run_authorisation", "observed_legacy"), "official_evaluation": STR,
                            "authorised": {"anyOf": [{"type": "null"}, HOME]}}),
     "clock": {"anyOf": [{"type": "null"}, CLOCK]}},
    description="trust_state and home_reference are absent only when the policy is not trusted (POLICY_NOT_TRUSTED).")

REPORT = obj(
    {"schema": {"const": "droneguard.flight_report/0.4.0-a5"}, "flight_id": STR, "evidence_dir": STR, "mode": STR,
     "generated_utc_ms": INT, "analysis_build": BUILD, "verification": {"$ref": "#/$defs/verification"},
     "decisions": obj({v: {"$ref": "#/$defs/decision"} for v in VARIANTS}), "limitations": {"type": "array", "items": STR}},
    {"reverification": obj({"requested_source": enum("auto", "server", "preserved"), "receipt_source": enum(*BASIS),
                            "basis": STR, "attempts": {"type": "array", "items": STR}, "server_log_available": BOOL,
                            "saved_as": NSTR}),
     "flight": {"type": "object"}},
    **{"$defs": {"verification": VERIFICATION, "decision": DECISION}})

FLIGHT_METADATA = obj(
    {"flight_id": STR, "session_id": STR},
    {"scenario": NSTR, "scenario_set_utc_ms": INT, "previous_scenarios": {"type": "array", "items": STR},
     "lab_mode": BOOL, "backend": enum("sitl", "gazebo"),
     "software": obj({"droneguard": STR}, {"droneguard_build": BUILD})},
    description="metadata/flight.json. Unsigned and descriptive: never an input to verification or decisions.")

SCHEMAS = {"run_authorisation": signed(RUN_AUTHORISATION), "server_export": SERVER_EXPORT,
           "anchoring_verification": VERIFICATION, "decision": DECISION, "flight_report": REPORT,
           "flight_metadata": FLIGHT_METADATA}


def render(name: str) -> str:
    doc = {"$schema": DRAFT, "$id": f"droneguard/0.4.0-a5/{name}.schema.json", "title": name, **SCHEMAS[name]}
    return json.dumps(doc, indent=1, sort_keys=True) + "\n"


def main() -> int:
    check, stale = "--check" in sys.argv, []
    for name in SCHEMAS:
        path, text = HERE / "schemas" / f"{name}.schema.json", render(name)
        if check:
            if not path.is_file() or path.read_text() != text:
                stale.append(path.name)
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(text)
    if stale:
        print("out of date: " + ", ".join(stale))
    return 1 if stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
