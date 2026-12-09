"""Mission orchestration service (simulation only) - one object behind the API and the tests.

Explicit state machine:
  IDLE -> INITIALIZING -> CONNECTING -> READY -> ARMED -> TAKING_OFF -> IN_FLIGHT -> LANDING
       -> FINALIZING_EVIDENCE -> VERIFYING -> COMPLETED            (FAILED from any state)
States that describe the vehicle follow its own telemetry on the evidence link (armed flag,
mode, altitude), not the commands that were sent.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import threading
import time
import traceback
import uuid
from pathlib import Path

from .. import __version__
from ..core.build import build_identity
from ..collection.recorder import Recorder, GAP_MS
from ..config import Materials, now_ms, provision
from ..core import policy as P
from ..core.canonical import file_sha256
from ..core.events import EventBus
from ..evaluation import expected as EXP
from ..evaluation import reference as REF        # evaluation layer only: written, never read back here
from ..integrity.checkpoint import Checkpointer, ServerClient
from ..lab import inject as LAB
from ..lab.tap import LinkTap
from ..live.monitor import ClockMonitor, RuleMonitor
from ..sim.missions import SCENARIOS, run_mission
from ..sim.gazebo import Gazebo
from ..sim.sitl import Sitl, start_time_for
from ..sim.vehicle import CommandError, Vehicle
from ..video.recorder import VideoRecorder
from ..sim.clock_recorder import ClockRecorder
from . import pipeline


class Orchestrator:
    def __init__(self, cfg):
        self.cfg = cfg
        provision(cfg)
        self.m = Materials(cfg)
        self.bus = EventBus()
        self.sitl = Sitl(cfg)
        self.gazebo = Gazebo(cfg)
        self.video = None
        self.clock_recorder = None
        self.client = ServerClient(cfg.server_url)
        self.state, self.detail = "IDLE", ""
        self.flight: dict | None = None
        self.vehicle = self.recorder = self.cp = self.monitor = self.clock_monitor = None
        self.security_alerts: list[dict] = []
        self.lab_records: list[dict] = []
        self.report = None
        self.last_completed: dict | None = None    # what the ended session was; never shown as current (D6)
        self._armed_once = False
        self._last_ui = 0.0
        self._last_position_rx = None
        self._busy = threading.Lock()
        self.bus.subscribe(self._on_event)

    # ---- state -----------------------------------------------------------
    def set_state(self, state: str, detail: str = ""):
        self.state, self.detail = state, detail
        self.bus.emit("state", {"state": state, "detail": detail, "flight_id": self.flight and self.flight["flight_id"]})

    def _fail(self, error):
        self.bus.emit("log", {"level": "error", "text": str(error)})
        self.set_state("FAILED", str(error))

    def _on_event(self, event):
        kind, data = event["kind"], event["data"]
        if kind == "security_alert":
            data.setdefault("alert_id", f"S{len(self.security_alerts) + 1:03d}")
            data.setdefault("status", "active")
            data.setdefault("flight_id", self.flight and self.flight["flight_id"])
            self.security_alerts.append(dict(data, t_utc_ms=event["t_utc_ms"]))
            for rec in self.lab_records:      # automated test outcome, kept apart from the alert itself
                if self._lab_match(rec, self.security_alerts[-1]):
                    break
        elif kind == "vehicle_event":
            if data.get("event") == "armed":
                self._armed_once = True
                if self.state == "READY":
                    self.set_state("ARMED")
            elif data.get("event") == "disarmed" and self._armed_once and self.state not in (
                    "FINALIZING_EVIDENCE", "VERIFYING", "COMPLETED", "FAILED"):
                threading.Thread(target=self._finalize, daemon=True, name="finalize").start()

    def _on_sample(self, live: dict, rec: dict):
        self._last_position_rx = (rec["rx_utc_ms"], rec["rx_mono_ms"])
        if self.monitor:
            self.monitor.update(live, rec)
        if self.clock_monitor:
            self.clock_monitor.update(live, rec)
        alt, mode = live.get("rel_alt_mm") or 0, live.get("mode")
        if self.state == "ARMED" and alt > 1000:
            self.set_state("TAKING_OFF")
        elif self.state == "TAKING_OFF" and alt > 5000 and abs(live.get("vz_cmps") or 0) < 50:
            self.set_state("IN_FLIGHT")
        elif self.state in ("IN_FLIGHT", "TAKING_OFF") and mode in ("LAND", "RTL"):
            self.set_state("LANDING", f"mode {mode}")
        elif self.state == "LANDING" and mode == "GUIDED":
            self.set_state("IN_FLIGHT")
        now = time.monotonic()
        if now - self._last_ui >= 0.2:
            self._last_ui = now
            self.bus.emit("telemetry", self.live_view(), persist=False)

    # ---- simulation lifecycle -------------------------------------------
    def start_simulation(self, clock_mode: str = "simulation", sim_local_time: str = "19:00", lab_mode: bool = False,
                         scenario: str | None = None, wait: bool = False, fence_crossing: bool = False,
                         lab_vehicle_clock: str | None = None, backend: str | None = None):
        """lab_vehicle_clock (Security Lab only): start the simulated vehicle clock at this local time while the
        signed run authorisation declares `sim_local_time` - a vehicle-clock tampering experiment."""
        if self.state not in ("IDLE", "COMPLETED", "FAILED"):
            raise RuntimeError(f"simulation already active ({self.state})")
        if lab_vehicle_clock and not (lab_mode and clock_mode == "simulation"):
            raise RuntimeError("the vehicle clock can only be changed in a Security Lab session with a simulation clock")
        backend = backend or self.cfg.sim_backend
        if backend not in ("sitl", "gazebo"):
            raise RuntimeError(f"unknown simulation backend {backend}")
        thread = threading.Thread(target=self._start, args=(clock_mode, sim_local_time, lab_mode, scenario, fence_crossing,
                                                            lab_vehicle_clock, backend), daemon=True, name="start-sim")
        thread.start()
        if wait:
            thread.join()

    def _start(self, clock_mode, sim_local_time, lab_mode, scenario, fence_crossing=False, lab_vehicle_clock=None,
               backend=None):
        try:
            self._teardown()
            self._last_position_rx = None
            self.security_alerts, self.lab_records, self.report, self._armed_once = [], [], None, False
            fid = time.strftime("F-%Y%m%d-%H%M%S")
            sid = uuid.uuid4().hex
            fdir = self.cfg.flight_dir(fid)
            (fdir / "metadata").mkdir(parents=True)
            self.bus.attach_timeline(fdir / "reports" / "event_timeline.jsonl")
            self.set_state("INITIALIZING", "preparing evidence store and keys")
            for name in ("mission_rules.signed.json", "collector_enrolment.json"):
                shutil.copy(self.cfg.home_path / "trust" / name, fdir / "metadata" / name)
            try:
                status, health = self.client.call("GET", "/health")
            except ConnectionError as error:
                raise RuntimeError(f"checkpoint server is not reachable at {self.cfg.server_url}: {error}")
            crossing = Path(self.cfg.overlay_param_file).with_name("droneguard_v5_fence_crossing.parm")
            backend = backend or self.cfg.sim_backend
            secret = self._signing_secret()             # P4: checked before anything is started
            build = build_identity()                    # provenance: commit and tree of the recording build
            home = P.authorised_home(self.cfg.home_location)   # P5: the launch point SITL is started at
            extra, gz_cmd = ((crossing,) if fence_crossing else ()), None
            if backend == "gazebo":
                problems = self.gazebo.preflight()
                if problems:
                    raise RuntimeError("Gazebo backend is not ready: " + "; ".join(problems))
                self.set_state("INITIALIZING", "starting Gazebo")
                gz_cmd = self.gazebo.start(self.cfg.run_dir(fid))
                extra = (Path(self.cfg.gazebo_param_file),) + extra
            start_unix, offset = start_time_for(sim_local_time) if clock_mode == "simulation" else (None, 0)
            auth = P.run_authorisation(self.m.custodian, flight_id=fid, policy=self.m.policy,
                                       collector_key_id=self.m.collector.key_id, clock_mode=clock_mode,
                                       declared_offset_s=offset, now_ms=now_ms(),
                                       simulation_start_utc_ms=start_unix * 1000
                                       if start_unix is not None else None,
                                       clock_reference="gazebo"
                                       if backend == "gazebo" and clock_mode == "simulation"
                                       else None,
                                       mavlink_signing_required=bool(self.cfg.mavlink_signing),
                                       software=build, home=home)
            vehicle_start = start_time_for(lab_vehicle_clock)[0] if lab_vehicle_clock else start_unix
            cmd = self.sitl.start(self.cfg.run_dir(fid), vehicle_start, extra, model="JSON" if backend == "gazebo" else "+")
            sitl_started = now_ms()
            self.flight = {"flight_id": fid, "session_id": sid, "lab_mode": bool(lab_mode), "scenario": scenario,
                           "backend": backend,
                           "mode_of_operation": "live simulation (Gazebo Harmonic physics and camera + ArduCopter SITL)"
                           if backend == "gazebo" else "live simulation (ArduCopter SITL, no Gazebo)",
                           "gazebo_command": gz_cmd,
                           "clock": {"mode": clock_mode, "declared_offset_s": offset, "sim_local_start": sim_local_time
                                     if clock_mode == "simulation" else None,
                                     "label": "SIMULATION CLOCK" if clock_mode == "simulation" else "REAL TIME"},
                           "sim_start_utc_ms": (start_unix * 1000) if start_unix else sitl_started,
                           "started_utc_ms": now_ms(), "sitl_command": cmd,
                           "parameter_deviation": "AVOID_ENABLE=2 overlay active (stop-at-fence avoidance off) (CR5: deviation from the approved "
                           "baseline, approval pending)" if fence_crossing else "none (approved baseline + stream-rate overlay)",
                           "interval_s": self.cfg.checkpoint_interval_s,
                           "interval_label": "approved default" if self.cfg.checkpoint_interval_s == 60
                           else "DEVELOPMENT interval (not the approved 60 s)",
                           "server": dict(health, url=self.cfg.server_url),
                           "software": self._versions(),
                           "video": "Gazebo camera, recorded as hashed Motion-JPEG segments" if backend == "gazebo"
                           else "unavailable (no camera source in SITL-only mode)"}
            (fdir / "metadata" / "flight.json").write_text(json.dumps(self.flight, indent=1))
            self.set_state("CONNECTING", "waiting for the simulator")
            live_truth = REF_LiveWriter(self.cfg.reference_dir(fid))
            self.vehicle = Vehicle(self.cfg, self.bus, on_sim_truth=live_truth.write)
            self.vehicle.connect()
            if secret:
                self.vehicle.setup_signing(secret)
            self.cp = Checkpointer(flight_id=fid, session_id=sid, flight_dir=fdir, materials=self.m, client=self.client,
                                   bus=self.bus, interval_s=self.cfg.checkpoint_interval_s, run_auth=auth)
            self.cp.open_session()
            self.monitor = RuleMonitor(self.m.policy, fid, self.flight["clock"], self.bus.emit)
            self.clock_monitor = ClockMonitor(
                offset * 1000,
                self.m.policy["thresholds"]["c5_clock_offset_tolerance_ms"],
                self.bus.emit,
                clock=auth["payload"]["clock"],
                reference_provider=lambda: (
                    self.clock_recorder.latest
                    if self.clock_recorder is not None
                    else None
                )
            )
            self.recorder = Recorder(cfg=self.cfg, flight_id=fid, session_id=sid, flight_dir=fdir, secret=secret,
                                     bus=self.bus, checkpointer=self.cp, on_sample=self._on_sample)
            self.recorder.authorised_home = (home["lat_e7"], home["lon_e7"])    # live geofence distance (P5)
            if lab_mode:
                self.recorder.tap = LinkTap(secret)          # pre-collector stage, Security Lab sessions only
            if backend == "gazebo":
                self.video = VideoRecorder(cfg=self.cfg, flight_dir=fdir, journal=self.recorder.journal,
                                           monitor=self.recorder.monitor, bus=self.bus, env=self.gazebo.env())
                self.recorder.companions.append(self.video)
                self.video.start()
                self.clock_recorder = ClockRecorder(
                    cfg=self.cfg,
                    flight_id=fid,
                    session_id=sid,
                    flight_dir=fdir,
                    journal=self.recorder.journal,
                    monitor=self.recorder.monitor,
                    bus=self.bus,
                    env=self.gazebo.env()
                )
                self.recorder.companions.append(self.clock_recorder)
                self.clock_recorder.start()
            if lab_vehicle_clock:
                self._lab_record({"injection_id": f"INJ-{now_ms()}", "action": "vehicle_clock_tamper",
                                  "injected_utc_ms": now_ms(), "target": "simulated vehicle clock (--start-time)",
                                  "vehicle_clock_local": lab_vehicle_clock, "authorised_clock_local": sim_local_time,
                                  "expected_alert": "TIMESTAMP_INCONSISTENCY", "expected_change": None,
                                  "expected_phase": None, "flight_id": fid, "outcome": None})
            self.recorder.start()
            timeout = self.cfg.gazebo_ready_timeout_s if backend == "gazebo" else self.cfg.ready_timeout_s
            if not self.vehicle.wait_ready(timeout):
                extra_info = f"; Gazebo: {self.gazebo.log_tail(3)}" if backend == "gazebo" else ""
                raise RuntimeError(f"vehicle did not become ready: {self.vehicle.s['prearm_text']}{extra_info}")
            if self.video is not None:
                self.flight["video_topic"], self.flight["video_status_at_ready"] = self.video.topic, self.video.status
            counts = self.recorder.reader.counts
            self.flight["mavlink_signing"] = (
                "ENABLED - incoming frames verified" if secret and counts["valid"] > 0 and counts["unsigned"] == 0
                else "NOT AUTHENTICATED - unsigned frames on the evidence link" if counts["unsigned"] else "DISABLED")
            (fdir / "metadata" / "flight.json").write_text(json.dumps(self.flight, indent=1))
            self.set_state("READY", "simulator connected, evidence recording active")
        except Exception as error:
            traceback.print_exc()
            self._fail(error)
            self._teardown()

    def _versions(self) -> dict:
        import cryptography
        import pymavlink
        commit = None
        try:
            commit = subprocess.run(["git", "-C", str(Path(self.cfg.ardupilot_dir).expanduser()), "rev-parse", "HEAD"],
                                    capture_output=True, text=True, timeout=5).stdout.strip() or None
        except Exception:
            pass
        param_sha = file_sha256(self.cfg.param_file)[0] if Path(self.cfg.param_file).is_file() else None
        return {"droneguard": __version__, "python": platform.python_version(),
                "pymavlink": getattr(pymavlink, "__version__", "2.4.50"), "cryptography": cryptography.__version__,
                "droneguard_build": build_identity(),
                "ardupilot_commit": commit, "baseline_param_sha256": param_sha,
                "overlay_param_sha256": file_sha256(self.cfg.overlay_param_file)[0]}

    def _teardown(self):
        for obj, method in ((self.vehicle, "close"), (self.video, "stop"), (self.clock_recorder, "stop"), (self.sitl, "stop"), (self.gazebo, "stop")):
            try:
                if obj:
                    getattr(obj, method)()
            except Exception:
                pass
        self.vehicle = self.video = None
        self.clock_recorder = None

    def stop_simulation(self):
        """Stop everything. If a recording is open it is finalized first so that no evidence is lost."""
        if self.recorder and self.state not in ("COMPLETED", "FAILED", "IDLE", "FINALIZING_EVIDENCE", "VERIFYING"):
            self._finalize(end_reason="simulation stopped by operator")
        if self._busy.acquire(timeout=self.FINALIZE_WAIT_S):   # a finalization started by landing finishes first
            self._busy.release()
        self._teardown()
        self.recorder = self.cp = self.monitor = self.clock_monitor = None
        self._clear_active_session()
        self.set_state("IDLE")

    FINALIZE_WAIT_S = 180.0

    def _clear_active_session(self):
        """D6: after Stop / reset nothing of the ended session may be presented as current.

        Only in-memory state is cleared. Evidence, metadata and reports on disk are not touched; the
        ended flight stays available through Flight History, and `last_completed` names it so that the
        interface can label its stored report as the last completed flight.
        """
        if self.flight:
            self.last_completed = {"flight_id": self.flight["flight_id"], "report_available": self.report is not None,
                                   "mission": self.report["decisions"]["B3"]["mission"] if self.report else None,
                                   "cleared_utc_ms": now_ms()}
        self.flight, self.report = None, None
        self.security_alerts, self.lab_records, self._armed_once = [], [], False

    def _signing_secret(self):
        """P4: the run authorisation says "required" exactly when cfg.mavlink_signing is set, so a secret must
        exist then. Starting without one would record a flight whose telemetry can never be eligible."""
        if not self.cfg.mavlink_signing:
            return None
        if not self.m.mavlink_secret:
            raise RuntimeError("MAVLink signing is required for this run but no signing secret is provisioned")
        return self.m.mavlink_secret

    def _write_flight_meta(self):
        """Persist the descriptive (unsigned) flight metadata of the ACTIVE flight."""
        path = self.cfg.flight_dir(self.flight["flight_id"]) / "metadata" / "flight.json"
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.flight, indent=1))
        tmp.replace(path)

    # ---- flight commands -------------------------------------------------
    def command(self, name: str, **kw):
        """Run one flight command; the result reports what the vehicle confirmed."""
        v = self.vehicle
        if v is None or not v.s["connected"]:
            raise RuntimeError("simulator is not connected")
        try:
            if name == "arm":
                v.arm()
            elif name == "takeoff":
                if self.state in ("READY", "ARMED"):
                    v.takeoff(float(kw.get("alt", 30)))
                else:
                    raise CommandError(f"takeoff not allowed in state {self.state}")
            elif name in ("land", "emergency_land"):
                v.land()
            elif name == "rtl":
                v.rtl()
            elif name == "hold":
                v.hold()
            elif name == "disarm":
                v.disarm()
            elif name == "nudge":
                v.nudge(kw.get("forward", 0), kw.get("right", 0), kw.get("down", 0), kw.get("duration", 3))
            elif name == "goto":
                v.goto(kw.get("north"), kw.get("east"), kw.get("alt"))
            else:
                raise CommandError(f"unknown command {name}")
            result = {"command": name, "ok": True, "confirmed": {"armed": v.s["armed"], "mode": v.s["mode"],
                                                                 "rel_alt": v.s["rel_alt"]}, "args": kw}
        except (CommandError, RuntimeError) as error:
            result = {"command": name, "ok": False, "error": str(error), "args": kw}
        self.bus.emit("command_result", result)
        return result

    def run_scenario(self, scenario: str):
        if scenario not in SCENARIOS:
            raise ValueError(f"unknown scenario {scenario}")

        def work():
            if self.state in ("IDLE", "COMPLETED", "FAILED"):
                self._start("simulation", SCENARIOS[scenario]["sim_local_time"], False, scenario,
                            SCENARIOS[scenario].get("fence_crossing", False))
            if self.state != "READY":
                return
            # D8: persist the scenario before the mission runs. flight.json was written at READY, possibly
            # by a manual "Start simulation" without a scenario; history and evaluation read that file.
            earlier = self.flight.get("scenario")
            if earlier and earlier != scenario:
                self.flight.setdefault("previous_scenarios", []).append(earlier)
            self.flight["scenario"] = scenario
            self.flight["scenario_set_utc_ms"] = now_ms()
            self._write_flight_meta()
            try:
                run_mission(self.vehicle, scenario, lambda text: self.bus.emit("log", {"level": "info", "text": text}))
            except Exception as error:
                self.bus.emit("log", {"level": "error", "text": f"mission aborted: {error}; landing"})
                try:
                    self.vehicle.land()
                except Exception:
                    pass
        threading.Thread(target=work, daemon=True, name="mission").start()

    # ---- security lab ----------------------------------------------------
    def _lab_match(self, rec: dict, alert: dict) -> bool:
        """Automated test outcome: did a detector raise the finding this injection should cause?"""
        if rec.get("outcome") is not None or rec.get("expected_alert") != alert.get("alert") \
                or alert.get("status") == "resolved" or alert.get("lab_matched") \
                or alert["t_utc_ms"] < rec["injected_utc_ms"] \
                or rec.get("expected_change") not in (None, alert.get("change")) \
                or rec.get("expected_phase") not in (None, alert.get("phase")):
            return False
        alert["lab_matched"] = rec["injection_id"]
        rec.update(outcome="PASSED - expected finding detected", detected_alert_id=alert["alert_id"],
                   detection_latency_ms=alert["t_utc_ms"] - rec["injected_utc_ms"], detected_by=alert.get("mechanism"),
                   detected_phase=alert.get("phase"), detected_change=alert.get("change"))
        self.bus.emit("lab_result", dict(rec))
        return True

    def _lab_record(self, record: dict):
        """Keep an injection record with the evaluation data, outside every evidence folder."""
        self.lab_records.append(record)
        out = self.cfg.home_path / "lab" / "records"
        out.mkdir(parents=True, exist_ok=True)
        with open(out / f"{record['flight_id']}__live.jsonl", "a") as handle:
            handle.write(json.dumps(record) + "\n")
        self.bus.emit("lab_injected", {k: record[k] for k in ("injection_id", "action", "injected_utc_ms")})

    def lab(self, action: str, **kw) -> dict:
        """Inject one controlled change. Only the change is made here; any alert must come from a detector."""
        if not (self.flight and self.flight["lab_mode"]):
            raise RuntimeError("live injections are only allowed in a session started in Security Lab mode")
        if self.recorder is None or self.state in ("IDLE", "COMPLETED", "FAILED"):
            raise RuntimeError("no active recording")
        record = LAB.live_inject(self.recorder, self.client, action, **kw)
        record["flight_id"], record["outcome"] = self.flight["flight_id"], None
        self._lab_record(record)
        for alert in list(self.security_alerts):       # a detector may have fired before the record was stored
            if self._lab_match(record, alert):
                break
        return record

    # ---- finalization and verification ------------------------------------
    def _finalize(self, end_reason: str = "landed and disarmed"):
        if not self._busy.acquire(blocking=False):
            return
        try:
            fid, fdir = self.flight["flight_id"], self.cfg.flight_dir(self.flight["flight_id"])
            t_landed = now_ms()
            self.set_state("FINALIZING_EVIDENCE", "waiting for the onboard log, closing the last segment")
            entries, original_bin = [], None
            log = self.sitl.wait_log_stable() if self.sitl.alive() else None
            if log and log.is_file():
                dest = fdir / "raw" / "onboard" / log.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(log, dest)
                sha, size = file_sha256(dest)
                original_bin = dest
                entries.append({"source_id": "onboard_bin", "segment_id": f"onboard/{log.name}", "size": size,
                                "sha256": sha, "first_committed": "post_flight", "committed_utc_ms": now_ms(),
                                "status": "ok", "start_utc_ms": None, "end_utc_ms": None})
                self.bus.emit("log", {"level": "info", "text": f"onboard log preserved and hashed ({size} bytes); "
                                      "this is its first commitment (post-flight)"})
            else:
                self.bus.emit("security_alert", {"alert": "EVIDENCE_SEGMENT_MISSING", "source": "onboard_bin",
                                                 "detected_utc_ms": now_ms(), "detail": "no onboard log was produced",
                                                 "mechanism": "evidence finalization"})
            if self.clock_recorder is not None:
                self.clock_recorder.stop()
            if self.video is not None:
                self.video.stop()

            self.monitor.close(now_ms())
            session_doc = self.recorder.stop_and_finalize(end_reason, extra_entries=entries)
            end = self.cp.close(end_reason)
            # evaluation layer: reference truth from the ORIGINAL log, stored outside the evidence tree
            if original_bin:
                try:
                    ref = REF.extract_reference(original_bin, self.m.policy, self.flight["sim_start_utc_ms"],
                                                self.flight["clock"]["mode"])
                    ref["scenario"] = self.flight.get("scenario")
                    ref["objective"] = EXP.check_objective(self.flight.get("scenario"), ref, self.flight["clock"]["mode"])
                    REF.save_reference(ref, self.cfg.reference_dir(fid))
                    if ref["objective"]["status"] == "NOT_ACHIEVED":
                        self.bus.emit("log", {"level": "error", "text": "scenario objective NOT achieved "
                                              "(evaluation layer): this run is not a valid test of the intended violation"})
                except Exception as error:
                    self.bus.emit("log", {"level": "error", "text": f"reference truth not captured: {error}"})
            for rec in self.lab_records:
                if rec.get("outcome") is None:
                    rec["outcome"] = ("FAILED - expected finding was not raised" if rec.get("expected_alert")
                                      else "no live alert expected for this injection")
            alerts = {"rule_alerts": self.monitor.alerts, "security_alerts": self.security_alerts,
                      "lab_injections": len(self.lab_records)}
            if self.lab_records:
                out = self.cfg.home_path / "lab" / "records"
                (out / f"{fid}__outcomes.json").write_text(json.dumps(self.lab_records, indent=1))
            (fdir / "reports").mkdir(exist_ok=True)
            (fdir / "reports" / "live_alerts.json").write_text(json.dumps(alerts, indent=1))
            for path in (fdir / "raw").rglob("*"):
                if path.is_file():
                    os.chmod(path, 0o444)              # originals become read-only
            self._teardown()
            self.set_state("VERIFYING", "re-hashing evidence against the anchored checkpoints")
            try:
                status, export = self.client.call("GET", f"/sessions/{self.flight['session_id']}/receipts")
                export = export if status == 200 else None
            except ConnectionError:
                export = None
            self.report = pipeline.analyse(fdir, self.m.verifier_trust, export)
            self.report["landing_to_decision_ms"] = now_ms() - t_landed
            self.report["flight"] = self.flight
            self.report["live_alerts"] = alerts
            self.report["checkpoint_metrics"] = self.cp.metrics
            self.report["session_end"] = "anchored" if end else "not anchored"
            (fdir / "reports" / "flight_report.json").write_text(json.dumps(self.report, indent=1))
            self.set_state("COMPLETED", "final decisions available")
            self.bus.emit("flight_completed", {"flight_id": fid, "mission": self.report["decisions"]["B3"]["mission"]})
        except Exception as error:
            traceback.print_exc()
            self._fail(f"finalization failed: {error}")
        finally:
            self._busy.release()

    # ---- views for the interface ------------------------------------------
    def live_view(self) -> dict:
        r, v = self.recorder, self.vehicle
        view = {"state": self.state, "detail": self.detail, "flight": self.flight,
                "now_utc_ms": now_ms(), "server_ok": self.cp.server_ok if self.cp else None}
        sample = self._last_position_rx
        active = r is not None and r.is_alive() and self.state not in (
            "IDLE", "COMPLETED", "FAILED", "VERIFYING", "FINALIZING_EVIDENCE")
        age = int(time.monotonic() * 1000) - sample[1] if sample else None

        if sample is None:
            freshness = "NOT AVAILABLE"
        elif not active:
            freshness = "LAST KNOWN"
        elif age > GAP_MS:
            freshness = "STALE"
        else:
            freshness = "LIVE"

        view["position_freshness"] = {
            "status": freshness,
            "last_received_utc_ms": sample[0] if sample else None,
            "age_ms": age,
            "threshold_ms": GAP_MS
        }
        view["video"] = self.video.view() if self.video else None
        if r:
            seg = r.segments[-1] if r.segments else None
            view.update(live=r.live, countdown_s=r.seconds_to_checkpoint(), records=r.record_index,
                        counters=r.reader.counts,
                        open_segment=seg and {"seq": seg.seq, "segment_id": seg.segment_id, "records": seg.records,
                                              "committed_blocks": len(seg.blocks), "committed_bytes": seg.committed_end,
                                              "last_block_sha256": seg.blocks[-1]["sha256"] if seg.blocks else None,
                                              "chain": seg.blocks[-1]["chain"] if seg.blocks else None,
                                              "start_utc_ms": seg.start_utc_ms, "status": seg.status},
                        monitor={"cycles": r.monitor.cycles, "last_cycle_ms": round(r.monitor.last_cycle_ms, 2)})
        if v:
            n, e = v.local()
            view["vehicle"] = dict(v.s, north=round(n, 1), east=round(e, 1), ready=v.ready())
        return view

    def status(self) -> dict:
        view = self.live_view()
        view.update(checkpoints=list(self.cp.records.values()) if self.cp else [],
                    rule_alerts=self.monitor.alerts if self.monitor else [],
                    security_alerts=self.security_alerts, lab=self.lab_records,
                    scenarios={k: {"title": v["title"], "sim_local_time": v["sim_local_time"]} for k, v in SCENARIOS.items()},
                    policy=self.m.policy, report_ready=self.report is not None,
                    last_completed=self.last_completed,
                    key_ids={"collector": self.m.collector.key_id, "custodian": self.m.custodian.key_id},
                    backend={"default": self.cfg.sim_backend, "active": self.flight and self.flight.get("backend")})
        return view


class REF_LiveWriter:
    """Writes live SIM_STATE truth to the evaluation folder (never to the evidence store)."""

    def __init__(self, directory: Path):
        directory.mkdir(parents=True, exist_ok=True)
        self._file = open(directory / "sim_state_live.jsonl", "a")

    def write(self, msg):
        try:
            self._file.write(json.dumps({"rx_utc_ms": now_ms(), "lat": msg.lat_int or int(msg.lat * 1e7),
                                         "lon": msg.lon_int or int(msg.lon * 1e7), "alt_mm": int(msg.alt * 1000)}) + "\n")
            self._file.flush()
        except Exception:
            pass
