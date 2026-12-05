"""Post-flight pipeline: C4 verification -> C5/C6 trust states -> C7 decisions (B0-B3) -> report.

Used for live flights after landing and for offline evaluation of preserved or derived
evidence (clearly labelled as offline). It never reads simulator truth.
"""
from __future__ import annotations

import importlib.util
import json
import time
from pathlib import Path

from ..config import REPO, now_ms
from ..decisions.engine import VARIANTS, decide
from ..integrity.verify import verify_flight


def a3_single_log(bin_path) -> dict:
    """External comparator: the unchanged A3 single-log checker (altitude and geofence only)."""
    if not bin_path or not Path(bin_path).is_file():
        return {"status": "not_available", "detail": "no onboard log"}
    try:
        spec = importlib.util.spec_from_file_location("a3_single_log_check", REPO / "scripts" / "single_log_check.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        t0 = time.perf_counter()
        r = mod.check_log(str(bin_path))
        return {"status": "executed", "altitude": r["altitude_result"], "geofence": r["geofence_result"],
                "operating_time": "N/A (not implemented in the A3 checker)", "max_altitude_m": r["max_altitude_m"],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1), "source": "scripts/single_log_check.py"}
    except Exception as error:
        return {"status": "execution_failed", "detail": str(error)}


def analyse(flight_dir, trust, export: dict | None, *, flight_id: str | None = None, mode: str = "live",
            variants=("B0", "B1", "B2", "B3"), save: bool = True) -> dict:
    d = Path(flight_dir)
    timing = {}
    t0 = time.perf_counter()
    verification = verify_flight(d, trust, export, now_ms(), flight_id)
    timing["c4_verification_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    try:
        policy = json.loads((d / "metadata" / "mission_rules.signed.json").read_text())["payload"]
    except (OSError, ValueError, KeyError):
        policy = None
    decisions = {}
    for variant in variants:
        t1 = time.perf_counter()
        if policy is None:
            decisions[variant] = {"variant": variant, "mission": "Inconclusive", "rules": {
                r: {"outcome": "Inconclusive", "reason_code": "POLICY_NOT_TRUSTED", "reason": "Mission policy missing."}
                for r in ("altitude", "geofence", "operating_time")}}
        else:
            decisions[variant] = decide(d, policy, verification, variant)
        timing[f"decision_{variant}_ms"] = round((time.perf_counter() - t1) * 1000, 1)
    bins = sorted((d / "raw" / "onboard").glob("*.BIN"))
    baselines = {"single_log_a3": a3_single_log(bins[0] if bins else None),
                 "mission_planner": {"status": "not_available", "detail": "adapter not implemented in this increment"},
                 "gryphon": {"status": "not_available", "detail": "adapter not implemented in this increment"}}
    timing["total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    report = {"schema": "droneguard.flight_report/0.4.0-a5", "flight_id": flight_id or d.name, "evidence_dir": d.name,
              "mode": mode, "generated_utc_ms": now_ms(), "verification": verification, "decisions": decisions,
              "variant_labels": {k: v["label"] for k, v in VARIANTS.items()}, "baselines": baselines,
              "processing": timing,
              "limitations": [
                  "All sources originate from one simulated flight controller; agreement shows recording "
                  "consistency, not physical truth.",
                  "The onboard log is first committed after disarm; changes before that commitment are not covered "
                  "by its hash.",
                  "Data falsified before it reaches the collector, or by whoever controls the collector and its "
                  "keys, is outside the guarantees.",
                  "Checkpoint server runs on the same machine in A5 (simulated trust boundary).",
                  "Thresholds are provisional until the team freeze."]}
    if save:
        for sub, name, obj in (("verification", "anchoring_verification.json", verification),
                               ("reports", "flight_report.json", report)):
            (d / sub).mkdir(parents=True, exist_ok=True)
            (d / sub / name).write_text(json.dumps(obj, indent=1))
        (d / "decisions").mkdir(exist_ok=True)
        for variant, doc in decisions.items():
            (d / "decisions" / f"decision_{variant}.json").write_text(json.dumps(doc, indent=1))
    return report
