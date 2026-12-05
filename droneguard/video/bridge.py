#!/usr/bin/env python3
"""Gazebo camera bridge. Runs OUTSIDE the DroneGuard virtual environment.

It is started by the application with the interpreter that has the Gazebo Python bindings
(Ubuntu packages python3-gz-transport13 and python3-gz-msgs10; `gz_python` in the configuration),
subscribes to one camera image topic and forwards every frame, unchanged, to the DroneGuard
video recorder over a local TCP socket:

    4 bytes header length | 4 bytes pixel-data length | header JSON | raw pixel data

The header carries what Gazebo published with the frame: width, height, pixel format, row step,
simulation time stamp, plus the bridge's own receive time and a frame counter. The bridge does
not decode, scale, re-order or generate images, and it has no fallback picture: if Gazebo sends
no frames, nothing is forwarded.

    python3 bridge.py --list                     list image topics and exit
    python3 bridge.py --port 5611 [--topic T]    forward frames (first */image topic if none is given)

This file imports nothing from the droneguard package, so it runs with the system interpreter.
"""
import argparse
import json
import socket
import struct
import sys
import threading
import time


def bindings():
    for transport, msgs in ((13, 10), (14, 11), (12, 9)):          # Harmonic, Ionic, Garden
        try:
            node = __import__(f"gz.transport{transport}", fromlist=["Node"]).Node
            image = __import__(f"gz.msgs{msgs}.image_pb2", fromlist=["Image"]).Image
            return node, image, f"gz-transport{transport} / gz-msgs{msgs}"
        except ImportError:
            continue
    print("BRIDGE_ERROR no Gazebo Python bindings found (install python3-gz-transport13 python3-gz-msgs10)", flush=True)
    sys.exit(3)


def image_topics(node) -> list:
    return sorted(t for t in node.topic_list() if t.endswith("/image"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5611)
    ap.add_argument("--topic", default="")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--wait", type=float, default=120.0, help="seconds to wait for the camera topic to appear")
    args = ap.parse_args()
    Node, Image, version = bindings()
    node = Node()
    print(f"BRIDGE_BINDINGS {version}", flush=True)
    deadline, topic = time.time() + (3 if args.list else args.wait), args.topic
    while True:
        topics = image_topics(node)
        if args.list and (topics or time.time() > deadline):
            print("BRIDGE_TOPICS " + json.dumps(topics), flush=True)
            return 0
        if topic and topic in node.topic_list():
            break
        if not topic and topics:
            topic = topics[0]
            break
        if time.time() > deadline:
            print("BRIDGE_ERROR camera topic not found: " + (args.topic or "no topic ending in /image"), flush=True)
            return 4
        time.sleep(0.5)
    print(f"BRIDGE_TOPIC {topic}", flush=True)
    sock = socket.create_connection(("127.0.0.1", args.port), timeout=10)
    sock.settimeout(None)
    lock, state = threading.Lock(), {"seq": 0, "dead": False}

    def on_image(msg):
        if state["dead"]:
            return
        stamp = msg.header.stamp
        header = json.dumps({"seq": state["seq"], "w": msg.width, "h": msg.height, "pf": int(msg.pixel_format_type),
                             "step": msg.step, "sim_ns": stamp.sec * 1_000_000_000 + stamp.nsec,
                             "bridge_rx_ns": time.time_ns(), "topic": topic}).encode()
        data = msg.data
        try:
            with lock:
                sock.sendall(struct.pack(">II", len(header), len(data)) + header + data)
                state["seq"] += 1
        except OSError:
            state["dead"] = True

    if not node.subscribe(Image, topic, on_image):
        print(f"BRIDGE_ERROR could not subscribe to {topic}", flush=True)
        return 5
    print("BRIDGE_READY", flush=True)
    last = 0
    while not state["dead"]:
        time.sleep(2)
        if state["seq"] != last:
            last = state["seq"]
            print(f"BRIDGE_FRAMES {last}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
