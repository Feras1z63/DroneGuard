"""C2 - hash-chained, Ed25519-signed checkpoints and their submission to the checkpoint server.

Per finalized interval:
  1. the segment file is closed (C1) and its bytes are re-read from disk;
  2. the re-read SHA-256 is compared with the write-time commitment (pre-submission check);
  3. a checkpoint manifest is built: segment digests, previous checkpoint digest, and the
     previous server receipt's digest + nonce (`anchor_link`) when a receipt is available;
  4. CheckpointDigest = SHA-256(canon(manifest)); Signature = Ed25519(collector key, canon(manifest));
  5. the signed checkpoint is stored in C3 and queued for the server; the receipt is verified
     with the pinned server key and bound to flight, session, sequence and checkpoint digest.

A segment that fails step 2 is never presented as sound: it is listed with status
`failed_before_submission`, both digests, and an incident report goes to the server.
If the server is unreachable, checkpoints queue in order and retry with bounded backoff; a
checkpoint built without a receipt says so (`anchor_link.type = "none"`), and the server marks
it `after_reconnect`. A late receipt proves existence at receipt time only.
"""
from __future__ import annotations

import json
import queue
import shutil
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from ..core.canonical import digest, file_sha256

SCHEMA = "droneguard.checkpoint/0.4.0-a5"


def now_ms() -> int:
    return time.time_ns() // 1_000_000


class ServerClient:
    """Minimal HTTP client. `fault` is a test-injection switch at the transport layer (Security Lab)."""

    def __init__(self, base_url: str, timeout: float = 4.0):
        self.base, self.timeout, self.fault = base_url.rstrip("/"), timeout, None

    def call(self, method: str, path: str, body=None):
        if self.fault == "drop":
            raise ConnectionError("injected transport fault: connection dropped")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read() or b"{}")
        except (urllib.error.URLError, OSError) as error:
            raise ConnectionError(str(error)) from error


def atomic_write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True))
    tmp.replace(path)


class Checkpointer:
    def __init__(self, *, flight_id: str, session_id: str, flight_dir: Path, materials, client: ServerClient,
                 bus, interval_s: int, run_auth: dict, health_interval_s: float = 5.0):
        self.flight_id, self.session_id, self.dir = flight_id, session_id, Path(flight_dir)
        self.m, self.client, self.bus, self.interval_s, self.run_auth = materials, client, bus, interval_s, run_auth
        self.policy_hash = run_auth["payload"]["policy_hash"]
        self.seq = 0
        self.prev_digest: str | None = None
        self.link: dict | None = None          # {"digest","nonce"} of the newest verified receipt / grant
        self.grant: dict | None = None
        self.records: dict[int, dict] = {}     # seq -> status record shown in the UI
        self.metrics: list[dict] = []
        self._q: queue.Queue = queue.Queue()
        self._stop = threading.Event()
        self._idle = threading.Event()
        self._idle.set()
        self.server_ok = True
        self._fail_since: int | None = None
        self.health_interval_s, self._last_health = health_interval_s, time.monotonic()
        self._worker = threading.Thread(target=self._run, daemon=True, name="checkpoint-submit")

    # ---- session ---------------------------------------------------------
    def open_session(self) -> dict:
        request = self.m.collector.sign({"type": "session_open", "flight_id": self.flight_id,
                                         "session_id": self.session_id, "policy_hash": self.policy_hash,
                                         "interval_s": self.interval_s, "created_utc_ms": now_ms()})
        status, grant = self.client.call("POST", "/sessions", {"request": request, "enrolment": self.m.enrolment,
                                                               "run_authorisation": self.run_auth})
        if status != 200:
            raise RuntimeError(f"checkpoint server refused the session: {grant}")
        g = grant.get("payload", {})
        if (self.m.verifier_trust.check(grant, "server") != "VALID" or g.get("session_id") != self.session_id
                or g.get("flight_id") != self.flight_id or g.get("request_digest") != digest(request["payload"])):
            raise RuntimeError("session grant failed verification (INVALID_SERVER_RECEIPT)")
        self.grant = grant
        self.prev_digest = digest(g)
        self.link = {"digest": digest(g), "nonce": g["nonce"]}
        atomic_write(self.dir / "metadata" / "session_grant.json", grant)
        atomic_write(self.dir / "metadata" / "session_request.json", request)
        atomic_write(self.dir / "metadata" / "run_authorisation.json", self.run_auth)
        self._worker.start()
        return grant

    # ---- checkpoint creation --------------------------------------------
    def _entry(self, seg) -> tuple[dict, dict | None]:
        """Pre-submission verification of one finalized segment against its write-time commitment."""
        t0 = time.perf_counter()
        expected = seg.final
        try:
            observed, size = file_sha256(seg.path)
        except OSError:
            observed, size = None, None
        hash_ms = (time.perf_counter() - t0) * 1000
        entry = {"source_id": seg.source, "segment_id": seg.segment_id, "seq": seg.seq, "size": expected["size"],
                 "sha256": expected["sha256"], "records": seg.records, "first_record": seg.first_record,
                 "last_record": seg.last_record, "blocks": expected["blocks"], "block_chain": expected["block_chain"],
                 "start_utc_ms": seg.start_utc_ms, "end_utc_ms": seg.end_utc_ms, "gaps": len(seg.gaps),
                 "first_committed": "during_flight", "status": "ok"}
        incident = None
        if observed != expected["sha256"] or size != expected["size"]:
            entry["status"] = "failed_before_submission"
            entry["observed_sha256"] = observed if observed else "missing"
            entry["observed_size"] = size if size is not None else -1
            quarantine = self.dir / "quarantine"
            quarantine.mkdir(parents=True, exist_ok=True)
            if observed:
                shutil.copy2(seg.path, quarantine / seg.path.name)   # keep the affected bytes for audit
            incident = {"type": "integrity_incident", "flight_id": self.flight_id, "session_id": self.session_id,
                        "segment_id": seg.segment_id, "finding": "PRE_SUBMISSION_HASH_MISMATCH",
                        "expected_sha256": expected["sha256"], "observed_sha256": entry["observed_sha256"],
                        "detected_utc_ms": now_ms()}
        return dict(entry, _hash_ms=hash_ms), incident

    def checkpoint(self, segments: list, *, start_utc_ms: int, end_utc_ms: int, final: bool = False,
                   extra_entries: list[dict] | None = None, sources: dict | None = None) -> dict:
        t0 = time.perf_counter()
        entries, incidents, hash_ms = [], [], 0.0
        for seg in segments:
            entry, incident = self._entry(seg)
            hash_ms += entry.pop("_hash_ms")
            entries.append(entry)
            if incident:
                incidents.append(incident)
        entries += extra_entries or []
        self.seq += 1
        link = dict(self.link, type="receipt") if self.link else {"type": "none", "reason": "no_receipt_available"}
        self.link = None                                   # a receipt can anchor exactly one next checkpoint
        payload = {"type": "checkpoint", "schema": SCHEMA, "flight_id": self.flight_id,
                   "session_id": self.session_id, "mission_id": self.m.policy["mission_id"],
                   "policy_hash": self.policy_hash, "seq": self.seq, "final": final,
                   "interval": {"start_utc_ms": start_utc_ms, "end_utc_ms": end_utc_ms},
                   "segments": entries,
                   "sources": sources or {"telemetry": "present", "video": "unavailable",
                                          "onboard_bin": "post_flight_only"},
                   "prev_checkpoint_digest": self.prev_digest, "anchor_link": link,
                   "created_utc_ms": now_ms(), "signing_key_id": self.m.collector.key_id}
        t1 = time.perf_counter()
        envelope = self.m.collector.sign(payload)
        sign_ms = (time.perf_counter() - t1) * 1000
        cp_digest = digest(payload)
        self.prev_digest = cp_digest
        atomic_write(self.dir / "checkpoints" / f"cp_{self.seq:06d}.json", envelope)
        failed = [e["segment_id"] for e in entries if e["status"] != "ok"]
        record = {"seq": self.seq, "checkpoint_digest": cp_digest, "signature": envelope["signature"]["value"],
                  "signing_key_id": envelope["signature"]["key_id"], "prev_checkpoint_digest": payload["prev_checkpoint_digest"],
                  "anchor_link": link["type"], "segments": entries, "final": final, "created_utc_ms": payload["created_utc_ms"],
                  "transmission": "pending", "receipt": None, "attempts": 0, "pre_submission_failed": failed}
        self.records[self.seq] = record
        metric = {"seq": self.seq, "hash_ms": round(hash_ms, 3), "sign_ms": round(sign_ms, 3),
                  "build_ms": round((time.perf_counter() - t0) * 1000, 3),
                  "bytes": sum(e.get("size", 0) for e in entries), "checkpoint_bytes": len(json.dumps(envelope))}
        self.metrics.append(metric)
        self.bus.emit("checkpoint_created", dict(record, metric=metric))
        for seg in segments:
            seg.status = "submitted"
        for incident in incidents:
            self._q.put(("incident", incident))
            self.bus.emit("security_alert", {"alert": "HASH_MISMATCH", "segment_id": incident["segment_id"],
                                             "phase": "before_checkpoint_submission",
                                             "mechanism": "pre-submission re-hash against the write-time commitment",
                                             "expected_sha256": incident["expected_sha256"],
                                             "observed_sha256": incident["observed_sha256"],
                                             "detected_utc_ms": incident["detected_utc_ms"],
                                             "eligible": False,
                                             "detail": "segment listed as failed_before_submission; incident report sent"})
        self._idle.clear()
        self._q.put(("checkpoint", self.seq, envelope, segments, time.perf_counter()))
        return record

    # ---- submission worker ----------------------------------------------
    def _server_state(self, ok: bool, why: str = ""):
        if ok and not self.server_ok:
            self.bus.emit("security_alert", {"alert": "CHECKPOINT_SERVER_DISCONNECTED", "status": "resolved",
                                             "since_utc_ms": self._fail_since, "resolved_utc_ms": now_ms()})
        if not ok and self.server_ok:
            self._fail_since = now_ms()
            self.bus.emit("security_alert", {"alert": "CHECKPOINT_SERVER_DISCONNECTED", "status": "active",
                                             "detected_utc_ms": self._fail_since, "detail": why,
                                             "mechanism": "checkpoint submission / periodic server health probe",
                                             "effect": "checkpoints queue locally; no remote anchor until reconnect"})
        self.server_ok = ok

    def _run(self):
        while not (self._stop.is_set() and self._q.empty()):
            try:
                item = self._q.get(timeout=0.2)
            except queue.Empty:
                self._idle.set()
                if time.monotonic() - self._last_health >= self.health_interval_s:   # notice an outage between checkpoints
                    self._last_health = time.monotonic()
                    try:
                        self.client.call("GET", "/health")
                        self._server_state(True)
                    except ConnectionError as error:
                        self._server_state(False, str(error))
                continue
            backoff = 1.0
            while True:
                try:
                    if item[0] == "incident":
                        self.client.call("POST", f"/sessions/{self.session_id}/incidents", self.m.collector.sign(item[1]))
                    else:
                        self._submit(*item[1:])
                    self._server_state(True)
                    break
                except ConnectionError as error:
                    self._server_state(False, str(error))
                    if item[0] == "checkpoint":
                        self.records[item[1]]["transmission"] = "pending (server unreachable, retrying)"
                        self.records[item[1]]["attempts"] += 1
                        self.bus.emit("checkpoint_status", self.records[item[1]])
                    if self._stop.wait(backoff):
                        return
                    backoff = min(backoff * 2, 15.0)        # bounded backoff
            if self._q.empty():
                self._idle.set()

    def _submit(self, seq, envelope, segments, t_created):
        record = self.records[seq]
        t0 = time.perf_counter()
        status, body = self.client.call("POST", f"/sessions/{self.session_id}/checkpoints", envelope)
        rt_ms = (time.perf_counter() - t0) * 1000
        record["attempts"] += 1
        if status != 200:
            record["transmission"] = f"rejected by server: {body.get('error')}"
            self.bus.emit("security_alert", {"alert": "RECEIPT_MISSING", "seq": seq, "detail": str(body),
                                             "detected_utc_ms": now_ms(), "mechanism": "server response"})
            self.bus.emit("checkpoint_status", record)
            return
        receipt = body["receipt"]
        t1 = time.perf_counter()
        r = receipt.get("payload", {})
        valid = (self.m.verifier_trust.check(receipt, "server") == "VALID" and r.get("flight_id") == self.flight_id
                 and r.get("session_id") == self.session_id and r.get("seq") == seq
                 and r.get("checkpoint_digest") == record["checkpoint_digest"])
        verify_ms = (time.perf_counter() - t1) * 1000
        if not valid:
            record["transmission"] = "receipt failed verification"
            self.bus.emit("security_alert", {"alert": "INVALID_SERVER_RECEIPT", "seq": seq, "detected_utc_ms": now_ms(),
                                             "mechanism": "receipt signature / binding check with pinned server key"})
            self.bus.emit("checkpoint_status", record)
            return
        atomic_write(self.dir / "receipts" / f"rc_{seq:06d}.json", receipt)
        if seq == self.seq:                      # newest checkpoint: its receipt anchors the next one
            self.link = {"digest": digest(r), "nonce": r["next_nonce"]}
        record.update(transmission="receipt verified", receipt={
            "server_received_utc_ms": r["server_received_utc_ms"], "anchoring_status": r["anchoring_status"],
            "gap_ms": r["gap_ms"], "receipt_digest": digest(r), "server_key_id": r["server_key_id"],
            "signature": receipt["signature"]["value"], "duplicate": body.get("duplicate", False)})
        for seg in segments:
            seg.status = "anchored"
        for metric in self.metrics:
            if metric["seq"] == seq:
                metric.update(submit_roundtrip_ms=round(rt_ms, 3), receipt_verify_ms=round(verify_ms, 3),
                              finalize_to_receipt_ms=round((time.perf_counter() - t_created) * 1000, 3))
        self.bus.emit("checkpoint_status", record)

    # ---- close ----------------------------------------------------------
    def close(self, end_reason: str, flush_timeout_s: float = 20.0) -> dict | None:
        deadline = time.monotonic() + flush_timeout_s
        while time.monotonic() < deadline and any(
                r["receipt"] is None and r["transmission"].startswith("pending") for r in self.records.values()):
            time.sleep(0.1)
        end = None
        pending = [s for s, r in self.records.items() if r["receipt"] is None]
        if not pending:
            env = self.m.collector.sign({"type": "session_end", "session_id": self.session_id,
                                         "flight_id": self.flight_id, "last_seq": self.seq,
                                         "last_checkpoint_digest": self.prev_digest, "end_reason": end_reason,
                                         "created_utc_ms": now_ms()})
            # kept with the evidence: C4 recomputes the end receipt's end_digest from this signed request
            atomic_write(self.dir / "metadata" / "session_end_request.json", env)
            try:
                status, body = self.client.call("POST", f"/sessions/{self.session_id}/end", env)
                b = body.get("payload", {}) if isinstance(body, dict) else {}
                if status == 200 and (self.m.verifier_trust.check(body, "server") == "VALID"
                                      and b.get("type") == "session_end_receipt"
                                      and b.get("session_id") == self.session_id
                                      and b.get("flight_id") == self.flight_id and b.get("last_seq") == self.seq
                                      and b.get("last_checkpoint_digest") == self.prev_digest
                                      and b.get("end_digest") == digest(env["payload"])):
                    end = body
                    atomic_write(self.dir / "receipts" / "session_end.json", body)
                elif status == 200:
                    self.bus.emit("security_alert", {"alert": "INVALID_SERVER_RECEIPT", "seq": self.seq,
                                                     "detected_utc_ms": now_ms(),
                                                     "mechanism": "session-end receipt signature / binding check",
                                                     "detail": "end receipt is not bound to this session's end"})
            except ConnectionError:
                pass
        self._stop.set()
        atomic_write(self.dir / "metadata" / "checkpoint_metrics.json", self.metrics)
        return end
