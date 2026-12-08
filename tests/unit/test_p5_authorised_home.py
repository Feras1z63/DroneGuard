"""P5 - altitude and geofence refer to the Home in the signed run authorisation.

Before P5, Home was whatever the evidence reported (HOME_POSITION in telemetry, ORGN in the onboard
log). A source carrying another Home moved the geofence centre and the altitude reference with it.
Acceptance tests P5-T1..T13 on synthetic evidence (temporary folders, real loader and engine).
"""
import json

import pytest

from droneguard.collection.recorder import Recorder
from droneguard.core import keys as K
from droneguard.core import policy as P
from droneguard.decisions.engine import decide
from droneguard.trust import sources as S
from synthetic import HOME, flight, second_source, shifted, verification
from test_integrity import Rig

POLICY = P.default_policy()
TH = POLICY["thresholds"]
TOL_H, TOL_V = P.HOME_TOLERANCE["horizontal_tolerance_mm"], P.HOME_TOLERANCE["vertical_tolerance_mm"]


def run(tmp_path, monkeypatch, variant="B3", *, onboard_kw=None, ver_kw=None, **kw):
    d, segs = flight(tmp_path, **kw)
    if onboard_kw is not None:
        stand_in = second_source(tmp_path, TH, **onboard_kw)
        monkeypatch.setattr(S, "load_bin", lambda path, thresholds: stand_in)
    return decide(d, POLICY, verification(segs, onboard=onboard_kw is not None, **(ver_kw or {})), variant)


def rule(doc, name):
    r = doc["rules"][name]
    return r["outcome"], r["reason_code"]


# a flight that really leaves the 150 m fence around the authorised Home (to 180 m east) ...
OUT_EAST = dict(east_mm=lambda i: 180_000 if 10 <= i < 45 else 20_000)
# ... while reporting a Home 60 m east of the authorised one, so that it stays within 150 m of *that* Home
HOME_60M_EAST = shifted(HOME, east_mm=60_000)
# a flight that really climbs to 150 m while reporting a Home altitude 40 m too high (relative altitude reads 110 m)
CLIMB_150 = dict(alt_mm=lambda i: 150_000 if 10 <= i < 45 else 30_000)
HOME_40M_UP = shifted(HOME, up_mm=40_000)


def test_t1_reported_home_within_tolerance(tmp_path, monkeypatch):
    doc = run(tmp_path, monkeypatch, reported_home=shifted(HOME, north_mm=300, up_mm=200), onboard_kw={})
    hr = doc["trust_state"]["telemetry"]["home_reference"]
    assert hr["state"] == "Satisfied" and hr["horizontal_ok"] is True and hr["vertical_ok"] is True
    assert 250 <= hr["horizontal_error_mm"] <= 350 and hr["vertical_error_mm"] == 200
    assert doc["rules"]["geofence"]["center_source"] == doc["rules"]["altitude"]["reference_source"] == "run_authorisation"
    assert doc["home_reference"]["source"] == "run_authorisation" and doc["home_reference"]["official_evaluation"] == "eligible"
    assert rule(doc, "altitude")[0] == rule(doc, "geofence")[0] == "Compliant"


def test_t2_shifted_home_in_telemetry_cannot_hide_a_geofence_breach(tmp_path, monkeypatch):
    kw = dict(reported_home=HOME_60M_EAST, **OUT_EAST)
    legacy = run(tmp_path / "legacy", monkeypatch, ver_kw={"home": None}, **kw)
    assert rule(legacy, "geofence") == ("Compliant", "REQUIREMENTS_SATISFIED")          # the defect: a false Compliant
    assert legacy["rules"]["geofence"]["max_measured_mm"]["telemetry"] < 150_000
    doc = run(tmp_path / "p5", monkeypatch, **kw)
    assert doc["rules"]["geofence"]["sources_used"] == [] and rule(doc, "geofence") == ("Inconclusive", "HOME_REFERENCE_MISMATCH")
    hr = doc["trust_state"]["telemetry"]["home_reference"]
    assert hr["state"] == "Failed" and hr["horizontal_ok"] is False and 59_000 < hr["horizontal_error_mm"] < 61_000
    assert rule(doc, "altitude")[0] == "Compliant"                                      # vertical axis is fine: R1 unaffected


def test_t3_shifted_home_in_the_onboard_log_excludes_only_that_source(tmp_path, monkeypatch):
    doc = run(tmp_path, monkeypatch, onboard_kw={"reported_home": HOME_60M_EAST})
    assert doc["rules"]["geofence"]["sources_used"] == ["telemetry"]
    excluded = doc["rules"]["geofence"]["sources_excluded"]
    assert [e["source"] for e in excluded] == ["onboard_bin"] and excluded[0]["why"].startswith("home reference Failed")
    assert rule(doc, "geofence")[0] == "Compliant"


def test_t4_both_sources_shifted_consistently(tmp_path, monkeypatch):
    kw = dict(reported_home=HOME_60M_EAST, **OUT_EAST)
    doc = run(tmp_path, monkeypatch, onboard_kw=dict(kw), **kw)
    assert rule(doc, "geofence") == ("Inconclusive", "HOME_REFERENCE_MISMATCH")
    assert doc["trust_state"]["cross_source"]["position"] == "Satisfied"     # the sources agree with each other
    assert doc["mission"] == "Inconclusive"


def test_t5_vertical_mismatch_excludes_the_source_from_altitude_only(tmp_path, monkeypatch):
    doc = run(tmp_path, monkeypatch, reported_home=HOME_40M_UP, onboard_kw=dict(CLIMB_150), **CLIMB_150)
    hr = doc["trust_state"]["telemetry"]["home_reference"]
    assert hr["vertical_ok"] is False and hr["horizontal_ok"] is True and hr["vertical_error_mm"] == 40_000
    assert doc["rules"]["altitude"]["sources_used"] == ["onboard_bin"]
    assert rule(doc, "altitude") == ("Violation", "RULE_BREACH_CONFIRMED")   # the eligible source shows the breach
    assert doc["rules"]["geofence"]["sources_used"] == ["telemetry", "onboard_bin"]


def test_t6_vertical_mismatch_in_every_source(tmp_path, monkeypatch):
    kw = dict(reported_home=HOME_40M_UP, **CLIMB_150)
    legacy = run(tmp_path / "legacy", monkeypatch, onboard_kw=dict(kw), ver_kw={"home": None}, **kw)
    assert rule(legacy, "altitude") == ("Compliant", "REQUIREMENTS_SATISFIED")          # the defect: 150 m flown, 110 m reported
    doc = run(tmp_path / "p5", monkeypatch, onboard_kw=dict(kw), **kw)
    assert rule(doc, "altitude") == ("Inconclusive", "HOME_REFERENCE_MISMATCH")
    assert rule(doc, "geofence")[0] == "Compliant"


def test_t7_home_taken_at_arming_is_checked_like_any_reported_home(tmp_path, monkeypatch):
    doc = run(tmp_path, monkeypatch, home_message=False)
    hr = doc["trust_state"]["telemetry"]["home_reference"]
    assert hr["horizontal_ok"] is True and hr["vertical_ok"] is None and hr["state"] == "Unknown"
    assert rule(doc, "geofence")[0] == "Compliant"
    assert rule(doc, "altitude") == ("Inconclusive", "HOME_REFERENCE_MISMATCH")   # altitude reference cannot be checked


def test_t9_run_authorised_without_a_home_keeps_the_earlier_behaviour_and_says_so(tmp_path, monkeypatch):
    doc = run(tmp_path, monkeypatch, onboard_kw={}, ver_kw={"home": None})
    assert doc["home_reference"]["source"] == "observed_legacy" and doc["home_reference"]["authorised"] is None
    assert doc["home_reference"]["official_evaluation"].startswith("not eligible")
    assert doc["rules"]["geofence"]["center_source"] == doc["rules"]["altitude"]["reference_source"] == "observed_legacy"
    assert doc["trust_state"]["telemetry"]["home_reference"]["state"] == "Unknown"
    assert [rule(doc, r)[0] for r in ("altitude", "geofence", "operating_time")] == ["Compliant"] * 3


@pytest.mark.parametrize("malformed", [{}, {"lat_e7": 1.5, "lon_e7": 2, "alt_msl_mm": 3}, "home", dict(HOME)])
def test_a_malformed_home_object_is_not_used(malformed):
    assert S.valid_home(malformed) is None                          # dict(HOME) lacks the tolerances
    assert S.valid_home(dict(HOME, **P.HOME_TOLERANCE)) is not None


def test_t10_tolerance_is_inclusive_and_one_millimetre_more_fails():
    assert S.judge_home(TOL_H, TOL_V, TOL_H, TOL_V) == (True, True)
    assert S.judge_home(TOL_H + 1, TOL_V, TOL_H, TOL_V) == (False, True)
    assert S.judge_home(TOL_H, TOL_V + 1, TOL_H, TOL_V) == (True, False)
    assert S.judge_home(0, -TOL_V, TOL_H, TOL_V) == (True, True) and S.judge_home(0, -TOL_V - 1, TOL_H, TOL_V) == (True, False)
    assert S.judge_home(None, None, TOL_H, TOL_V) == (None, None)


@pytest.mark.parametrize("up_mm,ok", [(TOL_V, True), (TOL_V + 1, False), (-TOL_V, True), (-TOL_V - 1, False)])
def test_t10_vertical_boundary_through_the_engine(tmp_path, monkeypatch, up_mm, ok):
    doc = run(tmp_path, monkeypatch, reported_home=shifted(HOME, up_mm=up_mm))
    assert doc["trust_state"]["telemetry"]["home_reference"]["vertical_ok"] is ok
    assert (doc["rules"]["altitude"]["sources_used"] == ["telemetry"]) is ok


def test_t11_a_real_breach_with_a_correct_home_is_a_violation(tmp_path, monkeypatch):
    doc = run(tmp_path, monkeypatch, onboard_kw=dict(OUT_EAST), **OUT_EAST)
    assert rule(doc, "geofence") == ("Violation", "RULE_BREACH_CONFIRMED")
    assert 179_000 < doc["rules"]["geofence"]["max_measured_mm"]["telemetry"] < 181_000


@pytest.mark.parametrize("variant", ["B0", "B1", "B2"])
def test_distance_uses_the_authorised_home_in_every_variant_but_the_gate_is_b3_only(tmp_path, monkeypatch, variant):
    """Same reference for the same rule in all variants; the Home agreement check is an 'other' trust gate."""
    doc = run(tmp_path, monkeypatch, variant, reported_home=HOME_60M_EAST, **OUT_EAST)
    assert doc["rules"]["geofence"]["center_source"] == "run_authorisation"
    assert doc["rules"]["geofence"]["sources_used"] == ["telemetry"]                    # not gated outside B3
    assert rule(doc, "geofence") == ("Violation", "RULE_BREACH_CONFIRMED")              # measured from the authorised Home
    assert doc["trust_state"]["telemetry"]["home_reference"]["state"] == "Failed"       # reported, not applied


# ---------------------------------------------------------------- the signed document, C4, orchestrator, live
def test_authorised_home_is_built_from_the_configured_launch_point():
    home = P.authorised_home("-35.363261,149.165230,584,353")
    assert home == {"lat_e7": -353632610, "lon_e7": 1491652300, "alt_msl_mm": 584000, **P.HOME_TOLERANCE}
    assert P.HOME_TOLERANCE == {"horizontal_tolerance_mm": 1000, "vertical_tolerance_mm": 500}
    for bad in ("", "here", "1,2", "91,0,0", "0,181,0"):
        with pytest.raises(ValueError):
            P.authorised_home(bad)
    with pytest.raises(ValueError):
        P.check_home(dict(home, vertical_tolerance_mm=0))
    with pytest.raises(ValueError):
        P.check_home(dict(home, lat_e7=-35.36))                       # floats are not canonical


def test_t8_run_authorisation_carries_the_home_and_c4_exposes_it_only_when_valid(tmp_path):
    rig = Rig(tmp_path)
    home = P.authorised_home(rig.cfg.home_location)
    auth = P.run_authorisation(rig.m.custodian, flight_id=rig.flight, policy=rig.m.policy,
                               collector_key_id=rig.m.collector.key_id, clock_mode="real", declared_offset_s=0,
                               now_ms=rig.clock(), home=home)
    assert auth["payload"]["home"] == home
    rig.anchored(1)
    path = rig.dir / "metadata" / "run_authorisation.json"
    path.write_text(json.dumps(auth))
    assert rig.verify()["policy"]["home"] == home
    edited = json.loads(path.read_text())
    edited["payload"]["home"]["lon_e7"] += 6500                       # move the authorised Home about 60 m
    path.write_text(json.dumps(edited))
    v = rig.verify()
    assert v["policy"]["home"] is None and v["policy"]["bound_to_run"] is False
    doc = decide(rig.dir, rig.m.policy, v, "B3")
    assert {r["reason_code"] for r in doc["rules"].values()} == {"POLICY_NOT_TRUSTED"}
    path.write_text(json.dumps(K.SigningKey.generate().sign(edited["payload"])))     # re-signed by another key
    assert rig.verify()["policy"]["home"] is None


def test_t12_live_distance_is_measured_from_the_authorised_home(tmp_path):
    rig = Rig(tmp_path)
    rec = Recorder(cfg=rig.cfg, flight_id=rig.flight, session_id=rig.session, flight_dir=rig.dir, secret=None,
                   bus=rig.bus, checkpointer=rig.cp)
    forged = shifted(HOME, east_mm=60_000)
    position = shifted(HOME, east_mm=180_000)
    meta = {"rx_utc_ms": 1, "rx_mono_ms": 1, "i": 0}
    fix = {"lat": position["lat_e7"], "lon": position["lon_e7"], "relative_alt": 30_000, "alt": 614_000,
           "vx": 0, "vy": 0, "vz": 0, "hdg": 0, "time_boot_ms": 1000}
    rec._update_live("HOME_POSITION", {"latitude": forged["lat_e7"], "longitude": forged["lon_e7"],
                                       "altitude": forged["alt_msl_mm"]}, meta, "valid")
    rec._update_live("GLOBAL_POSITION_INT", fix, meta, "valid")
    assert 119_000 < rec.live["dist_home_mm"] < 121_000 and rec.live["dist_home_reference"] == "reported"   # before P5
    rec.authorised_home = (HOME["lat_e7"], HOME["lon_e7"])
    rec._update_live("GLOBAL_POSITION_INT", fix, meta, "valid")
    assert 179_000 < rec.live["dist_home_mm"] < 181_000 and rec.live["dist_home_reference"] == "run_authorisation"


def test_no_live_distance_before_the_vehicle_has_a_position(tmp_path):
    """Before the estimator has an origin the autopilot reports latitude 0, longitude 0. Measured from the
    authorised Home that is thousands of kilometres and raised a false live geofence alert at start-up."""
    rig = Rig(tmp_path)
    rec = Recorder(cfg=rig.cfg, flight_id=rig.flight, session_id=rig.session, flight_dir=rig.dir, secret=None,
                   bus=rig.bus, checkpointer=rig.cp)
    rec.authorised_home = (HOME["lat_e7"], HOME["lon_e7"])
    meta = {"rx_utc_ms": 1, "rx_mono_ms": 1, "i": 0}
    nowhere = {"lat": 0, "lon": 0, "relative_alt": 0, "alt": 0, "vx": 0, "vy": 0, "vz": 0, "hdg": 0, "time_boot_ms": 1000}
    rec._update_live("GLOBAL_POSITION_INT", nowhere, meta, "valid")
    assert rec.live["dist_home_mm"] is None
    rec._update_live("HOME_POSITION", {"latitude": HOME["lat_e7"], "longitude": HOME["lon_e7"],
                                       "altitude": HOME["alt_msl_mm"]}, meta, "valid")
    rec._update_live("GLOBAL_POSITION_INT", {**nowhere, "lat": HOME["lat_e7"], "lon": HOME["lon_e7"]}, meta, "valid")
    assert rec.live["dist_home_mm"] == 0 and rec.live["dist_home_reference"] == "run_authorisation"
