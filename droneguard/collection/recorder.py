"""C1 - capture-side recorder: read-only MAVLink evidence link, segmentation, live state.

The recorder only listens (TCP to SITL SERIAL1). It never sends a command. Every received
frame is stored as one JSON line: the original frame bytes (hex, including the MAVLink
signature block), the signature status, collector receive times in two clock domains
(UTC wall clock and monotonic), and a decoded subset for convenience. The line bytes are
the evidence bytes that C2 hashes. Segments rotate every `checkpoint_interval_s` (60 s by
default) on the collector's monotonic clock; the last partial segment is finalized at stop.
"""
from __future__ import annotations

import json
import socket
import threading
import time
from pathlib import Path

from ..core.policy import haversine_mm
from .commit import EvidenceMonitor, Journal, Segment, SegmentWriter
from .mavframe import FrameReader

DECODE = {
    "GLOBAL_POSITION_INT": ("time_boot_ms", "lat", "lon", "alt", "relative_alt", "vx", "vy", "vz", "hdg"),
    "HEARTBEAT": ("type", "base_mode", "custom_mode", "system_status"),
    "GPS_RAW_INT": ("time_usec", "fix_type", "satellites_visible", "eph", "epv", "lat", "lon", "alt"),
    "EKF_STATUS_REPORT": ("flags",),
    "SYSTEM_TIME": ("time_unix_usec", "time_boot_ms"),
    "HOME_POSITION": ("latitude", "longitude", "altitude"),
    "STATUSTEXT": ("severity", "text"),
}
GAP_MS = 2000
COPTER_MODES = {0: "STABILIZE", 2: "ALT_HOLD", 3: "AUTO", 4: "GUIDED", 5: "LOITER", 6: "RTL", 9: "LAND", 17: "BRAKE"}


def now_ms() -> int:
    return time.time_ns() // 1_000_000


class Recorder(threading.Thread):
    def __init__(self, *, cfg, flight_id: str, session_id: str, flight_dir: Path, secret: bytes | None, bus,
                 checkpointer, on_sample=None):
        super().__init__(daemon=True, name="c1-recorder")
        self.cfg, self.flight_id, self.session_id, self.dir = cfg, flight_id, session_id, Path(flight_dir)
        self.bus, self.cp, self.on_sample = bus, checkpointer, on_sample
        self.reader = FrameReader(secret)
        self.signing_expected = secret is not None
        self.authorised_home: tuple[int, int] | None = None    # P5: set by the orchestrator from the run authorisation
        self.journal = Journal(cfg.state_dir(flight_id) / "commit_journal.jsonl")
        self.monitor = EvidenceMonitor(cfg.monitor_interval_ms, self._on_finding)
        self.segments: list[Segment] = []
        self.writer: SegmentWriter | None = None
        self.record_index = 0
        self.interval = cfg.checkpoint_interval_s
        self._stop_evt = threading.Event()
        self._lock = threading.Lock()
        self.t0_mono: float | None = None
        self.next_rotation: float | None = None
        self.connected = False
        self.end_reason = None
        self.last_rx_mono: float | None = None
        self._gap_open: dict | None = None
        self.arm_events: list[dict] = []
        self.statustexts: list[dict] = []
        self.companions: list = []      # other evidence sources that share checkpoint boundaries (video)
        self.tap = None                 # optional bytes -> bytes stage in front of the collector (Security Lab only)
        self._sock = None
        self.link_losses: list[dict] = []
        self.reconnects = 0
        self.live = {"armed": False, "mode": None, "lat": None, "lon": None, "rel_alt_mm": None, "alt_msl_mm": None,
                     "ground_speed_cmps": None, "vz_cmps": None, "hdg_cdeg": None, "home": None, "home_source": None,
                     "dist_home_mm": None, "gps_fix": None, "sats": None, "ekf_flags": None,
                     "vehicle_clock_offset_ms": None, "vehicle_utc_ms": None, "boot_ms": None, "signature": None,
                     "airborne_since_utc_ms": None}

    # ---- segment handling ------------------------------------------------
    def _open_segment(self):
        seq = len(self.segments) + 1
        seg = Segment("telemetry", seq, self.dir / "raw" / "telemetry" / f"seg_{seq:06d}.jsonl")
        seg.start_utc_ms, seg.start_mono_ms = now_ms(), int(time.monotonic() * 1000)
        self.writer = SegmentWriter(seg, self.journal, self.cfg.block_interval_ms)
        self.segments.append(seg)
        self.monitor.watch(seg)
        for companion in self.companions:
            companion.open(seq)
        self.bus.emit("segment_opened", {"source": "telemetry", "segment": seq, "segment_id": seg.segment_id,
                                         "start_utc_ms": seg.start_utc_ms})

    def _finalize_current(self, final: bool, extra_entries=None):
        seg = self.writer.seg
        seg.end_utc_ms, seg.end_mono_ms = now_ms(), int(time.monotonic() * 1000)
        t0 = time.perf_counter()
        commitment = self.writer.finalize()
        self.writer = None
        self.bus.emit("segment_finalized", {"source": "telemetry", "segment": seg.seq, "segment_id": seg.segment_id,
                                            "size": commitment["size"], "sha256": commitment["sha256"],
                                            "records": seg.records, "blocks": commitment["blocks"],
                                            "finalize_ms": round((time.perf_counter() - t0) * 1000, 3)})
        others = [x for x in (companion.close() for companion in self.companions) if x is not None]
        video = "present" if any(x.source == "video" for x in others) else (
            "no frames in this interval" if any(
                getattr(c, "source", None) == "video"
                for c in self.companions
            ) else "unavailable")
        clock = "present" if any(x.source == "clock" for x in others) else (
            "no samples in this interval" if any(
                getattr(c, "source", None) == "clock"
                for c in self.companions
            ) else "unavailable")
        self.cp.checkpoint([seg] + others, start_utc_ms=seg.start_utc_ms, end_utc_ms=seg.end_utc_ms, final=final,
                           extra_entries=extra_entries,
                           sources={"telemetry": "present", "video": video,
                                    "clock": clock, "onboard_bin": "post_flight_only"})

    def seconds_to_checkpoint(self) -> float | None:
        return None if self.next_rotation is None else max(0.0, self.next_rotation - time.monotonic())

    # ---- findings from the evidence monitor ------------------------------
    def _on_finding(self, seg: Segment, finding: dict):
        finding = dict(finding, eligible=False,
                       effect="segment excluded from eligible evidence; rule decisions may become Inconclusive")
        self.bus.emit("security_alert", finding)

    # ---- main loop -------------------------------------------------------
    def run(self):
        sock = None
        deadline = time.monotonic() + 40
        while not self._stop_evt.is_set() and sock is None:
            try:
                sock = socket.create_connection(("127.0.0.1", self.cfg.recorder_port), timeout=2)
                sock.settimeout(0.25)
            except OSError:
                if time.monotonic() > deadline:
                    self.end_reason = "evidence link unavailable"
                    self.bus.emit("security_alert", {"alert": "RECORDING_INTERRUPTED", "detected_utc_ms": now_ms(),
                                                     "detail": "could not connect to the evidence link"})
                    return
                time.sleep(0.5)
        if sock is None:
            return
        self.connected = True
        self._sock = sock
        self.t0_mono = self.last_rx_mono = time.monotonic()
        self.next_rotation = self.t0_mono + self.interval
        with self._lock:
            self._open_segment()
        self.monitor.start()
        self.bus.emit("recording_started", {"flight_id": self.flight_id, "session_id": self.session_id,
                                            "interval_s": self.interval, "signing_expected": self.signing_expected})
        try:
            while not self._stop_evt.is_set():
                data, lost = b"", None
                if self._sock is None:                       # link was lost: keep trying, recording stays open
                    try:
                        self._sock = socket.create_connection(("127.0.0.1", self.cfg.recorder_port), timeout=0.5)
                        self._sock.settimeout(0.25)
                        self.reconnects += 1
                        self.bus.emit("log", {"level": "info", "text": "evidence link reconnected"})
                    except OSError:
                        self._stop_evt.wait(0.5)
                else:
                    try:
                        data = self._sock.recv(8192)
                        if not data:
                            lost = "evidence link closed by the remote end"
                    except socket.timeout:
                        data = b""
                    except OSError as error:
                        lost = f"evidence link lost: {error}"
                    if lost:
                        try:
                            self._sock.close()
                        except OSError:
                            pass
                        self._sock = None
                        self.link_losses.append({"utc_ms": now_ms(), "reason": lost})
                if data and self.tap is not None:
                    data = self.tap(data)
                mono = time.monotonic()
                with self._lock:
                    if data:
                        if self._gap_open:
                            self._gap_open["end_utc_ms"] = now_ms()
                            self.writer.seg.gaps.append(self._gap_open)
                            self.bus.emit("security_alert", dict(self._gap_open, alert="RECORDING_INTERRUPTED",
                                                                 status="resolved",
                                                                 gap_ms=self._gap_open["end_utc_ms"] - self._gap_open["start_utc_ms"]))
                            self._gap_open = None
                        self.last_rx_mono = mono
                        for frame, status, msg in self.reader.feed(data):
                            self._record(frame, status, msg)
                    elif not self._gap_open and (lost or (mono - self.last_rx_mono) * 1000 > GAP_MS):
                        start = now_ms() - (0 if lost else GAP_MS)
                        self._gap_open = {"start_utc_ms": start, "segment": self.writer.seg.seq}
                        self.bus.emit("security_alert", {
                            "alert": "RECORDING_INTERRUPTED", "status": "active", "detected_utc_ms": now_ms(),
                            "segment": self.writer.seg.seq, "segment_id": self.writer.seg.segment_id,
                            "last_record_utc_ms": start, "phase": "before_checkpoint_submission",
                            "mechanism": "evidence link monitor (connection lost)" if lost
                            else "evidence link monitor (no bytes for 2 s)",
                            "detail": lost or "telemetry stopped arriving",
                            "eligible": True,
                            "effect": "records already committed stay eligible; the gap is recorded and the armed "
                                      "period may no longer be fully covered (C5 coverage)"})
                    if mono >= self.next_rotation:
                        self._finalize_current(final=False)
                        self._open_segment()
                        self.next_rotation += self.interval
        finally:
            try:
                if self._sock is not None:
                    self._sock.close()
            except OSError:
                pass

    def drop_link(self):
        """Close the evidence-link socket from outside (Security Lab); the recorder then reconnects by itself."""
        sock = self._sock
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def _record(self, frame: bytes, status: str, msg):
        rec = {"i": self.record_index, "rx_utc_ms": now_ms(), "rx_mono_ms": int(time.monotonic() * 1000),
               "sig": status, "sys": frame[5], "comp": frame[6], "seq": frame[4], "frame": frame.hex()}
        name = msg.get_type() if msg is not None else None
        if name:
            rec["msg"] = name
            fields = DECODE.get(name)
            if fields:
                rec["d"] = {f: getattr(msg, f) for f in fields}
        self.writer.write((json.dumps(rec, separators=(",", ":")) + "\n").encode(), self.record_index)
        self.record_index += 1
        if name and fields:
            self._update_live(name, rec["d"], rec, status)

    def _update_live(self, name, d, rec, status):
        live = self.live
        if name == "HEARTBEAT":
            if d["type"] == 6:      # a GCS heartbeat, not the vehicle
                return
            armed = bool(d["base_mode"] & 128)
            live["mode"] = COPTER_MODES.get(d["custom_mode"], str(d["custom_mode"]))
            if armed != live["armed"]:
                live["armed"] = armed
                event = {"event": "armed" if armed else "disarmed", "rx_utc_ms": rec["rx_utc_ms"],
                         "boot_ms": live["boot_ms"], "vehicle_utc_ms": live["vehicle_utc_ms"], "record": rec["i"],
                         "sig": status}
                self.arm_events.append(event)
                if armed and live["home"] is None and live["lat"] is not None:
                    live["home"], live["home_source"] = [live["lat"], live["lon"]], "position_at_arming"
                self.bus.emit("vehicle_event", event)
        elif name == "GLOBAL_POSITION_INT":
            live.update(lat=d["lat"], lon=d["lon"], rel_alt_mm=d["relative_alt"], alt_msl_mm=d["alt"],
                        ground_speed_cmps=int((d["vx"] ** 2 + d["vy"] ** 2) ** 0.5), vz_cmps=d["vz"],
                        hdg_cdeg=d["hdg"], boot_ms=d["time_boot_ms"], signature=status)
            clock_rx = live.get("vehicle_clock_rx_mono_ms")
            age = rec["rx_mono_ms"] - clock_rx if clock_rx is not None else None

            live["vehicle_clock_age_ms"] = age

            if (live["vehicle_clock_offset_ms"] is not None
                    and age is not None and 0 <= age <= 3000):
                live["vehicle_utc_ms"] = d["time_boot_ms"] + live["vehicle_clock_offset_ms"]
            else:
                live["vehicle_utc_ms"] = None
            if live["home"]:    # the vehicle has a position solution; before that it reports 0, 0
                reference = self.authorised_home or live["home"]    # the authorised Home, not the reported one
                live["dist_home_mm"] = haversine_mm(reference[0], reference[1], d["lat"], d["lon"])
                live["dist_home_reference"] = "run_authorisation" if self.authorised_home else "reported"
            if self.on_sample:
                self.on_sample(dict(live), rec)
        elif name == "GPS_RAW_INT":
            live.update(gps_fix=d["fix_type"], sats=d["satellites_visible"])
        elif name == "EKF_STATUS_REPORT":
            live["ekf_flags"] = d["flags"]
        elif name == "SYSTEM_TIME":
            if d["time_unix_usec"] > 0:
                live["vehicle_clock_offset_ms"] = d["time_unix_usec"] // 1000 - d["time_boot_ms"]
                live["vehicle_clock_rx_mono_ms"] = rec["rx_mono_ms"]
            else:
                live["vehicle_clock_offset_ms"] = None
                live["vehicle_clock_rx_mono_ms"] = None
                live["vehicle_utc_ms"] = None
        elif name == "HOME_POSITION":
            live["home"], live["home_source"] = [d["latitude"], d["longitude"]], "HOME_POSITION"
        elif name == "STATUSTEXT":
            self.statustexts.append({"rx_utc_ms": rec["rx_utc_ms"], "severity": d["severity"], "text": d["text"]})
            self.bus.emit("statustext", {"severity": d["severity"], "text": d["text"]})

    # ---- stop ------------------------------------------------------------
    def stop_and_finalize(self, end_reason: str, extra_entries=None) -> dict:
        """Stop recording, finalize the last partial segment and write the recording_session document."""
        self._stop_evt.set()
        if self.is_alive():
            self.join(timeout=5)
        with self._lock:
            if self._gap_open and self.writer is not None:
                self._gap_open["end_utc_ms"] = now_ms()
                self.writer.seg.gaps.append(self._gap_open)
                self._gap_open = None
            if self.writer is not None:
                self._finalize_current(final=True, extra_entries=extra_entries)
        self.monitor.check_once()
        self.monitor.stop()
        self.journal.close()
        self.end_reason = self.end_reason or end_reason
        doc = {"schema": "droneguard.recording_session/0.4.0-a5", "flight_id": self.flight_id,
               "session_id": self.session_id, "end_reason": self.end_reason, "interval_s": self.interval,
               "clock_domains": {"rx_utc_ms": "collector wall clock (UTC)", "rx_mono_ms": "collector monotonic",
                                 "time_boot_ms": "flight-controller boot-relative",
                                 "time_unix_usec": "flight-controller UTC (GPS-derived; simulation clock if declared)"},
               "segments": [{"seq": s.seq, "segment_id": s.segment_id, "records": s.records,
                             "first_record": s.first_record, "last_record": s.last_record,
                             "start_utc_ms": s.start_utc_ms, "end_utc_ms": s.end_utc_ms,
                             "size": s.final["size"] if s.final else None,
                             "sha256": s.final["sha256"] if s.final else None, "gaps": s.gaps,
                             "status": s.status, "findings": list(s.findings)} for s in self.segments],
               "mavlink_counters": dict(self.reader.counts), "records": self.record_index,
               "signing_expected": self.signing_expected, "arm_events": self.arm_events,
               "link_losses": self.link_losses, "reconnects": self.reconnects,
               "video_segments": [{"seq": v.seq, "segment_id": v.segment_id, "frames": v.records,
                                   "start_utc_ms": v.start_utc_ms, "end_utc_ms": v.end_utc_ms,
                                   "size": v.final["size"] if v.final else None,
                                   "sha256": v.final["sha256"] if v.final else None, "gaps": v.gaps,
                                   "status": v.status, "findings": list(v.findings)}
                                  for c in self.companions for v in c.segments
                                   if v.source == "video"],
               "clock_segments": [
                   {"seq": v.seq,
                    "segment_id": v.segment_id,
                    "samples": v.records,
                    "start_utc_ms": v.start_utc_ms,
                    "end_utc_ms": v.end_utc_ms,
                    "size": v.final["size"] if v.final else None,
                    "sha256": v.final["sha256"] if v.final else None,
                    "gaps": v.gaps,
                    "status": v.status,
                    "findings": list(v.findings)}
                   for c in self.companions for v in c.segments
                   if v.source == "clock"],
               "home": self.live["home"], "home_source": self.live["home_source"],
               "monitor": {"cycles": self.monitor.cycles, "last_cycle_ms": round(self.monitor.last_cycle_ms, 3),
                           "max_cycle_ms": round(self.monitor.max_cycle_ms, 3),
                           "interval_ms": self.cfg.monitor_interval_ms, "block_interval_ms": self.cfg.block_interval_ms}}
        path = self.dir / "metadata" / "recording_session.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, indent=1))
        return doc
