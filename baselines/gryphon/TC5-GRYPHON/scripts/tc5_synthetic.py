import sys
import struct
import hashlib
from pathlib import Path
from pymavlink import mavutil

run = Path(sys.argv[1])

original = run / "original/00000002.BIN"
working = run / "working/00000002.BIN"
derived = run / "working/TC5_SYNTHETIC_POS_ONLY.BIN"

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

expected = (run / "results/original.sha256").read_text().split()[0]

assert sha256(original) == expected
assert sha256(working) == expected

data = bytearray(working.read_bytes())
formats = {}
offset = 0
changed = 0
values = []

while offset + 3 <= len(data):
    assert data[offset:offset+2] == b"\xa3\x95", \
        f"Unexpected packet header at {offset}"

    msg_type = data[offset+2]

    if msg_type == 128:
        length = 89
        if offset + length > len(data):
            break

        mid, size, name, fmt, cols = struct.unpack_from(
            "<BB4s16s64s", data, offset+3
        )

        name = name.rstrip(b"\x00").decode()
        fmt = fmt.rstrip(b"\x00").decode()
        cols = cols.rstrip(b"\x00").decode().split(",")

        formats[mid] = (size, name, fmt, cols)

    else:
        assert msg_type in formats, \
            f"Unknown message type {msg_type}"

        length, name, fmt, cols = formats[msg_type]

        assert length >= 3

        if offset + length > len(data):
            print("Preserved incomplete final packet")
            break

        if name == "POS":
            assert fmt == "QLLfff"
            assert cols == [
                "TimeUS", "Lat", "Lng", "Alt",
                "RelHomeAlt", "RelOriginAlt"
            ]

            position = offset + 3 + 8 + 4 + 4 + 4
            old = struct.unpack_from("<f", data, position)[0]
            values.append(old)

            if old > 110.0:
                struct.pack_into("<f", data, position, 110.0)
                changed += 1

    offset += length

assert len(values) == 2663
assert changed > 0

with derived.open("xb") as f:
    f.write(data)

log = mavutil.mavlink_connection(str(derived))
new_values = []

while True:
    msg = log.recv_match(type="POS")
    if msg is None:
        break
    new_values.append(float(msg.RelHomeAlt))

log.close()

assert len(new_values) == len(values)
assert max(new_values) == 110.0
assert original.stat().st_size == derived.stat().st_size
assert sha256(original) == expected
assert sha256(working) == expected
assert sha256(derived) != expected

summary = f"""=== TC5 Synthetic Test Verification ===
Source: TC2-001
Artifact: {derived.name}
Scope: POS.RelHomeAlt only
Original POS records: {len(values)}
Derived POS records: {len(new_values)}
Modified records: {changed}
Original maximum: {max(values):.3f} m
Synthetic maximum: {max(new_values):.3f} m
Original size: {original.stat().st_size} bytes
Derived size: {derived.stat().st_size} bytes
Original SHA-256: {sha256(original)}
Derived SHA-256: {sha256(derived)}
Original integrity: PASS
Working source integrity: PASS
File size verification: PASS
POS record count verification: PASS
Synthetic altitude verification: PASS
Original versus derived hash: MISMATCH (expected)
Ground truth source: Unchanged
"""

print(summary)

(run / "results/tc5_modification_results.txt").write_text(summary)

(run / "results/derived.sha256").write_text(
    f"{sha256(derived)}  {derived.name}\n"
)
