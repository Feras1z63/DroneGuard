"""Continuous evidence commitment (C1/C2) and the on-disk evidence monitor.

Problem: hashing a segment for the first time at 60 s cannot notice a change made at 20 s.
Mechanism: every record is hashed at the moment it is written. The collector keeps
  * a running SHA-256 of all bytes of the segment (the expected final digest), and
  * a block commitment every `block_interval_ms`: byte range, block SHA-256, and a chain
    value  chain_i = SHA-256(chain_{i-1} || block_sha256 || end_offset).
The expected commitments are held in collector memory and appended to a journal in the
collector state directory -- never in the mutable recording file they protect.
`EvidenceMonitor` re-reads the committed bytes from disk every `monitor_interval_ms` and
compares them with the expected commitments, so a modification, truncation or deletion of
already-committed bytes is noticed during recording, before any checkpoint is submitted.

Limit (documented in the threat model): whoever controls the collector process and its
state directory can rewrite both the file and the expected commitments. Bytes falsified
before they reach the collector are committed as received.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path

GENESIS = "0" * 64


def _chain(prev: str, block_sha: str, end: int) -> str:
    return hashlib.sha256(bytes.fromhex(prev) + bytes.fromhex(block_sha) + end.to_bytes(8, "big")).hexdigest()


class Segment:
    """Expected commitments of one segment (collector-protected state)."""

    def __init__(self, source: str, seq: int, path: Path):
        self.source, self.seq, self.path = source, seq, Path(path)
        self.blocks: list[dict] = []
        self.final: dict | None = None
        self.status = "open"            # open -> finalized -> submitted -> anchored
        self.records = 0
        self.first_record = self.last_record = None
        self.start_utc_ms = self.end_utc_ms = None
        self.start_mono_ms = self.end_mono_ms = None
        self.gaps: list[dict] = []
        self.findings: dict[str, dict] = {}
        self.last_ok_ms: int | None = None

    @property
    def committed_end(self) -> int:
        return self.final["size"] if self.final else (self.blocks[-1]["end"] if self.blocks else 0)

    @property
    def segment_id(self) -> str:
        return f"{self.source}/{self.path.name}"


class SegmentWriter:
    """Append-only writer that commits bytes as they are written."""

    def __init__(self, segment: Segment, journal, block_interval_ms: int):
        self.seg, self.journal, self.block_ms = segment, journal, block_interval_ms
        segment.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(segment.path, "xb", buffering=0)   # unbuffered: bytes on disk == bytes hashed
        self._stream = hashlib.sha256()
        self._block = hashlib.sha256()
        self._block_start = self._offset = 0
        self._block_opened = time.monotonic()

    def write(self, data: bytes, record_index: int) -> None:
        self._file.write(data)
        self._stream.update(data)
        self._block.update(data)
        self._offset += len(data)
        seg = self.seg
        seg.records += 1
        seg.first_record = record_index if seg.first_record is None else seg.first_record
        seg.last_record = record_index
        if (time.monotonic() - self._block_opened) * 1000 >= self.block_ms:
            self.close_block()

    def close_block(self) -> None:
        if self._offset == self._block_start:
            self._block_opened = time.monotonic()
            return
        prev = self.seg.blocks[-1]["chain"] if self.seg.blocks else GENESIS
        sha = self._block.hexdigest()
        block = {"seg": self.seg.seq, "source": self.seg.source, "block": len(self.seg.blocks),
                 "start": self._block_start, "end": self._offset, "sha256": sha,
                 "chain": _chain(prev, sha, self._offset), "committed_utc_ms": time.time_ns() // 1_000_000}
        self.seg.blocks.append(block)
        self.journal.append(block)
        self._block, self._block_start, self._block_opened = hashlib.sha256(), self._offset, time.monotonic()

    def finalize(self) -> dict:
        """Close the file. Returns the expected final commitment (from the write-time running hash)."""
        self.close_block()
        os.fsync(self._file.fileno())
        self._file.close()
        final = {"seg": self.seg.seq, "source": self.seg.source, "final": True, "size": self._offset,
                 "sha256": self._stream.hexdigest(), "blocks": len(self.seg.blocks),
                 "block_chain": self.seg.blocks[-1]["chain"] if self.seg.blocks else GENESIS,
                 "committed_utc_ms": time.time_ns() // 1_000_000}
        self.seg.final, self.seg.status = final, "finalized"
        self.journal.append(final)
        return final


class Journal:
    """Append-only commitment journal in the collector state directory."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(path.parent, 0o700)
        self.path, self._lock = path, threading.Lock()
        self._file = open(path, "a", encoding="utf-8")

    def append(self, entry: dict) -> None:
        with self._lock:
            self._file.write(json.dumps(entry, sort_keys=True) + "\n")
            self._file.flush()

    def close(self):
        with self._lock:
            self._file.close()


def verify_segment(seg: Segment) -> dict | None:
    """Compare the committed bytes on disk with the expected commitments. None = intact."""
    # Snapshot the expected commitments first, then look at the file: the writer only appends, so a size
    # read after the snapshot can never be smaller than the committed end unless bytes were removed.
    final, blocks = seg.final, list(seg.blocks)
    end = final["size"] if final else (blocks[-1]["end"] if blocks else 0)
    try:
        size = os.path.getsize(seg.path)
    except OSError:
        return {"alert": "EVIDENCE_SEGMENT_MISSING", "detail": "committed recording file is no longer present"}
    if size < end:
        return {"alert": "RECORDING_TRUNCATED", "detail": f"file has {size} bytes, {end} were committed",
                "byte_range": [size, end]}
    if final and size > end:
        return {"alert": "EVIDENCE_MODIFICATION_DETECTED", "detail": f"{size - end} bytes appended after finalization",
                "byte_range": [end, size]}
    try:
        with open(seg.path, "rb") as handle:
            for block in blocks:
                data = handle.read(block["end"] - block["start"])
                if hashlib.sha256(data).hexdigest() != block["sha256"]:
                    return {"alert": "EVIDENCE_MODIFICATION_DETECTED", "block": block["block"],
                            "byte_range": [block["start"], block["end"]],
                            "committed_utc_ms": block["committed_utc_ms"],
                            "detail": "committed block no longer matches its protected hash"}
    except OSError as error:
        return {"alert": "EVIDENCE_SEGMENT_MISSING", "detail": f"unreadable: {error}"}
    return None


class EvidenceMonitor(threading.Thread):
    """Re-verifies every committed segment on disk while the flight is being recorded."""

    def __init__(self, interval_ms: int, on_finding):
        super().__init__(daemon=True, name="evidence-monitor")
        self.interval = interval_ms / 1000
        self.on_finding = on_finding
        self.segments: list[Segment] = []
        self._stop = threading.Event()
        self.cycles = 0
        self.last_cycle_ms = 0.0

    def watch(self, seg: Segment):
        self.segments.append(seg)

    def check_once(self):
        t0 = time.monotonic()
        for seg in list(self.segments):
            now = time.time_ns() // 1_000_000
            result = verify_segment(seg)
            if result is None:
                seg.last_ok_ms = now
                continue
            if result["alert"] in seg.findings:
                continue                                     # report each finding once, keep it active
            phase = "before_checkpoint_submission" if seg.status in ("open", "finalized") else \
                "after_checkpoint_submission"
            finding = dict(result, source=seg.source, segment=seg.seq, segment_id=seg.segment_id, phase=phase,
                           detected_utc_ms=now, last_verified_intact_utc_ms=seg.last_ok_ms,
                           mechanism="continuous commitment monitor (protected block hashes vs bytes on disk)")
            seg.findings[result["alert"]] = finding
            self.on_finding(seg, finding)
        self.cycles += 1
        self.last_cycle_ms = (time.monotonic() - t0) * 1000

    def run(self):
        while not self._stop.wait(self.interval):
            try:
                self.check_once()
            except Exception:
                pass

    def stop(self):
        self._stop.set()
