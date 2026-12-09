"""Development regression tests for evidence path containment."""
import shutil

import pytest

from droneguard.integrity import verify as verifier
from test_integrity import Rig


@pytest.fixture
def closed(tmp_path):
    rig = Rig(tmp_path)
    segment = rig.anchored(1)[0]
    assert rig.cp.close('test')
    return rig, segment


def test_regular_evidence(closed):
    rig, _ = closed
    assert rig.verify()['summary']['evidence_integrity'] == 'VERIFIED'


def test_missing_evidence(closed):
    rig, segment = closed
    segment.path.unlink()
    assert rig.verify()['segments'][0]['result'] == 'MISSING_EVIDENCE'


@pytest.mark.parametrize('segment_id', ['../outside.bin', '/outside.bin', 'telemetry/../outside.bin', 'C:/outside.bin', 'telemetry\\outside.bin'])
def test_invalid_relative_paths(tmp_path, segment_id):
    with pytest.raises(ValueError):
        verifier._evidence_path(tmp_path, segment_id)


@pytest.mark.parametrize('redirect', ['file_outside', 'file_inside', 'parent', 'raw', 'dangling'])
def test_redirected_evidence_is_not_hashed(closed, tmp_path, monkeypatch, redirect):
    rig, segment = closed
    raw = rig.dir / 'raw'
    outside = tmp_path / 'external'
    outside.mkdir()
    if redirect in ('file_outside', 'file_inside', 'dangling'):
        target = (raw if redirect == 'file_inside' else outside) / 'copy.bin'
        if redirect != 'dangling':
            shutil.copyfile(segment.path, target)
        segment.path.unlink()
        segment.path.symlink_to(target)
    elif redirect == 'parent':
        parent = segment.path.parent
        target = outside / parent.name
        parent.rename(target)
        parent.symlink_to(target, target_is_directory=True)
    else:
        target = outside / 'raw'
        raw.rename(target)
        raw.symlink_to(target, target_is_directory=True)
    def unexpected_hash(*args, **kwargs):
        pytest.fail('redirected evidence must not be opened for hashing')
    monkeypatch.setattr(verifier, 'file_sha256', unexpected_hash)
    result = rig.verify()
    assert result['segments'][0]['result'] == 'ERROR'
    assert result['segments'][0]['recomputed_sha256'] is None
    assert result['summary']['evidence_integrity'] != 'VERIFIED'
