"""C4 - post-flight integrity verification.

Re-hashes the preserved original bytes and checks them against what the checkpoint server
anchored. Three results are kept apart everywhere:
  * cryptographic verification status (this module),
  * automated test outcome (tests / Security Lab),
  * flight compliance decision (C7).
Trusted inputs: the pinned trust store (custodian + server public keys) and the server's own
export. Public keys found inside the evidence folder are never used. A verification error is
reported as ERROR, never as success.

A valid signature never establishes a binding on its own (A5-02-FZ). Independently of what the
server accepted at submission time, this module recomputes:
  * the checkpoint's policy hash against the custodian-signed run authorisation;
  * the anchor link (previous receipt digest and nonce) against the receipt chain;
  * the session-end receipt: object type, session, flight, last sequence, the terminal
    checkpoint digest, and end_digest against the collector's signed session-end request.
"""
from __future__ import annotations

import json
from pathlib import Path, PureWindowsPath

from ..core import keys as K
from ..core.canonical import digest, file_sha256
from .preserved import BASIS, SOURCE as PRESERVED

RESULTS = ("VERIFIED", "HASH_MISMATCH", "INVALID_SIGNATURE", "UNKNOWN_SIGNER", "MISSING_EVIDENCE",
           "MISSING_RECEIPT", "INVALID_RECEIPT", "BROKEN_CHAIN", "REPLAY_DETECTED", "PENDING", "UNKNOWN", "ERROR",
           "FAILED_BEFORE_SUBMISSION", "POLICY_MISMATCH")
END_STATES = ("VERIFIED", "MISSING", "INVALID", "UNBOUND")
# Finding codes of this module; a server rejection code or a segment result can also appear as a finding.
FINDING_CODES = ("POLICY_NOT_TRUSTED", "POLICY_MISMATCH", "CHAIN_INCOMPLETE", "MISSING_RECEIPT", "INVALID_RECEIPT",
                 "BROKEN_CHAIN", "BAD_RECEIPT_LINK", "REPLAY_DETECTED", "INVALID_SESSION_END", "SESSION_END_UNBOUND",
                 "UNEXPECTED_EVIDENCE", "ERROR")


def _payload(env) -> dict:
    p = env.get("payload") if isinstance(env, dict) else None
    return p if isinstance(p, dict) else {}


def check_session_end(end, requests, trust: K.TrustStore, collector_pub, *, flight_id: str, session_id,
                      terminal_seq, terminal_digest) -> tuple[str, dict, str]:
    """Validate the session-end receipt. Returns (state, checks, detail).

    VERIFIED  every binding holds;
    MISSING   no end receipt;
    INVALID   a binding is contradicted (wrong object, other session/flight, other last sequence,
              other terminal checkpoint, end_digest of another request, bad signature);
    UNBOUND   the receipt is well-formed but the collector's signed session-end request is not
              available, so end_digest cannot be recomputed (sessions closed before A5-02-FZ).
    Only VERIFIED lets a session count as complete; completeness additionally needs every
    checkpoint anchored and the terminal checkpoint marked final (decided by the caller).
    """
    if not end:
        return "MISSING", {}, "no session-end receipt"
    e = _payload(end)
    checks = {"server_signature": trust.check(end, "server") == "VALID",
              "type": e.get("type") == "session_end_receipt",
              "session_id": session_id is not None and e.get("session_id") == session_id,
              "flight_id": e.get("flight_id") == flight_id,
              "last_seq": terminal_seq is not None and e.get("last_seq") == terminal_seq}
    if "last_checkpoint_digest" in e:        # receipts issued from A5-02-FZ on name the terminal checkpoint
        checks["receipt_terminal_digest"] = terminal_digest is not None and e["last_checkpoint_digest"] == terminal_digest
    request = next((r for r in requests if r and digest(_payload(r)) == e.get("end_digest")), None)
    if request is None:
        checks["end_digest"] = False if any(requests) else None
    else:
        q = _payload(request)
        checks["end_digest"] = True
        checks["request_signature"] = bool(collector_pub) and K.verify_envelope(request, collector_pub)
        checks["request_binding"] = (q.get("type") == "session_end" and q.get("session_id") == session_id
                                     and q.get("flight_id") == flight_id and q.get("last_seq") == terminal_seq
                                     and terminal_digest is not None
                                     and q.get("last_checkpoint_digest") == terminal_digest)
    failed = [k for k, v in checks.items() if v is False]
    if failed:
        return "INVALID", checks, "failed: " + ", ".join(failed)
    if checks["end_digest"] is None:
        return "UNBOUND", checks, "session-end request unavailable: end_digest cannot be recomputed"
    return "VERIFIED", checks, ""


def _load(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _raw_root(flight_dir: Path) -> Path:
    """The raw directory must not redirect to another location."""
    root = flight_dir.resolve() / "raw"
    if root.is_symlink() or root.resolve() != root:
        raise ValueError("unsafe raw evidence directory")
    return root


def _evidence_path(flight_dir: Path, segment_id: str) -> Path:
    """Accept only relative evidence paths with no symbolic links."""
    if (not isinstance(segment_id, str) or not segment_id
            or "\\" in segment_id or "\x00" in segment_id
            or PureWindowsPath(segment_id).drive
            or any(part in ("", ".", "..") for part in segment_id.split("/"))):
        raise ValueError("unsafe evidence segment path")
    root = _raw_root(flight_dir)
    path = root
    for part in segment_id.split("/"):
        path = path / part
        if path.is_symlink():
            raise ValueError("symbolic links are not allowed in evidence paths")
    resolved = path.resolve()
    if not resolved.is_relative_to(root) or resolved != path:
        raise ValueError("evidence path leaves the raw directory or redirects")
    return resolved


def verify_flight(flight_dir, trust: K.TrustStore, server_export: dict | None, now_ms: int,
                  flight_id: str | None = None) -> dict:
    """Return the anchoring_verification document for one flight."""
    d = Path(flight_dir)
    fid = flight_id or d.name     # the flight this evidence claims to belong to
    findings: list[dict] = []
    out = {"schema": "droneguard.anchoring_verification/0.4.0-a5", "flight_id": fid, "verified_utc_ms": now_ms,
           "policy": {}, "session": {}, "chain": {}, "segments": [], "findings": findings}

    def finding(code, **kw):
        findings.append(dict(code=code, **kw))

    # ---- policy and run binding (C4/C7: unverified binding => Inconclusive) ----
    policy = _load(d / "metadata" / "mission_rules.signed.json")
    auth = _load(d / "metadata" / "run_authorisation.json")
    p_status = trust.check(policy, "custodian") if policy else "MISSING"
    a_status = trust.check(auth, "custodian") if auth else "MISSING"
    bound = (p_status == "VALID" and a_status == "VALID"
             and auth["payload"]["policy_hash"] == digest(policy["payload"])
             and auth["payload"]["flight_id"] == fid)
    auth_hash = auth["payload"].get("policy_hash") if auth and a_status == "VALID" else None
    out["policy"] = {"signature": p_status, "run_authorisation": a_status, "bound_to_run": bool(bound),
                     "policy_hash": digest(policy["payload"]) if policy else None,
                     "clock": auth["payload"]["clock"] if auth and a_status == "VALID" else None,
                     # signed requirements of the run; exposed only from a valid authorisation bound to this run
                     "evidence_link": auth["payload"].get("evidence_link") if bound else None,
                     "software": auth["payload"].get("software") if bound else None,
                     "home": auth["payload"].get("home") if bound else None}
    if not bound:
        finding("POLICY_NOT_TRUSTED", detail=f"policy {p_status}, authorisation {a_status}")

    # ---- collector key: trusted only through the custodian-signed enrolment ----
    enrol = _load(d / "metadata" / "collector_enrolment.json")
    e_status, collector_pub = K.check_enrolment(enrol, trust, now_ms) if enrol else ("MISSING", None)
    out["session"]["collector_enrolment"] = e_status

    local = {int(p.stem.split("_")[1]): _load(p) for p in sorted((d / "checkpoints").glob("cp_*.json"))}
    grant = (server_export or {}).get("grant")
    anchored = {c["seq"]: c for c in (server_export or {}).get("checkpoints", [])}
    g_ok = (bool(grant) and trust.check(grant, "server") == "VALID" and grant["payload"].get("flight_id") == fid
            and grant["payload"].get("type") == "session_grant")
    receipt_source = "none" if not server_export else (
        PRESERVED if server_export.get("source") == PRESERVED else "server_export")
    out["session"].update(server_export="available" if receipt_source == "server_export" else
                          "not consulted" if receipt_source == PRESERVED else "unavailable",
                          receipt_source=receipt_source,
                          grant="VERIFIED" if g_ok else ("MISSING" if not grant else "INVALID_RECEIPT"),
                          session_id=grant["payload"]["session_id"] if grant else None,
                          end="MISSING",                    # decided after the chain walk (terminal checkpoint)
                          server_rejections=(server_export or {}).get("rejections", []),
                          incidents=len((server_export or {}).get("incidents", [])))
    if not server_export:
        finding("MISSING_RECEIPT", detail="server export unavailable; nothing can be treated as anchored")
    for rej in out["session"]["server_rejections"]:
        if rej["code"] in ("REPLAY_DETECTED", "CONFLICTING_CHECKPOINT", "BROKEN_CHAIN", "SEQUENCE_GAP",
                           "BAD_RECEIPT_LINK", "POLICY_MISMATCH", "END_MISMATCH"):
            finding(rej["code"], detail=rej["detail"], where="server log", received_ms=rej["received_ms"])

    prev_cp = digest(grant["payload"]) if g_ok else None
    prev_rc = prev_cp
    prev_nonce = grant["payload"].get("nonce") if g_ok else None
    chain_ok, seqs = bool(g_ok), sorted(set(local) | set(anchored))
    seen_segments: set[str] = set()
    last_final = False
    terminal = {"seq": None, "digest": None, "final": False}      # newest checkpoint the server anchored
    for seq in seqs:
        env_local, a = local.get(seq), anchored.get(seq)
        env = a["checkpoint"] if a else env_local
        cp = {"seq": seq, "signature": "UNKNOWN", "chain": "UNKNOWN", "receipt": "MISSING_RECEIPT",
              "anchoring": "unanchored", "server_received_utc_ms": None, "policy": "UNKNOWN",
              "anchor_link": "UNKNOWN"}
        if env is None:
            continue
        payload = env["payload"]
        cp_digest = digest(payload)
        cp["checkpoint_digest"] = cp_digest
        cp["signature"] = ("UNKNOWN_SIGNER" if not collector_pub or
                           env["signature"].get("key_id") != K.key_id_of(K.unb64(collector_pub))
                           else ("VALID" if K.verify_envelope(env, collector_pub) else "INVALID_SIGNATURE"))
        if a and env_local and digest(env_local["payload"]) != cp_digest:
            cp["chain"] = "BROKEN_CHAIN"
            finding("BROKEN_CHAIN", seq=seq, detail="local checkpoint differs from the anchored checkpoint")
        if a:
            r = a["receipt"]
            rp = r.get("payload", {})
            terminal = {"seq": seq, "digest": cp_digest, "final": bool(payload.get("final"))}
            r_ok = (trust.check(r, "server") == "VALID" and rp.get("type") == "receipt"
                    and rp.get("checkpoint_digest") == cp_digest
                    and rp.get("seq") == seq and rp.get("session_id") == payload.get("session_id")
                    and rp.get("flight_id") == fid)
            cp["receipt"] = "VERIFIED" if r_ok else "INVALID_RECEIPT"
            if r_ok:
                cp["anchoring"] = rp["anchoring_status"]
                cp["server_received_utc_ms"] = rp["server_received_utc_ms"]
                cp["gap_ms"] = rp["gap_ms"]
                link_ok = payload.get("prev_checkpoint_digest") == prev_cp and rp.get("prev_receipt_digest") == prev_rc
                if cp["chain"] == "UNKNOWN":
                    cp["chain"] = "VERIFIED" if link_ok and chain_ok else "BROKEN_CHAIN"
                if not link_ok:
                    finding("BROKEN_CHAIN", seq=seq, detail="previous checkpoint or receipt digest does not match")
                # anchor link, recomputed here rather than taken from the server's acceptance
                link = payload.get("anchor_link")
                if not chain_ok:                       # an earlier receipt is unusable: nothing to compare with
                    a_ok = True
                elif isinstance(link, dict) and link.get("type") == "receipt":    # built on the previous receipt: digest and nonce must be its own
                    a_ok = (prev_rc is not None and isinstance(prev_nonce, str) and bool(prev_nonce)
                            and link.get("digest") == prev_rc
                            and link.get("nonce") == prev_nonce and rp["anchoring_status"] in ("on_time", "late"))
                    cp["anchor_link"] = "VERIFIED" if a_ok else "BAD_RECEIPT_LINK"
                else:                                  # built during an outage: only valid if labelled as such
                    a_ok = (isinstance(link, dict) and link.get("type") == "none"
                            and rp["anchoring_status"] == "after_reconnect")
                    cp["anchor_link"] = "NONE_AFTER_RECONNECT" if a_ok else "BAD_RECEIPT_LINK"
                if not a_ok:
                    cp["chain"] = "BROKEN_CHAIN"
                    finding("BAD_RECEIPT_LINK", seq=seq,
                            detail="anchor link does not match the previous receipt's digest and nonce, "
                                   "or contradicts the receipt's anchoring status")
                prev_cp, prev_rc, prev_nonce = cp_digest, digest(rp), rp.get("next_nonce")
            else:
                finding("INVALID_RECEIPT", seq=seq)
                chain_ok = False
        else:
            finding("MISSING_RECEIPT", seq=seq, detail="checkpoint exists locally but was never anchored")
            chain_ok = False
        if cp["signature"] != "VALID":
            finding(cp["signature"], seq=seq)
        if (payload.get("type") != "checkpoint" or payload.get("seq") != seq or payload.get("flight_id") != fid
                or (grant and payload.get("session_id") != grant["payload"]["session_id"])):
            cp["chain"] = "REPLAY_DETECTED"
            finding("REPLAY_DETECTED", seq=seq,
                    detail="checkpoint carries another flight, session or sequence identifier")
        if auth_hash is not None:
            cp["policy"] = "VERIFIED" if payload.get("policy_hash") == auth_hash else "POLICY_MISMATCH"
            if cp["policy"] != "VERIFIED":
                finding("POLICY_MISMATCH", seq=seq,
                        detail="checkpoint policy hash differs from the custodian-signed run authorisation")
        if cp["chain"] != "VERIFIED" or cp["signature"] != "VALID" or cp["receipt"] != "VERIFIED":
            chain_ok = False
        last_final = bool(payload.get("final"))
        out["chain"][str(seq)] = cp

        for entry in payload.get("segments", []):
            seen_segments.add(entry["segment_id"])
            seg = {"segment_id": entry["segment_id"], "source": entry["source_id"], "checkpoint_seq": seq,
                   "segment_seq": entry.get("seq"), "expected_sha256": entry["sha256"], "expected_size": entry["size"],
                   "start_utc_ms": entry.get("start_utc_ms"), "end_utc_ms": entry.get("end_utc_ms"),
                   "first_committed": entry.get("first_committed"), "signature": cp["signature"],
                   "receipt": cp["receipt"], "anchoring": cp["anchoring"], "chain": cp["chain"],
                   "server_received_utc_ms": cp["server_received_utc_ms"]}
            try:
                path = _evidence_path(d, entry["segment_id"])
                if path.is_file():
                    seg["recomputed_sha256"], seg["actual_size"] = file_sha256(path)
                    seg["hash_comparison"] = "MATCH" if seg["recomputed_sha256"] == entry["sha256"] else "MISMATCH"
                else:
                    seg["recomputed_sha256"], seg["hash_comparison"] = None, "MISSING"
            except (OSError, ValueError, RuntimeError) as error:
                seg["recomputed_sha256"], seg["hash_comparison"], seg["error"] = None, "ERROR", str(error)
            if seg["hash_comparison"] == "ERROR":
                result = "ERROR"
            elif cp["signature"] != "VALID":
                result = cp["signature"]
            elif cp["policy"] == "POLICY_MISMATCH":
                result = "POLICY_MISMATCH"
            elif cp["chain"] in ("BROKEN_CHAIN", "REPLAY_DETECTED"):
                result = cp["chain"]
            elif cp["receipt"] != "VERIFIED":
                result = cp["receipt"]
            elif entry.get("status") == "failed_before_submission":
                result = "FAILED_BEFORE_SUBMISSION"
            elif seg["hash_comparison"] == "MISSING":
                result = "MISSING_EVIDENCE"
            elif seg["hash_comparison"] == "MISMATCH":
                result = "HASH_MISMATCH"
            else:
                result = "VERIFIED"
            seg["result"] = result
            seg["explanation"] = EXPLAIN[result]
            if result != "VERIFIED":
                finding(result, segment_id=entry["segment_id"], seq=seq)
            out["segments"].append(seg)

    # ---- completeness -----------------------------------------------------
    expected = list(range(1, (max(seqs) if seqs else 0) + 1))
    missing = [s for s in expected if s not in anchored]
    out["session"]["checkpoints_anchored"] = len(anchored)
    out["session"]["missing_checkpoints"] = missing
    exp = server_export or {}
    end_state, end_checks, end_detail = check_session_end(
        exp.get("end"), [exp.get("end_request"), _load(d / "metadata" / "session_end_request.json")],
        trust, collector_pub, flight_id=fid, session_id=grant["payload"].get("session_id") if g_ok else None,
        terminal_seq=terminal["seq"], terminal_digest=terminal["digest"])
    out["session"]["end"] = end_state
    out["session"]["end_checks"] = end_checks
    out["session"]["terminal_checkpoint"] = terminal
    if end_state == "INVALID":
        finding("INVALID_SESSION_END", detail=end_detail)
    elif end_state == "UNBOUND":
        finding("SESSION_END_UNBOUND", detail=end_detail)
    out["session"]["complete"] = (bool(seqs) and not missing and last_final and terminal["final"]
                                  and end_state == "VERIFIED")
    if seqs and not out["session"]["complete"]:
        finding("CHAIN_INCOMPLETE", detail="no final checkpoint / session end receipt: tail coverage is Unknown")
    try:
        raw = _raw_root(d)
        for path in sorted(raw.rglob("*")):
            rel = path.relative_to(raw).as_posix()
            if path.is_symlink():
                finding("ERROR", segment_id=rel, detail="symbolic link in evidence inventory")
            elif path.is_file() and rel not in seen_segments:
                finding("UNEXPECTED_EVIDENCE", segment_id=rel, detail="file is not listed in any checkpoint")
    except (OSError, ValueError, RuntimeError) as error:
        finding("ERROR", detail=str(error))
    results = [s["result"] for s in out["segments"]]
    out["summary"] = {"basis": BASIS[receipt_source],
                      "segments": len(results), "verified": results.count("VERIFIED"),
                      "not_verified": len(results) - results.count("VERIFIED"),
                      "evidence_integrity": "VERIFIED" if results and all(r == "VERIFIED" for r in results)
                      and bound and out["session"]["complete"]
                      and not any(f["code"] == "ERROR" for f in findings)
                      else "FAILED" if any(
                          r in ("HASH_MISMATCH", "MISSING_EVIDENCE", "INVALID_SIGNATURE", "BROKEN_CHAIN",
                                "REPLAY_DETECTED", "FAILED_BEFORE_SUBMISSION", "INVALID_RECEIPT",
                                "POLICY_MISMATCH") for r in results)
                      else "INCOMPLETE"}
    return out


EXPLAIN = {
    "VERIFIED": "Recomputed SHA-256 equals the anchored digest; collector signature, chain and server receipt verify.",
    "HASH_MISMATCH": "The stored bytes no longer produce the anchored digest: the segment changed after it was committed.",
    "MISSING_EVIDENCE": "An anchored segment is no longer in the evidence store.",
    "FAILED_BEFORE_SUBMISSION": "The collector found this segment altered before submission and reported it as failed.",
    "INVALID_SIGNATURE": "The checkpoint signature does not verify with the enrolled collector key.",
    "UNKNOWN_SIGNER": "The checkpoint was signed by a key that is not enrolled by the custodian.",
    "MISSING_RECEIPT": "No server receipt exists for this checkpoint: the segment is unanchored.",
    "INVALID_RECEIPT": "The server receipt does not verify or is bound to another checkpoint.",
    "BROKEN_CHAIN": "The checkpoint does not link to the previous anchored checkpoint and receipt.",
    "REPLAY_DETECTED": "The checkpoint belongs to another flight or session.",
    "POLICY_MISMATCH": "The checkpoint names a policy other than the one the custodian authorised for this run.",
    "ERROR": "Verification could not be completed; this is not a successful verification.",
}
