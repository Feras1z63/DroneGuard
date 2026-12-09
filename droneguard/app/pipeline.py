"""Post-flight pipeline: C4 verification -> C5/C6 trust states -> C7 decisions (B0-B3) -> report.

Used for live flights after landing and for offline evaluation of preserved or derived
evidence (clearly labelled as offline). It never reads simulator truth.
"""
from __future__ import annotations

import importlib.util
import json
import time
from pathlib import Path

from ..baselines import adapters as C9
from ..config import REPO, now_ms
from ..decisions.engine import VARIANTS, decide
from ..core.build import build_identity
from ..integrity.preserved import BASIS, preserved_export, preserved_session_id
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
    a3 = a3_single_log(bins[0] if bins else None)
    c9 = C9.collect(d, a3, run_id=flight_id or d.name, mission_id=(policy or {}).get("mission_id", "unknown"),
                    bin_path=bins[0] if bins else None,
                     provenance={"kind": "experiment_result"})
    baselines = {"single_log_a3": a3, "c9": c9,
                 "mission_planner": {k: v for k, v in c9["mission_planner"].items() if k != "result"},
                 "gryphon": {k: v for k, v in c9["gryphon"].items() if k != "result"}}
    video = [x for x in verification["segments"] if x["source"] == "video"]
    video_summary = {"segments": len(video), "verified": sum(x["result"] == "VERIFIED" for x in video),
                     "not_verified": {x["segment_id"]: x["result"] for x in video if x["result"] != "VERIFIED"},
                     "status": "no video evidence in this flight" if not video else
                     "all video segments match their anchored digests" if all(x["result"] == "VERIFIED" for x in video)
                     else "video evidence integrity FAILED for the listed segments",
                     "role": "visual record only: video is integrity-protected but is not an input to the three "
                             "rule decisions"}
    timing["total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    report = {"schema": "droneguard.flight_report/0.4.0-a5", "flight_id": flight_id or d.name, "evidence_dir": d.name,
              "mode": mode, "generated_utc_ms": now_ms(), "analysis_build": build_identity(),
              "verification": verification, "decisions": decisions,
              "variant_labels": {k: v["label"] for k, v in VARIANTS.items()}, "baselines": baselines,
              "video": video_summary,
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


# ---------------------------------------------------------------- re-verification of a finished flight (D9)
REVERIFY_MODES = {"server_export": "re-verification of preserved evidence against the live checkpoint server export",
                  "preserved_local": "offline re-verification of preserved evidence from the signed receipts kept "
                                     "with it (checkpoint server not consulted)",
                  "none": "re-verification of preserved evidence WITHOUT receipts (no server export, no preserved "
                          "receipts): nothing can be treated as anchored"}


def reverify(flight_dir, trust, client, *, source: str = "auto", save: bool = True) -> dict:
    """Run C4-C7 again on a finished flight and save the result as a new timestamped report.

    The session is looked up with the identifier from the server-signed grant; unsigned metadata is not
    used to find or to verify anything. Files written when the flight was finalized
    (reports/flight_report.json, verification/anchoring_verification.json, decisions/) are never touched.
    """
    if source not in ("auto", "server", "preserved"):
        raise ValueError("source must be auto, server or preserved")
    d = Path(flight_dir)
    if not (d / "metadata").is_dir():
        raise ValueError("unknown flight")
    export, attempts = None, []
    if source in ("auto", "server"):
        session_id = preserved_session_id(d, trust)
        if session_id is None:
            attempts.append("server: no valid server-signed session grant to look the session up with")
        else:
            try:
                status, body = client.call("GET", f"/sessions/{session_id}/receipts")
                if status == 200:
                    export = body
                else:
                    attempts.append(f"server: answered {status} for this session")
            except ConnectionError as error:
                attempts.append(f"server: not reachable ({error})")
    if export is None and source in ("auto", "preserved"):
        export = preserved_export(d)
        if export is None:
            attempts.append("preserved: no session grant kept with the evidence")
    report = analyse(d, trust, export, mode="re-verification", save=False)
    basis = report["verification"]["session"]["receipt_source"]
    report["mode"] = REVERIFY_MODES[basis]
    original = None
    try:
        original = json.loads((d / "reports" / "flight_report.json").read_text())
    except (OSError, ValueError):
        pass
    for key in ("flight", "live_alerts", "checkpoint_metrics", "landing_to_decision_ms", "session_end"):
        if original and key in original:
            report[key] = original[key]            # facts of the flight itself, not re-derived here
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(report["generated_utc_ms"] / 1000))
    name = f"flight_report_{stamp}_{report['generated_utc_ms'] % 1000:03d}_{basis}.json"
    report["reverification"] = {
        "requested_source": source, "receipt_source": basis, "basis": BASIS[basis], "attempts": attempts,
        "server_log_available": basis == "server_export",
        "original_report": "reports/flight_report.json (unchanged)" if original else "none found",
        "original_evidence_integrity": original and original["verification"]["summary"]["evidence_integrity"],
        "saved_as": f"reports/reverification/{name}" if save else None}
    if basis == "preserved_local":
        report["limitations"] = report["limitations"] + [
            "Offline basis: the receipts were read from the evidence folder and verified with the pinned server "
            "key. The server's log of rejected submissions and incidents was not available, and it was not "
            "confirmed that the server still holds the same record."]
    if save:
        folder = d / "reports" / "reverification"
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / name, "x") as handle:               # "x": never replaces an existing file
            handle.write(json.dumps(report, indent=1))
    return report


# ---------------------------------------------------------------- offline controlled cases (Security Lab)
EXPECTED_FINDING = {"video_segment_modified": "HASH_MISMATCH", "video_segment_deleted": "MISSING_EVIDENCE",
                    "video_frame_removed": "HASH_MISMATCH", "bin_single_field": "HASH_MISMATCH", "bin_coherent": "HASH_MISMATCH",
                    "tlm_bin_coherent": "HASH_MISMATCH", "tlm_segment_modified": "HASH_MISMATCH",
                    "tlm_segment_deleted": "MISSING_EVIDENCE", "bin_missing": "MISSING_EVIDENCE",
                    "no_receipts": "MISSING_RECEIPT", "wrong_key": "POLICY_NOT_TRUSTED"}


def derived_case_report(cfg, client, materials, parent: str, kind: str) -> dict:
    """Copy a finished flight into the isolated lab folder, apply one manipulation to the copy and run the
    unchanged C4-C7 pipeline on it. The parent flight is never modified."""
    from ..core import keys as K
    from ..lab import inject as LAB
    try:
        meta = json.loads((cfg.flight_dir(parent) / "metadata" / "flight.json").read_text())
    except (OSError, ValueError):
        meta = None
    if meta is None or kind not in LAB.CASES:
        raise ValueError("unknown flight or case kind")
    case, record = LAB.derive_case(cfg, parent, kind, materials.mavlink_secret)
    export, trust = None, materials.verifier_trust
    if kind != "no_receipts":
        status, export = client.call("GET", f"/sessions/{meta['session_id']}/receipts")
        export = export if status == 200 else None
    if kind == "wrong_key":
        trust = K.TrustStore()
        trust.pin("custodian", K.SigningKey.generate())
        trust.pin("server", K.SigningKey.generate())
    rep = analyse(case, trust, export, flight_id=parent, mode="offline - derived copy of preserved evidence")
    found = {f["code"] for f in rep["verification"]["findings"]}
    rep["lab"] = {"record": record, "expected_finding": EXPECTED_FINDING[kind],
                  "test_outcome": "PASSED - expected finding detected" if EXPECTED_FINDING[kind] in found
                  else "FAILED - expected finding not detected", "findings": sorted(found)}
    (case / "reports" / "flight_report.json").write_text(json.dumps(rep, indent=1))
    return rep
