"""Simulation-only flight control over the orchestration link (SITL SERIAL0, tcp 5760).

Refuses anything that is not a local SITL TCP endpoint. Every command waits for its
COMMAND_ACK and then for the vehicle's own telemetry to confirm the new state (armed flag,
mode, altitude); the application shows the confirmed state, never the commanded one.
Movement uses guided velocity setpoints, because ArduCopter rejects guided position targets
outside an enabled fence and the experiments must be able to cross the limits.
"""
from __future__ import annotations

import math
import threading
import time

from pymavlink import mavutil

M = mavutil.mavlink
MODES = {"STABILIZE": 0, "ALT_HOLD": 2, "AUTO": 3, "GUIDED": 4, "LOITER": 5, "RTL": 6, "LAND": 9, "BRAKE": 17}
MODE_NAMES = {v: k for k, v in MODES.items()}
VEL_MASK = 0x0DC7     # use velocity only
ACK = {0: "ACCEPTED", 1: "TEMPORARILY_REJECTED", 2: "DENIED", 3: "UNSUPPORTED", 4: "FAILED", 5: "IN_PROGRESS",
       6: "CANCELLED"}


class CommandError(RuntimeError):
    pass


class Vehicle(threading.Thread):
    def __init__(self, cfg, bus, on_sim_truth=None):
        super().__init__(daemon=True, name="vehicle-control")
        self.cfg, self.bus, self.on_sim_truth = cfg, bus, on_sim_truth
        self.conn = None
        self._tx = threading.Lock()
        self._acks: dict[int, list] = {}
        self._stop_evt = threading.Event()
        self._guide_target = None
        self._last_hb = self._last_guide = 0.0
        self._signed_seen = False
        self.s = {"connected": False, "armed": False, "mode": None, "lat": None, "lon": None, "rel_alt": None,
                  "hdg": None, "vn": 0.0, "ve": 0.0, "vd": 0.0, "gps_fix": 0, "ekf_flags": 0, "prearm_ok": False,
                  "home": None, "signing": "off", "last_ack": None, "target": None, "prearm_text": None}

    # ---- connection ------------------------------------------------------
    def connect(self, timeout_s: float = 40.0):
        endpoint = f"tcp:127.0.0.1:{self.cfg.control_port}"     # local simulator only, by construction
        deadline, last = time.monotonic() + timeout_s, None
        while time.monotonic() < deadline:
            try:
                self.conn = mavutil.mavlink_connection(endpoint, source_system=255, retries=1)
                break
            except Exception as error:   # SITL not listening yet
                last = error
                time.sleep(0.5)
        if self.conn is None:
            raise ConnectionError(f"simulator did not accept the control link: {last}")
        if self.conn.wait_heartbeat(timeout=timeout_s) is None:
            raise ConnectionError("no heartbeat from the simulator")
        self.sys, self.comp = self.conn.target_system, self.conn.target_component
        self.s["connected"] = True
        self.start()
        with self._tx:
            self.conn.mav.request_data_stream_send(self.sys, self.comp, 0, 5, 1)
        for msg_id in (M.MAVLINK_MSG_ID_SIM_STATE, M.MAVLINK_MSG_ID_HOME_POSITION):
            try:
                self.command(M.MAV_CMD_SET_MESSAGE_INTERVAL, msg_id, 200_000, retries=1, check=False)
            except CommandError:
                pass

    def setup_signing(self, secret: bytes) -> bool:
        """Provision the MAVLink 2 secret over the local control link and confirm that telemetry is signed."""
        ts = int((time.time() - 1420070400) * 100_000)
        with self._tx:
            self.conn.mav.setup_signing_send(self.sys, self.comp, list(secret), ts)
        self._signed_seen = False
        ok = self._wait(lambda: self._signed_seen, 4.0)
        self.s["signing"] = "active (signed telemetry observed)" if ok else "requested, not confirmed"
        return ok

    def close(self):
        self._stop_evt.set()
        if self.is_alive():
            self.join(timeout=2)
        try:
            if self.conn:
                self.conn.close()
        except Exception:
            pass
        self.s["connected"] = False

    # ---- receive loop ----------------------------------------------------
    def run(self):
        while not self._stop_evt.is_set():
            try:
                msg = self.conn.recv_match(blocking=True, timeout=0.1)
            except Exception:
                self.s["connected"] = False
                self.bus.emit("vehicle_event", {"event": "control_link_lost"})
                return
            if msg is not None:
                self._on_message(msg)
            now = time.monotonic()
            if now - self._last_hb > 1.0:
                self._last_hb = now
                with self._tx:
                    self.conn.mav.heartbeat_send(M.MAV_TYPE_GCS, M.MAV_AUTOPILOT_INVALID, 0, 0, 0)
            if now - self._last_guide > 0.2:
                self._last_guide = now
                self._guide()

    def _on_message(self, msg):
        t, s = msg.get_type(), self.s
        if getattr(msg, "get_signed", None) and msg.get_signed():
            self._signed_seen = True
        if t == "HEARTBEAT" and msg.type != M.MAV_TYPE_GCS:
            s["armed"] = bool(msg.base_mode & M.MAV_MODE_FLAG_SAFETY_ARMED)
            s["mode"] = MODE_NAMES.get(msg.custom_mode, str(msg.custom_mode))
        elif t == "GLOBAL_POSITION_INT":
            s.update(lat=msg.lat / 1e7, lon=msg.lon / 1e7, rel_alt=msg.relative_alt / 1000, hdg=msg.hdg / 100,
                     vn=msg.vx / 100, ve=msg.vy / 100, vd=msg.vz / 100)
        elif t == "GPS_RAW_INT":
            s["gps_fix"] = msg.fix_type
        elif t == "EKF_STATUS_REPORT":
            s["ekf_flags"] = msg.flags
        elif t == "SYS_STATUS":
            s["prearm_ok"] = bool(msg.onboard_control_sensors_health & M.MAV_SYS_STATUS_PREARM_CHECK)
        elif t == "HOME_POSITION":
            s["home"] = (msg.latitude / 1e7, msg.longitude / 1e7, msg.altitude / 1000)
        elif t == "COMMAND_ACK":
            slot = self._acks.get(msg.command)
            if slot:
                slot[1] = msg.result
                slot[0].set()
        elif t == "STATUSTEXT":
            if msg.text.startswith("PreArm"):
                s["prearm_text"] = msg.text
        elif t == "SIM_STATE" and self.on_sim_truth:
            self.on_sim_truth(msg)

    # ---- helpers ---------------------------------------------------------
    def _wait(self, cond, timeout: float) -> bool:
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if cond():
                return True
            time.sleep(0.05)
        return bool(cond())

    def command(self, cmd, p1=0, p2=0, p3=0, p4=0, p5=0, p6=0, p7=0, timeout=3.0, retries=3, check=True):
        slot = self._acks[cmd] = [threading.Event(), None]
        for attempt in range(retries):
            with self._tx:
                self.conn.mav.command_long_send(self.sys, self.comp, cmd, attempt, p1, p2, p3, p4, p5, p6, p7)
            if slot[0].wait(timeout):
                result = ACK.get(slot[1], str(slot[1]))
                self.s["last_ack"] = {"command": cmd, "result": result}
                if result == "ACCEPTED" or not check:
                    return result
                if result == "IN_PROGRESS":
                    slot[0].clear()
                    continue
                raise CommandError(f"command {cmd} {result}" + (f" ({self.s['prearm_text']})" if cmd == 400 else ""))
        if check:
            raise CommandError(f"command {cmd}: no acknowledgement after {retries} attempts")
        return None

    def ready(self) -> bool:
        s = self.s
        return bool(s["connected"] and s["gps_fix"] >= 3 and (s["ekf_flags"] & 0x10) and (s["ekf_flags"] & 0x20)
                    and s["prearm_ok"])

    def wait_ready(self, timeout=90.0) -> bool:
        return self._wait(self.ready, timeout)

    def set_mode(self, name: str):
        self.command(M.MAV_CMD_DO_SET_MODE, 1, MODES[name])
        if not self._wait(lambda: self.s["mode"] == name, 4.0):
            raise CommandError(f"mode {name} was acknowledged but the vehicle reports {self.s['mode']}")

    # ---- flight operations (each confirmed from vehicle telemetry) --------
    def arm(self):
        self.set_mode("GUIDED")
        self.command(M.MAV_CMD_COMPONENT_ARM_DISARM, 1)
        if not self._wait(lambda: self.s["armed"], 5.0):
            raise CommandError("arm acknowledged but the vehicle did not report armed")

    def disarm(self):
        if (self.s["rel_alt"] or 0) > 1.0:
            raise CommandError("disarm refused: vehicle is not on the ground")
        self.command(M.MAV_CMD_COMPONENT_ARM_DISARM, 0)

    def takeoff(self, alt_m: float):
        if not self.s["armed"]:
            self.arm()
        self._guide_target = None
        self.command(M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, float(alt_m))
        if not self._wait(lambda: (self.s["rel_alt"] or 0) >= 0.95 * alt_m, alt_m / 1.5 + 25):
            raise CommandError(f"takeoff did not reach {alt_m} m (at {self.s['rel_alt']} m)")

    def land(self):
        self._guide_target = None
        self.set_mode("LAND")

    def rtl(self):
        self._guide_target = None
        self.set_mode("RTL")

    def hold(self):
        self._ensure_guided()
        self._guide_target = {"type": "vel", "frame": "ned", "v": (0.0, 0.0, 0.0), "until": time.monotonic() + 3600}

    def nudge(self, forward=0.0, right=0.0, down=0.0, duration=3.0):
        """Body-frame velocity for a short time (manual flight buttons)."""
        self._ensure_guided()
        self._guide_target = {"type": "vel", "frame": "body", "v": (float(forward), float(right), float(down)),
                        "until": time.monotonic() + float(duration)}

    def goto(self, north_m=None, east_m=None, alt_m=None, speed=8.0, vspeed=2.5):
        """Fly to a position given in metres north/east of Home and an altitude above Home."""
        self._ensure_guided()
        n, e = self.local()
        self._guide_target = {"type": "goto", "n": n if north_m is None else float(north_m),
                        "e": e if east_m is None else float(east_m),
                        "alt": self.s["rel_alt"] if alt_m is None else float(alt_m), "speed": speed, "vspeed": vspeed,
                        "arrived": False}

    def wait_arrived(self, timeout: float):
        target = self._guide_target
        if not self._wait(lambda: target.get("arrived") or self._guide_target is not target, timeout):
            raise CommandError("target not reached in time")

    def _ensure_guided(self):
        if not self.s["armed"]:
            raise CommandError("vehicle is not armed")
        if self.s["mode"] != "GUIDED":
            self.set_mode("GUIDED")

    def local(self) -> tuple[float, float]:
        """Metres north/east of Home from the vehicle's reported position."""
        s = self.s
        if s["home"] is None or s["lat"] is None:
            return 0.0, 0.0
        north = (s["lat"] - s["home"][0]) * 111_194.93
        east = (s["lon"] - s["home"][1]) * 111_194.93 * math.cos(math.radians(s["home"][0]))
        return north, east

    def _guide(self):
        target, s = self._guide_target, self.s
        self.s["target"] = None if target is None else {k: v for k, v in target.items() if k != "until"}
        if target is None or not s["armed"] or s["mode"] != "GUIDED":
            return
        if target["type"] == "vel":
            if time.monotonic() > target["until"]:
                self._guide_target = {"type": "vel", "frame": "ned", "v": (0.0, 0.0, 0.0), "until": time.monotonic() + 3600}
                return
            f, r, d = target["v"]
            if target["frame"] == "body":
                yaw = math.radians(s["hdg"] or 0.0)
                vn, ve, vd = f * math.cos(yaw) - r * math.sin(yaw), f * math.sin(yaw) + r * math.cos(yaw), d
            else:
                vn, ve, vd = f, r, d
        else:
            n, e = self.local()
            dn, de, dz = target["n"] - n, target["e"] - e, target["alt"] - (s["rel_alt"] or 0.0)
            dist = math.hypot(dn, de)
            speed = min(target["speed"], 0.6 * dist) if dist > 0.5 else 0.0
            vn, ve = (speed * dn / dist, speed * de / dist) if dist > 0.5 else (0.0, 0.0)
            vd = -max(-target["vspeed"], min(target["vspeed"], 0.8 * dz))
            target["arrived"] = dist < 2.0 and abs(dz) < 1.0
        with self._tx:
            self.conn.mav.set_position_target_local_ned_send(0, self.sys, self.comp, M.MAV_FRAME_LOCAL_NED, VEL_MASK,
                                                             0, 0, 0, vn, ve, vd, 0, 0, 0, 0, 0)
