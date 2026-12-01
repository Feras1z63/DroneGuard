import sys
import math
import hashlib
from pathlib import Path
from collections import Counter
from pymavlink import mavutil

task = Path(sys.argv[1])

source = task / "working/00000001.BIN"
output = task / "edited/TC5_PRELIMINARY_SYNTHETIC.BIN"
temporary = task / "edited/TC5_UNVALIDATED.BIN"

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def inspect(path):
    log = mavutil.mavlink_connection(str(path))
    counts = Counter()
    gps = []
    peak = None

    while True:
        msg = log.recv_match()
        if msg is None:
            break

        kind = msg.get_type()
        counts[kind] += 1

        if kind == "GPS":
            gps.append(msg.to_dict())

            if math.isfinite(msg.Alt):
                if peak is None or msg.Alt > peak.Alt:
                    peak = msg

    return counts, gps, peak

assert not output.exists(), "Output already exists"
assert not temporary.exists(), "Temporary output already exists"

original = source.read_bytes()
counts_before, gps_before, peak = inspect(source)

assert peak is not None, "No GPS altitude found"

before_alt = float(peak.Alt)
print(f"Original maximum GPS altitude: {before_alt:.4f} m")
print(f"GPS records: {len(gps_before)}")

old_record = peak.get_msgbuf()

assert old_record, "Cannot encode original record"

# Explicit synthetic test change.
peak.Alt = before_alt + 10.0
new_record = peak.get_msgbuf()

assert new_record, "Cannot encode test record"
assert len(old_record) == len(new_record)
assert original.count(old_record) == 1

candidate = original.replace(old_record, new_record, 1)

assert candidate != original
assert len(candidate) == len(original)

with temporary.open("xb") as f:
    f.write(candidate)

counts_after, gps_after, new_peak = inspect(temporary)

assert counts_before == counts_after
assert len(gps_before) == len(gps_after)

changes = []

for old, new in zip(gps_before, gps_after):
    for field in old:
        if old[field] != new[field]:
            changes.append(
                (field, old[field], new[field])
            )

assert len(changes) == 1
assert changes[0][0] == "Alt"
assert new_peak is not None

after_alt = float(new_peak.Alt)

assert math.isclose(
    after_alt - before_alt,
    10.0,
    abs_tol=0.01
)

temporary.rename(output)

print(f"Edited maximum GPS altitude: {after_alt:.4f} m")
print(f"Altitude difference: {after_alt-before_alt:.4f} m")

print("Changed GPS fields:", changes)
print("Message counts: MATCH")
print("File size: MATCH")

print("Original SHA-256:", sha256(original))
print("Edited SHA-256:  ", sha256(candidate))
print("Hash comparison: MISMATCH (EXPECTED)")

print("Output classification: SYNTHETIC PRELIMINARY TEST")
print("Output file:", output.name)

print("PRELIMINARY MODIFICATION: PASS")
