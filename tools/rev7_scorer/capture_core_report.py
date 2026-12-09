"""Generate a separate receipt-independent Rev7 candidate report.

Run from repository root with PYTHONPATH=. and the V5 virtualenv. No evaluator labels
or server-export files are inputs. Never overwrites the operational report.
"""
import argparse
import json
import time
from pathlib import Path

from droneguard.core import keys as K
from droneguard.core.build import build_identity
from droneguard.core.policy import signing_requirement
from droneguard.integrity.verify import _raw_root
from droneguard.integrity.rev7_local import PROFILE, verify_local
from droneguard.decisions.engine import VARIANTS, decide

REPORT_SCHEMA = "droneguard.rev7.core_report/1"


def analyse_core(flight_dir, trust, *, flight_id=None, now_ms=None):
    d = Path(flight_dir)
    # Derived cases may have distinct directory names. The signed identity must
    # remain that of the parent; see the explicit flight_id input below.
    raw = _raw_root(d)
    if raw.exists() and not raw.is_dir():
        raise ValueError("Unsafe raw evidence directory")
    for p in raw.rglob("*"):
        if p.is_symlink() or not (p.is_file() or p.is_dir()):
            raise ValueError("Unsafe raw evidence path")
    if len(list((raw / "onboard").glob("*.BIN"))) > 1:
        raise ValueError("Multiple BIN files: select one common input before freezing the bundle")
    now = int(time.time() * 1000) if now_ms is None else now_ms
    v = verify_local(d, trust, now, flight_id=flight_id)
    policy = None
    if v["policy"].get("bound_to_run"):
        try:
            policy = json.loads((d / "metadata" / "mission_rules.signed.json").read_text())["payload"]
        except (OSError, ValueError, KeyError, TypeError):
            pass
    if policy is not None and v["policy"].get("bound_to_run"):
        if not signing_requirement(v["policy"].get("evidence_link"))["required"]:
            raise ValueError("Rev7 core requires a signing-required run authorisation")
        decisions = {name: decide(d, policy, v, name, evaluation_profile=PROFILE) for name in VARIANTS}
    else:
        decisions = {name: {"schema": "droneguard.rev7.core_decision/1", "variant": name, "evaluation_profile": PROFILE,
                           "remote_receipt_eligibility": False, "mission": "Inconclusive",
                           "rules": {r: {"outcome": "Inconclusive", "reason_code": "POLICY_NOT_TRUSTED"}
                                     for r in ("altitude", "geofence", "operating_time")}} for name in VARIANTS}
    return {"schema": REPORT_SCHEMA, "evaluation_profile": PROFILE, "remote_receipt_eligibility": False,
            "flight_id": v["flight_id"], "evidence_dir": d.name, "generated_utc_ms": now,
            "analysis_build": build_identity(), "verification": v, "decisions": decisions,
            "limitations": ["Development candidate; approval and freeze required before held-out scoring.",
                            "Pinned-server session grant is still required to authenticate the root; no checkpoint or end receipts are consumed.",
                            "Local signatures and hashes do not establish independent capture time or resistance to collector/key compromise.",
                            "B3 real-time R3 abstains without an approved receipt-independent timing reference; Gazebo checks authorised simulation-time mapping only.",
                            "Local signed final checkpoint does not constitute remote session closure.",
                            "MAVLink admission uses the recorder's preserved signature verdicts, not independent re-verification of wire bytes.",
                            "Operate on a sealed, quiescent evidence copy and record its inventory hash separately."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--flight-dir", type=Path, required=True)
    p.add_argument("--flight-id", help="Signed parent flight identity for a derived evidence directory")
    p.add_argument("--trust", type=Path, required=True, help="Pinned public trust store outside the evidence bundle")
    p.add_argument("--out", type=Path, required=True, help="New report path outside the evidence bundle")
    a = p.parse_args()
    root = a.flight_dir.resolve()
    if a.trust.resolve().is_relative_to(root) or a.out.resolve().is_relative_to(root):
        p.error("Trust and output must be outside the evidence bundle")
    report = analyse_core(root, K.TrustStore.load(a.trust), flight_id=a.flight_id)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
