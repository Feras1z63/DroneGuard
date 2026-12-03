"""Generate DroneGuard v0.3 draft JSON Schemas and synthetic examples (A4-02-FZ draft).

Run: python3 build_interfaces.py  -> writes interfaces/v0.3/{schemas,examples}/ and validates every example.
"""
import json
import pathlib

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = pathlib.Path(__file__).parent
BASE = "https://github.com/Feras1z63/DroneGuard/interfaces/v0.3/schemas/"
VERSION = "0.3.0-draft"
C = "common.schema.json#/$defs/"


def ref(name):
    return {"$ref": C + name}


def header(name, title, description):
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": BASE + f"{name}.schema.json",
        "title": title,
        "description": description + " Status: DRAFT v0.3, open for the 4 Dec review; not frozen.",
        "type": "object",
        "additionalProperties": False,
    }


def doc_head(kind):
    """Fields every DroneGuard document starts with."""
    return {
        "schema": {"const": f"droneguard.{kind}"},
        "schema_version": ref("schema_version"),
        "data_provenance": ref("data_provenance"),
    }


# ---------------------------------------------------------------- common
common = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": BASE + "common.schema.json",
    "title": "DroneGuard shared definitions",
    "description": "Identifiers, time, hashes, provenance and evidence references shared by all DroneGuard documents. Status: DRAFT v0.3.",
    "$defs": {
        "schema_version": {
            "type": "string",
            "const": VERSION,
            "description": "Exact schema version required by this interface.",
        },
        "mission_id": {
            "type": "string", "pattern": r"^MSN-[A-Za-z0-9-]{3,40}$",
            "description": "Approved mission, e.g. MSN-A5-ALT-01.",
        },
        "run_id": {
            "type": "string", "pattern": r"^RUN-[A-Za-z0-9-]{3,40}$",
            "description": "One flight (one power cycle) of a mission, e.g. RUN-TC2-001.",
        },
        "source_id": {
            "type": "string", "pattern": r"^RUN-[A-Za-z0-9-]{3,40}:(bin|tlog|jsonl)(-[0-9]{2})?$",
            "description": "One evidence source of one run: <run_id>:<source_type>[-NN], e.g. RUN-TC2-001:bin.",
        },
        "source_type": {"enum": ["bin", "tlog", "jsonl"]},
        "rule_id": {
            "enum": ["altitude", "geofence", "operating_time"],
            "description": "Mission rule identifiers used across all documents.",
        },
        "sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "utc_timestamp": {
            "type": "string", "format": "date-time", "pattern": r"Z$",
            "description": "RFC 3339 timestamp in UTC, always ending in Z, e.g. 2026-12-09T18:46:48.120Z.",
        },
        "iana_timezone": {
            "type": "string", "pattern": r"^[A-Za-z]+(/[A-Za-z_+-]+)+$",
            "description": "IANA time zone name, e.g. Asia/Riyadh. Used only where local time matters.",
        },
        "local_time_hhmm": {"type": "string", "pattern": r"^([01][0-9]|2[0-3]):[0-5][0-9]$"},
        "data_provenance": {
            "type": "object",
            "additionalProperties": False,
            "required": ["kind"],
            "properties": {
                "kind": {
                    "enum": ["synthetic_example", "experiment_result"],
                    "description": "synthetic_example: illustrative values only, never reported as results. experiment_result: produced by a recorded run.",
                },
                "generated_by": {"type": "string", "description": "Tool and version that produced the document, e.g. dg-cli 0.1.0."},
                "note": {"type": "string"},
            },
        },
        "file_ref": {
            "type": "object",
            "additionalProperties": False,
            "required": ["path", "sha256"],
            "properties": {
                "path": {"type": "string", "description": "Path relative to the run directory."},
                "sha256": {"$ref": "#/$defs/sha256"},
            },
        },
        "evidence_ref": {
            "type": "object",
            "description": "Points to the exact records that support a state or decision.",
            "additionalProperties": False,
            "required": ["source_id", "file_sha256"],
            "properties": {
                "source_id": {"$ref": "#/$defs/source_id"},
                "file_sha256": {"$ref": "#/$defs/sha256"},
                "message_type": {"type": "string", "description": "e.g. POS, GPS, GLOBAL_POSITION_INT."},
                "field": {"type": "string", "description": "e.g. RelHomeAlt."},
                "record_index_range": {
                    "type": "array", "items": {"type": "integer", "minimum": 0}, "minItems": 2, "maxItems": 2,
                    "description": "First and last record index, inclusive.",
                },
                "time_range_utc": {
                    "type": "array", "items": {"$ref": "#/$defs/utc_timestamp"}, "minItems": 2, "maxItems": 2,
                },
            },
        },
        "reason": {
            "type": "object",
            "additionalProperties": False,
            "required": ["code", "text"],
            "properties": {
                "code": {
                    "type": "string", "pattern": "^[A-Z][A-Z0-9_]{2,60}$",
                    "description": "Reason code. The code list is open until the 4 Dec review.",
                },
                "text": {"type": "string"},
            },
        },
        "thresholds_profile": {
            "type": "object",
            "description": "Which threshold set was used. Values are not fixed in v0.3; they are frozen before held-out tests.",
            "additionalProperties": False,
            "required": ["profile_id", "status"],
            "properties": {
                "profile_id": {"type": "string"},
                "status": {"enum": ["draft", "frozen"]},
                "frozen_at": {"$ref": "#/$defs/utc_timestamp"},
                "file": {"$ref": "#/$defs/file_ref"},
            },
        },
    },
}

# ---------------------------------------------------------------- mission_rules
mission_rules = header(
    "mission_rules", "DroneGuard mission rules",
    "Approved mission limits (trusted reference). Signed by the custodian with a detached Ed25519 signature "
    "(mission_rules.json.sig). policy_hash = SHA-256 of the canonical JSON of this document.",
)
mission_rules["required"] = ["schema", "schema_version", "data_provenance", "mission_id", "policy_version",
                             "approved_by", "approved_at_utc", "rules"]
mission_rules["properties"] = {
    **doc_head("mission_rules"),
    "mission_id": ref("mission_id"),
    "policy_version": {"type": "string", "description": "Version of these limits, e.g. 1.0."},
    "planned_run_ids": {
        "type": "array", "items": ref("run_id"), "uniqueItems": True,
        "description": "Runs this policy applies to. Binding rules (mission_id, run_id, policy_hash) are fixed at the 4 Dec review.",
    },
    "approved_by": {"type": "string", "description": "Role, not a personal identifier, e.g. evidence custodian."},
    "approved_at_utc": ref("utc_timestamp"),
    "valid_from_utc": ref("utc_timestamp"),
    "valid_until_utc": ref("utc_timestamp"),
    "rules": {
        "type": "object",
        "additionalProperties": False,
        "required": ["altitude", "geofence", "operating_time"],
        "properties": {
            "altitude": {
                "type": "object", "additionalProperties": False,
                "required": ["max_altitude_m", "altitude_reference"],
                "properties": {
                    "max_altitude_m": {"type": "number", "exclusiveMinimum": 0},
                    "altitude_reference": {"enum": ["relative_home", "amsl"]},
                },
            },
            "geofence": {
                "type": "object", "additionalProperties": False,
                "required": ["shape", "center", "radius_m"],
                "properties": {
                    "shape": {"const": "circle", "description": "Polygon fences are Semester 2."},
                    "center": {
                        "oneOf": [
                            {"const": "home", "description": "Home position recorded at arming."},
                            {"type": "object", "additionalProperties": False, "required": ["lat_deg", "lon_deg"],
                             "properties": {"lat_deg": {"type": "number", "minimum": -90, "maximum": 90},
                                            "lon_deg": {"type": "number", "minimum": -180, "maximum": 180}}},
                        ]
                    },
                    "radius_m": {"type": "number", "exclusiveMinimum": 0},
                    "margin_m": {"type": "number", "minimum": 0},
                },
            },
            "operating_time": {
                "type": "object", "additionalProperties": False,
                "required": ["window_start_local", "window_end_local", "timezone", "applies_to"],
                "properties": {
                    "window_start_local": ref("local_time_hhmm"),
                    "window_end_local": ref("local_time_hhmm"),
                    "timezone": ref("iana_timezone"),
                    "applies_to": {"enum": ["armed_period"], "description": "The whole armed period must fall inside the window."},
                },
            },
        },
    },
}

# ---------------------------------------------------------------- evidence_manifest
evidence_manifest = header(
    "evidence_manifest", "DroneGuard evidence manifest (C2)",
    "Hashes of each evidence file at collection, signed with Ed25519. The signature shows the files have not changed "
    "since signing; it does not show the data was correct before signing. signed_at_utc alone is not proof of collection time.",
)
evidence_manifest["required"] = ["schema", "schema_version", "data_provenance", "manifest_id", "mission_id", "run_id",
                                 "policy_hash", "created_at_utc", "files", "signature"]
evidence_manifest["properties"] = {
    **doc_head("evidence_manifest"),
    "manifest_id": {"type": "string", "pattern": r"^MAN-[A-Za-z0-9-]{3,40}$"},
    "mission_id": ref("mission_id"),
    "run_id": ref("run_id"),
    "policy_hash": ref("sha256"),
    "created_at_utc": ref("utc_timestamp"),
    "collector": {
        "type": "object", "additionalProperties": False,
        "properties": {
            "host": {"type": "string"},
            "tool_version": {"type": "string"},
            "clock_source": {"type": "string", "description": "e.g. ntp; verification conditions are set at the 4 Dec review."},
        },
    },
    "files": {
        "type": "array", "minItems": 1,
        "items": {
            "type": "object", "additionalProperties": False,
            "required": ["source_id", "source_type", "path", "size_bytes", "sha256", "hashed_at_utc"],
            "properties": {
                "source_id": ref("source_id"),
                "source_type": ref("source_type"),
                "path": {"type": "string"},
                "size_bytes": {"type": "integer", "minimum": 0},
                "sha256": ref("sha256"),
                "recording_started_at_utc": ref("utc_timestamp"),
                "recording_closed_at_utc": ref("utc_timestamp"),
                "hashed_at_utc": ref("utc_timestamp"),
            },
        },
    },
    "signature": {
        "type": "object", "additionalProperties": False,
        "required": ["algorithm", "key_id", "signed_at_utc", "value_b64", "signed_content"],
        "properties": {
            "algorithm": {"const": "Ed25519"},
            "key_id": {"allOf": [ref("sha256")], "description": "SHA-256 fingerprint of the pinned public key."},
            "signed_at_utc": ref("utc_timestamp"),
            "value_b64": {"type": "string", "pattern": r"^[A-Za-z0-9+/]+={0,2}$"},
            "signed_content": {"const": "canonical_json_without_signature"},
        },
    },
}

# ---------------------------------------------------------------- evidence_bundle
evidence_bundle = header(
    "evidence_bundle", "DroneGuard evidence bundle (C3)",
    "Everything the verifier needs for one run: sources, manifest and mission rules. SIM ground truth is never part of a bundle.",
)
evidence_bundle["required"] = ["schema", "schema_version", "data_provenance", "bundle_id", "mission_id", "run_id",
                               "created_at_utc", "manifest", "mission_rules", "sources"]
evidence_bundle["properties"] = {
    **doc_head("evidence_bundle"),
    "bundle_id": {"type": "string", "pattern": r"^BND-[A-Za-z0-9-]{3,40}$"},
    "mission_id": ref("mission_id"),
    "run_id": ref("run_id"),
    "created_at_utc": ref("utc_timestamp"),
    "manifest": ref("file_ref"),
    "mission_rules": {
        "type": "object", "additionalProperties": False,
        "required": ["path", "sha256", "policy_hash", "signature_path"],
        "properties": {
            "path": {"type": "string"}, "sha256": ref("sha256"),
            "policy_hash": ref("sha256"), "signature_path": {"type": "string"},
        },
    },
    "pinned_public_key": {
        "type": "object", "additionalProperties": False, "required": ["key_id"],
        "properties": {"key_id": ref("sha256"), "pinned_from": {"type": "string", "description": "Out-of-band source of the key."}},
    },
    "sources": {
        "type": "array", "minItems": 1,
        "items": {
            "type": "object", "additionalProperties": False,
            "required": ["source_id", "source_type", "role", "path", "sha256", "size_bytes", "producer", "time_base"],
            "properties": {
                "source_id": ref("source_id"),
                "source_type": ref("source_type"),
                "role": {"enum": ["onboard_log", "gcs_telemetry_log", "droneguard_telemetry"],
                         "description": "Ground truth is not a valid role."},
                "path": {"type": "string"},
                "sha256": ref("sha256"),
                "size_bytes": {"type": "integer", "minimum": 0},
                "producer": {
                    "type": "object", "additionalProperties": False, "required": ["name"],
                    "properties": {"name": {"enum": ["ardupilot_sitl", "mission_planner", "c1_recorder"]},
                                   "version": {"type": "string"}},
                },
                "controller_id": {
                    "type": "string",
                    "description": "Flight controller the measurements come from. Sources with the same controller_id are correlated, not independent.",
                },
                "time_base": {"enum": ["TimeUS", "time_boot_ms", "gcs_receive_utc"]},
            },
        },
    },
}

# ---------------------------------------------------------------- trust_state
STATE_NAMES = ["integrity", "collection_time", "temporal_coverage", "measurement_quality", "source_consistency"]
trust_state = header(
    "trust_state", "DroneGuard trust-state record (C4-C6)",
    "Trust states for each evidence source (and source pair for consistency). Contains no mission-rule results.",
)
trust_state["required"] = ["schema", "schema_version", "data_provenance", "assessment_id", "mission_id", "run_id",
                           "bundle", "assessed_at_utc", "thresholds_profile", "states"]
state_item = {
    "type": "object", "additionalProperties": False,
    "required": ["state", "status", "assessed_by", "reasons"],
    "properties": {
        "state": {"enum": STATE_NAMES},
        "source_id": ref("source_id"),
        "source_pair": {"type": "array", "items": ref("source_id"), "minItems": 2, "maxItems": 2, "uniqueItems": True},
        "scope": {
            "type": "object", "additionalProperties": False,
            "description": "Optional time interval the state applies to; absent means the whole run.",
            "properties": {"from_utc": ref("utc_timestamp"), "to_utc": ref("utc_timestamp")},
        },
        "status": {"enum": ["satisfied", "failed", "unknown"],
                   "description": "unknown is never treated as satisfied."},
        "assessed_by": {"enum": ["C4", "C5", "C6"]},
        "reasons": {"type": "array", "minItems": 1, "items": ref("reason")},
        "measurements": {
            "type": "array",
            "items": {
                "type": "object", "additionalProperties": False, "required": ["name", "value", "unit"],
                "properties": {"name": {"type": "string"}, "value": {"type": ["number", "string", "boolean"]},
                               "unit": {"type": "string", "description": "e.g. ms, m, s, count, ratio, none."},
                               "threshold_name": {"type": "string", "description": "Name in the thresholds profile; no value is fixed here."}},
            },
        },
        "evidence_refs": {"type": "array", "items": ref("evidence_ref")},
    },
    "allOf": [
        {"if": {"properties": {"state": {"const": "source_consistency"}}},
         "then": {"required": ["source_pair"], "not": {"required": ["source_id"]}},
         "else": {"required": ["source_id"], "not": {"required": ["source_pair"]}}},
    ],
}

# A satisfied assessment requires supporting references.
# Reference correctness is checked separately at runtime.
state_item["allOf"].append({
    "if": {
        "properties": {
            "status": {"const": "satisfied"}
        }
    },
    "then": {
        "required": ["evidence_refs"],
        "properties": {
            "evidence_refs": {"minItems": 1}
        }
    }
})


# Explicit assessment scope.
# A declared scope is not proof that coverage is sufficient.

state_item["properties"]["scope"] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["kind"],
    "properties": {
        "kind": {
            "enum": [
                "whole_file",
                "whole_run",
                "utc_interval",
                "record_range",
                "aligned_overlap",
                "unknown"
            ]
        },
        "measurement": {
            "enum": [
                "altitude",
                "position",
                "time",
                "gps_ekf",
                "general"
            ]
        },
        "from_utc": ref("utc_timestamp"),
        "to_utc": ref("utc_timestamp"),
        "record_index_range": {
            "type": "array",
            "items": {
                "type": "integer",
                "minimum": 0
            },
            "minItems": 2,
            "maxItems": 2
        }
    },
    "allOf": [
        {
            "if": {
                "properties": {
                    "kind": {"const": "utc_interval"}
                }
            },
            "then": {
                "required": ["from_utc", "to_utc"]
            }
        },
        {
            "if": {
                "properties": {
                    "kind": {"const": "record_range"}
                }
            },
            "then": {
                "required": ["record_index_range"]
            }
        }
    ]
}

state_item["required"].append("scope")

state_item["allOf"].append({
    "if": {
        "properties": {
            "state": {"const": "source_consistency"}
        }
    },
    "then": {
        "properties": {
            "scope": {
                "required": ["measurement"]
            }
        }
    }
})

trust_state["properties"] = {
    **doc_head("trust_state"),
    "assessment_id": {"type": "string", "pattern": r"^TS-[A-Za-z0-9-]{3,40}$"},
    "mission_id": ref("mission_id"),
    "run_id": ref("run_id"),
    "bundle": ref("file_ref"),
    "assessed_at_utc": ref("utc_timestamp"),
    "engine_version": {"type": "string"},
    "thresholds_profile": ref("thresholds_profile"),
    "states": {"type": "array", "minItems": 1, "items": state_item},
}

# ---------------------------------------------------------------- decision
decision = header(
    "decision", "DroneGuard decision (C7)",
    "Per-rule outcomes and the mission outcome, with the trust states, measurements and evidence they rest on. "
    "Outcomes are compliant, violation or inconclusive; N/A is not a DroneGuard outcome.",
)
decision["required"] = ["schema", "schema_version", "data_provenance", "decision_id", "mission_id", "run_id",
                        "decided_at_utc", "inputs", "decision_policy", "rule_results", "mission_result"]
OUTCOME = {"enum": ["compliant", "violation", "inconclusive"]}
decision["properties"] = {
    **doc_head("decision"),
    "decision_id": {"type": "string", "pattern": r"^DEC-[A-Za-z0-9-]{3,40}$"},
    "mission_id": ref("mission_id"),
    "run_id": ref("run_id"),
    "decided_at_utc": ref("utc_timestamp"),
    "engine_version": {"type": "string"},
    "variant": {"enum": ["full", "integrity_only", "cross_log_only"],
                "description": "Ablation variant (C10); full is the DroneGuard design."},
    "inputs": {
        "type": "object", "additionalProperties": False,
        "required": ["bundle", "trust_state", "mission_rules_policy_hash"],
        "properties": {"bundle": ref("file_ref"), "trust_state": ref("file_ref"),
                       "mission_rules_policy_hash": ref("sha256")},
    },
    "decision_policy": {
        "type": "object", "additionalProperties": False, "required": ["policy_id", "status"],
        "description": "Requirements matrix used. Final decision conditions are set at the 4 Dec review.",
        "properties": {"policy_id": {"type": "string"}, "status": {"enum": ["draft", "frozen"]},
                       "file": ref("file_ref")},
    },
    "rule_results": {
        "type": "array", "minItems": 1,
        "items": {
            "type": "object", "additionalProperties": False,
            "required": ["rule_id", "outcome", "required_states", "eligible_sources", "reasons"],
            "properties": {
                "rule_id": ref("rule_id"),
                "outcome": OUTCOME,
                "required_states": {
                    "type": "array",
                    "items": {
                        "type": "object", "additionalProperties": False, "required": ["state", "status"],
                        "properties": {"state": {"enum": STATE_NAMES}, "source_id": ref("source_id"),
                                       "source_pair": {"type": "array", "items": ref("source_id"), "minItems": 2, "maxItems": 2},
                                       "status": {"enum": ["satisfied", "failed", "unknown"]}},
                    },
                    "description": "Copied from trust_state.json for traceability; states are not re-evaluated here.",
                },
                "eligible_sources": {"type": "array", "items": ref("source_id")},
                "excluded_sources": {
                    "type": "array",
                    "items": {"type": "object", "additionalProperties": False, "required": ["source_id", "reason"],
                              "properties": {"source_id": ref("source_id"), "reason": ref("reason")}},
                },
                "observed": {
                    "type": "object", "additionalProperties": False,
                    "description": "Values measured from eligible sources only, with units in the field name.",
                    "properties": {
                        "max_altitude_m": {"type": "number"},
                        "max_distance_from_center_m": {"type": "number"},
                        "armed_start_utc": ref("utc_timestamp"),
                        "armed_end_utc": ref("utc_timestamp"),
                        "first_breach_utc": ref("utc_timestamp"),
                    },
                },
                "reasons": {"type": "array", "minItems": 1, "items": ref("reason")},
                "evidence_refs": {"type": "array", "items": ref("evidence_ref")},
            },
            "allOf": [
                {"if": {"properties": {"outcome": {"enum": ["compliant", "violation"]}}},
                 "then": {
                    "properties": {
                        "eligible_sources": {"minItems": 1},
                        "evidence_refs": {"minItems": 1},
                    },
                    "required": ["evidence_refs"],
                 }},
            ],
        },
    },
    "mission_result": {
        "type": "object", "additionalProperties": False, "required": ["outcome", "aggregation", "reasons"],
        "properties": {"outcome": OUTCOME,
                       "aggregation": {"type": "string", "description": "Aggregation rule id; final rule set at the 4 Dec review."},
                       "reasons": {"type": "array", "minItems": 1, "items": ref("reason")}},
    },
}

# ---------------------------------------------------------------- baseline_result
baseline_result = header(
    "baseline_result", "Baseline result after normalisation (C9)",
    "What a baseline produced for one run, keeping its original meaning. not_applicable means the baseline has no such "
    "capability; it is never mapped to inconclusive, which is a DroneGuard outcome only.",
)
baseline_result["required"] = ["schema", "schema_version", "data_provenance", "result_id", "mission_id", "run_id",
                               "baseline", "inputs", "produced_at_utc", "execution_status", "rule_outputs"]
baseline_result["properties"] = {
    **doc_head("baseline_result"),
    "result_id": {"type": "string", "pattern": r"^BSL-[A-Za-z0-9-]{3,40}$"},
    "mission_id": ref("mission_id"),
    "run_id": ref("run_id"),
    "baseline": {
        "type": "object", "additionalProperties": False, "required": ["name", "version", "configuration"],
        "properties": {"name": {"enum": ["mission_planner", "gryphon", "single_log_check"]},
                       "version": {"type": "string"},
                       "configuration": {"type": "string", "description": "Reference to the documented A3 configuration."}},
    },
    "inputs": {"type": "array", "minItems": 1,
               "items": {"type": "object", "additionalProperties": False, "required": ["source_id", "sha256"],
                         "properties": {"source_id": ref("source_id"), "sha256": ref("sha256")}},
               "description": "Same files, by hash, that DroneGuard used."},
    "produced_at_utc": ref("utc_timestamp"),
    "adapter_version": {"type": "string"},
    "execution_status": {
        "enum": ["completed", "failed", "unavailable"],
        "description": "Execution status, independent of native output categories."
    },
    "execution_reason": {
        "type": "string",
        "minLength": 1
    },
    "execution_artifact": ref("file_ref"),
    "rule_outputs": {
        "type": "array",
        "items": {
            "type": "object", "additionalProperties": False,
            "required": ["output_kind", "original_output"],
            "properties": {
                "rule_id": ref("rule_id"),
                "output_kind": {"enum": ["warning", "observation", "decision", "not_applicable"]},
                "original_output": {"type": "string", "description": "The baseline's own text or value, unchanged."},
                "baseline_decision": {"enum": ["compliant", "violation", "insufficient_data"],
                                      "description": "Only when output_kind is decision (single-log check)."},
                "observed_at_utc": ref("utc_timestamp"),
                "artifact": ref("file_ref"),
                "note": {"type": "string"},
            },
            "allOf": [
                {
                    "if": {
                        "properties": {
                            "output_kind": {
                                "enum": ["warning", "decision", "not_applicable"]
                            }
                        }
                    },
                    "then": {"required": ["rule_id"]}
                },
                {"if": {"properties": {"output_kind": {"const": "decision"}}},
                 "then": {"required": ["baseline_decision"]},
                 "else": {"not": {"required": ["baseline_decision"]}}},
            ],
        },
    },
}

baseline_result["allOf"] = [
    {
        "if": {
            "properties": {
                "execution_status": {"const": "completed"}
            }
        },
        "then": {
            "properties": {
                "rule_outputs": {"minItems": 1}
            }
        },
        "else": {
            "required": ["execution_reason"],
            "properties": {
                "rule_outputs": {"maxItems": 0}
            }
        }
    }
]


SCHEMAS = {
    "common": common, "mission_rules": mission_rules, "evidence_manifest": evidence_manifest,
    "evidence_bundle": evidence_bundle, "trust_state": trust_state, "decision": decision,
    "baseline_result": baseline_result,
}

# ---------------------------------------------------------------- synthetic examples
H = lambda n: f"{n:064x}"  # obviously synthetic hashes
SYN = {"kind": "synthetic_example", "generated_by": "A4-02-FZ draft",
       "note": "Synthetic values for illustration only. Not an experiment result."}
RUN, MSN = "RUN-EX-001", "MSN-EX-ALT-01"
BIN, TLOG, JSONL = f"{RUN}:bin", f"{RUN}:tlog", f"{RUN}:jsonl"
POLICY = H(0xA1)

EXAMPLES = {
    "mission_rules": {
        "schema": "droneguard.mission_rules", "schema_version": VERSION, "data_provenance": SYN,
        "mission_id": MSN, "policy_version": "1.0", "planned_run_ids": [RUN],
        "approved_by": "evidence custodian", "approved_at_utc": "2026-12-09T14:00:00Z",
        "valid_from_utc": "2026-12-09T14:00:00Z", "valid_until_utc": "2026-12-10T21:00:00Z",
        "rules": {
            "altitude": {"max_altitude_m": 120, "altitude_reference": "relative_home"},
            "geofence": {"shape": "circle", "center": "home", "radius_m": 150, "margin_m": 2},
            "operating_time": {"window_start_local": "18:00", "window_end_local": "21:00",
                               "timezone": "Asia/Riyadh", "applies_to": "armed_period"},
        },
    },
    "evidence_manifest": {
        "schema": "droneguard.evidence_manifest", "schema_version": VERSION, "data_provenance": SYN,
        "manifest_id": "MAN-EX-001", "mission_id": MSN, "run_id": RUN, "policy_hash": POLICY,
        "created_at_utc": "2026-12-09T15:52:10Z",
        "collector": {"host": "benchmark-desktop", "tool_version": "dg-cli 0.1.0", "clock_source": "ntp"},
        "files": [
            {"source_id": BIN, "source_type": "bin", "path": "logs/00000002.BIN", "size_bytes": 1048576,
             "sha256": H(1), "hashed_at_utc": "2026-12-09T15:52:05Z"},
            {"source_id": JSONL, "source_type": "jsonl", "path": "telemetry/telemetry.jsonl", "size_bytes": 524288,
             "sha256": H(2), "recording_started_at_utc": "2026-12-09T15:44:30Z",
             "recording_closed_at_utc": "2026-12-09T15:51:58Z", "hashed_at_utc": "2026-12-09T15:52:00Z"},
            {"source_id": TLOG, "source_type": "tlog", "path": "mp/mav.tlog", "size_bytes": 786432,
             "sha256": H(3), "hashed_at_utc": "2026-12-09T15:52:03Z"},
        ],
        "signature": {"algorithm": "Ed25519", "key_id": H(0xBEEF), "signed_at_utc": "2026-12-09T15:52:10Z",
                      "value_b64": "U1lOVEhFVElDLUVYQU1QTEUtU0lHTkFUVVJF", "signed_content": "canonical_json_without_signature"},
    },
    "evidence_bundle": {
        "schema": "droneguard.evidence_bundle", "schema_version": VERSION, "data_provenance": SYN,
        "bundle_id": "BND-EX-001", "mission_id": MSN, "run_id": RUN, "created_at_utc": "2026-12-09T16:00:00Z",
        "manifest": {"path": "manifest.json", "sha256": H(4)},
        "mission_rules": {"path": "mission_rules.json", "sha256": H(5), "policy_hash": POLICY,
                          "signature_path": "mission_rules.json.sig"},
        "pinned_public_key": {"key_id": H(0xBEEF), "pinned_from": "custodian handover record"},
        "sources": [
            {"source_id": BIN, "source_type": "bin", "role": "onboard_log", "path": "logs/00000002.BIN",
             "sha256": H(1), "size_bytes": 1048576, "producer": {"name": "ardupilot_sitl", "version": "4.6.3"},
             "controller_id": "SITL-1", "time_base": "TimeUS"},
            {"source_id": JSONL, "source_type": "jsonl", "role": "droneguard_telemetry", "path": "telemetry/telemetry.jsonl",
             "sha256": H(2), "size_bytes": 524288, "producer": {"name": "c1_recorder", "version": "0.1.0"},
             "controller_id": "SITL-1", "time_base": "gcs_receive_utc"},
            {"source_id": TLOG, "source_type": "tlog", "role": "gcs_telemetry_log", "path": "mp/mav.tlog",
             "sha256": H(3), "size_bytes": 786432, "producer": {"name": "mission_planner", "version": "1.3.83"},
             "controller_id": "SITL-1", "time_base": "time_boot_ms"},
        ],
    },
    "trust_state": {
        "schema": "droneguard.trust_state", "schema_version": VERSION, "data_provenance": SYN,
        "assessment_id": "TS-EX-001", "mission_id": MSN, "run_id": RUN,
        "bundle": {"path": "bundle.json", "sha256": H(6)}, "assessed_at_utc": "2026-12-09T16:01:00Z",
        "engine_version": "0.1.0", "thresholds_profile": {"profile_id": "draft-2026-12-03", "status": "draft"},
        "states": [
            {"state": "integrity", "source_id": BIN, "status": "satisfied", "assessed_by": "C4",
             "reasons": [{"code": "HASH_MATCH_SIGNED", "text": "SHA-256 matches the signed manifest; signature valid with the pinned key."}]},
            {"state": "collection_time", "source_id": JSONL, "status": "unknown", "assessed_by": "C5",
             "reasons": [{"code": "TIME_CONDITIONS_PENDING", "text": "Collection-time verification conditions are set at the 4 Dec review."}]},
            {"state": "temporal_coverage", "source_id": BIN, "status": "satisfied", "assessed_by": "C5",
             "reasons": [{"code": "ARMED_PERIOD_COVERED", "text": "Records cover the armed period with no gap above the draft threshold."}],
             "measurements": [{"name": "max_gap", "value": 0.4, "unit": "s", "threshold_name": "max_gap_s"}]},
            {"state": "measurement_quality", "source_id": BIN, "status": "satisfied", "assessed_by": "C5",
             "reasons": [{"code": "GPS_EKF_OK", "text": "GPS fix and EKF status within the draft limits."}]},
            {"state": "source_consistency", "source_pair": [BIN, JSONL], "status": "failed", "assessed_by": "C6",
             "reasons": [{"code": "ALTITUDE_CONFLICT", "text": "Aligned records disagree on altitude beyond the draft tolerance."}],
             "measurements": [{"name": "max_altitude_difference", "value": 40.0, "unit": "m", "threshold_name": "altitude_tolerance_m"},
                              {"name": "max_time_offset", "value": 38, "unit": "ms", "threshold_name": "alignment_tolerance_ms"}],
             "evidence_refs": [{"source_id": BIN, "file_sha256": H(1), "message_type": "POS", "field": "RelHomeAlt",
                                "record_index_range": [900, 1983]},
                               {"source_id": JSONL, "file_sha256": H(2), "message_type": "GLOBAL_POSITION_INT",
                                "field": "relative_alt", "record_index_range": [450, 1010]}]},
        ],
    },
    "decision": {
        "schema": "droneguard.decision", "schema_version": VERSION, "data_provenance": SYN,
        "decision_id": "DEC-EX-001", "mission_id": MSN, "run_id": RUN, "decided_at_utc": "2026-12-09T16:01:05Z",
        "engine_version": "0.1.0", "variant": "full",
        "inputs": {"bundle": {"path": "bundle.json", "sha256": H(6)},
                   "trust_state": {"path": "trust_state.json", "sha256": H(7)}, "mission_rules_policy_hash": POLICY},
        "decision_policy": {"policy_id": "draft-2026-12-03", "status": "draft"},
        "rule_results": [
            {"rule_id": "altitude", "outcome": "inconclusive",
             "required_states": [{"state": "integrity", "source_id": BIN, "status": "satisfied"},
                                 {"state": "source_consistency", "source_pair": [BIN, JSONL], "status": "failed"}],
             "eligible_sources": [],
             "excluded_sources": [{"source_id": BIN, "reason": {"code": "UNRESOLVED_CONFLICT", "text": "Altitude conflicts with the telemetry record."}},
                                  {"source_id": JSONL, "reason": {"code": "UNRESOLVED_CONFLICT", "text": "Altitude conflicts with the onboard log."}}],
             "reasons": [{"code": "NO_ELIGIBLE_EVIDENCE", "text": "Sources disagree on altitude and the conflict cannot be resolved."}]},
            {"rule_id": "geofence", "outcome": "compliant",
             "required_states": [{"state": "integrity", "source_id": BIN, "status": "satisfied"},
                                 {"state": "temporal_coverage", "source_id": BIN, "status": "satisfied"},
                                 {"state": "measurement_quality", "source_id": BIN, "status": "satisfied"}],
             "eligible_sources": [BIN], "observed": {"max_distance_from_center_m": 0.1},
             "reasons": [{"code": "WITHIN_LIMIT", "text": "Maximum distance from home stays inside the radius."}],
             "evidence_refs": [{"source_id": BIN, "file_sha256": H(1), "message_type": "POS", "record_index_range": [0, 2662]}]},
            {"rule_id": "operating_time", "outcome": "inconclusive",
             "required_states": [{"state": "collection_time", "source_id": JSONL, "status": "unknown"}],
             "eligible_sources": [],
             "reasons": [{"code": "REQUIRED_STATE_UNKNOWN", "text": "Collection time is not verified."}]},
        ],
        "mission_result": {"outcome": "inconclusive", "aggregation": "draft-any-inconclusive",
                           "reasons": [{"code": "RULE_INCONCLUSIVE", "text": "Two rules are inconclusive."}]},
    },
    "baseline_result": {
        "schema": "droneguard.baseline_result", "schema_version": VERSION, "data_provenance": SYN,
        "result_id": "BSL-EX-001", "mission_id": MSN, "run_id": RUN,
        "baseline": {"name": "single_log_check", "version": "a3-submission", "configuration": "A3 configuration, 120 m / 150 m"},
        "inputs": [{"source_id": BIN, "sha256": H(1)}], "produced_at_utc": "2026-12-09T16:02:00Z", "adapter_version": "0.1.0",
        "execution_status": "completed",
        "rule_outputs": [
            {"rule_id": "altitude", "output_kind": "decision", "original_output": "Compliant", "baseline_decision": "compliant"},
            {"rule_id": "geofence", "output_kind": "decision", "original_output": "Compliant", "baseline_decision": "compliant"},
            {"rule_id": "operating_time", "output_kind": "not_applicable",
             "original_output": "Operating time is not checked by this tool.",
             "note": "Capability absent; not an Inconclusive outcome."},
        ],
    },
}



# Synthetic references for interface validation only.
# These are not verified flight evidence.

for state in EXAMPLES["trust_state"]["states"]:
    if state["status"] != "satisfied":
        continue

    if state.get("evidence_refs"):
        continue

    source_id = state["source_id"]

    source = next(
        s for s in EXAMPLES["evidence_bundle"]["sources"]
        if s["source_id"] == source_id
    )

    evidence = {
        "source_id": source_id,
        "file_sha256": source["sha256"],
    }

    if state["state"] == "temporal_coverage":
        evidence["message_type"] = "POS"
        evidence["record_index_range"] = [0, 2662]

    elif state["state"] == "measurement_quality":
        evidence["message_type"] = "GPS"

    state["evidence_refs"] = [evidence]


# Illustrative assessment scopes, not experimental results.

for state in EXAMPLES["trust_state"]["states"]:

    name = state["state"]

    if name == "integrity":
        scope = {"kind": "whole_file"}

    elif name == "collection_time":
        scope = {
            "kind": "unknown",
            "measurement": "time"
        }

    elif name == "temporal_coverage":
        scope = {
            "kind": "record_range",
            "record_index_range": [0, 2662]
        }

    elif name == "measurement_quality":
        scope = {
            "kind": "record_range",
            "measurement": "gps_ekf",
            "record_index_range": [0, 2662]
        }

    elif name == "source_consistency":
        scope = {
            "kind": "aligned_overlap",
            "measurement": "altitude"
        }

    else:
        raise ValueError(name)

    state["scope"] = scope


# P4: Proposed context and configuration requirements.

mission_rules["required"].append("planned_run_ids")

mission_rules["properties"]["planned_run_ids"][
    "minItems"
] = 1

common["$defs"]["thresholds_profile"][
    "required"
].append("file")

common["$defs"]["thresholds_profile"]["allOf"] = [
    {
        "if": {
            "properties": {
                "status": {"const": "frozen"}
            }
        },
        "then": {
            "required": ["frozen_at"]
        }
    }
]

decision["properties"]["decision_policy"][
    "required"
].append("file")

source_item = evidence_bundle[
    "properties"
]["sources"]["items"]

source_item["required"].append("controller_id")

source_item["properties"]["controller_id"] = {
    "type": ["string", "null"],
    "minLength": 1,
    "description": (
        "Controller identity; null means unknown dependence, "
        "not independence."
    )
}

decision["required"].append("variant")

decision["properties"]["variant"]["enum"] = [
    "rule_only",
    "integrity_only",
    "cross_log_only",
    "full"
]

# Synthetic references: format validation only.

EXAMPLES["mission_rules"]["planned_run_ids"] = [
    EXAMPLES["evidence_bundle"]["run_id"]
]

EXAMPLES["trust_state"]["thresholds_profile"]["file"] = {
    "path": "config/thresholds.json",
    "sha256": "a" * 64
}

EXAMPLES["decision"]["decision_policy"]["file"] = {
    "path": "config/decision_policy.json",
    "sha256": "b" * 64
}


def main():
    (ROOT / "schemas").mkdir(parents=True, exist_ok=True)
    (ROOT / "examples").mkdir(parents=True, exist_ok=True)
    for name, schema in SCHEMAS.items():
        (ROOT / "schemas" / f"{name}.schema.json").write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n")
    registry = Registry().with_resources(
        [(s["$id"], Resource.from_contents(s)) for s in SCHEMAS.values()]
        + [(f"common.schema.json", Resource.from_contents(common))]
    )
    for name, schema in SCHEMAS.items():
        Draft202012Validator.check_schema(schema)
    for name, ex in EXAMPLES.items():
        path = ROOT / "examples" / f"{name}.example.json"
        path.write_text(json.dumps(ex, indent=2, ensure_ascii=False) + "\n")
        v = Draft202012Validator(SCHEMAS[name], registry=registry,
                                 format_checker=Draft202012Validator.FORMAT_CHECKER)
        errors = list(v.iter_errors(ex))
        print(f"{name}: {'OK' if not errors else errors[0].message}")
        assert not errors


if __name__ == "__main__":
    main()
