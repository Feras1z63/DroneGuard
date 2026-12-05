#!/usr/bin/env python3
"""Read Gazebo simulation clock without using vehicle telemetry."""

import argparse
import json
import threading
import time

from gz.transport13 import Node
from gz.msgs10.clock_pb2 import Clock


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--topic",
        default="/world/iris_runway/clock"
    )
    parser.add_argument(
        "--interval", type=float, default=0.2
    )
    args = parser.parse_args()

    node = Node()
    lock = threading.Lock()
    last = 0
    seq = 0

    def on_clock(msg):
        nonlocal last, seq

        with lock:
            mono = time.monotonic_ns()

            if mono - last < args.interval * 1e9:
                return

            last = mono

            def ns(t):
                return t.sec * 1_000_000_000 + t.nsec

            record = {
                "seq": seq,
                "source": "gazebo_clock",
                "topic": args.topic,
                "system_ns": ns(msg.system),
                "real_ns": ns(msg.real),
                "sim_ns": ns(msg.sim),
                "rx_utc_ns": time.time_ns(),
                "rx_mono_ns": mono,
                "lag_ns": ns(msg.real) - ns(msg.sim)
            }

            print(json.dumps(record), flush=True)
            seq += 1

    if not node.subscribe(Clock, args.topic, on_clock):
        raise RuntimeError("Clock subscription failed")

    while True:
        time.sleep(0.5)


if __name__ == "__main__":
    main()
