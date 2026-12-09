"""C5 / C6 / C7 - evidence trust states and the trust-aware per-rule decision (A4 Appendix B, C).

Five trust states per source, each Satisfied / Failed / Unknown; no global trust score.
Unknown is treated as not satisfied. A rejected source does not invalidate other eligible
evidence. Security findings change eligibility only: they are never a rule violation.
Per rule:  unverified policy -> Inconclusive;  unresolved material conflict between eligible
sources -> Inconclusive;  an eligible breach beyond the margin -> Violation;  eligible
coverage of the whole armed period with every value inside the limit -> Compliant;
anything else -> Inconclusive with a reason code.

Variants (A4-14-MQ Rev7, ablation matrix) are four switch settings of this one evaluator:

            rule check   integrity   cross-log   other trust gates
    B0         ON           OFF         OFF            OFF           rule-only, primary matched control
    B1         ON           ON          OFF            OFF           integrity-only
    B2         ON           OFF         ON             OFF           cross-log-only
    B3         ON           ON          ON             ON            full DroneGuard

All four receive the same evidence bundle and read the same sources (telemetry and onboard log) with
the same parser, limits, margins and units; what a variant may use is decided only by its switches
(Rev7: "access to inputs is controlled by the variant"). The signed-policy and run-authorisation check
is common to all four. With too little rule data every variant, B0 included, returns Inconclusive
(INSUFFICIENT_EVIDENCE); "Insufficient data" is the native wording of the external A3 single-log
checker only.
This module never imports droneguard.evaluation and never reads simulator truth.
"""
from __future__ import annotations

import bisect
from pathlib import Path

from ..core.policy import policy_hash, signing_requirement, window_check
from ..trust import sources as S
from ..trust.clock import assess_clock, assess_armed_coverage
from ..integrity.rev7_local import PROFILE, LOCAL_OK

VARIANTS = {
    "B0": {"integrity": False, "crosslog": False, "other": False, "sources": ("telemetry", "onboard_bin"),
           "label": "Rule-only (matched control)"},
    "B1": {"integrity": True, "crosslog": False, "other": False, "sources": ("telemetry", "onboard_bin"),
           "label": "Integrity-only"},
    "B2": {"integrity": False, "crosslog": True, "other": False, "sources": ("telemetry", "onboard_bin"),
           "label": "Cross-log-only"},
    "B3": {"integrity": True, "crosslog": True, "other": True, "sources": ("telemetry", "onboard_bin"),
           "label": "DroneGuard (full)"},
}
SAT, FAIL, UNK = "Satisfied", "Failed", "Unknown"
OUTCOMES = ("Compliant", "Violation", "Inconclusive")
# Every reason code a rule decision can carry (interfaces/v0.4.0-a5/schemas/decision.schema.json).
REASON_CODES = ("POLICY_NOT_TRUSTED", "SOURCE_CONFLICT", "RULE_BREACH_CONFIRMED", "INTEGRITY_FAILED",
                "HOME_REFERENCE_MISMATCH", "INSUFFICIENT_EVIDENCE", "REQUIREMENTS_SATISFIED", "WITHIN_MARGIN",
                "COVERAGE_INSUFFICIENT", "TIME_PRECISION")


def _state(state, reason, **kw):
    return dict(state=state, reason=reason, **kw)


# ---------------------------------------------------------------- C6 helpers
def pair_consistency(a: dict, b: dict, th: dict) -> dict:
    """Compare two sources after aligning on the flight-controller boot clock (same controller: this shows
    recording consistency, not physical truth)."""
    tb = [s["t"] for s in b["samples"]]
    tol, pairs, alt_bad, pos_bad, max_alt, max_pos = th["c6_alignment_tolerance_ms"], 0, 0, 0, 0, 0
    for s in S.armed_samples(a):
        i = bisect.bisect_left(tb, s["t"])
        best = min((j for j in (i - 1, i) if 0 <= j < len(tb)), key=lambda j: abs(tb[j] - s["t"]), default=None)
        if best is None or abs(tb[best] - s["t"]) > tol:
            continue
        o = b["samples"][best]
        pairs += 1
        da = abs(s["alt"] - o["alt"])
        dp = S.haversine_mm(s["lat"], s["lon"], o["lat"], o["lon"])
        max_alt, max_pos = max(max_alt, da), max(max_pos, dp)
        alt_bad += da > th["c6_altitude_discrepancy_mm"]
        pos_bad += dp > th["c6_position_discrepancy_mm"]
    out = {"pairs": pairs, "max_altitude_diff_mm": max_alt, "max_position_diff_mm": max_pos,
           "altitude_pairs_beyond_tolerance": alt_bad, "position_pairs_beyond_tolerance": pos_bad}
    for key, bad in (("altitude", alt_bad), ("position", pos_bad)):
        if pairs < 20:
            out[key] = UNK
        else:
            out[key] = FAIL if bad * 1000 > pairs * th["c6_material_fraction_permille"] else SAT
    return out


def intra_bin_altitude(src: dict, th: dict) -> dict:
    """Sensor cross-check inside the onboard log: POS relative altitude against GPS, barometer and the
    EKF-origin altitude. A sustained difference is a flag (fault or edit), not proof of tampering."""
    if not src["samples"]:
        return {"state": UNK, "detail": "no position samples"}
    limit, hold_ms, home_alt = th["c6_gps_baro_discrepancy_mm"], 3_000, src["home_alt_msl_mm"]
    out = {"state": SAT, "checks": {}}
    refs = {"barometer": src["aux"].get("baro", []), "ekf_origin_altitude": src["aux"].get("origin_alt", [])}
    if home_alt is not None:
        refs["gps"] = [(t, a - home_alt) for t, a in src["aux"].get("gps_alt", [])]
    for name, series in refs.items():
        if len(series) < 10:
            continue
        times = [t for t, _ in series]
        worst = run_start = None
        longest = 0
        for s in S.armed_samples(src):
            i = bisect.bisect_left(times, s["t"])
            if i >= len(times):
                continue
            diff = abs(s["alt"] - series[i][1])
            if diff > limit:
                run_start = s["t"] if run_start is None else run_start
                longest = max(longest, s["t"] - run_start)
                worst = max(worst or 0, diff)
            else:
                run_start = None
        out["checks"][name] = {"max_difference_mm": worst or 0, "longest_run_ms": longest}
        if longest >= hold_ms:
            out["state"] = FAIL
            out["detail"] = (f"POS relative altitude differs from {name} by up to {(worst or 0) / 1000:.1f} m "
                             f"for {longest / 1000:.0f} s")
    return out


def coverage(samples: list[dict], arm: dict | None, disarm: dict | None, th: dict) -> dict:
    if not arm or not disarm:
        return _state(UNK, "arm or disarm event not present: the armed period cannot be placed")
    if not samples:
        return _state(FAIL, "no eligible records inside the armed period")
    points = [arm["t"]] + [s["t"] for s in samples] + [disarm["t"]]
    gaps = [(points[i], points[i + 1]) for i in range(len(points) - 1)
            if points[i + 1] - points[i] > max(th["c5_max_position_gap_ms"], 1500 if i in (0, len(points) - 2) else 0)]
    duration = max(1, disarm["t"] - arm["t"])
    uncovered = sum(b - a for a, b in gaps)
    result = {"coverage_permille": int(1000 * (1 - uncovered / duration)), "gaps": gaps[:20], "gap_count": len(gaps),
              "armed_duration_ms": duration}
    if gaps:
        return _state(FAIL, f"{len(gaps)} gap(s) totalling {uncovered / 1000:.1f} s inside the armed period", **result)
    return _state(SAT, "eligible records cover the whole armed period", **result)


def _breach(samples: list[dict], key: str, limit: int, margin: int, n: int) -> dict | None:
    run, best = [], None
    for s in samples:
        if s[key] is not None and s[key] > limit + margin:
            run.append(s)
            continue
        if len(run) >= n and (best is None or len(run) > best["samples"]):
            best = {"samples": len(run), "from_t": run[0]["t"], "to_t": run[-1]["t"], "peak": max(r[key] for r in run),
                    "from_utc": run[0].get("utc"), "to_utc": run[-1].get("utc")}
        run = []
    if len(run) >= n and (best is None or len(run) > best["samples"]):
        best = {"samples": len(run), "from_t": run[0]["t"], "to_t": run[-1]["t"], "peak": max(r[key] for r in run),
                "from_utc": run[0].get("utc"), "to_utc": run[-1].get("utc")}
    return best


# ---------------------------------------------------------------- main entry
def decide(flight_dir, policy: dict, verification: dict | None, variant: str = "B3",
           bin_path: str | Path | None = None, *, evaluation_profile: str = "operational") -> dict:
    """Trust states and per-rule decisions for one flight and one variant."""
    cfg, th, rules = VARIANTS[variant], policy["thresholds"], policy["rules"]
    d = Path(flight_dir)
    ver = verification or {"policy": {"bound_to_run": False}, "segments": [], "findings": []}
    local_core = evaluation_profile == PROFILE
    if evaluation_profile not in ("operational", PROFILE) or local_core != (ver.get("profile") == PROFILE):
        raise ValueError("Verification/evaluation profile mismatch")
    result_field, accepted = ("local_result", LOCAL_OK) if local_core else ("result", "VERIFIED")
    def segment_ok(segment):
        return segment.get(result_field) == accepted
    doc = {"schema": "droneguard.decision/0.4.0-a5", "flight_id": d.name, "variant": variant,
           "variant_label": cfg["label"], "policy_hash": policy_hash(policy), "rules": {}, "trust_state": {},
           "alerts": sorted({f["code"] for f in ver.get("findings", [])})}
    if local_core:
        doc["schema"] = "droneguard.rev7.core_decision/1"
        doc["flight_id"] = ver.get("flight_id", d.name)
        doc["evaluation_profile"] = PROFILE
        doc["remote_receipt_eligibility"] = False
    clock = (ver.get("policy") or {}).get("clock") or {"mode": "unknown", "declared_offset_s": 0}
    doc["clock"] = clock
    if not ver["policy"].get("bound_to_run") or (local_core and ver["policy"].get("policy_hash") != policy_hash(policy)):
        for rule in ("altitude", "geofence", "operating_time"):
            doc["rules"][rule] = {"outcome": "Inconclusive", "reason_code": "POLICY_NOT_TRUSTED",
                                  "reason": "The signed mission policy or its binding to this run could not be verified."}
        doc["mission"] = "Inconclusive"
        return doc

    # ---- load sources through the integrity gate -------------------------
    seg_results = {s["segment_id"]: s for s in ver["segments"] if not local_core or isinstance(s.get("segment_id"), str)}
    tel_segs = {k: v for k, v in seg_results.items() if v["source"] == "telemetry"}
    bin_seg = next((v for v in seg_results.values() if v["source"] == "onboard_bin"), None)
    verified = {k for k, v in tel_segs.items() if segment_ok(v)}
    # P4: whether frames need a valid MAVLink signature comes from the custodian-signed run authorisation
    # as verified by C4. The unsigned metadata/recording_session.json is not consulted.
    signing = signing_requirement(ver["policy"].get("evidence_link"))
    signing["applied"] = bool(cfg["integrity"] and signing["required"])
    srcs: dict[str, dict] = {}
    if "telemetry" in cfg["sources"]:
        srcs["telemetry"] = S.load_telemetry(d, th, verified if cfg["integrity"] else None, signing["applied"])
    if bin_path is None:
        found = sorted((d / "raw" / "onboard").glob("*.BIN"))
        bin_path = found[0] if found else None
    if local_core:
        # Bind the exact file decoded to its own signed commitment, not another BIN's.
        if bin_path is not None:
            path = Path(bin_path).resolve()
            root = d.resolve() / "raw" / "onboard"
            if path.parent != root:
                raise ValueError("BIN must be inside this evidence bundle")
            bin_seg = seg_results.get(f"onboard/{path.name}")
            if bin_seg and bin_seg.get("source") != "onboard_bin":
                bin_seg = None
        else:
            bin_seg = None
        # Still expose the source for B0/B2, but never parse a rejected BIN in B1/B3.
        if cfg["integrity"] and (bin_seg is None or not segment_ok(bin_seg)):
            bin_path = None
    srcs["onboard_bin"] = S.load_bin(bin_path, th)

    # P5: "above Home" and "from Home" refer to the Home in the signed run authorisation. Distances are
    # measured from it in every variant (same reference for the same rule). Whether a source's own idea
    # of Home agrees with it is a trust gate and belongs to the "other" switch (B3).
    auth_home = S.valid_home(ver["policy"].get("home"))
    home_source = "run_authorisation" if auth_home else "observed_legacy"
    if auth_home:
        for src in srcs.values():
            S.apply_authorised_home(src, auth_home)
    doc["home_reference"] = {
        "source": home_source, "authorised": auth_home,
        "official_evaluation": "eligible" if auth_home else
        "not eligible: this run was authorised without a Home (before P5); distances use the Home the evidence reports"}

    # ---- trust states ----------------------------------------------------
    trust = doc["trust_state"]

    gazebo_clock = (
        variant == "B3"
        and clock.get("mode") == "simulation"
        and clock.get("reference") == "gazebo"
    )

    if gazebo_clock:
        trust["clock"] = assess_clock(
            d,
            clock,
            ver["segments"],
            th["c5_clock_offset_tolerance_ms"],
            expected_session_id=ver.get("session", {}).get("session_id"),
            **({"local_only": True, "expected_flight_id": ver.get("flight_id")} if local_core else {})
        )

        if (
            not ver.get("session", {}).get("local_final" if local_core else "complete")
            or not ver.get("session", {}).get("session_id")
        ):
            trust["clock"] = _state(
                UNK,
                "Local checkpoint tail is unconfirmed" if local_core else "Session chain is incomplete"
            )
    for name, src in srcs.items():
        t = trust[name] = {"present": src["present"], "notes": src["notes"], "counts": src["counts"]}
        t["home_reference"] = S.home_reference(src, auth_home)
        if name == "telemetry":
            t["signature_requirement"] = signing
            failed = {k: v.get(result_field, "UNKNOWN") for k, v in tel_segs.items() if not segment_ok(v)}
            if not tel_segs:
                t["integrity"] = _state(UNK, "no local signed checkpoint covers telemetry" if local_core else "no anchored checkpoint covers the telemetry segments")
            elif failed:
                t["integrity"] = _state(FAIL, f"{len(failed)} of {len(tel_segs)} segments are not verified; "
                                        "those segments are excluded", scope=failed)
            else:
                t["integrity"] = _state(SAT, f"all {len(tel_segs)} segments match their locally signed digests" if local_core else f"all {len(tel_segs)} segments match their anchored digests")
            # scoped (A4 Table C2): only the segments that hold the arm and disarm events matter for timing
            events = {src[k]["seg"] for k in ("arm", "disarm") if src[k] and src[k].get("seg")}
            late = {} if local_core else {k: v["anchoring"] for k, v in tel_segs.items() if v["anchoring"] != "on_time" and k in events}
            if not local_core:
                t["late_segments"] = {k: v["anchoring"] for k, v in tel_segs.items() if v["anchoring"] != "on_time"}
            off, rxv = src["clock_offset_ms"], src["aux"].get("rx_minus_vehicle_ms", [])
            declared = clock.get("declared_offset_s", 0) * 1000
            if gazebo_clock:
                assessment = trust["clock"]

                if assessment["state"] != SAT:
                    t["collection_time"] = assessment

                elif off is None or not rxv:
                    t["collection_time"] = _state(
                        UNK,
                        "No eligible vehicle clock mapping"
                    )

                elif not tel_segs or (not local_core and late):
                    t["collection_time"] = _state(
                        UNK,
                        "Armed interval evidence missing" if local_core else "Armed interval evidence not anchored on time"
                    )

                else:
                    arm = src.get("arm") or {}
                    disarm = src.get("disarm") or {}

                    clock_coverage = assess_armed_coverage(
                        assessment.get("matched_times", []),
                        arm.get("rx_mono_ms"),
                        disarm.get("rx_mono_ms"),
                        max_gap_ms=3000
                    )

                    t["clock_coverage"] = clock_coverage

                    # D7: the coverage result decides. Every earlier requirement of this branch
                    # still has to hold (session complete, clock evidence Satisfied, vehicle clock
                    # mapping present, arm/disarm segments anchored on time).
                    if clock_coverage["state"] == SAT:
                        t["collection_time"] = _state(
                            SAT,
                            ("vehicle clock agrees with the authorised Gazebo clock over the armed interval; "
                             "local simulation-time mapping only, not independent wall-clock capture time" if local_core else
                             "vehicle clock agrees with the authorised Gazebo clock, matched timing "
                             "evidence covers the armed interval, and the segments holding the arm "
                             "and disarm events are bounded by on-time chained receipts"),
                            coverage=clock_coverage
                        )
                    else:
                        t["collection_time"] = _state(
                            UNK,
                            "clock evidence does not cover the armed interval: "
                            + clock_coverage["reason"],
                            coverage=clock_coverage
                        )

            elif off is None or not rxv:
                t["collection_time"] = _state(UNK, "no SYSTEM_TIME reference in eligible telemetry")
            else:
                observed = -sorted(rxv)[len(rxv) // 2]
                t["observed_clock_offset_ms"], t["declared_clock_offset_ms"] = observed, declared
                if abs(observed - declared) > th["c5_clock_offset_tolerance_ms"] or \
                        max(rxv) - min(rxv) > th["c5_clock_offset_tolerance_ms"]:
                    t["collection_time"] = _state(FAIL, "vehicle clock is inconsistent with the collector clock and "
                                                  f"the declared offset (observed {observed} ms, declared {declared} ms)")
                elif local_core:
                    t["collection_time"] = _state(UNK, "clock agreement alone does not establish independent capture time; "
                                                  "no approved receipt-independent real-time reference")
                elif late or not tel_segs:
                    t["collection_time"] = _state(UNK, "checkpoint(s) anchored late, after reconnection or not at all: "
                                                  "the receipt only bounds existence from receipt time", scope=late)
                else:
                    t["collection_time"] = _state(SAT, "vehicle clock agrees with the collector clock and the declared "
                                                  "offset; the segments holding the arm and disarm events are "
                                                  "bounded by on-time chained receipts")
        else:
            if local_core and bin_seg is not None and not segment_ok(bin_seg):
                t["integrity"] = _state(FAIL, f"onboard log is {bin_seg.get(result_field, 'UNKNOWN')}")
            elif not src["present"]:
                t["integrity"] = _state(UNK, "onboard log not present or excluded" if local_core else "onboard log not present")
            elif bin_seg is None:
                t["integrity"] = _state(UNK, "onboard log is not listed in a local signed checkpoint" if local_core else
                                        "onboard log is not listed in any anchored checkpoint")
            elif segment_ok(bin_seg):
                t["integrity"] = _state(SAT, "matches the digest committed after disarm (first commitment is "
                                        "post-flight: changes before that commitment are not covered)")
            else:
                t["integrity"] = _state(FAIL, f"onboard log is {bin_seg.get(result_field, 'UNKNOWN')}")
            tel = srcs.get("telemetry")
            if src["clock_offset_ms"] is None:
                t["collection_time"] = _state(UNK, "no GPS time in the onboard log")
            elif tel and tel["clock_offset_ms"] is not None and \
                    abs(tel["clock_offset_ms"] - src["clock_offset_ms"]) <= th["c5_clock_offset_tolerance_ms"] and \
                    trust.get("telemetry", {}).get("collection_time", {}).get("state") == SAT:
                t["collection_time"] = _state(SAT, "log clock mapping agrees with local authorised simulation-time mapping" if local_core else "log clock mapping agrees with the anchored telemetry mapping")
            else:
                t["collection_time"] = _state(UNK, "controller clock in a post-flight log is not independently bounded")
            t["sensor_cross_check"] = intra_bin_altitude(src, th)
        armed = S.armed_samples(src)
        t["armed_period"] = {"arm": src["arm"], "disarm": src["disarm"], "samples": len(armed)}
        for dim, key in (("measurement_quality_altitude", "q_alt"), ("measurement_quality_position", "q_pos")):
            good = sum(1 for s in armed if s[key] and s["plausible"])
            if not armed:
                t[dim] = _state(UNK, "no samples in the armed period")
            elif good == 0:
                t[dim] = _state(UNK, "estimator / fix status missing or stale for every sample")
            elif good * 1000 >= len(armed) * 990:
                t[dim] = _state(SAT, f"{good}/{len(armed)} samples have a valid estimate and plausible motion")
            else:
                t[dim] = _state(FAIL, f"{len(armed) - good}/{len(armed)} samples fail quality or plausibility; excluded")

    consistency = None
    if cfg["crosslog"] and "telemetry" in srcs and srcs["telemetry"]["samples"] and srcs["onboard_bin"]["samples"]:
        consistency = pair_consistency(srcs["telemetry"], srcs["onboard_bin"], th)
    trust["cross_source"] = consistency or {"altitude": UNK, "position": UNK, "pairs": 0,
                                            "note": "not evaluated in this variant or insufficient overlap"}

    # ---- per-rule decisions ---------------------------------------------
    def eligible(name: str, rule: str):
        """(samples, exclusion reason) for a source and rule under this variant's gates."""
        src, t = srcs[name], trust[name]
        if not src["present"] or not src["samples"]:
            return None, "source not available"
        if cfg["integrity"] and name == "onboard_bin" and t["integrity"]["state"] != SAT:
            return None, f"integrity {t['integrity']['state']}: {t['integrity']['reason']}"
        if cfg["integrity"] and name == "telemetry" and not tel_segs:
            return None, "integrity Unknown: no local commitment" if local_core else "integrity Unknown: telemetry is unanchored"
        if cfg["crosslog"] and name == "onboard_bin" and rule == "altitude" and \
                t.get("sensor_cross_check", {}).get("state") == FAIL:
            return None, "sensor inconsistency inside the log: " + t["sensor_cross_check"]["detail"]
        if cfg["other"] and auth_home:
            hr = t["home_reference"]
            if (hr["vertical_ok"] if rule == "altitude" else hr["horizontal_ok"]) is not True:
                return None, f"home reference {hr['state']}: {hr['reason']}"
        samples = S.breach_samples(src)
        if cfg["other"]:
            key = "q_alt" if rule == "altitude" else "q_pos"
            samples = [s for s in samples if s[key] and s["plausible"]]
        return samples, None

    n_min = th["breach_min_consecutive_samples"]
    for rule, key, limit, margin, unit in (("altitude", "alt", rules["altitude"]["limit_mm"], rules["altitude"]["margin_mm"], "m"),
                                           ("geofence", "dist", rules["geofence"]["radius_mm"], rules["geofence"]["margin_mm"], "m")):
        used, excluded, breaches, peaks, cov = [], [], [], {}, {}
        for name in srcs:
            samples, why = eligible(name, rule)
            if samples is None:
                excluded.append({"source": name, "why": why})
                continue
            if rule == "geofence" and srcs[name]["home"] is None and not auth_home:
                excluded.append({"source": name, "why": "Home position not recorded"})
                continue
            used.append(name)
            cov[name] = coverage(samples, srcs[name]["arm"], srcs[name]["disarm"], th)
            peaks[name] = max((s[key] for s in samples if s[key] is not None), default=None)
            b = _breach(samples, key, limit, margin, n_min)
            if b:
                breaches.append(dict(b, source=name))
        r = {"rule_definition": f"{'relative altitude above Home' if rule == 'altitude' else 'distance from Home'} "
                                f"<= {limit / 1000:.0f} {unit} (margin {margin / 1000:.1f} {unit})",
             "limit_mm": limit, "margin_mm": margin, "sources_used": used, "sources_excluded": excluded,
             "max_measured_mm": peaks, "coverage": cov,
             ("reference_source" if rule == "altitude" else "center_source"): home_source}
        dim = "altitude" if rule == "altitude" else "position"
        conflict = cfg["crosslog"] and consistency and consistency[dim] == FAIL and len(used) == 2
        if conflict:
            r.update(outcome="Inconclusive", reason_code="SOURCE_CONFLICT",
                     reason=f"Eligible sources disagree on {dim} beyond the tolerance "
                            f"(max difference {consistency['max_' + dim + '_diff_mm'] / 1000:.1f} m) and the "
                            "conflict is unresolved.")
        elif breaches:
            b = max(breaches, key=lambda x: x["peak"])
            r.update(outcome="Violation", reason_code="RULE_BREACH_CONFIRMED", violation_interval=b,
                     reason=f"Eligible {b['source']} evidence shows {b['peak'] / 1000:.1f} {unit}, above the "
                            f"{limit / 1000:.0f} {unit} limit by {(b['peak'] - limit) / 1000:.1f} {unit} "
                            f"({b['samples']} consecutive samples).")
        elif not used:
            code = "INTEGRITY_FAILED" if any("integrity" in e["why"] for e in excluded) else \
                "HOME_REFERENCE_MISMATCH" if any(e["why"].startswith("home reference") for e in excluded) else \
                "INSUFFICIENT_EVIDENCE"
            r.update(outcome="Inconclusive", reason_code=code,
                     reason="No eligible evidence for this rule: " + "; ".join(f"{e['source']} - {e['why']}" for e in excluded))
        elif all(p is None for p in peaks.values()):
            r.update(outcome="Inconclusive", reason_code="INSUFFICIENT_EVIDENCE",
                     reason="The eligible sources contain no usable measurement for this rule.")
        else:
            within = all(p is None or p <= limit for p in peaks.values())
            covered = [n for n in used if cov[n]["state"] == SAT] if cfg["other"] else used
            local_tail_unknown = local_core and cfg["other"] and not ver.get("session", {}).get("local_final")
            if within and covered and local_tail_unknown:
                r.update(outcome="Inconclusive", reason_code="COVERAGE_INSUFFICIENT",
                         reason="Local signed checkpoint tail is unconfirmed; complete coverage cannot be established.")
            elif within and covered:
                r.update(outcome="Compliant", reason_code="REQUIREMENTS_SATISFIED",
                         reason=f"Eligible evidence ({', '.join(covered)}) covers the whole armed period and the "
                                f"maximum is {max(p for p in peaks.values() if p is not None) / 1000:.1f} {unit}, inside the limit.")
            elif not within:
                r.update(outcome="Inconclusive", reason_code="WITHIN_MARGIN",
                         reason="A value lies between the limit and the limit plus margin: neither compliance nor a "
                                "breach is established.")
            else:
                r.update(outcome="Inconclusive", reason_code="COVERAGE_INSUFFICIENT",
                         reason="No breach in the eligible records, but they do not cover the whole armed period: "
                                + "; ".join(f"{n}: {cov[n]['reason']}" for n in used))
        doc["rules"][rule] = r

    # operating time
    rule, prec = rules["operating_time"], rules["operating_time"]["precision_s"] * 1000
    used, excluded, intervals = [], [], {}
    for name, src in srcs.items():
        t = trust[name]
        why = None
        if not src["present"]:
            why = "source not available"
        elif cfg["integrity"] and ((name == "onboard_bin" and t["integrity"]["state"] != SAT)
                                   or (name == "telemetry" and not tel_segs)):
            why = f"integrity {t['integrity']['state']}"
        elif not src["arm"] or not src["disarm"] or src["arm"].get("utc") is None or src["disarm"].get("utc") is None:
            why = "arm / disarm event or clock mapping not present"
        elif cfg["other"] and t["collection_time"]["state"] != SAT:
            why = f"collection time {t['collection_time']['state']}: {t['collection_time']['reason']}"
        if why:
            excluded.append({"source": name, "why": why})
        else:
            used.append(name)
            intervals[name] = (src["arm"]["utc"], src["disarm"]["utc"])
    r = {"rule_definition": f"whole armed period inside {rule['start_local']}-{rule['end_local']} {rule['tz']} "
                            f"(start inclusive, end exclusive; {rule['precision_s']} s precision)",
         "clock": "simulation clock (declared offset)" if clock.get("mode") == "simulation" else "real time",
         "sources_used": used, "sources_excluded": excluded, "armed_interval_utc_ms": intervals}
    if not used:
        code = "INTEGRITY_FAILED" if any("integrity" in e["why"] for e in excluded) else "INSUFFICIENT_EVIDENCE"
        r.update(outcome="Inconclusive", reason_code=code,
                 reason="No eligible evidence fixes the armed period in time: "
                        + "; ".join(f"{e['source']} - {e['why']}" for e in excluded))
    else:
        spans = list(intervals.values())
        if cfg["crosslog"] and len(spans) == 2 and (abs(spans[0][0] - spans[1][0]) > prec or abs(spans[0][1] - spans[1][1]) > prec):
            r.update(outcome="Inconclusive", reason_code="SOURCE_CONFLICT",
                     reason="Eligible sources disagree on the armed period by more than the rule precision.")
        else:
            start, end = min(s[0] for s in spans), max(s[1] for s in spans)
            w = window_check(policy, start, end)
            r["measured"] = w
            edge = window_check(policy, start - prec, end + prec)
            if not w["inside"] and w["outside_by_ms"] > prec:
                r.update(outcome="Violation", reason_code="RULE_BREACH_CONFIRMED",
                         reason=f"The armed period {w['start_local']} to {w['end_local']} is outside the permitted "
                                f"window {w['window_local']} by {w['outside_by_ms'] / 1000:.0f} s.")
            elif w["inside"] and edge["inside"]:
                r.update(outcome="Compliant", reason_code="REQUIREMENTS_SATISFIED",
                         reason=f"The armed period {w['start_local']} to {w['end_local']} is inside the permitted "
                                f"window {w['window_local']}.")
            else:
                r.update(outcome="Inconclusive", reason_code="TIME_PRECISION",
                         reason="The armed period is within the rule's time precision of a window boundary.")
    doc["rules"]["operating_time"] = r
    outcomes = [x["outcome"] for x in doc["rules"].values()]
    doc["mission"] = "Violation" if "Violation" in outcomes else "Compliant" if all(o == "Compliant" for o in outcomes) \
        else "Inconclusive"
    return doc
