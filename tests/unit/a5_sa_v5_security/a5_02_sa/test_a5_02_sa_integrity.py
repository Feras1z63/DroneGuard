"""AI-assisted development fixtures for DroneGuard A5-02-SA.
Run with the project's original tests/unit directory on PYTHONPATH.
Uses only temporary synthetic evidence and fresh fixture keys; no live links.
Not held-out evaluation runs or a claim of student-authored code.
"""
import pytest
from test_integrity import Rig


@pytest.fixture
def closed_fixture(tmp_path):
    rig = Rig(tmp_path)
    segments = rig.anchored(3)
    assert rig.cp.close('development-test') is not None
    yield rig, segments


def statuses(rig, **kwargs):
    result = rig.verify(**kwargs)
    values = [s['result'] for s in result['segments']]
    print('segments:', ', '.join(values), '| overall:', result['summary']['evidence_integrity'])
    return result, values


def test_int01_original(closed_fixture):
    rig, _ = closed_fixture
    out, values = statuses(rig)
    assert values == ['VERIFIED'] * 3
    assert out['session']['complete'] and out['summary']['evidence_integrity'] == 'VERIFIED'


def test_int02_edit(closed_fixture):
    rig, segments = closed_fixture
    path = segments[0].path
    original = path.read_bytes()
    updated = original.replace(b'"i": 3', b'"i": 9', 1)
    assert updated != original
    path.write_bytes(updated)
    out, values = statuses(rig)
    assert values == ['HASH_MISMATCH', 'VERIFIED', 'VERIFIED']
    assert out['summary']['evidence_integrity'] == 'FAILED'


def test_int03_missing(closed_fixture):
    rig, segments = closed_fixture
    # Only a file generated inside pytest's temporary fixture is removed.
    segments[1].path.unlink()
    out, values = statuses(rig)
    assert values == ['VERIFIED', 'MISSING_EVIDENCE', 'VERIFIED']
    assert out['summary']['evidence_integrity'] == 'FAILED'


def test_int04_swapped_segment_contents(closed_fixture):
    rig, segments = closed_fixture
    a, b = segments[0].path, segments[1].path
    first, second = a.read_bytes(), b.read_bytes()
    assert first != second
    a.write_bytes(second)
    b.write_bytes(first)
    out, values = statuses(rig)
    assert values == ['HASH_MISMATCH', 'HASH_MISMATCH', 'VERIFIED']
    assert out['summary']['evidence_integrity'] == 'FAILED'


def test_int05_unavailable_reference(closed_fixture):
    rig, _ = closed_fixture
    out, values = statuses(rig, export=None)
    assert values == ['MISSING_RECEIPT'] * 3
    assert out['summary']['evidence_integrity'] != 'VERIFIED'
