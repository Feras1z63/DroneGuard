"""Reproduction of the false RECORDING_TRUNCATED alert seen in flight F-20261205-164332.

A writer thread appends records at the recorder's rate and commits a block every 2 s (the
production setting). Two checkers poll the same segment as fast as they can:
  old   reads the file size first and the committed end second (the ordering in the first build);
  new   droneguard.collection.commit.verify_segment (commitments snapshotted first, then the size).
Nothing removes any byte, so every finding is a false alarm.

    python tests/integration/monitor_race.py --seconds 60 --out result.json
"""
import argparse
import json
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from droneguard.collection.commit import Journal, Segment, SegmentWriter, verify_segment  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--rate", type=int, default=100, help="records per second (the recorder writes about 100/s)")
    ap.add_argument("--block-ms", type=int, default=2000)
    ap.add_argument("--out")
    args = ap.parse_args()
    tmp = Path(tempfile.mkdtemp(prefix="dg_race_"))
    seg = Segment("telemetry", 1, tmp / "seg_000001.jsonl")
    writer = SegmentWriter(seg, Journal(tmp / "state" / "journal.jsonl"), args.block_ms)
    stop = threading.Event()
    counts = {"old_checks": 0, "old_false_truncations": 0, "new_checks": 0, "new_findings": 0, "records": 0}

    def write():
        line = (json.dumps({"frame": "fd" * 60, "rx_utc_ms": 0}) + "\n").encode()
        while not stop.is_set():
            writer.write(line, counts["records"])
            counts["records"] += 1
            time.sleep(1 / args.rate)

    def old():
        while not stop.is_set():
            try:
                size = seg.path.stat().st_size            # 1. look at the file
                time.sleep(0)                             #    (the scheduler may run the writer here)
                end = seg.committed_end                   # 2. look at the commitments
            except OSError:
                continue
            counts["old_checks"] += 1
            counts["old_false_truncations"] += size < end

    def new():
        while not stop.is_set():
            counts["new_checks"] += 1
            counts["new_findings"] += verify_segment(seg) is not None
            time.sleep(0.001)

    threads = [threading.Thread(target=f) for f in (write, old, new)]
    for t in threads:
        t.start()
    time.sleep(args.seconds)
    stop.set()
    for t in threads:
        t.join()
    writer.finalize()
    result = dict(counts, seconds=args.seconds, block_ms=args.block_ms, committed_blocks=len(seg.blocks),
                  final_size=seg.final["size"], final_check=verify_segment(seg))
    print(json.dumps(result, indent=1))
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
