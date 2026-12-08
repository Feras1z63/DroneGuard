"""Video evidence recorder (C1 for the camera source).

Frames arrive from the Gazebo camera bridge as raw pixels. Each frame is JPEG-encoded once and
appended to the open video segment through the same `SegmentWriter` as telemetry, so video gets
exactly the same protection: a running SHA-256, a block commitment every `block_interval_ms`,
on-disk re-verification by the evidence monitor, and one entry per segment in the signed
60-second checkpoint (same sequence number and interval as the telemetry segment).

A segment file is a plain Motion-JPEG stream (JPEG images one after another), so standard tools
can play it. Each JPEG carries a comment with the frame index, Gazebo simulation time and the
collector receive time. The bytes hashed are the bytes written: nothing is re-encoded later.

The telemetry recorder drives rotation (`open(seq)` / `close()`), so both sources always share
checkpoint boundaries. The recorder has no synthetic source: if no frame arrives, no video
exists, a VIDEO_STREAM_INTERRUPTED alert is raised and checkpoints say video is absent.
"""
from __future__ import annotations

import io
import json
import socket
import struct
import subprocess
import threading
import time
from pathlib import Path

from ..collection.commit import Segment, SegmentWriter

GAP_MS = 2000
PIXEL_MODES = {1: ("L", 1), 3: ("RGB", 3), 4: ("RGBA", 4), 8: ("RGB", 3), 9: ("RGBA", 4)}   # gz.msgs.PixelFormatType
BGR = {8, 9}


def now_ms() -> int:
    return time.time_ns() // 1_000_000


def encode_jpeg(header: dict, data: bytes, quality: int, comment: dict) -> bytes:
    from PIL import Image
    mode, channels = PIXEL_MODES.get(header.get("pf"), ("RGB", 3))
    w, h = header["w"], header["h"]
    step = header.get("step") or w * channels
    image = Image.frombuffer(mode, (w, h), data, "raw", mode, step, 1)
    if header.get("pf") in BGR:
        bands = image.split()
        image = Image.merge("RGB", (bands[2], bands[1], bands[0]))
    elif mode != "RGB":
        image = image.convert("RGB")
    out = io.BytesIO()
    image.save(out, "JPEG", quality=quality, comment=json.dumps(comment, separators=(",", ":")).encode())
    return out.getvalue()


def split_frames(data: bytes):
    """Yield the JPEG images of a Motion-JPEG segment (used for playback and tests, never for hashing)."""
    pos = 0
    while True:
        start = data.find(b"\xff\xd8", pos)
        if start < 0:
            return
        end = data.find(b"\xff\xd9", start + 2)
        if end < 0:
            return
        yield data[start:end + 2]
        pos = end + 2


class VideoRecorder(threading.Thread):
    source = "video"

    def __init__(self, *, cfg, flight_dir: Path, journal, monitor, bus, env: dict | None = None,
                 start_bridge: bool = True):
        super().__init__(daemon=True, name="c1-video")
        self.cfg, self.dir, self.journal, self.monitor, self.bus = cfg, Path(flight_dir), journal, monitor, bus
        self.env, self._start_bridge = env, start_bridge
        self.segments: list[Segment] = []
        self.writer: SegmentWriter | None = None
        self._lock = threading.Lock()
        self._stop_evt = threading.Event()
        self._seq = 1
        self.frames = self.dropped = 0
        self.latest_jpeg: bytes | None = None
        self.latest_meta: dict = {}
        self.topic = None
        self.status = "waiting for the Gazebo camera"
        self.bridge = None
        self._last_frame_mono: float | None = None
        self._gap_open: dict | None = None
        self._fps_window: list[float] = []
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(("127.0.0.1", cfg.video_bridge_port))
        self.server.listen(1)
        self.server.settimeout(0.5)

    # ---- bridge process --------------------------------------------------
    def launch_bridge(self):
        script = Path(__file__).with_name("bridge.py")
        cmd = [self.cfg.gz_python, str(script), "--port", str(self.cfg.video_bridge_port)]
        if self.cfg.camera_topic:
            cmd += ["--topic", self.cfg.camera_topic]
        log = self.dir / "metadata" / "video_bridge.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        self._bridge_log = open(log, "wb")
        self.bridge = subprocess.Popen(cmd, stdout=self._bridge_log, stderr=subprocess.STDOUT, env=self.env,
                                       stdin=subprocess.DEVNULL)

    def bridge_messages(self) -> list[str]:
        try:
            return (self.dir / "metadata" / "video_bridge.log").read_text(errors="replace").splitlines()[-20:]
        except OSError:
            return []

    # ---- rotation (driven by the telemetry recorder) ------------------------
    def open(self, seq: int):
        with self._lock:
            self._seq = seq

    def close(self) -> Segment | None:
        """Finalize the open video segment, if any frames were recorded in this interval."""
        with self._lock:
            if self.writer is None:
                return None
            seg = self.writer.seg
            seg.end_utc_ms, seg.end_mono_ms = now_ms(), int(time.monotonic() * 1000)
            commitment = self.writer.finalize()
            self.writer = None
        self.bus.emit("segment_finalized", {"source": "video", "segment": seg.seq, "segment_id": seg.segment_id,
                                            "size": commitment["size"], "sha256": commitment["sha256"],
                                            "records": seg.records, "blocks": commitment["blocks"]})
        return seg

    # ---- frames ------------------------------------------------------------
    def _write(self, header: dict, data: bytes):
        rx = now_ms()
        jpeg = encode_jpeg(header, data, self.cfg.video_jpeg_quality,
                           {"i": self.frames, "sim_ns": header.get("sim_ns"), "rx_utc_ms": rx, "src_seq": header.get("seq")})
        with self._lock:
            if self.writer is None:
                seg = Segment("video", self._seq, self.dir / "raw" / "video" / f"seg_{self._seq:06d}.mjpeg")
                seg.start_utc_ms, seg.start_mono_ms = rx, int(time.monotonic() * 1000)
                self.writer = SegmentWriter(seg, self.journal, self.cfg.block_interval_ms)
                self.segments.append(seg)
                self.monitor.watch(seg)
                self.bus.emit("segment_opened", {"source": "video", "segment": seg.seq, "segment_id": seg.segment_id,
                                                 "start_utc_ms": rx})
            if self._gap_open:
                self._gap_open["end_utc_ms"] = rx
                self.writer.seg.gaps.append(self._gap_open)
                self.bus.emit("security_alert", dict(self._gap_open, alert="VIDEO_STREAM_INTERRUPTED", status="resolved",
                                                     source="video"))
                self._gap_open = None
            self.writer.write(jpeg, self.frames)
        self.frames += 1
        self.latest_jpeg = jpeg
        self.latest_meta = {"w": header["w"], "h": header["h"], "sim_ns": header.get("sim_ns"), "rx_utc_ms": rx,
                            "bytes": len(jpeg)}
        self.topic = header.get("topic", self.topic)

    def fps(self) -> float:
        w = self._fps_window
        return round((len(w) - 1) / (w[-1] - w[0]), 1) if len(w) > 2 and w[-1] > w[0] else 0.0

    def _recv(self, conn, n: int) -> bytes | None:
        buf = bytearray()
        while len(buf) < n and not self._stop_evt.is_set():
            try:
                chunk = conn.recv(min(1 << 20, n - len(buf)))
            except socket.timeout:
                self._check_gap()
                continue
            except OSError:
                return None
            if not chunk:
                return None
            buf += chunk
        return bytes(buf) if len(buf) == n else None

    def _check_gap(self):
        last = self._last_frame_mono
        if last is not None and not self._gap_open and (time.monotonic() - last) * 1000 > GAP_MS:
            with self._lock:
                seg = self.writer.seg if self.writer else None
            self._gap_open = {"start_utc_ms": now_ms() - GAP_MS, "segment": seg.seq if seg else None}
            self.status = "camera stream interrupted"
            self.bus.emit("security_alert", {
                "alert": "VIDEO_STREAM_INTERRUPTED", "status": "active", "source": "video", "detected_utc_ms": now_ms(),
                "segment_id": seg.segment_id if seg else None, "phase": "before_checkpoint_submission",
                "mechanism": "video recorder (no frame for 2 s)", "detail": "camera frames stopped arriving",
                "eligible": True, "effect": "frames already committed stay verifiable; the gap is recorded"})

    def run(self):
        if self._start_bridge:
            try:
                self.launch_bridge()
            except OSError as error:
                self.status = f"camera bridge could not start: {error}"
                return
        conn, min_dt, last_kept = None, 1.0 / max(1, self.cfg.video_max_fps), 0.0
        while not self._stop_evt.is_set():
            if conn is None:
                try:
                    conn, _ = self.server.accept()
                    conn.settimeout(0.5)
                    self.status = "camera connected"
                except socket.timeout:
                    if self.bridge is not None and self.bridge.poll() is not None and self.frames == 0:
                        self.status = "camera bridge exited: " + " | ".join(self.bridge_messages()[-2:])
                    self._check_gap()
                    continue
                except OSError:
                    return
            head = self._recv(conn, 8)
            if head is None:
                if not self._stop_evt.is_set():
                    conn.close()
                    conn = None
                    self.status = "camera bridge disconnected"
                continue
            hlen, dlen = struct.unpack(">II", head)
            if hlen > 65536 or dlen > 64 << 20:
                conn.close()
                conn = None
                continue
            raw = self._recv(conn, hlen + dlen)
            if raw is None:
                continue
            mono = time.monotonic()
            if mono - last_kept < min_dt * 0.9:              # faster than the recording rate: not recorded
                self.dropped += 1
                continue
            last_kept = self._last_frame_mono = mono
            try:
                self._write(json.loads(raw[:hlen]), raw[hlen:])
                self.status = "recording"
                self._fps_window = (self._fps_window + [mono])[-30:]
            except Exception as error:                        # a frame that cannot be encoded is not evidence
                self.dropped += 1
                self.status = f"frame rejected: {error}"
        if conn is not None:
            conn.close()

    def stop(self):
        self._stop_evt.set()
        if self.is_alive():
            self.join(timeout=5)
        if self.bridge is not None and self.bridge.poll() is None:
            self.bridge.terminate()
            try:
                self.bridge.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.bridge.kill()
        try:
            self.server.close()
        except OSError:
            pass

    def view(self) -> dict:
        with self._lock:
            seg = self.writer.seg if self.writer else None
            open_seg = seg and {"segment_id": seg.segment_id, "frames": seg.records, "committed_blocks": len(seg.blocks),
                                "committed_bytes": seg.committed_end,
                                "last_block_sha256": seg.blocks[-1]["sha256"] if seg.blocks else None}
        return {"status": self.status, "topic": self.topic, "frames": self.frames, "not_recorded": self.dropped,
                "fps": self.fps(), "latest": self.latest_meta, "open_segment": open_seg, "segments": len(self.segments),
                "max_fps": self.cfg.video_max_fps, "jpeg_quality": self.cfg.video_jpeg_quality}
