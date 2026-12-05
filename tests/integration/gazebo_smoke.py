"""End-to-end check of the Gazebo backend (real Gazebo Harmonic + ArduPilotPlugin + ArduCopter SITL):
start everything through the orchestrator, take off, hover across at least one 60 s checkpoint, optionally
modify committed video bytes (Security Lab), land, and print what the pipeline produced.

    python tests/integration/gazebo_smoke.py [--lab] [--hover 75] [--alt 15] [--out result.json]

Prerequisite: scripts/setup_gazebo_harmonic.sh (or DG_GAZEBO_DIR / DG_GZ_CMD / DG_GZ_PYTHON pointing at an
existing installation). Nothing here fakes a camera: without frames from Gazebo the video part reports none.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from droneguard.app.orchestrator import Orchestrator  # noqa: E402
from droneguard.config import load_config  # noqa: E402


def wait(cond, timeout, step=0.5):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(step)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", action="store_true", help="Security Lab session: modify committed video bytes in flight")
    ap.add_argument("--hover", type=float, default=75)
    ap.add_argument("--alt", type=float, default=15)
    ap.add_argument("--ready-timeout", type=int, default=None)
    ap.add_argument("--out")
    args = ap.parse_args()
    cfg = load_config()
    cfg.sim_backend, cfg.checkpoint_interval_s = "gazebo", 60
    if args.ready_timeout:
        cfg.gazebo_ready_timeout_s = args.ready_timeout
    server = subprocess.Popen([sys.executable, "-m", "droneguard.server"], env=os.environ)
    time.sleep(2)
    orch = Orchestrator(cfg)
    out = {"preflight_problems": orch.gazebo.preflight()}
    print("preflight:", out["preflight_problems"] or "ready", flush=True)
    try:
        if out["preflight_problems"]:
            return 2
        t0 = time.time()
        orch.start_simulation("simulation", "19:00", lab_mode=args.lab, wait=True, backend="gazebo")
        out.update(state_after_start=orch.state, detail=orch.detail, seconds_to_ready=round(time.time() - t0))
        print(f"state {orch.state} after {out['seconds_to_ready']} s: {orch.detail}", flush=True)
        if orch.state != "READY":
            out["gazebo_log_tail"] = orch.gazebo.log_tail(12)
            out["bridge_log"] = orch.video.bridge_messages() if orch.video else None
            print(json.dumps(out, indent=1))
            return 1
        fid = orch.flight["flight_id"]
        print(fid, "signing:", orch.flight["mavlink_signing"], "| video:", orch.video.view(), flush=True)
        print("arm:", orch.command("arm")["ok"], "takeoff:", orch.command("takeoff", alt=args.alt), flush=True)
        wait(lambda: orch.state == "IN_FLIGHT", 180)
        t_hover = time.time()
        injected = False
        while time.time() - t_hover < args.hover:
            v = orch.video.view()
            if args.lab and not injected and v["open_segment"] and v["open_segment"]["committed_blocks"] >= 4:
                try:
                    print("lab:", orch.lab("modify_committed_bytes", source="video")["target"], flush=True)
                except Exception as error:
                    print("lab refused:", error, flush=True)
                injected = True
            time.sleep(5)
            print(f"  t+{time.time() - t_hover:3.0f}s alt {orch.vehicle.s['rel_alt']:.1f} m | video {v['status']}, "
                  f"{v['frames']} frames, {v['fps']} fps | checkpoints {len(orch.cp.records)}", flush=True)
        out["video_before_landing"] = orch.video.view()
        print("land:", orch.command("land")["ok"], flush=True)
        wait(lambda: orch.state in ("COMPLETED", "FAILED"), 600)
        rep = orch.report
        out.update(flight_id=fid, final_state=orch.state, final_detail=orch.detail)
        if rep:
            v = rep["verification"]
            out.update(
                c4=v["summary"], video=rep["video"],
                segments=[(s["segment_id"], s["source"], s["result"], s["anchoring"]) for s in v["segments"]],
                checkpoints=[{"seq": r["seq"], "sources": [(e["source_id"], e["segment_id"], e["size"], e["status"])
                                                           for e in r["segments"]],
                              "receipt": r["receipt"] and r["receipt"]["anchoring_status"]} for r in orch.cp.records.values()],
                decisions={k: {r: x["outcome"] for r, x in d["rules"].items()} for k, d in rep["decisions"].items()},
                b3_reasons={r: x["reason_code"] for r, x in rep["decisions"]["B3"]["rules"].items()},
                security_alerts=[(a["alert"], a.get("source"), a.get("change"), a.get("phase"), a.get("status"))
                                 for a in rep["live_alerts"]["security_alerts"]],
                lab=[(r["action"], r.get("source"), r["outcome"], r.get("detection_latency_ms")) for r in orch.lab_records],
                clock={"observed_offset_ms": rep["decisions"]["B3"]["trust_state"].get("telemetry", {}).get("observed_clock_offset_ms"),
                       "declared_offset_ms": rep["decisions"]["B3"]["trust_state"].get("telemetry", {}).get("declared_clock_offset_ms")},
                monitor=json.loads((cfg.flight_dir(fid) / "metadata" / "recording_session.json").read_text())["monitor"])
        print(json.dumps(out, indent=1, default=str))
        return 0 if orch.state == "COMPLETED" else 1
    finally:
        if args.out:
            Path(args.out).write_text(json.dumps(out, indent=1, default=str))
        try:
            orch.stop_simulation()
        except Exception:
            pass
        orch._teardown()
        server.terminate()


if __name__ == "__main__":
    sys.exit(main())
