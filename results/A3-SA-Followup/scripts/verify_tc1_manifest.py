import subprocess
import hashlib
import csv
import io
import json

ref = subprocess.check_output(
    ["git", "rev-parse", "ed9ba1e"],
    text=True
).strip()

base = "flights/TC1-001"

def read(path):
    return subprocess.check_output(
        ["git", "show", f"{ref}:{path}"]
    )

def sha(data):
    return hashlib.sha256(data).hexdigest()

rows = list(csv.DictReader(io.StringIO(
    read(f"{base}/manifest.csv").decode("utf-8-sig")
)))

row = next(r for r in rows
           if r["file_name"] == "telemetry.jsonl")

data = read(f"{base}/telemetry.jsonl")
size = int(row["bytes"])

prefix = data[:size]
extra = data[size:]

records = [
    json.loads(line)
    for line in extra.splitlines()
    if line.strip()
]

timeouts = sum(
    r.get("kind") == "receive_timeout"
    for r in records
)

binrow = next(r for r in rows
              if r["file_name"] == "00000002.BIN")

bindata = read(f"{base}/logs/00000002.BIN")

bin_match = (
    sha(bindata) == binrow["sha256"]
    and len(bindata) == int(binrow["bytes"])
)

print("=== TC1 Manifest Verification ===")
print("Source commit:", ref)
print("Recorded size:", size)
print("Published size:", len(data))
print("Additional bytes:", len(extra))
print("Recorded SHA-256:", row["sha256"])
print("Published SHA-256:", sha(data))
print("Original prefix SHA-256:", sha(prefix))
print("Full file match:", sha(data) == row["sha256"])
print("Original prefix match:", sha(prefix) == row["sha256"])
print("Prefix ends with newline:", prefix.endswith(b"\n"))
print("Additional JSON records:", len(records))
print("receive_timeout records:", timeouts)

print("\n=== Additional Record Timestamps ===")
print("First appended record:", records[0].get("received_utc"))
print("Last appended record:", records[-1].get("received_utc"))

print("\n=== Official TC1 BIN ===")
print("BIN size:", len(bindata))
print("BIN SHA-256:", sha(bindata))
print("BIN manifest match:", bin_match)

assert sha(prefix) == row["sha256"]
assert prefix.endswith(b"\n")
assert len(extra) == 8710
assert len(records) == timeouts == 65
assert bin_match

print("\nVerification: PASS")
print("Original repository evidence was not modified.")
