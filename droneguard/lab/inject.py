"""Security Laboratory - controlled test injection (never the detection mechanism).

Separation kept in code:
  injection      this module: changes bytes of a lab flight or of an isolated copy;
  detection      collection.commit.EvidenceMonitor, integrity.checkpoint (pre-submission),
                 integrity.verify (C4) - they only ever see the affected bytes;
  decision       decisions.engine - never told which test ran or what is expected;
  expectation    stored in <DG_HOME>/lab/records, outside every evidence folder.
Live injections are refused unless the session was started in lab mode. Offline cases work
on a full copy of a finished flight; the original flight folder is never touched.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import time
from pathlib import Path

from ..collection.mavframe import x25

FMT = {"b": "b", "B": "B", "h": "h", "H": "H", "i": "i", "I": "I", "q": "q", "Q": "Q", "f": "f", "d": "d",
       "n": "4s", "N": "16s", "Z": "64s", "c": "h", "C": "H", "e": "i", "E": "I", "L": "i", "M": "B", "a": "64s"}
SCALE = {"c": 0.01, "C": 0.01, "e": 0.01, "E": 0.01}


def now_ms() -> int:
    return time.time_ns() // 1_000_000


# ---------------------------------------------------------------- onboard log editing (copies only)
def patch_bin(src: Path, dst: Path, edits: dict) -> dict:
    """Rewrite numeric fields of a DataFlash log copy. edits: {"POS": {"RelHomeAlt": fn(value, record)}}."""
    data = bytearray(Path(src).read_bytes())
    formats, changed, offset = {}, {}, 0
    while offset + 3 <= len(data):
        if data[offset] != 0xA3 or data[offset + 1] != 0x95:
            offset += 1
            continue
        kind = data[offset + 2]
        if kind == 128 and offset + 89 <= len(data):
            ident, size, name, enc, cols = struct.unpack_from("<BB4s16s64s", data, offset + 3)
            formats[ident] = (size, name.rstrip(b"\0").decode(), enc.rstrip(b"\0").decode(),
                              cols.rstrip(b"\0").decode().split(","))
            offset += 89
            continue
        if kind not in formats:
            offset += 1
            continue
        size, name, enc, cols = formats[kind]
        if offset + size > len(data):
            break
        if name in edits:
            st = struct.Struct("<" + "".join(FMT[c] for c in enc))
            values = list(st.unpack_from(data, offset + 3))
            record = {c: (v * SCALE[e] if e in SCALE else v) for c, v, e in zip(cols, values, enc)}
            for field, fn in edits[name].items():
                if field in cols:
                    i = cols.index(field)
                    new = fn(record[field], record)
                    values[i] = int(round(new / SCALE[enc[i]])) if enc[i] in SCALE else (new if enc[i] in "fd" else int(new))
                    changed[f"{name}.{field}"] = changed.get(f"{name}.{field}", 0) + 1
            st.pack_into(data, offset + 3, *values)
        offset += size
    Path(dst).write_bytes(bytes(data))
    return changed


def bin_peak(path: Path) -> tuple[float, float]:
    """(max POS.RelHomeAlt, home altitude MSL) of a log, used to size an edit."""
    peak, home = 0.0, None

    def look(v, r):
        nonlocal peak, home
        peak = max(peak, v)
        home = r["Alt"] - v if home is None else home
        return v
    patch_bin(path, Path(os.devnull), {"POS": {"RelHomeAlt": look}})
    return peak, home or 0.0


def edit_bin_single_field(src: Path, dst: Path, cap_m: float = 110.0) -> dict:
    """L0 (the A3 TC5 pattern): only POS.RelHomeAlt is capped; every other altitude field is left alone."""
    return patch_bin(src, dst, {"POS": {"RelHomeAlt": lambda v, r: min(v, cap_m)}})


def edit_bin_coherent(src: Path, dst: Path, cap_m: float = 110.0) -> dict:
    """L1: every main altitude carrier is rescaled consistently so the log agrees with itself."""
    peak, home = bin_peak(src)
    k = cap_m / peak if peak > cap_m else 1.0
    rel = lambda v, r: v * k
    msl = lambda v, r: home + (v - home) * k
    return patch_bin(src, dst, {"POS": {"RelHomeAlt": rel, "RelOriginAlt": rel, "Alt": msl}, "GPS": {"Alt": msl},
                                "BARO": {"Alt": rel}, "CTUN": {"Alt": rel, "BAlt": rel, "DAlt": rel},
                                "XKF1": {"PD": rel}, "AHR2": {"Alt": msl}}) | {"scale": k}


def rewrite_telemetry_altitude(segment: Path, secret: bytes | None, k: float) -> int:
    """L2 part: rescale altitude in every GLOBAL_POSITION_INT of a segment copy and re-sign the MAVLink
    frames with the shared secret (an operator who controls the recorder holds that secret)."""
    out, n = [], 0
    for line in segment.read_bytes().splitlines():
        r = json.loads(line)
        if r.get("msg") == "GLOBAL_POSITION_INT":
            f = bytearray.fromhex(r["frame"])
            plen = f[1]
            if plen >= 20:
                alt, rel = struct.unpack_from("<ii", f, 10 + 12)
                new_rel = int(rel * k)
                struct.pack_into("<ii", f, 10 + 12, alt - rel + new_rel, new_rel)
                crc = x25(bytes([104]), x25(bytes(f[1:10 + plen])))
                struct.pack_into("<H", f, 10 + plen, crc)
                if f[2] & 1 and secret:
                    tail = bytes(f[12 + plen:12 + plen + 7])
                    f[12 + plen + 7:] = hashlib.sha256(secret + bytes(f[:12 + plen]) + tail).digest()[:6]
                r["frame"] = f.hex()
                r["d"]["alt"], r["d"]["relative_alt"] = alt - rel + new_rel, new_rel
                n += 1
        out.append(json.dumps(r, separators=(",", ":")))
    segment.write_bytes(("\n".join(out) + "\n").encode())
    return n


# ---------------------------------------------------------------- offline derived cases
CASES = {
    "bin_single_field": "L0 - one altitude field of the onboard log capped at 110 m (A3 TC5 pattern)",
    "bin_coherent": "L1 - all main altitude fields of the onboard log rescaled consistently",
    "tlm_bin_coherent": "L2 - onboard log and every telemetry segment rewritten consistently after the flight",
    "tlm_segment_modified": "one anchored telemetry segment altered (single value changed)",
    "tlm_segment_deleted": "one anchored telemetry segment deleted",
    "bin_missing": "onboard log removed",
    "no_receipts": "checkpoint server export unavailable (nothing can be treated as anchored)",
    "wrong_key": "verification with a trust store that does not contain the real custodian / server keys",
}


def derive_case(cfg, parent_id: str, kind: str, secret: bytes | None) -> tuple[Path, dict]:
    """Create an isolated copy of a finished flight and apply one manipulation to the copy."""
    parent = cfg.flight_dir(parent_id)
    case = cfg.home_path / "lab" / "cases" / f"{parent_id}__{kind}"
    if case.exists():
        shutil.rmtree(case)
    shutil.copytree(parent, case, ignore=shutil.ignore_patterns("verification", "decisions", "reports", "baselines"))
    for path in case.rglob("*"):
        if path.is_file():
            os.chmod(path, 0o644)
    bins = sorted((case / "raw" / "onboard").glob("*.BIN"))
    segs = sorted((case / "raw" / "telemetry").glob("seg_*.jsonl"))
    record = {"case": case.name, "parent": parent_id, "kind": kind, "description": CASES[kind],
              "created_utc_ms": now_ms(), "changes": {}}
    if kind == "bin_single_field" and bins:
        record["changes"] = edit_bin_single_field(bins[0], bins[0])
    elif kind == "bin_coherent" and bins:
        record["changes"] = edit_bin_coherent(bins[0], bins[0])
    elif kind == "tlm_bin_coherent" and bins:
        record["changes"] = edit_bin_coherent(bins[0], bins[0])
        k = record["changes"]["scale"]
        record["changes"]["telemetry_frames"] = sum(rewrite_telemetry_altitude(s, secret, k) for s in segs)
    elif kind == "tlm_segment_modified" and segs:
        target = segs[len(segs) // 2]
        data = bytearray(target.read_bytes())
        pos = data.find(b'"relative_alt":') + 15
        data[pos] = ord("9") if data[pos] != ord("9") else ord("1")
        target.write_bytes(bytes(data))
        record["changes"] = {"segment": target.name, "byte": pos}
    elif kind == "tlm_segment_deleted" and segs:
        target = segs[len(segs) // 2]
        target.unlink()
        record["changes"] = {"segment": target.name}
    elif kind == "bin_missing" and bins:
        bins[0].unlink()
        record["changes"] = {"removed": bins[0].name}
    out = cfg.home_path / "lab" / "records"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{case.name}.json").write_text(json.dumps(record, indent=1))
    return case, record


# ---------------------------------------------------------------- live injections (lab-mode sessions only)
def live_inject(recorder, client, action: str) -> dict:
    segs = recorder.segments
    record = {"injection_id": f"INJ-{now_ms()}", "action": action, "injected_utc_ms": now_ms(), "expected_alert": None}
    if action == "modify_committed_bytes":
        seg = segs[-1]
        end = seg.committed_end
        if end < 200:
            raise RuntimeError("nothing committed yet in the open segment; try again in a few seconds")
        with open(seg.path, "r+b") as handle:
            data = handle.read(end)
            pos = data.rfind(b'"relative_alt":', 0, end - 40)
            pos = pos + 15 if pos >= 0 else end // 2
            handle.seek(pos)
            handle.write(b"9" if data[pos:pos + 1] != b"9" else b"1")
        record.update(target=seg.segment_id, byte=pos, expected_alert="EVIDENCE_MODIFICATION_DETECTED",
                      phase="before_checkpoint_submission")
    elif action == "delete_committed_segment":
        done = [s for s in segs if s.status == "anchored" and not s.findings] or \
            [s for s in segs if s.status == "anchored"]          # prefer a segment that is still intact
        if not done:
            raise RuntimeError("no anchored segment yet; wait for the first checkpoint receipt")
        os.unlink(done[-1].path)
        record.update(target=done[-1].segment_id, expected_alert="EVIDENCE_SEGMENT_MISSING",
                      phase="after_checkpoint_submission")
    elif action == "truncate_recording":
        seg = segs[-1]
        if seg.committed_end < 400:
            raise RuntimeError("nothing committed yet in the open segment; try again in a few seconds")
        os.truncate(seg.path, seg.committed_end // 2)
        record.update(target=seg.segment_id, expected_alert="RECORDING_TRUNCATED", phase="before_checkpoint_submission")
    elif action == "server_disconnect":
        client.fault = "drop"
        record.update(target="checkpoint transport", expected_alert="CHECKPOINT_SERVER_DISCONNECTED")
    elif action == "server_reconnect":
        client.fault = None
        record.update(target="checkpoint transport", expected_alert=None)
    else:
        raise ValueError(f"unknown lab action {action}")
    return record
