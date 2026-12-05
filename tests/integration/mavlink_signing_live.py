"""MAVLink 2 message signing on the live simulated links: what ArduCopter accepts and what it rejects.

Runs against a real ArduCopter SITL instance (no mocks). After the shared secret is provisioned
(SETUP_SIGNING over the local control link, as the application does), a harmless command
(DO_SET_MODE between STABILIZE and ALT_HOLD, vehicle disarmed on the ground) is sent in several
ways. A command counts as ACCEPTED only when the vehicle's own heartbeat on the independent
control link shows the new mode; the COMMAND_ACK seen on the tested link is recorded as well.

    python tests/integration/mavlink_signing_live.py --out result.json

Links: SERIAL0 tcp 5760 = control link (MAVLink channel 0), SERIAL1 tcp 5762 = C1 evidence link,
SERIAL2 tcp 5763 = spare telemetry link. ArduPilot always accepts unsigned frames on channel 0
(it treats that port as the trusted USB port); that case is measured too and is a documented limit.
"""
import argparse
import json
import socket
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pymavlink.dialects.v20 import ardupilotmega as mavlink  # noqa: E402

from droneguard.collection.mavframe import EPOCH_2015, FrameReader  # noqa: E402
from droneguard.config import Materials, load_config, provision  # noqa: E402
from droneguard.core.events import EventBus  # noqa: E402
from droneguard.sim.sitl import Sitl  # noqa: E402
from droneguard.sim.vehicle import Vehicle  # noqa: E402

MODES = {0: "STABILIZE", 2: "ALT_HOLD"}


def ts_now(offset_s: float = 0.0) -> int:
    return int((time.time() - EPOCH_2015 + offset_s) * 100_000)


class Link:
    """A raw TCP client on one SITL serial port, with our own frame classification of what comes back."""

    def __init__(self, port: int, secret: bytes):
        self.port = port
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        self.sock.settimeout(0.2)
        self.reader = FrameReader(secret)
        self.acks: list[tuple[float, int, int]] = []
        self.not_valid: dict[str, int] = {}                # frames that did not verify, by origin and type
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        while not self._stop.is_set():
            try:
                data = self.sock.recv(8192)
            except socket.timeout:
                continue
            except OSError:
                return
            for frame, status, msg in self.reader.feed(data):
                if status != "valid":
                    key = f"{status} sysid={frame[5]} compid={frame[6]} {msg.get_type() if msg is not None else '?'}"
                    self.not_valid[key] = self.not_valid.get(key, 0) + 1
                if msg is not None and msg.get_type() == "COMMAND_ACK":
                    self.acks.append((time.monotonic(), msg.command, msg.result))

    def send(self, data: bytes):
        self.sock.sendall(data)

    def close(self):
        self._stop.set()
        self.sock.close()


def set_mode_frame(mode: int, *, key: bytes | None, link_id: int = 0, timestamp: int | None = None,
                   sysid: int = 255, compid: int = 77, seq: int = 0) -> bytes:
    mav = mavlink.MAVLink(None, srcSystem=sysid, srcComponent=compid)
    mav.seq = seq
    if key is not None:
        mav.signing.secret_key, mav.signing.sign_outgoing, mav.signing.link_id = key, True, link_id
        mav.signing.timestamp = timestamp if timestamp is not None else ts_now()
    msg = mavlink.MAVLink_command_long_message(1, 1, mavlink.MAV_CMD_DO_SET_MODE, 0, 1, mode, 0, 0, 0, 0, 0)
    return bytes(msg.pack(mav))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--attempts", type=int, default=3)
    args = ap.parse_args()
    cfg = load_config()
    provision(cfg)
    secret = Materials(cfg).mavlink_secret
    wrong = bytes(reversed(secret))
    run_id = time.strftime("MS-%Y%m%d-%H%M%S")
    sitl, bus = Sitl(cfg), EventBus()
    cmd = sitl.start(cfg.run_dir(run_id))
    vehicle = Vehicle(cfg, bus)
    results, seq = [], [0]
    try:
        vehicle.connect()
        time.sleep(3)
        before = {}
        for port in (5762, 5763):                          # what do the telemetry links carry before signing is set up?
            link = Link(port, secret)
            time.sleep(3)
            before[port] = dict(link.reader.counts)
            link.close()
        signing_confirmed = vehicle.setup_signing(secret)
        time.sleep(2)
        links = {5762: Link(5762, secret), 5763: Link(5763, secret)}
        time.sleep(4)
        telemetry = {port: dict(link.reader.counts) for port, link in links.items()}

        def current() -> int:
            return {v: k for k, v in MODES.items()}.get(vehicle.s["mode"], -1)

        def attempt(name, expect, port, build):
            """Send one frame asking for the mode the vehicle is NOT in; accepted = heartbeat shows that mode."""
            link = links.get(port)
            rows = []
            for _ in range(args.attempts if expect == "rejected" else 1):
                start_mode = current()
                if start_mode not in MODES:                # bring the vehicle to a known mode over the control link
                    vehicle.set_mode("STABILIZE")
                    start_mode = current()
                target = 2 if start_mode == 0 else 0
                seq[0] += 1
                data = build(target, seq[0])
                t0 = time.monotonic()
                if link:
                    link.send(data)
                else:
                    with vehicle._tx:
                        vehicle.conn.write(data)
                changed = None
                while time.monotonic() - t0 < 3.0:
                    if current() == target:
                        changed = round((time.monotonic() - t0) * 1000)
                        break
                    time.sleep(0.05)
                acks = [r for t, c, r in (link.acks if link else []) if t >= t0 and c == mavlink.MAV_CMD_DO_SET_MODE]
                rows.append({"requested_mode": MODES[target], "mode_before": MODES[start_mode],
                             "mode_after": vehicle.s["mode"], "mode_changed_after_ms": changed,
                             "command_ack_results": acks, "frame_bytes": len(data), "frame": data})
            observed = "accepted" if all(r["mode_changed_after_ms"] is not None for r in rows) else \
                "rejected" if all(r["mode_changed_after_ms"] is None and not r["command_ack_results"] for r in rows) else "mixed"
            results.append({"case": name, "port": port, "expected": expect, "observed": observed,
                            "verdict": "PASS" if observed == expect else "FAIL",
                            "attempts": [{k: v for k, v in r.items() if k != "frame"} for r in rows]})
            print(f"{results[-1]['verdict']}  {name}: expected {expect}, observed {observed}",
                  [(r["mode_before"], "->", r["mode_after"], r["command_ack_results"]) for r in rows])
            return rows

        vehicle.set_mode("STABILIZE")
        for port, label in ((5763, "SERIAL2 telemetry link"), (5762, "SERIAL1 evidence link")):
            attempt(f"MS1 unsigned command on {label}", "rejected", port,
                    lambda mode, n: set_mode_frame(mode, key=None, seq=n))
            attempt(f"MS2 command signed with a wrong key on {label}", "rejected", port,
                    lambda mode, n, p=port: set_mode_frame(mode, key=wrong, link_id=p % 250, seq=n))
        good = attempt("MS3 command signed with the provisioned key, fresh timestamp (SERIAL2)", "accepted", 5763,
                       lambda mode, n: set_mode_frame(mode, key=secret, link_id=21, seq=n))
        captured, captured_mode = good[0]["frame"], good[0]["requested_mode"]
        vehicle.set_mode("STABILIZE" if captured_mode == "ALT_HOLD" else "ALT_HOLD")     # move away, then replay
        time.sleep(1)
        attempt("MS4 exact replay of the accepted signed frame (SERIAL2)", "rejected", 5763,
                lambda mode, n: captured)
        attempt("MS5 valid key, timestamp older than the stream's last one (SERIAL2, same link id)", "rejected", 5763,
                lambda mode, n: set_mode_frame(mode, key=secret, link_id=21, timestamp=ts_now(-30), seq=n))
        attempt("MS6 valid key, new link id, timestamp five minutes in the past (SERIAL2)", "rejected", 5763,
                lambda mode, n: set_mode_frame(mode, key=secret, link_id=22, timestamp=ts_now(-300), seq=n))
        attempt("MS7 valid signed command again after the rejections (SERIAL2)", "accepted", 5763,
                lambda mode, n: set_mode_frame(mode, key=secret, link_id=21, seq=n))
        attempt("MS8 valid signed command on the SERIAL1 evidence link", "accepted", 5762,
                lambda mode, n: set_mode_frame(mode, key=secret, link_id=23, seq=n))
        attempt("MS9 unsigned command on SERIAL0, the control link (MAVLink channel 0)", "accepted", 5760,
                lambda mode, n: set_mode_frame(mode, key=None, compid=78, seq=n))
        time.sleep(1)
        after = {port: dict(link.reader.counts) for port, link in links.items()}
        not_valid = {port: dict(link.not_valid) for port, link in links.items()}
    finally:
        try:
            vehicle.close()
        finally:
            sitl.stop()
    out = {"run_id": run_id, "sitl_command": cmd, "signing_setup_confirmed_on_control_link": signing_confirmed,
           "telemetry_frames_before_signing": before, "telemetry_frames_after_signing_first_4s": telemetry,
           "telemetry_frames_at_end": after, "frames_not_valid_by_origin": not_valid, "cases": results,
           "passed": sum(r["verdict"] == "PASS" for r in results), "total": len(results),
           "notes": ["Accepted = the heartbeat on the control link shows the requested mode within 3 s.",
                     "Rejected = no mode change and no COMMAND_ACK on the tested link for every attempt.",
                     "MAVLink 2 signing is a shared-secret message authentication (48-bit truncated SHA-256); "
                     "it is not Ed25519 and does not encrypt telemetry."]}
    print(json.dumps({k: out[k] for k in ("passed", "total", "telemetry_frames_at_end",
                                          "frames_not_valid_by_origin")}, indent=1))
    if args.out:
        Path(args.out).write_text(json.dumps(out, indent=1))
    return 0 if out["passed"] == out["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
