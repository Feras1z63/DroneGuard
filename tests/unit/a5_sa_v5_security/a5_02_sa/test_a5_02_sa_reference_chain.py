"""AI-assisted development fixtures for DroneGuard V5; synthetic local data only."""
from test_integrity import Rig
from droneguard.core.canonical import digest
from droneguard.core import keys as K


def test_authenticated_reference_required(tmp_path):
    rig = Rig(tmp_path)
    rig.anchored(3)
    assert rig.cp.close('test') is not None
    assert rig.verify()['summary']['evidence_integrity'] == 'VERIFIED'
    trust = K.TrustStore()
    trust.pin('custodian', K.SigningKey.generate())
    trust.pin('server', K.SigningKey.generate())
    result = rig.verify(trust=trust)
    statuses = [s['result'] for s in result['segments']]
    print('Untrusted reference:', statuses, '| overall:', result['summary']['evidence_integrity'])
    assert statuses and all(s != 'VERIFIED' for s in statuses)
    assert result['summary']['evidence_integrity'] != 'VERIFIED'
    assert not result['policy']['bound_to_run']


def test_clean_signed_receipt_chain(tmp_path):
    rig = Rig(tmp_path)
    rig.anchored(3)
    assert rig.cp.close('test') is not None
    export = rig.export()
    grant = export['grant']['payload']
    prev_cp = prev_rc = digest(grant)
    nonce = grant['nonce']
    checkpoints = export['checkpoints']
    assert [x['seq'] for x in checkpoints] == [1, 2, 3]
    for seq, item in enumerate(checkpoints, 1):
        cp, rc = item['checkpoint'], item['receipt']
        p, r = cp['payload'], rc['payload']
        assert K.verify_envelope(cp, rig.m.collector.public_b64)
        assert rig.m.verifier_trust.check(rc, 'server') == 'VALID'
        assert p['session_id'] == r['session_id'] == rig.session
        assert p['flight_id'] == r['flight_id'] == rig.flight
        assert p['seq'] == r['seq'] == seq
        assert p['prev_checkpoint_digest'] == prev_cp
        assert r['prev_receipt_digest'] == prev_rc
        assert r['checkpoint_digest'] == digest(p)
        assert p['anchor_link']['type'] == 'receipt'
        assert p['anchor_link']['digest'] == prev_rc
        assert p['anchor_link']['nonce'] == nonce
        prev_cp, prev_rc, nonce = digest(p), digest(r), r['next_nonce']
        print(f'Checkpoint {seq}: signatures, session, sequence, digests and nonce MATCH')
    result = rig.verify()
    assert result['summary']['evidence_integrity'] == 'VERIFIED'
    assert result['session']['complete']
    print('Normal signed chain: 3/3 links matched | overall: VERIFIED')
