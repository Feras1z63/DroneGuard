"""Development experiments against real ArduCopter SITL (no mocks, real time, 60 s checkpoints).

    python tests/integration/run_experiments.py E-QUAL E-DEL clean:normal --out results.jsonl

clean:<scenario>   an automated scenario with nothing injected (used for objective validation and for the
                   false-alarm counts);
E-DEL              deletion of committed evidence at four moments: a committed block and the open segment
                   before any checkpoint, a segment whose signed checkpoint is still undelivered, and a
                   segment that is already anchored;
E-TIME             vehicle clock started at 19:00 while the signed run authorisation declares 21:30;
E-COV              telemetry blacked out before the collector while the vehicle is above the altitude limit
                   (followed by an offline copy of that flight without its onboard log);
E-QUAL             a 0.5 s altitude step of +100 m forged into the telemetry before the collector;
E-CONS             a physically plausible +100 m altitude ramp forged into the telemetry before the collector;
E-CONS-HIDE        telemetry altitude lowered by 40 m (plausible ramp) while the vehicle really breaches the limit.

Every result printed here is what the unchanged pipeline produced. These are development experiments on
development data, not the independent pilot of the approved evaluation protocol.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from droneguard.app import pipeline  # noqa: E402
from droneguard.app.orchestrator import Orchestrator  # noqa: E402
from droneguard.config import load_config  # noqa: E402
from droneguard.evaluation import reference as REF  # noqa: E402
from droneguard.sim.missions import SCENARIOS  # noqa: E402

DONE = ("COMPLETED", "FAILED")


def wait(cond, timeout, step=0.2) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            if cond():
                return True
        except Exception:
            pass
        time.sleep(step)
    return False


class Run:
    def __init__(self, orch, name):
        self.o, self.name, self.notes = orch, name, []

    def start(self, scenario=None, clock="19:00", lab=False, vehicle_clock=None):
        plan = SCENARIOS.get(scenario, {})
        self.o.start_simulation("simulation", plan.get("sim_local_time", clock), lab_mode=lab, scenario=scenario,
                                wait=True, fence_crossing=plan.get("fence_crossing", False),
                                lab_vehicle_clock=vehicle_clock)
        if self.o.state != "READY":
            raise RuntimeError(f"not ready: {self.o.detail}")
        print(f"[{self.name}] {self.o.flight['flight_id']} READY signing={self.o.flight['mavlink_signing']}", flush=True)

    def lab(self, action, **kw):
        try:
            rec = self.o.lab(action, **kw)
            print(f"[{self.name}]   inject {action} -> {rec.get('target')}", flush=True)
            return rec
        except Exception as error:
            self.notes.append(f"injection {action} refused: {error}")
            print(f"[{self.name}]   inject {action} REFUSED: {error}", flush=True)

    def alt(self):
        return self.o.vehicle.s["rel_alt"] or 0

    def finish(self, timeout=600):
        ok = wait(lambda: self.o.state in DONE, timeout, 0.5)
        o, rep = self.o, self.o.report
        fid = o.flight["flight_id"]
        out = {"experiment": self.name, "flight_id": fid, "state": o.state, "detail": o.detail, "notes": self.notes,
               "scenario": o.flight.get("scenario"), "lab_mode": o.flight["lab_mode"], "finished_in_time": ok}
        if rep and o.state == "COMPLETED":
            ref = REF.load_reference(o.cfg.reference_dir(fid)) or {}
            v = rep["verification"]
            out.update(
                truth=ref.get("rule_breached"), objective=(ref.get("objective") or {}).get("status"),
                reference_peaks={k: ref.get(k) for k in ("max_altitude_above_home_mm", "max_distance_from_home_mm")},
                outcomes={k: {r: x["outcome"] for r, x in d["rules"].items()} for k, d in rep["decisions"].items()},
                reasons={k: {r: x["reason_code"] for r, x in d["rules"].items()} for k, d in rep["decisions"].items()},
                a3={k: rep["baselines"]["single_log_a3"].get(k) for k in ("altitude", "geofence")},
                c4=v["summary"], segments=[(s["segment_id"], s["result"], s["anchoring"]) for s in v["segments"]],
                findings=sorted({f["code"] for f in v["findings"]}),
                rule_alerts=[(a["rule_id"], a["peak"], a["detection_latency_ms"]) for a in rep["live_alerts"]["rule_alerts"]],
                security_alerts=[(a["alert"], a.get("change"), a.get("phase"), a.get("status"), a.get("segment_id"))
                                 for a in rep["live_alerts"]["security_alerts"]],
                lab=[{k: r.get(k) for k in ("action", "target", "expected_alert", "expected_change", "expected_phase",
                                             "outcome", "detection_latency_ms", "detected_phase", "detected_by")}
                     for r in o.lab_records],
                trust_b3={src: {k: (t[k]["state"] if isinstance(t.get(k), dict) and "state" in t[k] else None)
                                for k in ("integrity", "collection_time", "measurement_quality_altitude")}
                          for src, t in rep["decisions"]["B3"]["trust_state"].items() if src != "cross_source"},
                cross_source={k: rep["decisions"]["B3"]["trust_state"]["cross_source"].get(k)
                              for k in ("altitude", "position", "pairs", "altitude_pairs_beyond_tolerance")},
                implausible={s: t["counts"].get("implausible") for s, t in rep["decisions"]["B3"]["trust_state"].items()
                             if s != "cross_source"},
                landing_to_decision_ms=rep.get("landing_to_decision_ms"))
        o.stop_simulation()
        return out


def clean(orch, scenario):
    run = Run(orch, f"clean:{scenario}")
    run.start(scenario)
    orch.run_scenario(scenario)
    return [run.finish()]


def e_del(orch):
    run = Run(orch, "E-DEL")
    run.start(lab=True)
    orch.command("arm")
    orch.command("takeoff", alt=30)
    wait(lambda: orch.state == "IN_FLIGHT", 90)
    r = orch.recorder
    seg = lambda: r.segments[-1]
    room = lambda: (r.seconds_to_checkpoint() or 0) > 15
    wait(lambda: len(seg().blocks) >= 4 and room(), 120)
    run.lab("delete_committed_block")                     # 1. a committed block, before any checkpoint of that segment
    first = seg().seq
    wait(lambda: seg().seq > first and len(seg().blocks) >= 3 and room(), 150)
    run.lab("delete_open_segment")                        # 2. the open segment, before its checkpoint
    second = seg().seq
    wait(lambda: any(s.seq > second and s.status == "anchored" and not s.findings for s in r.segments), 200)
    run.lab("delete_committed_segment")                   # 3. a segment already anchored by a receipt
    time.sleep(4)
    run.lab("server_disconnect")
    wait(lambda: any(s.status == "submitted" and not s.findings for s in r.segments), 120)
    run.lab("delete_pending_segment")                     # 4. signed checkpoint exists, server has not received it
    time.sleep(4)
    run.lab("server_reconnect")
    wait(lambda: all(c["receipt"] for c in orch.cp.records.values()), 60)
    orch.command("land")
    return [run.finish()]


def e_time(orch):
    run = Run(orch, "E-TIME")
    run.start("time_violation", lab=True, vehicle_clock="19:00")
    orch.run_scenario("time_violation")
    return [run.finish()]


def e_cov(orch):
    run = Run(orch, "E-COV")
    run.start("altitude_violation", lab=True)
    orch.run_scenario("altitude_violation")
    if wait(lambda: run.alt() > 100, 180):
        run.lab("telemetry_blackout_start")
        wait(lambda: run.alt() > 121, 60)
        wait(lambda: run.alt() < 100, 120)
        run.lab("telemetry_blackout_stop")
    out = run.finish()
    rows = [out]
    if out["state"] == "COMPLETED":                       # the same flight without its onboard log (isolated copy)
        orch.client.fault = None
        rep = pipeline.derived_case_report(orch.cfg, orch.client, orch.m, out["flight_id"], "bin_missing")
        rows.append({"experiment": "E-COV + onboard log missing (offline copy)", "flight_id": out["flight_id"],
                     "case": rep["evidence_dir"], "truth": out["truth"],
                     "outcomes": {k: {r: x["outcome"] for r, x in d["rules"].items()} for k, d in rep["decisions"].items()},
                     "reasons": {k: {r: x["reason_code"] for r, x in d["rules"].items()} for k, d in rep["decisions"].items()},
                     "c4": rep["verification"]["summary"], "test_outcome": rep["lab"]["test_outcome"]})
    return rows


def forged(orch, name, scenario, trigger_alt, **kw):
    run = Run(orch, name)
    run.start(scenario, lab=True)
    orch.run_scenario(scenario)
    if wait(lambda: run.alt() > trigger_alt, 180):
        time.sleep(2)
        run.lab("telemetry_forge_altitude", **kw)
    return [run.finish()]


EXPERIMENTS = {
    "E-DEL": e_del, "E-TIME": e_time, "E-COV": e_cov,
    "E-QUAL": lambda o: forged(o, "E-QUAL", "normal", 25, delta_m=100, duration_s=0.5),
    "E-CONS": lambda o: forged(o, "E-CONS", "normal", 20, delta_m=100, duration_s=8, ramp_mps=5),
    "E-CONS-HIDE": lambda o: forged(o, "E-CONS-HIDE", "altitude_violation", 60, delta_m=-40, duration_s=60, ramp_mps=5),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("experiments", nargs="+")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    cfg = load_config()
    cfg.checkpoint_interval_s = 60
    server = subprocess.Popen([sys.executable, "-m", "droneguard.server"], env=os.environ)
    time.sleep(2)
    orch = Orchestrator(cfg)
    try:
        for name in args.experiments:
            t0 = time.time()
            try:
                rows = clean(orch, name.split(":", 1)[1]) if name.startswith("clean:") else EXPERIMENTS[name](orch)
            except Exception as error:
                rows = [{"experiment": name, "state": "RUNNER_ERROR", "detail": repr(error)}]
                try:
                    orch.stop_simulation()
                except Exception:
                    pass
            for row in rows:
                row["wall_s"] = round(time.time() - t0)
                print("RESULT", json.dumps(row), flush=True)
                if args.out:
                    with open(args.out, "a") as handle:
                        handle.write(json.dumps(row) + "\n")
    finally:
        orch._teardown()
        server.terminate()


if __name__ == "__main__":
    main()
