"""B0-B3 controlled comparison (A4-14-MQ Rev7 ablation matrix).

The four variants must differ only by their switches. These tests pin the matrix, check that every
variant reads the same sources from the same bundle, and show for each switch a case in which
exactly that switch changes the outcome. Synthetic evidence, temporary folders, real loader and engine.
"""
import pytest

from droneguard.core import policy as P
from droneguard.decisions import engine
from droneguard.decisions.engine import VARIANTS, decide
from droneguard.trust import sources as S
from synthetic import ONBOARD, flight, second_source, verification

POLICY = P.default_policy()
TH = POLICY["thresholds"]
ALL = ("B0", "B1", "B2", "B3")


def run(tmp_path, monkeypatch, variant, *, onboard_kw=None, ver_kw=None, **kw):
    """One decision. `kw` shapes the telemetry, `onboard_kw` the stand-in for the onboard log."""
    d, segs = flight(tmp_path, **kw)
    if onboard_kw is not None:
        stand_in = second_source(tmp_path, TH, **onboard_kw)
        monkeypatch.setattr(S, "load_bin", lambda path, thresholds: stand_in)
    return decide(d, POLICY, verification(segs, onboard=onboard_kw is not None, **(ver_kw or {})), variant)


def outcome(doc, rule="altitude"):
    return doc["rules"][rule]["outcome"], doc["rules"][rule]["reason_code"]


def test_switch_matrix_is_the_rev7_matrix():
    switches = {v: (c["integrity"], c["crosslog"], c["other"]) for v, c in VARIANTS.items()}
    assert switches == {"B0": (False, False, False), "B1": (True, False, False),
                        "B2": (False, True, False), "B3": (True, True, True)}
    assert {c["sources"] for c in VARIANTS.values()} == {("telemetry", "onboard_bin")}     # identical inputs


@pytest.mark.parametrize("variant", ALL)
def test_every_variant_reads_both_sources_and_agrees_on_clean_evidence(tmp_path, monkeypatch, variant):
    doc = run(tmp_path, monkeypatch, variant, onboard_kw={})
    assert doc["trust_state"]["telemetry"]["present"] and doc["trust_state"]["onboard_bin"]["present"]
    for rule in ("altitude", "geofence", "operating_time"):
        assert doc["rules"][rule]["sources_used"] == ["telemetry", "onboard_bin"], (variant, rule)
        assert doc["rules"][rule]["outcome"] == "Compliant"
    assert doc["mission"] == "Compliant"


def test_rule_definitions_limits_and_measurements_are_identical_across_variants(tmp_path, monkeypatch):
    docs = {v: run(tmp_path / v, monkeypatch, v, onboard_kw={}) for v in ALL}
    for rule in ("altitude", "geofence"):
        for key in ("rule_definition", "limit_mm", "margin_mm", "max_measured_mm"):
            assert len({str(docs[v]["rules"][rule][key]) for v in ALL}) == 1, (rule, key)
    assert len({docs[v]["rules"]["operating_time"]["rule_definition"] for v in ALL}) == 1
    assert len({str(docs[v]["rules"]["operating_time"]["armed_interval_utc_ms"]) for v in ALL}) == 1
    assert len({docs[v]["policy_hash"] for v in ALL}) == 1


@pytest.mark.parametrize("variant", ALL)
def test_without_rule_data_every_variant_is_inconclusive_in_the_same_words(tmp_path, variant):
    (tmp_path / "F-EMPTY").mkdir()
    doc = decide(tmp_path / "F-EMPTY", POLICY, verification([]), variant)
    for rule in ("altitude", "geofence", "operating_time"):
        assert outcome(doc, rule) == ("Inconclusive", "INSUFFICIENT_EVIDENCE")
    assert "Insufficient data" not in str(doc)            # that wording belongs to the external A3 checker


@pytest.mark.parametrize("variant", ALL)
def test_untrusted_policy_blocks_every_variant(tmp_path, variant):
    d, segs = flight(tmp_path)
    ver = verification(segs)
    ver["policy"]["bound_to_run"] = False
    doc = decide(d, POLICY, ver, variant)
    assert {r["reason_code"] for r in doc["rules"].values()} == {"POLICY_NOT_TRUSTED"}


# ---------------------------------------------------------------- one switch at a time
def test_integrity_switch_is_the_only_difference_between_b0_and_b1(tmp_path, monkeypatch):
    """A telemetry segment that C4 did not verify, no onboard log. Rev7: B0 may give an unsupported
    conclusion from it, B1 must not use it."""
    kw = dict(ver_kw={"results": {"telemetry/seg_000001.jsonl": "HASH_MISMATCH"}})
    b0, b1 = (run(tmp_path / v, monkeypatch, v, **kw) for v in ("B0", "B1"))
    assert b0["rules"]["altitude"]["sources_used"] == ["telemetry"] and outcome(b0) == ("Compliant", "REQUIREMENTS_SATISFIED")
    assert b1["rules"]["altitude"]["sources_used"] == []
    assert outcome(b1)[0] == "Inconclusive"
    assert b0["trust_state"]["telemetry"]["counts"]["excluded_segment"] == 0
    assert b1["trust_state"]["telemetry"]["counts"]["excluded_segment"] > 0


def test_b0_and_b1_agree_when_the_integrity_control_has_nothing_to_reject(tmp_path, monkeypatch):
    breach = lambda i: 150_000 if 10 <= i < 40 else 30_000                 # noqa: E731
    b0, b1 = (run(tmp_path / v, monkeypatch, v, onboard_kw={"alt_mm": breach}, alt_mm=breach) for v in ("B0", "B1"))
    for rule in ("altitude", "geofence", "operating_time"):
        assert outcome(b0, rule) == outcome(b1, rule)
    assert outcome(b0) == ("Violation", "RULE_BREACH_CONFIRMED")


def test_cross_log_switch_is_the_only_difference_between_b0_and_b2(tmp_path, monkeypatch):
    """The two sources disagree on altitude by 40 m (the TC5 pattern). B0 decides anyway; B2 reports the conflict."""
    kw = dict(alt_mm=lambda i: 150_000 if 10 <= i < 40 else 30_000,                 # telemetry: real breach
              onboard_kw={"alt_mm": lambda i: 110_000 if 10 <= i < 40 else 30_000})  # onboard stand-in: capped
    b0, b2 = (run(tmp_path / v, monkeypatch, v, **kw) for v in ("B0", "B2"))
    assert b0["rules"]["altitude"]["sources_used"] == b2["rules"]["altitude"]["sources_used"] == ["telemetry", "onboard_bin"]
    assert outcome(b0) == ("Violation", "RULE_BREACH_CONFIRMED")
    assert outcome(b2) == ("Inconclusive", "SOURCE_CONFLICT")
    assert b0["trust_state"]["cross_source"]["altitude"] == "Unknown"        # not evaluated: the switch is off
    assert b2["trust_state"]["cross_source"]["altitude"] == "Failed"


def test_other_gates_are_the_only_difference_between_b1_plus_b2_and_b3_for_coverage(tmp_path, monkeypatch):
    """Ten seconds of position records missing while armed, values otherwise inside the limits.
    Rev7: B0/B1 may return an unsupported Compliant, B3 is expected Inconclusive."""
    kw = dict(drop=range(20, 30), onboard_kw={"drop": range(20, 30)})
    docs = {v: run(tmp_path / v, monkeypatch, v, **kw) for v in ALL}
    for v in ("B0", "B1", "B2"):
        assert outcome(docs[v]) == ("Compliant", "REQUIREMENTS_SATISFIED"), v
    assert outcome(docs["B3"]) == ("Inconclusive", "COVERAGE_INSUFFICIENT")
    assert outcome(docs["B3"], "geofence") == ("Inconclusive", "COVERAGE_INSUFFICIENT")


@pytest.mark.parametrize("variant", ALL)
def test_a_confirmed_breach_stays_a_violation_despite_incomplete_coverage(tmp_path, monkeypatch, variant):
    kw = dict(alt_mm=lambda i: 150_000 if 10 <= i < 40 else 30_000, drop=range(45, 55))
    doc = run(tmp_path, monkeypatch, variant, onboard_kw=dict(kw), **kw)
    assert outcome(doc) == ("Violation", "RULE_BREACH_CONFIRMED")
    assert doc["mission"] == "Violation"


def test_full_variant_needs_one_fully_covering_eligible_source_for_compliant(tmp_path, monkeypatch):
    doc = run(tmp_path, monkeypatch, "B3", drop=range(20, 30), onboard_kw={})        # onboard stand-in is complete
    assert outcome(doc) == ("Compliant", "REQUIREMENTS_SATISFIED")
    assert doc["rules"]["altitude"]["coverage"]["telemetry"]["state"] == "Failed"
    assert doc["rules"]["altitude"]["coverage"]["onboard_bin"]["state"] == "Satisfied"


def test_decision_never_reads_simulator_truth_or_the_evaluation_package():
    import inspect
    source = inspect.getsource(engine)
    assert "droneguard.evaluation" not in source.replace("never imports droneguard.evaluation", "")
    assert "import evaluation" not in source and "SIM" not in S.BIN_ALLOW
