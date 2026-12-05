"""Ed25519 keys, signed envelopes and pinned trust stores.

Four separate key roles (A4 Security Design, Table G2):
  custodian  - offline in production; signs mission rules, collector enrolment, run authorisation
  collector  - C2 on the capture side; signs checkpoints, session open/end and incident reports
  server     - checkpoint server; signs session grants and receipts
  mavlink    - 32-byte shared secret for MAVLink 2 signing (not Ed25519, handled in collection/)

A verifier never takes a public key from the evidence it is checking: keys come from a
trust store file that is provisioned separately (`TrustStore`).
Signed envelope: {"payload": <document>, "signature": {"alg","key_id","value"}} where the
signature covers canon(payload) exactly.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from .canonical import canon, sha256_hex

ROLES = ("custodian", "collector", "server")


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def unb64(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


def key_id_of(public_raw: bytes) -> str:
    return "ed25519:" + sha256_hex(public_raw)[:16]


class SigningKey:
    def __init__(self, private: Ed25519PrivateKey):
        self._private = private
        self.public_raw = private.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        self.key_id = key_id_of(self.public_raw)
        self.public_b64 = b64(self.public_raw)

    @classmethod
    def generate(cls) -> "SigningKey":
        return cls(Ed25519PrivateKey.generate())

    @classmethod
    def load(cls, path) -> "SigningKey":
        return cls(serialization.load_pem_private_key(Path(path).read_bytes(), password=None))

    def save(self, path) -> None:
        """Write the private key with owner-only permissions (0600); never inside evidence folders."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(path.parent, 0o700)
        pem = self._private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                          serialization.NoEncryption())
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(pem)

    def sign(self, payload) -> dict:
        """Return a signed envelope; the signature covers canon(payload)."""
        return {"payload": payload,
                "signature": {"alg": "Ed25519", "key_id": self.key_id,
                              "value": b64(self._private.sign(canon(payload)))}}


def verify_envelope(envelope: dict, public_b64: str) -> bool:
    """True only if the envelope's signature over canon(payload) verifies with this public key."""
    try:
        sig = envelope["signature"]
        if sig.get("alg") != "Ed25519":
            return False
        Ed25519PublicKey.from_public_bytes(unb64(public_b64)).verify(unb64(sig["value"]), canon(envelope["payload"]))
        return True
    except (InvalidSignature, KeyError, TypeError, ValueError):
        return False


class TrustStore:
    """Pinned public keys by role. Loaded from a file that is not part of any evidence bundle."""

    def __init__(self, keys: dict | None = None):
        self.keys = dict(keys or {})  # key_id -> {"role","public_key","status"}

    @classmethod
    def load(cls, path) -> "TrustStore":
        return cls(json.loads(Path(path).read_text())["keys"])

    def save(self, path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"keys": self.keys}, indent=2, sort_keys=True))

    def pin(self, role: str, key: SigningKey | None = None, *, public_b64: str | None = None) -> str:
        public = key.public_b64 if key else public_b64
        kid = key_id_of(unb64(public))
        self.keys[kid] = {"role": role, "public_key": public, "status": "active"}
        return kid

    def revoke(self, key_id: str) -> None:
        if key_id in self.keys:
            self.keys[key_id]["status"] = "revoked"

    def check(self, envelope: dict, role: str) -> str:
        """VALID | UNKNOWN_SIGNER | REVOKED_KEY | WRONG_ROLE | INVALID_SIGNATURE for a signed envelope."""
        try:
            kid = envelope["signature"]["key_id"]
        except (KeyError, TypeError):
            return "INVALID_SIGNATURE"
        entry = self.keys.get(kid)
        if entry is None:
            return "UNKNOWN_SIGNER"
        if entry["role"] != role:
            return "WRONG_ROLE"
        if entry["status"] != "active":
            return "REVOKED_KEY"
        return "VALID" if verify_envelope(envelope, entry["public_key"]) else "INVALID_SIGNATURE"


def enrolment(custodian: SigningKey, collector: SigningKey, now_ms: int, valid_days: int = 30) -> dict:
    """Custodian-signed statement that registers a collector public key (how the key becomes trusted)."""
    return custodian.sign({"type": "collector_enrolment", "collector_key_id": collector.key_id,
                           "public_key": collector.public_b64, "valid_from_ms": now_ms,
                           "valid_to_ms": now_ms + valid_days * 86_400_000, "key_class": "test"})


def check_enrolment(envelope: dict, trust: TrustStore, now_ms: int) -> tuple[str, str | None]:
    """Validate a collector enrolment against the pinned custodian key. Returns (status, collector public key)."""
    status = trust.check(envelope, "custodian")
    if status != "VALID":
        return status, None
    p = envelope["payload"]
    if p.get("type") != "collector_enrolment" or key_id_of(unb64(p["public_key"])) != p["collector_key_id"]:
        return "INVALID_ENROLMENT", None
    if not (p["valid_from_ms"] <= now_ms <= p["valid_to_ms"]):
        return "ENROLMENT_EXPIRED", None
    return "VALID", p["public_key"]
