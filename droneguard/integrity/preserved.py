"""Receipts preserved with the evidence - re-verification without the checkpoint server (D9).

During a flight the collector keeps every signed object it sends or receives:

    metadata/session_grant.json           signed by the server
    checkpoints/cp_NNNNNN.json            signed by the collector
    receipts/rc_NNNNNN.json               signed by the server
    receipts/session_end.json             signed by the server
    metadata/session_end_request.json     signed by the collector (from A5-02-FZ P1 on)

`preserved_export` arranges these files in the shape of the server export, so that the unchanged
verifier (C4) checks them with the pinned server key and the custodian-enrolled collector key.
Nothing is trusted because it is stored here: every object is accepted only through its signature
and its bindings, exactly as with the live export. Unsigned files (flight.json,
recording_session.json, reports) are not read.

What this basis cannot show, and why it is always labelled:
  * the server's own log of rejected submissions and incident reports is not available;
  * that the server still holds the same record is not confirmed;
  * the files sit in the operator's storage. Removing the newest checkpoints and receipts cannot be
    hidden (the end receipt names the terminal checkpoint), but removing the end receipt as well
    makes the session look unfinished rather than complete.
"""
from __future__ import annotations

import json
from pathlib import Path

SOURCE = "preserved_local"
BASIS = {"server_export": "live checkpoint server export",
         SOURCE: "signed receipts preserved with the evidence (checkpoint server not consulted)",
         "none": "no receipts available"}


def _load(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def preserved_export(flight_dir) -> dict | None:
    """Server-export-shaped document built only from signed files in the evidence folder.

    Returns None when no session grant is preserved (nothing could be verified from it).
    """
    d = Path(flight_dir)
    grant = _load(d / "metadata" / "session_grant.json")
    if not isinstance(grant, dict) or not isinstance(grant.get("payload"), dict):
        return None
    checkpoints = []
    for path in sorted((d / "checkpoints").glob("cp_*.json")):
        try:
            seq = int(path.stem.split("_")[1])
        except (IndexError, ValueError):
            continue
        checkpoint, receipt = _load(path), _load(d / "receipts" / f"rc_{seq:06d}.json")
        if isinstance(checkpoint, dict) and isinstance(receipt, dict):     # without a receipt it is not anchored
            checkpoints.append({"seq": seq, "checkpoint": checkpoint, "receipt": receipt})
    return {"source": SOURCE, "session_id": grant["payload"].get("session_id"),
            "flight_id": grant["payload"].get("flight_id"), "grant": grant, "checkpoints": checkpoints,
            "incidents": [], "rejections": [],
            "end": _load(d / "receipts" / "session_end.json"),
            "end_request": _load(d / "metadata" / "session_end_request.json")}


def preserved_session_id(flight_dir, trust) -> str | None:
    """Session identifier taken from the server-signed grant (never from unsigned metadata)."""
    grant = _load(Path(flight_dir) / "metadata" / "session_grant.json")
    if isinstance(grant, dict) and trust.check(grant, "server") == "VALID":
        return grant["payload"].get("session_id")
    return None
