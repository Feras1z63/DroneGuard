"""MAVLink 2 frame extraction and signature verification for the C1 evidence link.

MAVLink 2 signing is a shared-secret message authentication (first 48 bits of
SHA-256(secret || header || payload || CRC || link id || timestamp)); it is not Ed25519, not
encryption, and anyone holding the secret can forge messages. pymavlink only reports
"dropped" for a bad packet, so C1 checks each raw frame itself and classifies it:

  valid            signature verifies and the timestamp is fresh for its stream
  bad_signature    signature block present but does not verify
  stale_timestamp  signature verifies but the timestamp is not newer than the stream's last
                   one, or is more than one minute behind (replay)
  unsigned         no signature block (or MAVLink 1)
  no_key           signed frame seen while the recorder holds no key (cannot be checked)
"""
from __future__ import annotations

import hashlib
import time

from pymavlink.dialects.v20 import ardupilotmega as mavlink

EPOCH_2015 = 1420070400
ONE_MINUTE = 60 * 100_000          # in 10-microsecond units
SIM_TRUTH_IDS = {108, 164}         # SIM_STATE, SIMSTATE: simulator truth, never stored as evidence


def x25(data: bytes, crc: int = 0xFFFF) -> int:
    for byte in data:
        tmp = (byte ^ (crc & 0xFF)) & 0xFF
        tmp = (tmp ^ (tmp << 4)) & 0xFF
        crc = ((crc >> 8) ^ (tmp << 8) ^ (tmp << 3) ^ (tmp >> 4)) & 0xFFFF
    return crc


def sign_frame(frame_wo_sig: bytes, secret: bytes, link_id: int, timestamp: int) -> bytes:
    """Signature block for a frame whose incompat flag already has the signed bit (used by tests)."""
    tail = bytes([link_id]) + timestamp.to_bytes(6, "little")
    return tail + hashlib.sha256(secret + frame_wo_sig + tail).digest()[:6]


class FrameReader:
    """Splits a byte stream into MAVLink frames and classifies each one."""

    def __init__(self, secret: bytes | None, filter_sim_truth: bool = True):
        self.secret, self.filter_sim_truth = secret, filter_sim_truth
        self.buf = bytearray()
        self.streams: dict[tuple, int] = {}
        self.local_ts = 0
        self.decoder = mavlink.MAVLink(None)
        self.decoder.robust_parsing = True
        self.counts = {"valid": 0, "unsigned": 0, "bad_signature": 0, "stale_timestamp": 0, "no_key": 0,
                       "crc_error": 0, "sim_truth_filtered": 0}

    def _now_ts(self) -> int:
        return int((time.time() - EPOCH_2015) * 100_000)

    def classify(self, frame: bytes, signed: bool) -> str:
        if not signed:
            return "unsigned"
        if not self.secret:
            return "no_key"
        body, link_id, ts, sig = frame[:-13], frame[-13], int.from_bytes(frame[-12:-6], "little"), frame[-6:]
        if hashlib.sha256(self.secret + body + frame[-13:-6]).digest()[:6] != sig:
            return "bad_signature"            # never updates stream timestamps
        key = (frame[5], frame[6], link_id)
        self.local_ts = max(self.local_ts, self._now_ts())
        last = self.streams.get(key)
        if (last is not None and ts <= last) or (last is None and ts + ONE_MINUTE < self.local_ts):
            return "stale_timestamp"
        self.streams[key] = ts
        self.local_ts = max(self.local_ts, ts)
        return "valid"

    def feed(self, data: bytes):
        """Yield (frame bytes, status, decoded message or None) for every complete frame."""
        buf = self.buf
        buf += data
        while True:
            start = buf.find(b"\xfd")
            v1 = buf.find(b"\xfe")
            if start < 0 or (0 <= v1 < start):
                start = v1 if v1 >= 0 else start
            if start < 0:
                buf.clear()
                return
            if start:
                del buf[:start]
            if len(buf) < 12:
                return
            if buf[0] == 0xFD:
                signed = bool(buf[2] & 0x01)
                total = 12 + buf[1] + (13 if signed else 0)
                if len(buf) < total:
                    return
                msgid = buf[7] | (buf[8] << 8) | (buf[9] << 16)
                crc_end = 10 + buf[1]
            else:                                # MAVLink 1: cannot be signed
                signed, total, msgid, crc_end = False, 8 + buf[1], buf[5], 6 + buf[1]
                if len(buf) < total:
                    return
            entry = mavlink.mavlink_map.get(msgid)
            crc = x25(bytes(buf[1:crc_end]))
            ok = entry is not None and x25(bytes([entry.crc_extra]), crc) == (buf[crc_end] | (buf[crc_end + 1] << 8))
            if not ok:
                self.counts["crc_error"] += 1
                del buf[:1]                      # resynchronise on the next magic byte
                continue
            frame = bytes(buf[:total])
            del buf[:total]
            if not self.filter_sim_truth:            # splitter mode (Security Lab tap): frames pass unchanged
                yield frame, None, None
                continue
            if msgid in SIM_TRUTH_IDS:
                self.counts["sim_truth_filtered"] += 1
                continue
            status = self.classify(frame, signed)
            self.counts[status] += 1
            try:
                decoded = self.decoder.decode(bytearray(frame))
            except Exception:
                decoded = None
            yield frame, status, decoded
