"""Security Laboratory - a controlled stage *in front of* the collector (lab-mode sessions only).

`LinkTap` sits between the evidence-link socket and the C1 frame reader. It models an
adversary (or a fault) upstream of the collector:

  blackout   bytes are dropped, as if the telemetry link were jammed or unplugged;
  forgery    GLOBAL_POSITION_INT frames are rewritten and re-signed with the MAVLink shared
             secret, as an attacker who controls the telemetry path and holds that secret would.

Forged frames are committed by the collector exactly as received: hashes, signatures and
receipts stay valid. This is the documented "falsified before the collector" case. The tap
never raises an alert and never tells any detector what it did; what the detectors and the
decision engine make of the resulting evidence is the experiment.
"""
from __future__ import annotations

import hashlib
import struct
import time

from ..collection.mavframe import FrameReader, x25

GPI_ID, GPI_LEN, GPI_CRC_EXTRA = 33, 28, 104


def forge_gpi(frame: bytes, secret: bytes | None, change) -> bytes:
    """Return a MAVLink 2 GLOBAL_POSITION_INT frame with altitude changed by `change(relative_alt_mm)`.

    The checksum is recomputed and, for a signed frame, the signature is recomputed with `secret`
    (same link id and timestamp), so the result is a well-formed, validly signed frame.
    """
    if frame[0] != 0xFD or (frame[7] | frame[8] << 8 | frame[9] << 16) != GPI_ID:
        return frame
    plen, signed = frame[1], bool(frame[2] & 1)
    payload = bytearray(frame[10:10 + plen]) + bytes(GPI_LEN - plen)      # MAVLink 2 trims trailing zero bytes
    alt, rel = struct.unpack_from("<ii", payload, 12)
    new_rel = int(change(rel))
    struct.pack_into("<ii", payload, 12, alt - rel + new_rel, new_rel)
    body = bytes(payload).rstrip(b"\0") or b"\0"
    head = bytes([0xFD, len(body)]) + frame[2:10]
    crc = x25(bytes([GPI_CRC_EXTRA]), x25(head[1:] + body))
    out = head + body + struct.pack("<H", crc)
    if signed:
        tail = frame[12 + plen:12 + plen + 7]                           # link id + 48-bit timestamp, unchanged
        if secret:
            out += tail + hashlib.sha256(secret + out + tail).digest()[:6]
        else:
            out += frame[12 + plen:]                                     # no key: the old signature no longer fits
    return out


class LinkTap:
    def __init__(self, secret: bytes | None):
        self.secret = secret
        self.reader = FrameReader(None, filter_sim_truth=False)          # used as a frame splitter only
        self.blackout = False
        self._forge = None                                               # (change function, end time monotonic)
        self.stats = {"dropped_bytes": 0, "forged_frames": 0, "blackouts": 0}

    def start_blackout(self):
        self.blackout = True
        self.stats["blackouts"] += 1

    def stop_blackout(self):
        self.blackout = False

    def start_forgery(self, delta_mm: int, duration_s: float, ramp_mmps: int = 0):
        """Add `delta_mm` to the reported altitude for `duration_s`.

        ramp_mmps = 0   the offset appears and disappears in one sample (a step: physically impossible motion);
        ramp_mmps > 0   the offset grows and shrinks at that rate (the forged track stays physically plausible),
                        and `duration_s` is the time at the full offset.
        """
        t0 = time.monotonic()
        if ramp_mmps <= 0:
            self._forge = (lambda rel: rel + delta_mm, t0 + duration_s)
            return
        ramp_s = abs(delta_mm) / ramp_mmps
        sign = 1 if delta_mm >= 0 else -1

        def change(rel):
            t = time.monotonic() - t0
            if t < ramp_s:
                offset = ramp_mmps * t
            elif t < ramp_s + duration_s:
                offset = abs(delta_mm)
            else:
                offset = max(0.0, abs(delta_mm) - ramp_mmps * (t - ramp_s - duration_s))
            return rel + sign * int(offset)
        self._forge = (change, t0 + 2 * ramp_s + duration_s)

    def __call__(self, data: bytes) -> bytes:
        if self.blackout:
            self.stats["dropped_bytes"] += len(data)
            return b""
        out = bytearray()
        forge = self._forge
        if forge and time.monotonic() > forge[1]:
            forge = self._forge = None
        for frame, _status, _msg in self.reader.feed(data):
            if forge and len(frame) > 9 and frame[0] == 0xFD and (frame[7] | frame[8] << 8 | frame[9] << 16) == GPI_ID:
                frame = forge_gpi(frame, self.secret, forge[0])
                self.stats["forged_frames"] += 1
            out += frame
        return bytes(out)
