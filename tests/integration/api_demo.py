"""Drive the supervisor demonstration through the HTTP API only (what the interface buttons call):
manual flight, manual altitude and geofence violation, live Security Lab injections, landing,
automatic verification and decisions, offline derived cases, evaluation. Needs a running
`python -m droneguard.app`.   python tests/integration/api_demo.py http://127.0.0.1:8000 [parent_flight]
"""
import json
import subprocess
import sys
import time
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
PARENT = sys.argv[2] if len(sys.argv) > 2 else None
SHOT = sys.argv[3] if len(sys.argv) > 3 else None


def call(path, body=None):
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="GET" if body is None else "POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())


def status():
    return call("/api/status")


def wait(cond, timeout, what):
    end = time.time() + timeout
    while time.time() < end:
        s = status()
        if cond(s):
            return s
        time.sleep(0.5)
    raise SystemExit(f"TIMEOUT waiting for {what}; state={status()['state']}")


def shot(page, name):
    if SHOT:
        r = subprocess.run(["node", SHOT, BASE, page, f"/home/claude/work/shots/{name}.png", "2500"],
                           capture_output=True, text=True)
        print("   screenshot", name, r.stdout.strip()[:200])


def step(n, text):
    print(f"[{time.strftime('%H:%M:%S')}] {n}. {text}")


step(2, "start simulator (Security Lab session, simulation clock 19:00) -> " +
     str(call("/api/sim/start", {"clock_mode": "simulation", "sim_local_time": "19:00", "lab_mode": True, "fence_crossing": True})))
s = wait(lambda s: s["state"] in ("READY", "FAILED"), 200, "READY")
print("   state", s["state"], "|", s["flight"]["mavlink_signing"], "|", s["flight"]["parameter_deviation"])
step(4, "arm -> " + json.dumps(call("/api/flight/arm", {}))[:160])
step(4, "take off 30 m -> " + json.dumps(call("/api/flight/takeoff", {"alt": 30}))[:160])
shot("flight", "01_in_flight")
step(6, "manual ascend beyond 120 m (2.5 m/s) -> " + json.dumps(call("/api/flight/nudge", {"down": -2.5, "duration": 60}))[:100])
s = wait(lambda s: any(a["rule"] == "altitude" for a in s["rule_alerts"]), 90, "altitude alert")
a = [a for a in s["rule_alerts"] if a["rule"] == "altitude"][0]
print(f"   7. ALERT {a['text']} | id {a['violation_id']} | latency {a['detection_latency_ms']} ms | trust: {a['evidence_trust']}")
wait(lambda s: (s["live"]["rel_alt_mm"] or 0) > 128000, 30, "128 m")
call("/api/flight/hold", {})
shot("flight", "02_altitude_alert")
step(13, "LAB modify recorded evidence before checkpoint -> " + json.dumps(call("/api/lab/live/modify_committed_bytes", {}))[:230])
s = wait(lambda s: any(x["alert"] == "EVIDENCE_MODIFICATION_DETECTED" for x in s["security_alerts"]), 10, "modification alert")
x = [x for x in s["security_alerts"] if x["alert"] == "EVIDENCE_MODIFICATION_DETECTED"][0]
print(f"   14. SECURITY ALERT {x['alert']} on {x['segment_id']} bytes {x['byte_range']} | phase {x['phase']} | by: {x['mechanism']}")
print("       lab outcome:", [(r["action"], r["outcome"], r.get("detection_latency_ms")) for r in s["lab"]])
step(8, "manual move forward 8 m/s -> " + json.dumps(call("/api/flight/nudge", {"forward": 8, "duration": 30}))[:100])
s = wait(lambda s: any(a["rule"] == "geofence" for a in s["rule_alerts"]), 60, "geofence alert")
a = [a for a in s["rule_alerts"] if a["rule"] == "geofence"][0]
print(f"   9. ALERT {a['text']} | latency {a['detection_latency_ms']} ms")
call("/api/flight/hold", {})
shot("evidence", "03_evidence")
s = wait(lambda s: any(c["receipt"] for c in s["checkpoints"]), 90, "first receipt")
c = [c for c in s["checkpoints"] if c["receipt"]][0]
print(f"   12. checkpoint {c['seq']} digest {c['checkpoint_digest'][:24]}… signed {c['signing_key_id']} receipt {c['receipt']['anchoring_status']}")
step(15, "LAB delete an anchored telemetry segment -> " + json.dumps(call("/api/lab/live/delete_committed_segment", {}))[:200])
s = wait(lambda s: any(x["alert"] == "EVIDENCE_SEGMENT_MISSING" for x in s["security_alerts"]), 10, "missing-segment alert")
x = [x for x in s["security_alerts"] if x["alert"] == "EVIDENCE_SEGMENT_MISSING"][0]
print(f"   16. SECURITY ALERT {x['alert']} on {x['segment_id']} | phase {x['phase']}")
step("15b", "LAB disconnect checkpoint server -> " + json.dumps(call("/api/lab/live/server_disconnect", {}))[:120])
s = wait(lambda s: any(x["alert"] == "CHECKPOINT_SERVER_DISCONNECTED" and x.get("status") == "active" for x in s["security_alerts"]), 80, "disconnect alert")
print("       SECURITY ALERT CHECKPOINT_SERVER_DISCONNECTED; pending:", [(c["seq"], c["transmission"]) for c in s["checkpoints"] if not c["receipt"]])
time.sleep(20)
call("/api/lab/live/server_reconnect", {})
shot("lab", "04_lab")
step(17, "fly back and land")
call("/api/flight/goto", {"north": 0, "east": 0, "alt": 30})
wait(lambda s: (s["live"]["dist_home_mm"] or 0) < 5000 and (s["live"]["rel_alt_mm"] or 0) < 33000, 150, "back at home")
call("/api/flight/land", {})
s = wait(lambda s: s["state"] in ("COMPLETED", "FAILED"), 200, "COMPLETED")
fid = s["flight"]["flight_id"]
rep = call("/api/flights/" + fid)
v = rep["verification"]
step(18, f"state {s['state']}; C4 {v['summary']}; findings {sorted({f['code'] for f in v['findings']})}")
print("   checkpoints:", [(c["seq"], c["receipt"] and c["receipt"]["anchoring_status"], c["anchor_link"], c["pre_submission_failed"]) for c in s["checkpoints"]])
for seg in v["segments"]:
    print(f"   {seg['segment_id']:28s} {seg['hash_comparison']:9s} sig {seg['signature']:6s} receipt {seg['receipt']:9s} {seg['anchoring']:16s} -> {seg['result']}")
step(19, "final decisions")
for variant in ("B0", "B3"):
    print(f"   {variant}:", {k: f"{x['outcome']} [{x['reason_code']}]" for k, x in rep["decisions"][variant]["rules"].items()})
for k, x in rep["decisions"]["B3"]["rules"].items():
    print(f"   B3 {k}: used {x.get('sources_used')} excluded {[e['source'] for e in x.get('sources_excluded', [])]} | {x['reason'][:230]}")
print("   reference truth (evaluation layer):", rep["evaluation"]["reference"]["rule_breached"],
      "max alt", rep["evaluation"]["reference"]["max_altitude_above_home_mm"], "max dist", rep["evaluation"]["reference"]["max_distance_from_home_mm"])
print("   lab outcomes:", [(r["action"], r["outcome"], r.get("detection_latency_ms")) for r in s["lab"]])
shot("decisions", "05_decisions")
if PARENT:
    step(20, f"offline derived cases on {PARENT}")
    for kind in call("/api/lab/cases"):
        r = call("/api/lab/derive", {"flight_id": PARENT, "kind": kind})
        print(f"   {kind:22s} C4 {r['verification']['summary']['evidence_integrity']:10s} test: {r['lab']['test_outcome'][:6]} | "
              f"B0 alt {r['decisions']['B0']['rules']['altitude']['outcome']:17s} | B2 alt {r['decisions']['B2']['rules']['altitude']['outcome']:12s} | "
              f"B3 alt {r['decisions']['B3']['rules']['altitude']['outcome']:12s} [{r['decisions']['B3']['rules']['altitude']['reason_code']}]")
e = call("/api/evaluation")
step(22, "evaluation metrics (numerator/denominator)")
for variant, m in e["metrics"].items():
    f = lambda x: f"{x['numerator']}/{x['denominator']}"
    print(f"   {variant:14s} N={m['instances']:3d} cases={m['cases']:2d} FCR {f(m['false_compliance_rate'])}  VDR {f(m['violation_detection_rate'])}  "
          f"FVR {f(m['false_violation_rate'])}  INC {f(m['inconclusive_decision_rate'])}  COV {f(m['decision_coverage'])}")
shot("evaluation", "06_evaluation")
shot("history", "07_history")
call("/api/sim/stop", {})
print("DONE", fid)
