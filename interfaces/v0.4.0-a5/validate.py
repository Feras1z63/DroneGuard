"""Minimal JSON Schema checker for the DroneGuard interface schemas (no third-party dependency).

Supports exactly the keywords the schemas in this folder use: type, enum, const, required,
properties, additionalProperties, patternProperties (".*" only), items, anyOf, minimum, and local
"$ref": "#/$defs/<name>". Anything else in a schema raises, so that a keyword is never silently
ignored. For general use, any standard validator (draft 2020-12) accepts the same files.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
KNOWN = {"$schema", "$id", "$defs", "title", "description", "type", "enum", "const", "required", "properties",
         "additionalProperties", "patternProperties", "items", "anyOf", "minimum", "$ref"}
TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def load(name: str) -> dict:
    return json.loads((HERE / "schemas" / f"{name}.schema.json").read_text())


def _is(value, kind: str) -> bool:
    if kind == "integer":
        return type(value) is int
    if kind == "number":
        return type(value) in (int, float)
    return isinstance(value, TYPES[kind]) and not (kind != "boolean" and isinstance(value, bool))


def errors(value, schema: dict, root: dict | None = None, path: str = "$") -> list[str]:
    """Every violation as 'path: message'; an empty list means the value conforms."""
    root = root if root is not None else schema
    unknown = set(schema) - KNOWN
    if unknown:
        raise ValueError(f"unsupported schema keyword(s) at {path}: {sorted(unknown)}")
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/$defs/"):
            raise ValueError(f"only local $defs references are supported: {ref}")
        return errors(value, root["$defs"][ref[len("#/$defs/"):]], root, path)
    out = []
    if "anyOf" in schema:
        if not any(not errors(value, option, root, path) for option in schema["anyOf"]):
            out.append(f"{path}: matches none of the allowed alternatives")
    if "type" in schema:
        kinds = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is(value, k) for k in kinds):
            return out + [f"{path}: expected {' or '.join(kinds)}, found {type(value).__name__}"]
    if "const" in schema and value != schema["const"]:
        out.append(f"{path}: must be {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{path}: {value!r} is not one of the defined values")
    if "minimum" in schema and type(value) in (int, float) and value < schema["minimum"]:
        out.append(f"{path}: below the minimum {schema['minimum']}")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                out.append(f"{path}: required field '{key}' is missing")
        props = schema.get("properties", {})
        for key, item in value.items():
            if key in props:
                out += errors(item, props[key], root, f"{path}.{key}")
            elif ".*" in schema.get("patternProperties", {}):
                out += errors(item, schema["patternProperties"][".*"], root, f"{path}.{key}")
            elif schema.get("additionalProperties") is False:
                out.append(f"{path}: field '{key}' is not defined")
            elif isinstance(schema.get("additionalProperties"), dict):
                out += errors(item, schema["additionalProperties"], root, f"{path}.{key}")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            out += errors(item, schema["items"], root, f"{path}[{i}]")
    return out


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3:
        raise SystemExit("usage: validate.py <schema name> <document.json>   e.g. validate.py flight_report report.json")
    found = errors(json.loads(Path(sys.argv[2]).read_text()), load(sys.argv[1]))
    print("\n".join(found) if found else "conforms")
    raise SystemExit(1 if found else 0)
