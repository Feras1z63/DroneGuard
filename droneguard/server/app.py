"""Checkpoint server (A4 "Trusted Remote Server").

In A5 it runs as a second local process: a SIMULATED TRUST BOUNDARY. Two processes on one
machine are not independent; the service is written so that it moves to another host by
copying its home directory and setting `server_url` (use TLS for any remote deployment).

API (A4 Appendix A):
  POST /sessions                    signed session-open  -> signed grant (carries the first nonce)
  POST /sessions/{id}/checkpoints   signed checkpoint    -> signed receipt
  POST /sessions/{id}/incidents     signed integrity incident report -> signed acknowledgement
  POST /sessions/{id}/end           signed session end   -> signed end receipt
  GET  /sessions/{id}/receipts      read-only export for the evaluator / C4

Bindings enforced at submission (A5-02-FZ):
  * the policy hash named in the custodian-signed run authorisation is recorded when the session
    opens; every checkpoint must carry exactly that hash (POLICY_MISMATCH otherwise);
  * the session-end receipt names the terminal checkpoint digest and the digest of the collector's
    signed session-end request, and that request is kept so that the export lets a verifier
    recompute the binding instead of trusting the receipt's signature alone.

The server stores hashes and signed documents, never evidence bytes. It records its own
receive time; a receipt proves that these bytes' digest existed at the server by that time,
nothing earlier. Each receipt hands out a fresh nonce; a checkpoint that embeds the previous
receipt's digest and nonce cannot have been created before that receipt existed.
"""
from __future__ import annotations

import json
import secrets
import sqlite3
import threading
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..core import keys as K
from ..core.canonical import digest

# Every rejection code this server can answer with (interfaces/v0.4.0-a5).
REJECTION_CODES = ("COLLECTOR_NOT_TRUSTED", "RUN_NOT_AUTHORISED", "AUTHORISATION_MISMATCH", "INVALID_SIGNATURE",
                   "REPLAY_DETECTED", "CONFLICTING_CHECKPOINT", "SESSION_CLOSED", "POLICY_MISMATCH", "SEQUENCE_GAP",
                   "BROKEN_CHAIN", "BAD_RECEIPT_LINK", "END_MISMATCH", "UNKNOWN_SESSION")

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions(session_id TEXT PRIMARY KEY, flight_id TEXT UNIQUE, collector_pub TEXT,
  interval_ms INTEGER, opened_ms INTEGER, grant TEXT, grant_digest TEXT, ended TEXT);
CREATE TABLE IF NOT EXISTS checkpoints(session_id TEXT, seq INTEGER, checkpoint_digest TEXT, envelope TEXT,
  receipt TEXT, receipt_digest TEXT, received_ms INTEGER, nonce TEXT, PRIMARY KEY(session_id, seq));
CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, received_ms INTEGER,
  envelope TEXT, ack TEXT);
CREATE TABLE IF NOT EXISTS rejections(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, received_ms INTEGER,
  code TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS session_bindings(session_id TEXT PRIMARY KEY, policy_hash TEXT, end_request TEXT);
"""


def create_app(server_home, clock=None, grace_ms: int = 15_000) -> FastAPI:
    home = Path(server_home)
    key = K.SigningKey.load(home / "keys" / "private.pem")
    trust = K.TrustStore.load(home / "trust.json")       # pinned custodian key(s)
    db = sqlite3.connect(home / "checkpoints.sqlite", check_same_thread=False)
    db.executescript(SCHEMA)
    db.commit()
    lock = threading.Lock()
    now = clock or (lambda: time.time_ns() // 1_000_000)
    app = FastAPI(title="DroneGuard checkpoint server", version="0.4.0-a5")
    app.state.key_id = key.key_id

    def reject(session_id, code, detail="", status=409):
        db.execute("INSERT INTO rejections(session_id, received_ms, code, detail) VALUES(?,?,?,?)",
                   (session_id, now(), code, detail))
        db.commit()
        return JSONResponse({"error": code, "detail": detail}, status_code=status)

    def session_row(session_id):
        return db.execute("SELECT session_id, flight_id, collector_pub, interval_ms, opened_ms, grant, grant_digest,"
                          " ended FROM sessions WHERE session_id=?", (session_id,)).fetchone()

    def binding_row(session_id):
        """(authorised policy hash, signed session-end request); absent for sessions opened before A5-02-FZ."""
        return db.execute("SELECT policy_hash, end_request FROM session_bindings WHERE session_id=?",
                          (session_id,)).fetchone()

    @app.get("/health")
    def health():
        return {"status": "ok", "server_key_id": key.key_id, "time_utc_ms": now(),
                "trust_boundary": "simulated (same machine)"}

    @app.post("/sessions")
    async def open_session(request: Request):
        body = await request.json()
        with lock:
            t = now()
            status, collector_pub = K.check_enrolment(body.get("enrolment", {}), trust, t)
            if status != "VALID":
                return reject(None, "COLLECTOR_NOT_TRUSTED", status, 403)
            if trust.check(body.get("run_authorisation", {}), "custodian") != "VALID":
                return reject(None, "RUN_NOT_AUTHORISED", "", 403)
            req, auth = body.get("request", {}), body["run_authorisation"]["payload"]
            if not K.verify_envelope(req, collector_pub):
                return reject(None, "INVALID_SIGNATURE", "session request", 400)
            p = req["payload"]
            if (p.get("type") != "session_open" or auth.get("flight_id") != p.get("flight_id")
                    or auth.get("policy_hash") != p.get("policy_hash")
                    or auth.get("collector_key_id") != req["signature"]["key_id"]):
                return reject(p.get("session_id"), "AUTHORISATION_MISMATCH", "", 403)
            if db.execute("SELECT 1 FROM sessions WHERE session_id=? OR flight_id=?",
                          (p["session_id"], p["flight_id"])).fetchone():
                return reject(p["session_id"], "REPLAY_DETECTED", "session or flight identifier already used")
            grant = key.sign({"type": "session_grant", "flight_id": p["flight_id"], "session_id": p["session_id"],
                              "request_digest": digest(p), "server_received_utc_ms": t,
                              "nonce": secrets.token_hex(16), "server_key_id": key.key_id})
            db.execute("INSERT INTO sessions VALUES(?,?,?,?,?,?,?,NULL)",
                       (p["session_id"], p["flight_id"], collector_pub, int(p["interval_s"]) * 1000, t,
                        json.dumps(grant), digest(grant["payload"])))
            db.execute("INSERT INTO session_bindings(session_id, policy_hash) VALUES(?,?)",
                       (p["session_id"], auth["policy_hash"]))
            db.commit()
            return grant

    @app.post("/sessions/{session_id}/checkpoints")
    async def submit_checkpoint(session_id: str, request: Request):
        env = await request.json()
        with lock:
            t = now()
            s = session_row(session_id)
            if s is None:
                return reject(session_id, "UNKNOWN_SESSION", "", 404)
            if not K.verify_envelope(env, s[2]):
                return reject(session_id, "INVALID_SIGNATURE", "checkpoint", 400)
            p = env["payload"]
            if p.get("type") != "checkpoint" or p.get("session_id") != session_id or p.get("flight_id") != s[1]:
                return reject(session_id, "REPLAY_DETECTED", "checkpoint belongs to another session or flight")
            cp_digest, seq = digest(p), int(p["seq"])
            last = db.execute("SELECT seq, checkpoint_digest, receipt_digest, received_ms, nonce FROM checkpoints"
                              " WHERE session_id=? ORDER BY seq DESC LIMIT 1", (session_id,)).fetchone()
            last_seq = last[0] if last else 0
            if seq <= last_seq:
                stored = db.execute("SELECT checkpoint_digest, receipt FROM checkpoints WHERE session_id=? AND seq=?",
                                    (session_id, seq)).fetchone()
                if stored and stored[0] == cp_digest:   # identical resubmission: same receipt, no new anchor
                    return {"duplicate": True, "receipt": json.loads(stored[1])}
                return reject(session_id, "CONFLICTING_CHECKPOINT", f"seq {seq} already anchored with another digest")
            if s[7] is not None:
                return reject(session_id, "SESSION_CLOSED")
            bound = binding_row(session_id)
            if bound is None or not bound[0] or p.get("policy_hash") != bound[0]:
                return reject(session_id, "POLICY_MISMATCH",
                              "checkpoint does not carry the policy hash authorised for this session")
            if seq != last_seq + 1:
                return reject(session_id, "SEQUENCE_GAP", f"expected {last_seq + 1}, got {seq}")
            prev_cp = last[1] if last else s[6]
            prev_receipt, prev_time, nonce = (last[2], last[3], last[4]) if last else \
                (s[6], s[4], json.loads(s[5])["payload"]["nonce"])
            if p.get("prev_checkpoint_digest") != prev_cp:
                return reject(session_id, "BROKEN_CHAIN", "prev_checkpoint_digest does not match")
            link = p.get("anchor_link", {})
            if link.get("type") == "receipt":
                if link.get("digest") != prev_receipt or link.get("nonce") != nonce:
                    return reject(session_id, "BAD_RECEIPT_LINK", "does not match the previous receipt")
                gap = t - prev_time
                status = "on_time" if gap <= s[3] + grace_ms else "late"
            else:   # collector had no receipt when it built this checkpoint: lower time bound is lost
                gap, status = t - prev_time, "after_reconnect"
            next_nonce = secrets.token_hex(16)
            receipt = key.sign({"type": "receipt", "flight_id": s[1], "session_id": session_id, "seq": seq,
                                "checkpoint_digest": cp_digest, "server_received_utc_ms": t,
                                "prev_receipt_digest": prev_receipt, "gap_ms": gap, "anchoring_status": status,
                                "next_nonce": next_nonce, "server_key_id": key.key_id})
            db.execute("INSERT INTO checkpoints VALUES(?,?,?,?,?,?,?,?)",
                       (session_id, seq, cp_digest, json.dumps(env), json.dumps(receipt),
                        digest(receipt["payload"]), t, next_nonce))
            db.commit()
            return {"duplicate": False, "receipt": receipt}

    @app.post("/sessions/{session_id}/incidents")
    async def incident(session_id: str, request: Request):
        env = await request.json()
        with lock:
            t, s = now(), session_row(session_id)
            if s is None:
                return reject(session_id, "UNKNOWN_SESSION", "", 404)
            if not K.verify_envelope(env, s[2]) or env["payload"].get("session_id") != session_id:
                return reject(session_id, "INVALID_SIGNATURE", "incident", 400)
            ack = key.sign({"type": "incident_ack", "session_id": session_id, "incident_digest": digest(env["payload"]),
                            "server_received_utc_ms": t, "server_key_id": key.key_id})
            db.execute("INSERT INTO incidents(session_id, received_ms, envelope, ack) VALUES(?,?,?,?)",
                       (session_id, t, json.dumps(env), json.dumps(ack)))
            db.commit()
            return ack

    @app.post("/sessions/{session_id}/end")
    async def end_session(session_id: str, request: Request):
        env = await request.json()
        with lock:
            t, s = now(), session_row(session_id)
            if s is None:
                return reject(session_id, "UNKNOWN_SESSION", "", 404)
            if s[7] is not None:
                return json.loads(s[7])
            if not K.verify_envelope(env, s[2]) or env["payload"].get("session_id") != session_id:
                return reject(session_id, "INVALID_SIGNATURE", "session end", 400)
            last = db.execute("SELECT seq, checkpoint_digest FROM checkpoints WHERE session_id=? ORDER BY seq DESC"
                              " LIMIT 1", (session_id,)).fetchone()
            p = env["payload"]
            if p.get("type") != "session_end" or p.get("flight_id") != s[1]:
                return reject(session_id, "END_MISMATCH", "not a session-end request for this flight")
            if (last[0] if last else 0) != p.get("last_seq") or (last[1] if last else None) != p.get("last_checkpoint_digest"):
                return reject(session_id, "END_MISMATCH", "last sequence or digest differs from the anchored chain")
            end = key.sign({"type": "session_end_receipt", "session_id": session_id, "flight_id": s[1],
                            "last_seq": p["last_seq"], "last_checkpoint_digest": p["last_checkpoint_digest"],
                            "end_digest": digest(p), "server_received_utc_ms": t, "server_key_id": key.key_id})
            db.execute("UPDATE sessions SET ended=? WHERE session_id=?", (json.dumps(end), session_id))
            db.execute("INSERT INTO session_bindings(session_id, end_request) VALUES(?,?) ON CONFLICT(session_id)"
                       " DO UPDATE SET end_request=excluded.end_request", (session_id, json.dumps(env)))
            db.commit()
            return end

    @app.get("/sessions/{session_id}/receipts")
    def export(session_id: str):
        with lock:
            s = session_row(session_id)
            if s is None:
                return JSONResponse({"error": "UNKNOWN_SESSION"}, status_code=404)
            cps = db.execute("SELECT seq, envelope, receipt FROM checkpoints WHERE session_id=? ORDER BY seq",
                             (session_id,)).fetchall()
            inc = db.execute("SELECT received_ms, envelope, ack FROM incidents WHERE session_id=? ORDER BY id",
                             (session_id,)).fetchall()
            rej = db.execute("SELECT received_ms, code, detail FROM rejections WHERE session_id=? ORDER BY id",
                             (session_id,)).fetchall()
            bound = binding_row(session_id)
            return {"session_id": session_id, "flight_id": s[1], "interval_ms": s[3], "grant": json.loads(s[5]),
                    "authorised_policy_hash": bound[0] if bound else None,
                    "end_request": json.loads(bound[1]) if bound and bound[1] else None,
                    "checkpoints": [{"seq": c[0], "checkpoint": json.loads(c[1]), "receipt": json.loads(c[2])}
                                    for c in cps],
                    "incidents": [{"received_ms": i[0], "report": json.loads(i[1]), "ack": json.loads(i[2])}
                                  for i in inc],
                    "rejections": [{"received_ms": r[0], "code": r[1], "detail": r[2]} for r in rej],
                    "end": json.loads(s[7]) if s[7] else None}

    return app
