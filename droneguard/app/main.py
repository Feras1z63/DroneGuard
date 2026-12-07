"""DroneGuard application: HTTP API, live WebSocket feed and the web interface (C8).

Every value shown by the interface comes from the orchestrator's actual state or from files
produced by the pipeline; nothing is hard-coded. Simulation reference truth is returned only
under the "evaluation" key and is never passed to C7.
"""
from __future__ import annotations

import asyncio
import csv
import io
import json
import os
import signal
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from ..evaluation import expected as EXP
from ..evaluation import metrics as MET
from ..evaluation import reference as REF
from ..lab import inject as LAB
from . import pipeline
from .orchestrator import Orchestrator

UI = Path(__file__).resolve().parent.parent / "ui"

def create_api(cfg) -> FastAPI:
    orch = Orchestrator(cfg)
    sockets: set[WebSocket] = set()
    queue: asyncio.Queue = asyncio.Queue()

    @asynccontextmanager
    async def lifespan(app):
        loop = asyncio.get_running_loop()
        orch.bus.subscribe(lambda event: loop.call_soon_threadsafe(queue.put_nowait, event))

        async def pump():
            while True:
                event = await queue.get()
                for ws in list(sockets):
                    try:
                        await ws.send_json(event)
                    except Exception:
                        sockets.discard(ws)
        task = asyncio.create_task(pump())
        yield
        task.cancel()
        orch._teardown()

    app = FastAPI(title="DroneGuard V5", lifespan=lifespan)
    app.state.orch = orch

    def guard(fn):
        try:
            return fn()
        except Exception as error:
            return JSONResponse({"ok": False, "error": str(error)}, status_code=400)

    # ---- live ------------------------------------------------------------
    @app.get("/api/status")
    def status():
        return orch.status()

    @app.websocket("/ws")
    async def ws(socket: WebSocket):
        await socket.accept()
        sockets.add(socket)
        try:
            while True:
                await socket.receive_text()
        except WebSocketDisconnect:
            sockets.discard(socket)

    @app.post("/api/sim/start")
    def sim_start(body: dict):
        return guard(lambda: (orch.start_simulation(body.get("clock_mode", "simulation"),
                                                    body.get("sim_local_time", "19:00"),
                                                    bool(body.get("lab_mode")),
                                                    fence_crossing=bool(body.get("fence_crossing")),
                                                    lab_vehicle_clock=body.get("lab_vehicle_clock") or None,
                                                    backend=body.get("backend") or None),
                      {"ok": True})[1])

    @app.post("/api/sim/stop")
    def sim_stop():
        return guard(lambda: (orch.stop_simulation(), {"ok": True})[1])

    @app.post("/api/shutdown")
    def shutdown():
        """Stop everything from the interface (the launcher shortcut runs without a terminal)."""
        def later():
            time.sleep(0.5)
            try:
                orch.stop_simulation()                 # an open recording is finalized first
            except Exception:
                pass
            os.kill(os.getpid(), signal.SIGTERM)
        threading.Thread(target=later, daemon=True).start()
        return {"ok": True, "detail": "DroneGuard is shutting down"}

    @app.post("/api/flight/{name}")
    def flight(name: str, body: dict | None = None):
        return guard(lambda: orch.command(name, **(body or {})))

    @app.post("/api/mission/{scenario}")
    def mission(scenario: str):
        return guard(lambda: (orch.run_scenario(scenario), {"ok": True})[1])

    @app.post("/api/lab/live/{action}")
    def lab_live(action: str, body: dict | None = None):
        return guard(lambda: {"ok": True, "injection": orch.lab(action, **(body or {}))})

    @app.get("/api/backend")
    def backend():
        """Which simulation backends can start on this machine (the Gazebo problem list is empty when ready)."""
        return {"default": cfg.sim_backend, "sitl": {"ready": cfg.sitl_binary.is_file()},
                "gazebo": {"problems": orch.gazebo.preflight(), "world": str(orch.gazebo.world()),
                           "gui": cfg.gazebo_gui, "environment": cfg.gazebo_env}}

    @app.get("/api/video/stream")
    async def video_stream():
        """Live camera: the newest recorded frame as Motion-JPEG. Nothing is shown without a real camera source."""
        if orch.video is None:
            return JSONResponse({"error": "no camera source in this session"}, status_code=404)

        async def frames():
            last = None
            while orch.video is not None:
                jpeg = orch.video.latest_jpeg
                if jpeg is not None and jpeg is not last:
                    last = jpeg
                    yield (b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(jpeg)).encode()
                           + b"\r\n\r\n" + jpeg + b"\r\n")
                await asyncio.sleep(0.05)
        return StreamingResponse(frames(), media_type="multipart/x-mixed-replace; boundary=frame")

    @app.get("/api/flights/{flight_id}/video/{name}")
    def video_segment(flight_id: str, name: str):
        """A recorded video segment exactly as stored (Motion-JPEG; plays in VLC or ffplay)."""
        path = cfg.flight_dir(flight_id) / "raw" / "video" / Path(name).name
        if not path.is_file():
            return JSONResponse({"error": "no such video segment"}, status_code=404)
        return FileResponse(path, media_type="video/x-motion-jpeg", filename=f"{flight_id}_{path.name}")

    @app.get("/api/lab/actions")
    def lab_actions():
        return LAB.LIVE_ACTIONS

    # ---- history, reports, offline lab, evaluation -------------------------
    def flight_dirs():
        root = cfg.home_path / "evidence" / "flights"
        return sorted((p for p in root.glob("F-*") if p.is_dir()), reverse=True) if root.is_dir() else []

    def load(path: Path):
        try:
            return json.loads(path.read_text())
        except (OSError, ValueError):
            return None

    def scenario_of(meta: dict | None, rep: dict | None):
        """Scenario label of a flight (descriptive, unsigned). Flights recorded before the D8 fix have it
        only in their report when the mission was started after the simulation: read it there, write nothing."""
        return (meta or {}).get("scenario") or ((rep or {}).get("flight") or {}).get("scenario")

    def reference_block(flight_id: str):
        ref = REF.load_reference(cfg.reference_dir(flight_id))
        return {"layer": "EVALUATION ONLY - simulation reference truth, never an input to decisions", "reference": ref}

    @app.get("/api/flights")
    def flights():
        out = []
        for d in flight_dirs():
            meta, rep = load(d / "metadata" / "flight.json") or {}, load(d / "reports" / "flight_report.json")
            out.append({"flight_id": d.name, "scenario": scenario_of(meta, rep), "lab_mode": meta.get("lab_mode"),
                        "started_utc_ms": meta.get("started_utc_ms"), "clock": (meta.get("clock") or {}).get("label"),
                        "interval_s": meta.get("interval_s"),
                        "mission": rep and rep["decisions"]["B3"]["mission"],
                        "rules": rep and {k: v["outcome"] for k, v in rep["decisions"]["B3"]["rules"].items()},
                        "integrity": rep and rep["verification"]["summary"]["evidence_integrity"]})
        return out

    @app.get("/api/flights/{flight_id}")
    def flight_report(flight_id: str):
        rep = load(cfg.flight_dir(flight_id) / "reports" / "flight_report.json")
        if rep is None:
            return JSONResponse({"error": "no report for this flight"}, status_code=404)
        rep["evaluation"] = reference_block(flight_id)
        return rep

    @app.post("/api/flights/{flight_id}/reverify")
    def reverify(flight_id: str, body: dict | None = None):
        """Run C4-C7 again on the preserved evidence of a finished flight (nothing is re-flown).

        source "auto" (default): the live checkpoint server export when the server answers for this
        session, otherwise the signed receipts preserved with the evidence; "server" / "preserved"
        force one of the two. The result is saved as a NEW timestamped report: the report written when
        the flight was finalized is never overwritten (D9).
        """
        def run():
            rep = pipeline.reverify(cfg.flight_dir(flight_id), orch.m.verifier_trust, orch.client,
                                    source=(body or {}).get("source", "auto"))
            rep["evaluation"] = reference_block(flight_id)
            return rep
        return guard(run)

    @app.get("/api/flights/{flight_id}/reverifications")
    def reverifications(flight_id: str):
        folder = cfg.flight_dir(flight_id) / "reports" / "reverification"
        out = []
        for path in sorted(folder.glob("flight_report_*.json")) if folder.is_dir() else []:
            rep = load(path) or {}
            out.append({"file": f"reports/reverification/{path.name}", "generated_utc_ms": rep.get("generated_utc_ms"),
                        "mode": rep.get("mode"), "reverification": rep.get("reverification"),
                        "integrity": (rep.get("verification") or {}).get("summary", {}).get("evidence_integrity")})
        return out

    @app.get("/api/lab/cases")
    def lab_kinds():
        return LAB.CASES

    @app.post("/api/lab/derive")
    def lab_derive(body: dict):
        def run():
            rep = pipeline.derived_case_report(cfg, orch.client, orch.m, body["flight_id"], body["kind"])
            rep["evaluation"] = reference_block(body["flight_id"])
            return rep
        return guard(run)

    def instances():
        rows, cases = [], []

        def add(case, parent, kind, rep, ref):
            truth = (ref or {}).get("rule_breached") or {}
            decisions = dict(rep["decisions"])
            a3 = rep["baselines"]["single_log_a3"]
            objective = None
            if kind == "live flight":
                meta = load(cfg.flight_dir(case) / "metadata" / "flight.json") or {}
                objective = EXP.check_objective(scenario_of(meta, rep), ref,
                                                (meta.get("clock") or {}).get("mode", "simulation"))
            entry = {"case": case, "parent": parent, "kind": kind, "truth": truth, "outcomes": {}, "objective": objective,
                     "reason_codes": {v: {r: x.get("reason_code") for r, x in doc["rules"].items()}
                                      for v, doc in decisions.items()},
                     "integrity": rep["verification"]["summary"]["evidence_integrity"],
                     "test_outcome": (rep.get("lab") or {}).get("test_outcome")}
            for variant, doc in decisions.items():
                entry["outcomes"][variant] = {r: x["outcome"] for r, x in doc["rules"].items()}
                for rule, x in doc["rules"].items():
                    rows.append({"case": case, "parent": parent, "kind": kind, "variant": variant, "rule": rule,
                                 "truth_breached": truth.get(rule), "outcome": x["outcome"]})
            if a3.get("status") == "executed":
                entry["outcomes"]["A3-single-log"] = {"altitude": a3["altitude"], "geofence": a3["geofence"],
                                                      "operating_time": "N/A"}
                for rule in ("altitude", "geofence"):
                    rows.append({"case": case, "parent": parent, "kind": kind, "variant": "A3-single-log",
                                 "rule": rule, "truth_breached": truth.get(rule), "outcome": a3[rule]})
            cases.append(entry)

        for d in flight_dirs():
            rep = load(d / "reports" / "flight_report.json")
            if rep:
                add(d.name, d.name, "live flight", rep, REF.load_reference(cfg.reference_dir(d.name)))
        lab_root = cfg.home_path / "lab" / "cases"
        for d in sorted(lab_root.glob("*__*")) if lab_root.is_dir() else []:
            rep = load(d / "reports" / "flight_report.json")
            parent, kind = d.name.split("__", 1)
            if rep:
                add(d.name, parent, f"derived: {kind}", rep, REF.load_reference(cfg.reference_dir(parent)))
        return rows, cases

    @app.get("/api/evaluation")
    def evaluation():
        rows, cases = instances()
        overhead = []
        for d in flight_dirs():
            rep = load(d / "reports" / "flight_report.json")
            if rep and rep.get("checkpoint_metrics"):
                overhead.append({"flight_id": d.name, "checkpoints": rep["checkpoint_metrics"],
                                 "processing": rep["processing"], "landing_to_decision_ms": rep.get("landing_to_decision_ms"),
                                 "rule_alert_latency_ms": [a["detection_latency_ms"] for a in rep["live_alerts"]["rule_alerts"]]})
        flights = []
        for d in flight_dirs():
            rep, meta = load(d / "reports" / "flight_report.json"), load(d / "metadata" / "flight.json") or {}
            if not rep:
                continue
            session = load(d / "metadata" / "recording_session.json") or {}
            injections = []
            try:
                lines = (cfg.home_path / "lab" / "records" / f"{d.name}__live.jsonl").read_text().splitlines()
                injections = [json.loads(line) for line in lines]
            except (OSError, ValueError):
                pass
            segs = session.get("segments") or []
            ref = REF.load_reference(cfg.reference_dir(d.name)) or {}
            upstream = {"telemetry_forge_altitude", "telemetry_blackout_start", "evidence_link_drop", "vehicle_clock_tamper"}
            flights.append({"flight_id": d.name, "lab_mode": bool(meta.get("lab_mode")), "truth": ref.get("rule_breached"),
                            "rule_alerts": rep["live_alerts"]["rule_alerts"],
                            "security_alerts": rep["live_alerts"]["security_alerts"], "injections": injections,
                            "monitor_cycles": (session.get("monitor") or {}).get("cycles"),
                            "recording_ms": (segs[-1]["end_utc_ms"] - segs[0]["start_utc_ms"]) if segs else 0,
                            "forged": any(i["action"] in upstream for i in injections)})
        return {"definitions": MET.__doc__, "metrics": MET.score(rows), "cases": cases, "overhead": overhead,
                "alert_quality": MET.alert_quality(flights, LAB.CONSEQUENCES),
                "alert_quality_definitions": MET.alert_quality.__doc__,
                "note": "Derived cases share their parent's flight and are not independent samples. "
                        "Simulation reference truth is used only here."}

    @app.get("/api/export/{flight_id}.csv")
    def export_csv(flight_id: str):
        rep = load(cfg.flight_dir(flight_id) / "reports" / "flight_report.json")
        if rep is None:
            return JSONResponse({"error": "no report"}, status_code=404)
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["flight_id", "variant", "rule", "outcome", "reason_code", "reason"])
        for variant, doc in rep["decisions"].items():
            for rule, x in doc["rules"].items():
                w.writerow([flight_id, variant, rule, x["outcome"], x["reason_code"], x["reason"]])
        return PlainTextResponse(buf.getvalue(), media_type="text/csv")

    @app.get("/favicon.ico")
    def favicon():
        return PlainTextResponse("", status_code=204)

    @app.get("/")
    def index():
        return FileResponse(UI / "index.html")

    app.mount("/ui", StaticFiles(directory=UI), name="ui")
    return app
