"""Create a CSV manifest for the original logs of one flight."""
import argparse
import csv
import hashlib
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("case_id")
parser.add_argument("output", type=Path)
parser.add_argument("files", type=Path, nargs="+")
args = parser.parse_args()
if args.output.resolve() in {path.resolve() for path in args.files}:
    parser.error("Output must differ from all input files.")
records = []
for path in args.files:
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    records.append((args.case_id, path.name, path.stat().st_size, digest))
with args.output.open("x", encoding="utf-8", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(("case_id", "file_name", "bytes", "sha256"))
    writer.writerows(records)
