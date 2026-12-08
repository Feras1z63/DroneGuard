"""Provenance: repository commit and tree of the recording build and of the analysing build."""
import json
import subprocess

from droneguard.app import pipeline
from droneguard.app.orchestrator import Orchestrator
from droneguard.core import policy as P
from droneguard.core.build import REPO, build_identity
from test_d6_d8_d9 import FlightRig
from test_integrity import Rig


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


def test_identity_of_a_clean_checkout_names_commit_and_tree(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "a.txt").write_text("one\n")
    git(tmp_path, "add", "a.txt")
    git(tmp_path, "commit", "-q", "-m", "first")
    b = build_identity(tmp_path)
    assert b["source"] == "git" and b["git_dirty"] is False and b["git_dirty_paths"] == []
    assert b["git_commit"] == git(tmp_path, "rev-parse", "HEAD") and len(b["git_commit"]) == 40
    assert b["git_tree"] == git(tmp_path, "rev-parse", "HEAD^{tree}") and b["droneguard_version"]


def test_changed_or_untracked_files_are_reported_as_dirty(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "a.txt").write_text("one\n")
    git(tmp_path, "add", "a.txt")
    git(tmp_path, "commit", "-q", "-m", "first")
    tree = build_identity(tmp_path)["git_tree"]
    (tmp_path / "a.txt").write_text("two\n")
    b = build_identity(tmp_path)
    assert b["git_dirty"] is True and b["git_dirty_paths"] == ["a.txt"] and b["git_tree"] == tree
    git(tmp_path, "checkout", "-q", "a.txt")
    (tmp_path / "new_module.py").write_text("x = 1\n")
    assert build_identity(tmp_path)["git_dirty"] is True


def test_same_source_gives_the_same_tree_under_different_commits(tmp_path):
    """Why consumers compare the tree: `git am` on another machine gives another commit id."""
    trees, commits = set(), set()
    for name, author in (("a", "one"), ("b", "two")):
        root = tmp_path / name
        root.mkdir()
        git(root, "init", "-q")
        (root / "a.txt").write_text("same\n")
        git(root, "add", "a.txt")
        subprocess.run(["git", "-C", str(root), "-c", f"user.name={author}", "-c", "user.email=x@example.invalid",
                        "commit", "-q", "-m", "first"], check=True)
        b = build_identity(root)
        trees.add(b["git_tree"]); commits.add(b["git_commit"])
    assert len(trees) == 1 and len(commits) == 2


def test_outside_a_checkout_the_identity_is_unavailable_not_an_error(tmp_path):
    b = build_identity(tmp_path)
    assert b["git_commit"] is None and b["git_tree"] is None and b["git_dirty"] is None
    assert b["source"].startswith("unavailable") and b["droneguard_version"]
    nested = REPO / "droneguard"                      # inside a checkout but not its top level
    assert build_identity(nested)["source"].startswith("unavailable")


def test_recording_build_is_signed_in_the_run_authorisation_and_exposed_only_when_valid(tmp_path):
    rig = Rig(tmp_path)
    build = build_identity()
    auth = P.run_authorisation(rig.m.custodian, flight_id=rig.flight, policy=rig.m.policy,
                               collector_key_id=rig.m.collector.key_id, clock_mode="real", declared_offset_s=0,
                               now_ms=rig.clock(), software=build)
    assert auth["payload"]["software"] == {k: build[k] for k in ("droneguard_version", "git_commit", "git_tree",
                                                                 "git_dirty", "source")}
    rig.anchored(1)
    path = rig.dir / "metadata" / "run_authorisation.json"
    path.write_text(json.dumps(auth))
    assert rig.verify()["policy"]["software"]["git_tree"] == build["git_tree"]
    edited = json.loads(path.read_text())
    edited["payload"]["software"]["git_tree"] = "0" * 40                  # claim another build after the flight
    path.write_text(json.dumps(edited))
    v = rig.verify()
    assert v["policy"]["software"] is None and v["policy"]["bound_to_run"] is False


def test_flight_metadata_and_report_carry_the_build(tmp_path):
    rig = FlightRig(tmp_path)
    versions = Orchestrator(rig.cfg)._versions()
    assert versions["droneguard_build"]["git_tree"] == build_identity()["git_tree"]
    assert versions["droneguard_build"]["source"] == build_identity()["source"]     # "git" in a checkout
    rig.anchored(2)
    rig.cp.close("test")
    report = pipeline.analyse(rig.dir, rig.m.verifier_trust, rig.export(), save=False)
    assert report["analysis_build"]["git_tree"] == build_identity()["git_tree"]
    later = pipeline.reverify(rig.dir, rig.m.verifier_trust, rig.client, save=False)
    assert later["analysis_build"]["git_commit"] == build_identity()["git_commit"]   # the build that re-verified
