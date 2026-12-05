"""Reference-truth isolation: operational code must not be able to reach evaluation or lab code."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "droneguard"
OPERATIONAL = ("collection", "integrity", "trust", "decisions", "baselines", "live", "core", "server")


def imports(path):
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            yield "." * node.level + (node.module or "") + ":" + ",".join(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            yield ",".join(a.name for a in node.names)


def test_operational_packages_never_import_evaluation_or_lab():
    for package in OPERATIONAL:
        for path in (ROOT / package).glob("*.py"):
            for name in imports(path):
                assert "evaluation" not in name and "lab" not in name and "missions" not in name, f"{path}: {name}"


def test_decision_inputs_exclude_simulator_truth():
    from droneguard.collection.mavframe import SIM_TRUTH_IDS
    from droneguard.trust.sources import BIN_ALLOW
    assert not [m for m in BIN_ALLOW if m.startswith("SIM")]
    assert {108, 164} <= SIM_TRUTH_IDS
    overlay = (ROOT.parent / "configurations" / "droneguard_v5_overlay.parm").read_text()
    assert "SR1_EXTRA1 0" in overlay


def test_pipeline_does_not_read_the_reference_folder():
    for name in ("app/pipeline.py", "decisions/engine.py", "trust/sources.py", "integrity/verify.py"):
        text = (ROOT / name).read_text()
        assert "reference_dir" not in text and "reference_truth" not in text
