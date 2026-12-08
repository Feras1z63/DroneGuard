"""Which build of DroneGuard is running: repository commit and tree (provenance, A5 freeze).

A flight report has to be attributable to an exact build. The commit identifier differs between
machines when the same patches are applied with `git am` (committer and time differ); the tree
identifier is the same wherever the source is the same, so consumers should compare the tree.

This is a statement by the running software about itself. Inside the run authorisation it is
signed, which makes it tamper-evident after the flight; it is not an attestation by a third party.
`git_dirty` is true when the working tree differs from that commit (tracked changes or untracked
files that are not ignored): the tree identifier then does not fully describe what ran.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from .. import __version__

REPO = Path(__file__).resolve().parents[2]


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10)
    if done.returncode != 0:
        raise RuntimeError(done.stderr.strip() or "git failed")
    return done.stdout


def build_identity(root: Path | str | None = None) -> dict:
    """{droneguard_version, git_commit, git_tree, git_dirty, git_dirty_paths, source}; never raises."""
    root = Path(root) if root is not None else REPO
    out = {"droneguard_version": __version__, "git_commit": None, "git_tree": None, "git_dirty": None,
           "git_dirty_paths": [], "source": "unavailable"}
    try:
        if Path(_git(root, "rev-parse", "--show-toplevel").strip()).resolve() != root.resolve():
            raise RuntimeError("not the top level of a git checkout")
        out["git_commit"] = _git(root, "rev-parse", "HEAD").strip()
        out["git_tree"] = _git(root, "rev-parse", "HEAD^{tree}").strip()
        changed = [line[3:] for line in _git(root, "status", "--porcelain").splitlines() if line.strip()]
        out["git_dirty"], out["git_dirty_paths"], out["source"] = bool(changed), changed[:10], "git"
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        out["source"] = f"unavailable: {str(error)[:120]}"
    return out
