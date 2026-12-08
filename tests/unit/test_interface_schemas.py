"""Interface schemas (interfaces/v0.4.0-a5): the documents the code writes conform, and the schemas
refuse the values that are not part of the contract (unknown codes, missing bindings).
"""
import copy
import importlib.util
import json
import re
from pathlib import Path

import pytest

from droneguard.app import pipeline
from droneguard.core import policy as P
from droneguard.core.build import build_identity
from droneguard.decisions.engine import OUTCOMES, REASON_CODES, VARIANTS, decide
from droneguard.integrity import verify as C4
from droneguard.server import app as SERVER
from droneguard.trust import sources as S
from synthetic import HOME, flight, second_source, shifted, verification
from test_d6_d8_d9 import FlightRig
from test_integrity import Rig

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "interfaces" / "v0.4.0-a5"


def module(name):
    spec = importlib.util.spec_from_file_location(f"dg_interface_{name}", FOLDER / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


V, BUILD = module("validate"), module("build_schemas")


def conforms(document, name):
    found = V.errors(document, V.load(name))
    assert not found, found
    return True


def refused(document, name, fragment):
    found = V.errors(document, V.load(name))
    assert any(fragment in e for e in found), found


def literals(path, pattern):
    return set(re.findall(pattern, (ROOT / path).read_text()))


# ---------------------------------------------------------------- the schema files themselves
@pytest.mark.parametrize("name", sorted(BUILD.SCHEMAS))
def test_schema_file_is_what_the_generator_writes(name):
    assert (FOLDER / "schemas" / f"{name}.schema.json").read_text() == BUILD.render(name)


def test_declared_codes_are_exactly_the_codes_the_code_emits():
    assert literals("droneguard/server/app.py", r'reject\([^,]+, "([A-Z_]+)"') == set(SERVER.REJECTION_CODES)
    emitted = literals("droneguard/integrity/verify.py", r'finding\("([A-Z_]+)"')
    assert emitted == set(C4.FINDING_CODES)
    source = (ROOT / "droneguard/decisions/engine.py").read_text().split("def _state", 1)[1]
    assigned = set(re.findall(r'reason_code["=: ]+"([A-Z_]+)"', source)) | set(re.findall(r'code = "([A-Z_]+)"', source))
    assert assigned and assigned <= set(REASON_CODES)
    assert all(f'"{code}"' in source for code in REASON_CODES)       # every declared code is reachable
    outcomes = set(re.findall(r'outcome["=: ]+"([A-Za-z ]+)"', source))
    assert outcomes == set(OUTCOMES)


def test_the_checker_refuses_a_schema_keyword_it_does_not_implement():
    with pytest.raises(ValueError):
        V.errors({}, {"type": "object", "maxProperties": 1})


# ---------------------------------------------------------------- documents written by the code
def authorisation(rig, **kw):
    return P.run_authorisation(rig.m.custodian, flight_id=rig.flight, policy=rig.m.policy,
                               collector_key_id=rig.m.collector.key_id, clock_mode="real", declared_offset_s=0,
                               now_ms=rig.clock(), **kw)


def test_run_authorisation_with_and_without_the_newer_fields(tmp_path):
    rig = Rig(tmp_path)
    assert conforms(rig.auth, "run_authorisation")                     # issued without Home / signing / software
    build = {k: v for k, v in build_identity().items() if k != "git_dirty_paths"}
    full = authorisation(rig, mavlink_signing_required=True, home=P.authorised_home(rig.cfg.home_location), software=build)
    assert conforms(full, "run_authorisation")
    assert set(full["payload"]) >= {"evidence_link", "home", "software"}
    assert conforms(authorisation(rig, mavlink_signing_required=False), "run_authorisation")


@pytest.mark.parametrize("change, fragment", [
    (lambda p: p["evidence_link"].update(mavlink_signing="optional"), "not one of the defined values"),
    (lambda p: p["evidence_link"].update(note="x"), "field 'note' is not defined"),
    (lambda p: p["home"].pop("vertical_tolerance_mm"), "required field 'vertical_tolerance_mm' is missing"),
    (lambda p: p["home"].update(lat_e7=-35.36), "expected integer"),
    (lambda p: p["home"].update(radius_mm=5), "field 'radius_mm' is not defined"),
    (lambda p: p.pop("policy_hash"), "required field 'policy_hash' is missing"),
    (lambda p: p.update(type="authorisation"), "must be 'run_authorisation'"),
])
def test_run_authorisation_schema_refuses(tmp_path, change, fragment):
    rig = Rig(tmp_path)
    doc = authorisation(rig, mavlink_signing_required=True, home=P.authorised_home(rig.cfg.home_location))
    change(doc["payload"])
    refused(doc, "run_authorisation", fragment)


@pytest.fixture
def closed(tmp_path):
    rig = FlightRig(tmp_path)
    rig.anchored(3)
    assert rig.cp.close("test") is not None
    return rig


def test_server_export_and_c4_document_of_a_closed_flight(closed):
    export = closed.export()
    assert conforms(export, "server_export") and export["end"] and export["end_request"]
    v = closed.verify()
    assert conforms(v, "anchoring_verification")
    assert v["session"]["end"] == "VERIFIED" and v["summary"]["evidence_integrity"] == "VERIFIED"


def test_c4_documents_with_findings_and_rejections_conform(tmp_path):
    rig = FlightRig(tmp_path)
    segs = rig.anchored(3)                                             # open tail: no session end
    with open(segs[1].path, "ab") as f:
        f.write(b"x")
    (rig.dir / "raw" / "telemetry" / "extra.jsonl").write_text("{}\n")
    v = rig.verify()
    assert conforms(v, "anchoring_verification")
    assert {f["code"] for f in v["findings"]} >= {"HASH_MISMATCH", "CHAIN_INCOMPLETE", "UNEXPECTED_EVIDENCE"}
    assert conforms(rig.verify(export=None), "anchoring_verification")             # no server export at all
    assert conforms(rig.export(), "server_export")


def test_flight_report_and_both_reverification_bases_conform(closed):
    report = pipeline.analyse(closed.dir, closed.m.verifier_trust, closed.export())
    assert conforms(report, "flight_report") and set(report["decisions"]) == set(VARIANTS)
    (closed.dir / "reports" / "flight_report.json").write_text(json.dumps(report))
    (closed.dir / "metadata" / "flight.json").write_text(json.dumps({"flight_id": closed.flight, "session_id": closed.session}))
    assert conforms(pipeline.reverify(closed.dir, closed.m.verifier_trust, closed.client), "flight_report")
    closed.client.fault = "drop"
    offline = pipeline.reverify(closed.dir, closed.m.verifier_trust, closed.client)
    assert conforms(offline, "flight_report") and offline["reverification"]["receipt_source"] == "preserved_local"
    nothing = pipeline.reverify(closed.dir, closed.m.verifier_trust, closed.client, source="server")
    assert conforms(nothing, "flight_report") and nothing["reverification"]["receipt_source"] == "none"


def test_flight_metadata_written_by_the_application_conforms():
    meta = {"flight_id": "F-1", "session_id": "s", "scenario": "normal", "scenario_set_utc_ms": 5, "lab_mode": False,
            "backend": "sitl", "software": {"droneguard": "5", "droneguard_build": build_identity()}}
    assert conforms(meta, "flight_metadata")
    refused(dict(meta, backend="airsim"), "flight_metadata", "not one of the defined values")


# ---------------------------------------------------------------- decisions
def decision(tmp_path, monkeypatch, variant, *, onboard_kw=None, ver_kw=None, **kw):
    policy = Rig(tmp_path / "rig").m.policy
    d, segs = flight(tmp_path, **kw)
    if onboard_kw is not None:
        stand_in = second_source(tmp_path, policy["thresholds"], **onboard_kw)
        monkeypatch.setattr(S, "load_bin", lambda path, thresholds: stand_in)
    return decide(d, policy, verification(segs, onboard=onboard_kw is not None, **(ver_kw or {})), variant)


CASES = {
    "compliant": dict(onboard_kw={}),
    "altitude breach": dict(onboard_kw={}, alt_mm=lambda i: 150_000 if 10 <= i < 45 else 30_000),
    "home mismatch in every source": dict(reported_home=shifted(HOME, east_mm=60_000),
                                          onboard_kw={"reported_home": shifted(HOME, east_mm=60_000)}),
    "vertical home mismatch in one source": dict(reported_home=shifted(HOME, up_mm=40_000), onboard_kw={}),
    "authorised before P5 and P4": dict(onboard_kw={}, ver_kw={"home": None, "evidence_link": None}),
    "signing not required": dict(onboard_kw={}, ver_kw={"evidence_link": "not_required"}),
    "one source only": dict(),
    "incomplete session": dict(onboard_kw={}, ver_kw={"complete": False}),
    "outside the window": dict(onboard_kw={"start_local": (22, 0)}, start_local=(22, 0)),
}


@pytest.mark.parametrize("variant", sorted(VARIANTS))
@pytest.mark.parametrize("case", sorted(CASES))
def test_decisions_of_every_variant_conform(tmp_path, monkeypatch, variant, case):
    doc = decision(tmp_path, monkeypatch, variant, **CASES[case])
    assert conforms(doc, "decision")
    assert doc["mission"] in OUTCOMES and all(r["reason_code"] in REASON_CODES for r in doc["rules"].values())


def test_the_new_reason_code_and_reference_fields_appear_where_the_contract_says(tmp_path, monkeypatch):
    doc = decision(tmp_path, monkeypatch, "B3", **CASES["home mismatch in every source"])
    assert doc["rules"]["geofence"]["reason_code"] == "HOME_REFERENCE_MISMATCH" and conforms(doc, "decision")
    assert doc["rules"]["geofence"]["center_source"] == doc["rules"]["altitude"]["reference_source"] == "run_authorisation"
    assert doc["home_reference"]["source"] == "run_authorisation"
    assert doc["trust_state"]["telemetry"]["signature_requirement"] == {"required": True, "applied": True,
                                                                        "source": "run_authorisation"}


def test_decision_with_an_untrusted_policy_conforms(tmp_path, monkeypatch):
    policy = Rig(tmp_path / "rig").m.policy
    d, segs = flight(tmp_path)
    ver = verification(segs)
    ver["policy"]["bound_to_run"] = False
    doc = decide(d, policy, ver, "B3")
    assert {r["reason_code"] for r in doc["rules"].values()} == {"POLICY_NOT_TRUSTED"} and conforms(doc, "decision")


@pytest.mark.parametrize("change, fragment", [
    (lambda d: d["rules"]["altitude"].update(reason_code="HOME_MISMATCH"), "'HOME_MISMATCH' is not one of the defined values"),
    (lambda d: d["rules"]["geofence"].update(outcome="Insufficient data"), "'Insufficient data' is not one of the defined values"),
    (lambda d: d.update(mission="Compliant with warnings"), "is not one of the defined values"),
    (lambda d: d.update(variant="B4"), "'B4' is not one of the defined values"),
    (lambda d: d["rules"].pop("operating_time"), "required field 'operating_time' is missing"),
    (lambda d: d["rules"].update(speed={}), "field 'speed' is not defined"),
    (lambda d: d["trust_state"]["telemetry"]["home_reference"].update(state="Mismatch"), "is not one of the defined values"),
    (lambda d: d["trust_state"]["telemetry"]["signature_requirement"].update(source="recording_session"),
     "is not one of the defined values"),
    (lambda d: d["rules"]["geofence"].update(center_source="HOME_POSITION"), "is not one of the defined values"),
    (lambda d: d["home_reference"]["authorised"].pop("horizontal_tolerance_mm"), "matches none of the allowed alternatives"),
])
def test_decision_schema_refuses(tmp_path, monkeypatch, change, fragment):
    doc = copy.deepcopy(decision(tmp_path, monkeypatch, "B3", onboard_kw={}))
    change(doc)
    refused(doc, "decision", fragment)


@pytest.mark.parametrize("change, fragment", [
    (lambda v: v["findings"].append({"code": "LOOKS_SUSPICIOUS"}), "is not one of the defined values"),
    (lambda v: v["session"].update(end="CLOSED"), "'CLOSED' is not one of the defined values"),
    (lambda v: v["session"].update(receipt_source="metadata"), "'metadata' is not one of the defined values"),
    (lambda v: v["segments"][0].update(result="TRUSTED"), "'TRUSTED' is not one of the defined values"),
    (lambda v: v["chain"]["1"].update(policy="ASSUMED"), "'ASSUMED' is not one of the defined values"),
    (lambda v: v["chain"]["1"].pop("anchor_link"), "required field 'anchor_link' is missing"),
    (lambda v: v["policy"].update(evidence_link={"mavlink_signing": "off"}), "matches none of the allowed alternatives"),
    (lambda v: v["summary"].pop("basis"), "required field 'basis' is missing"),
])
def test_c4_schema_refuses(closed, change, fragment):
    v = closed.verify()
    change(v)
    refused(v, "anchoring_verification", fragment)
