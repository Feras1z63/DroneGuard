"""Gazebo clock evidence recorder."""

from __future__ import annotations

import json
import subprocess
import threading
import time
from pathlib import Path

from ..collection.commit import Segment, SegmentWriter
from .clock_reference import ClockContinuity


class ClockRecorder(threading.Thread):

    source = "clock"

    def __init__(
        self, *, cfg, flight_dir, journal, flight_id, session_id,
        monitor, bus, env=None
    ):
        super().__init__(
            daemon=True,
            name="c1-clock"
        )

        self.cfg = cfg
        self.flight_id = flight_id
        self.session_id = session_id
        self.dir = Path(flight_dir)
        self.journal = journal
        self.monitor = monitor
        self.bus = bus
        self.env = env

        self.segments = []
        self.writer = None
        self.bridge = None
        self.latest = None
        self.continuity = ClockContinuity()
        self.rejected = 0
        self.reference_failure = None
        self.samples = 0
        self.status = "waiting"

        self._seq = None
        self._lock = threading.Lock()
        self._stop_evt = threading.Event()

    def open(self, seq):
        with self._lock:
            if not self._stop_evt.is_set():
                self._seq = seq

    def close(self):
        with self._lock:
            self._seq = None

            if self.writer is None:
                return None

            seg = self.writer.seg

            seg.end_utc_ms = time.time_ns() // 1000000
            seg.end_mono_ms = time.monotonic_ns() // 1000000

            result = self.writer.finalize()
            self.writer = None

        self.bus.emit("segment_finalized", {
            "source": "clock",
            "segment": seg.seq,
            "segment_id": seg.segment_id,
            "sha256": result["sha256"],
            "size": result["size"],
            "records": seg.records,
            "blocks": result["blocks"]
        })

        return seg

    def _write(self, sample):
        with self._lock:

            if self._stop_evt.is_set():
                return

            if self._seq is None:
                return

            if self.writer is None:

                path = (
                    self.dir / "raw" / "clock"
                    / f"seg_{self._seq:06d}.jsonl"
                )

                seg = Segment(
                    "clock", self._seq, path
                )

                seg.start_utc_ms = time.time_ns() // 1000000
                seg.start_mono_ms = time.monotonic_ns() // 1000000

                self.writer = SegmentWriter(
                    seg,
                    self.journal,
                    self.cfg.block_interval_ms
                )

                self.segments.append(seg)
                self.monitor.watch(seg)

            record = dict(sample)
            record["flight_id"] = self.flight_id
            record["session_id"] = self.session_id
            record["i"] = self.samples

            valid, reason = self.continuity.update(sample)

            record["reference_valid"] = valid
            record["reference_reason"] = reason

            data = (
                json.dumps(record, separators=(",", ":"))
                + "\n"
            ).encode()

            self.writer.write(data, self.samples)

            self.samples += 1

            if valid:
                self.latest = record
                self.status = "recording"
            else:
                self.latest = None
                self.rejected += 1
                self.status = "invalid reference"

                if self.reference_failure is None:
                    self.reference_failure = reason

                    self.bus.emit("security_alert", {
                        "alert": "CLOCK_REFERENCE_INCONSISTENCY",
                        "status": "active",
                        "source": "clock",
                        "detected_utc_ms": time.time_ns() // 1000000,
                        "eligible": False,
                        "segment_id": self.writer.seg.segment_id,
                        "record": record["i"],
                        "phase": "before_checkpoint_submission",
                        "mechanism": "clock continuity validation",
                        "detail": reason,
                        "effect": "clock reference is not eligible for timing decisions"
                    })

    def run(self):

        script = Path(__file__).with_name(
            "clock_bridge.py"
        )

        log = self.dir / "metadata" / "clock_bridge.log"
        log.parent.mkdir(parents=True, exist_ok=True)

        try:
            with log.open("ab") as errors:

                with self._lock:
                    if self._stop_evt.is_set():
                        return

                    self.bridge = subprocess.Popen(
                        [
                            self.cfg.gz_python,
                            str(script),
                            "--interval", "0.2"
                        ],
                        stdout=subprocess.PIPE,
                        stderr=errors,
                        stdin=subprocess.DEVNULL,
                        text=True,
                        env=self.env
                    )

                for line in self.bridge.stdout:

                    if self._stop_evt.is_set():
                        break

                    try:
                        sample = json.loads(line)

                        if sample.get("source") == "gazebo_clock":
                            self._write(sample)

                    except (ValueError, TypeError, AttributeError):
                        continue

        except Exception as error:
            self.status = f"error: {error}"

        finally:
            if not self._stop_evt.is_set():
                self.status = "disconnected"

    def stop(self):

        self._stop_evt.set()

        with self._lock:
            proc = self.bridge

        if proc is not None and proc.poll() is None:
            proc.terminate()

            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)

        if self.is_alive():
            self.join(timeout=5)

        self.status = "stopped"

    def view(self):
        with self._lock:
            return {
                "source": "gazebo_clock",
                "status": self.status,
                "samples": self.samples,
                "accepted": self.continuity.accepted,
                "rejected": self.rejected,
                "reference_failure": self.reference_failure,
                "latest": self.latest,
                "segments": len(self.segments)
            }
