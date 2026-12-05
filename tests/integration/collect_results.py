"""Offline recomputation over everything stored in DG_HOME (nothing is flown):
re-verify every finished flight with the current pipeline, re-create the existing offline lab cases,
and write the evaluation document (decision metrics, alert quality, scenario objectives, overhead).

    python tests/integration/collect_results.py --out evaluation.json
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fastapi.testclient import TestClient  # noqa: E402

from droneguard.app.main import create_api  # noqa: E402
from droneguard.config import load_config  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-reverify", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    server = subprocess.Popen([sys.executable, "-m", "droneguard.server"], env=os.environ)
    time.sleep(2)
    try:
        with TestClient(create_api(cfg)) as api:
            flights = api.get("/api/flights").json()
            if not args.no_reverify:
                for f in flights:
                    if f["mission"]:
                        r = api.post(f"/api/flights/{f['flight_id']}/reverify").json()
                        print("re-verified", f["flight_id"], r.get("error") or r["decisions"]["B3"]["mission"], flush=True)
                root = cfg.home_path / "lab" / "cases"
                for case in sorted(root.glob("*__*")) if root.is_dir() else []:
                    parent, kind = case.name.split("__", 1)
                    r = api.post("/api/lab/derive", json={"flight_id": parent, "kind": kind}).json()
                    print("re-derived", case.name, r.get("error") or r["lab"]["test_outcome"], flush=True)
            ev = api.get("/api/evaluation").json()
        Path(args.out).write_text(json.dumps(ev, indent=1))
        show = lambda x: "N/A" if x["value"] is None else f"{x['numerator']}/{x['denominator']}"
        print(f"{'variant':15} {'inst':>4} {'FCR':>7} {'VDR':>7} {'FVR':>7} {'INC':>7} {'COV':>7}")
        for k, m in ev["metrics"].items():
            print(f"{k:15} {m['instances']:>4} {show(m['false_compliance_rate']):>7} {show(m['violation_detection_rate']):>7} "
                  f"{show(m['false_violation_rate']):>7} {show(m['inconclusive_decision_rate']):>7} {show(m['decision_coverage']):>7}")
        q = ev["alert_quality"]
        s = q["security"]
        print("security alerts: clean flights", s["clean_flights"], "minutes", s["clean_recording_minutes"], "cycles",
              s["clean_monitor_cycles"], "false", s["false_alarms_in_clean_flights"], s["false_alarm_list"],
              "| lab attributed", s["lab_alerts_attributed_to_an_injection"], "unattributed", s["lab_unattributed_list"])
        for k, v in q["rule"].items():
            print("rule alerts", k, "false", show(v["false_alert_rate"]), v["false_alerts"], "missed",
                  show(v["missed_alert_rate"]), v["missed_alerts"])
        for c in ev["cases"]:
            if c["objective"] and c["objective"]["status"] != "NO_OBJECTIVE":
                print("objective", c["case"], c["objective"]["scenario"], c["objective"]["status"],
                      {k: v["result"] for k, v in c["objective"].get("rules", {}).items() if v["result"] != "as intended"})
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
