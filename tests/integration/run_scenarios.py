"""End-to-end run against real ArduCopter SITL (no mocks): start the checkpoint server, fly the
selected scenarios through the orchestrator, wait for the automatic post-flight pipeline and
print what actually happened. Optional live Security Lab injections: --lab action@seconds_after_arm

    python tests/integration/run_scenarios.py normal altitude_violation --interval 60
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenarios", nargs="+")
    ap.add_argument("--interval", type=int, default=60)
    ap.add_argument("--lab", action="append", default=[], help="action@seconds_after_arm (lab-mode session)")
    ap.add_argument("--clock", default=None, help="'real' to use the real clock instead of the scenario's")
    args = ap.parse_args()
    cfg = load_config()
    cfg.checkpoint_interval_s = args.interval
    server = subprocess.Popen([sys.executable, "-m", "droneguard.server"], env=os.environ)
    time.sleep(2)
    orch = Orchestrator(cfg)
    results = []
    try:
        for scenario in args.scenarios:
            from droneguard.sim.missions import SCENARIOS
            plan = SCENARIOS[scenario]
            orch.start_simulation("real" if args.clock == "real" else "simulation", plan["sim_local_time"],
                                  lab_mode=bool(args.lab), scenario=scenario, wait=True,
                                  fence_crossing=plan.get("fence_crossing", False))
            if orch.state != "READY":
                print(f"[{scenario}] FAILED to start: {orch.detail}")
                results.append((scenario, None))
                continue
            fid = orch.flight["flight_id"]
            print(f"[{scenario}] {fid} READY  signing={orch.flight['mavlink_signing']}  clock={orch.flight['clock']}")
            orch.run_scenario(scenario)
            pending = sorted((a.split("@")[0], float(a.split("@")[1])) for a in args.lab)
            armed_at, t0 = None, time.time()
            while orch.state not in ("COMPLETED", "FAILED") and time.time() - t0 < 900:
                if armed_at is None and orch.state in ("ARMED", "TAKING_OFF", "IN_FLIGHT"):
                    armed_at = time.time()
                for item in list(pending):
                    if armed_at and time.time() - armed_at >= item[1]:
                        pending.remove(item)
                        try:
                            print(f"   lab inject {item[0]}:", json.dumps(orch.lab(item[0]))[:200])
                        except Exception as error:
                            print(f"   lab inject {item[0]} refused: {error}")
                time.sleep(0.5)
            print(f"[{scenario}] final state {orch.state} {orch.detail}  ({time.time() - t0:.0f} s)")
            rep = orch.report
            if rep:
                v = rep["verification"]
                print("   C4:", v["summary"], "| complete:", v["session"]["complete"],
                      "| findings:", sorted({f["code"] for f in v["findings"]}))
                print("   checkpoints:", [(r["seq"], r["receipt"] and r["receipt"]["anchoring_status"], r["anchor_link"])
                                           for r in orch.cp.records.values()])
                for variant, doc in rep["decisions"].items():
                    print(f"   {variant}:", {k: f"{x['outcome']} [{x['reason_code']}]" for k, x in doc["rules"].items()})
                print("   A3 single-log:", {k: rep["baselines"]["single_log_a3"].get(k) for k in ("altitude", "geofence")})
                print("   rule alerts:", [(a["rule_id"], a["status"], a["peak"], f"latency {a['detection_latency_ms']} ms")
                                         for a in rep["live_alerts"]["rule_alerts"]])
                print("   security alerts:", [(a["alert"], a.get("phase"), a.get("segment_id") or a.get("segment"))
                                             for a in rep["live_alerts"]["security_alerts"]])
                print("   lab outcomes:", [(r["action"], r["outcome"], r.get("detection_latency_ms")) for r in orch.lab_records])
                print("   landing->decision ms:", rep["landing_to_decision_ms"], "| processing:", rep["processing"])
                print("   B3 altitude reason:", rep["decisions"]["B3"]["rules"]["altitude"]["reason"])
                print("   B3 time reason:", rep["decisions"]["B3"]["rules"]["operating_time"]["reason"])
            results.append((scenario, orch.flight["flight_id"]))
            orch.stop_simulation()
    finally:
        orch._teardown()
        server.terminate()
    print("RESULTS", json.dumps(results))


if __name__ == "__main__":
    main()
