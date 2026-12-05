"""Deterministic serialization and hashing used for every signed or hashed DroneGuard document.

Canonical form (a strict subset of RFC 8785 JCS):
  * UTF-8, object keys sorted, no insignificant whitespace;
  * values are objects, arrays, strings, integers, booleans or null;
  * floats are rejected, so numbers never depend on a serializer (time is integer ms,
    distance integer mm, coordinates integer 1e-7 degrees);
  * object keys are ASCII, which makes Python's ordering equal to the JCS ordering.

What is hashed and signed: always `canon(payload)` -- the exact bytes returned here.
"""
from __future__ import annotations

import hashlib
import json


def _check(value, path="$"):
    if isinstance(value, bool) or value is None or isinstance(value, (int, str)):
        return
    if isinstance(value, float):
        raise TypeError(f"float not allowed in canonical document at {path}")
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str) or not key.isascii():
                raise TypeError(f"non-ASCII or non-string key at {path}")
            _check(item, f"{path}.{key}")
        return
    if isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _check(item, f"{path}[{index}]")
        return
    raise TypeError(f"unsupported type {type(value).__name__} at {path}")


def canon(payload) -> bytes:
    """Canonical bytes of a JSON-compatible document."""
    _check(payload)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(payload) -> str:
    """SHA-256 (hex) of the canonical bytes of a document."""
    return sha256_hex(canon(payload))


def file_sha256(path, chunk=1 << 20) -> tuple[str, int]:
    """SHA-256 and size of a file's actual bytes."""
    h, size = hashlib.sha256(), 0
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk)
            if not block:
                break
            h.update(block)
            size += len(block)
    return h.hexdigest(), size
