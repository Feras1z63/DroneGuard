"""Compare EKF field preservation in a preliminary TLOG and JSONL export."""

import argparse
import hashlib
import json
import struct
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path


POSITION_ID = 33
EKF_ID = 193
CRC_EXTRA = {POSITION_ID: 104, EKF_ID: 71}
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def mavlink_crc(data, extra):
    crc = 0xFFFF
    for byte in data + bytes([extra]):
        value = (byte ^ crc) & 0xFF
        value ^= (value << 4) & 0xFF
        crc = (crc >> 8) ^ (value << 8) ^ (value << 3) ^ (value >> 4)
    return crc


def read_tlog(data):
    """Read selected messages from an eight-byte timestamp-prefixed TLOG."""
    selected = {POSITION_ID: [], EKF_ID: []}
    offset, frames = 0, 0
    while offset < len(data):
        start = offset + 8
        if start + 2 > len(data) or data[start] not in (0xFE, 0xFD):
            raise ValueError(f"Invalid TLOG frame at byte {offset}")

        v2 = data[start] == 0xFD
        header_length = 10 if v2 else 6
        if start + header_length > len(data):
            raise ValueError(f"Incomplete MAVLink header at byte {start}")
        incompat = data[start + 2] if v2 else 0
        if incompat & ~1:
            raise ValueError(f"Unknown MAVLink incompatibility flags at byte {start}")
        payload_end = start + header_length + data[start + 1]
        end = payload_end + 2 + (13 if incompat & 1 else 0)
        if end > len(data):
            raise ValueError(f"Incomplete MAVLink frame at byte {start}")

        msg_id = int.from_bytes(data[start + 7:start + 10], "little") if v2 else data[start + 5]
        if msg_id in selected:
            expected_crc = int.from_bytes(data[payload_end:payload_end + 2], "little")
            actual_crc = mavlink_crc(data[start + 1:payload_end], CRC_EXTRA[msg_id])
            if actual_crc != expected_crc:
                raise ValueError(f"CRC failed for message {msg_id} at byte {start}")

            sequence, system, component = data[start + (4 if v2 else 2):start + (7 if v2 else 5)]
            payload = data[start + header_length:payload_end]
            stamp = int.from_bytes(data[offset:start], "big") & ~3
            time = EPOCH + timedelta(microseconds=stamp)
            if msg_id == POSITION_ID:
                value = struct.unpack_from("<I", payload.ljust(4, b"\0"))[0]
            else:
                value = struct.unpack_from("<H", payload.ljust(22, b"\0"), 20)[0]
            selected[msg_id].append(((system, component, sequence), value, time, frames))

        frames += 1
        offset = end
    return frames, selected


def find_contiguous_segment(recorded, exported, label):
    """Match the ordered export within the longer capture, including sequence wrap."""
    candidates = [
        start
        for start in range(len(recorded) - len(exported) + 1)
        if recorded[start] == exported[0] and recorded[start:start + len(exported)] == exported
    ]
    if len(candidates) != 1:
        raise ValueError(f"{label}: expected one matching span in the TLOG, found {len(candidates)}")
    return candidates[0]


def compare(tlog_path, jsonl_path):
    tlog_bytes = tlog_path.read_bytes()
    jsonl_bytes = jsonl_path.read_bytes()
    frame_count, wire = read_tlog(tlog_bytes)
    export = {"GLOBAL_POSITION_INT": [], "EKF_STATUS_REPORT": []}
    for index, line in enumerate(jsonl_bytes.splitlines()):
        record = json.loads(line)
        if record["kind"] in export:
            export[record["kind"]].append((record, index))

    position_export = export["GLOBAL_POSITION_INT"]
    ekf_export = export["EKF_STATUS_REPORT"]
    if not all((position_export, ekf_export, wire[POSITION_ID], wire[EKF_ID])):
        raise ValueError("One of the inputs lacks position or EKF records")

    def key(record):
        return record["sysid"], record["compid"], record["seq"]

    position_wire_ids = [(identity, boot) for identity, boot, _, _ in wire[POSITION_ID]]
    position_export_ids = [(key(record), record["boot_ms"]) for record, _ in position_export]
    ekf_wire_ids = [identity for identity, _, _, _ in wire[EKF_ID]]
    ekf_export_ids = [key(record) for record, _ in ekf_export]
    position_start = find_contiguous_segment(position_wire_ids, position_export_ids, "Position")
    ekf_start = find_contiguous_segment(ekf_wire_ids, ekf_export_ids, "EKF")
    matched_ekf = wire[EKF_ID][ekf_start:ekf_start + len(ekf_export)]

    delays_ms = [
        abs((datetime.fromisoformat(record["received_utc"]) - wire_time).total_seconds()) * 1000
        for (record, _), (_, _, wire_time, _) in zip(ekf_export, matched_ekf, strict=True)
    ]
    flags = Counter(value for _, value, _, _ in matched_ekf)
    jsonl_with_flags = sum(
        record.get("flags") is not None
        or isinstance(record.get("payload"), dict) and record["payload"].get("flags") is not None
        for record, _ in ekf_export
    )
    return {
        "scope": "Preliminary A3-FZ-001 recorder export comparison",
        "input_sha256": {
            "tlog": hashlib.sha256(tlog_bytes).hexdigest(),
            "jsonl": hashlib.sha256(jsonl_bytes).hexdigest(),
        },
        "tlog_frames_parsed": frame_count,
        "tlog_position_records": len(wire[POSITION_ID]),
        "tlog_ekf_records": len(wire[EKF_ID]),
        "position_records_matching_ordered_source_sequence_and_boot_time": len(position_export),
        "ekf_records_matching_ordered_source_and_sequence": len(ekf_export),
        "tlog_position_records_before_overlap": position_start,
        "tlog_ekf_records_before_overlap": ekf_start,
        "tlog_ekf_records_after_overlap": len(wire[EKF_ID]) - ekf_start - len(ekf_export),
        "matched_tlog_frame_index_range_zero_based_inclusive": [matched_ekf[0][3], matched_ekf[-1][3]],
        "matched_jsonl_line_index_range_zero_based_inclusive": [ekf_export[0][1], ekf_export[-1][1]],
        "ekf_clock_basis": "Absolute difference between recorder receive timestamps",
        "ekf_max_absolute_timestamp_difference_ms": round(max(delays_ms), 3),
        "matched_tlog_ekf_flags_histogram_hex": {f"0x{value:04X}": flags[value] for value in sorted(flags)},
        "matched_tlog_ekf_constant_position_count": sum(n for value, n in flags.items() if value & 0x0080),
        "jsonl_ekf_rows_with_flags": jsonl_with_flags,
        "scope_note": "Selected MAVLink frames were CRC checked. Timestamp proximity and matching frame identities identify the same recorded stream, not independent measurements or verified collection time.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tlog", type=Path)
    parser.add_argument("jsonl", type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.tlog, args.jsonl)
    except (OSError, ValueError, KeyError, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
