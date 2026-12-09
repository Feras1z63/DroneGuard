"""Security acceptance checks on isolated synthetic development fixtures."""
import json

from droneguard.core import policy as P
from test_integrity import Rig


def test_cross_session_checkpoint_rejected(tmp_path):
    r = Rig(tmp_path)
    r.anchored(1)
    cp = r.export()['checkpoints'][0]['checkpoint']
    other = r.m.collector.sign({**cp['payload'], 'session_id': 'other-fixture-session'})
    before = len(r.export()['checkpoints'])
    res = r.tc.post(f'/sessions/{r.session}/checkpoints', json=other)
    assert res.json()['error'] == 'REPLAY_DETECTED'
    assert len(r.export()['checkpoints']) == before
    assert r.cp.close('test')


def test_wrong_signed_policy_metadata_not_verified(tmp_path):
    r = Rig(tmp_path)
    r.anchored(1)
    assert r.cp.close('test')
    different = P.default_policy(mission_id='OTHER-FIXTURE-MISSION')
    (r.dir / 'metadata' / 'mission_rules.signed.json').write_text(json.dumps(r.m.custodian.sign(different)))
    result = r.verify()
    assert result['policy']['signature'] == 'VALID'
    assert not result['policy']['bound_to_run']
    assert result['summary']['evidence_integrity'] != 'VERIFIED'


def test_checkpoint_wrong_policy_not_verified(tmp_path):
    r = Rig(tmp_path)
    r.cp.open_session()
    # A synthetic collector with a mismatched policy reference; no real keys or logs.
    r.cp.policy_hash = P.policy_hash(P.default_policy(mission_id='OTHER-FIXTURE-MISSION'))
    seg, writer = r.segment()
    writer.finalize()
    r.cp.checkpoint([seg], start_utc_ms=1, end_utc_ms=2, final=True)
    r.wait()
    r.cp.close('test')
    result = r.verify()
    assert result['summary']['evidence_integrity'] != 'VERIFIED', 'checkpoint policy differs from authorised policy'


def test_reordered_export_list_preserves_logical_sequence(tmp_path):
    r = Rig(tmp_path)
    r.anchored(3)
    assert r.cp.close('test')
    export = r.export()
    export['checkpoints'].reverse()
    result = r.verify(export=export)
    assert list(result['chain']) == ['1', '2', '3']
    assert result['summary']['evidence_integrity'] == 'VERIFIED'


def test_reordered_checkpoint_sequence_binding_rejected(tmp_path):
    r = Rig(tmp_path)
    r.anchored(3)
    assert r.cp.close('test')
    export = r.export()
    export['checkpoints'][0]['seq'], export['checkpoints'][1]['seq'] = 2, 1
    result = r.verify(export=export)
    assert result['summary']['evidence_integrity'] != 'VERIFIED'


def test_abnormal_tail_without_final_checkpoint(tmp_path):
    r = Rig(tmp_path)
    r.cp.open_session()
    seg, writer = r.segment()
    writer.finalize()
    r.cp.checkpoint([seg], start_utc_ms=1, end_utc_ms=2, final=False)
    r.wait()
    # Capture the incomplete state before closure; then close the fixture for cleanup.
    try:
        result = r.verify()
        assert not result['session']['complete']
        assert result['summary']['evidence_integrity'] != 'VERIFIED'
        assert any(f['code'] == 'CHAIN_INCOMPLETE' for f in result['findings'])
    finally:
        r.cp.close('fixture cleanup')
