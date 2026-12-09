"""AI-assisted local development regressions; synthetic fixtures, ASGI only."""
import pytest
from test_integrity import Rig


@pytest.mark.parametrize('field,expected', [
    ('nonce', 'BAD_RECEIPT_LINK'),
    ('receipt_digest', 'BAD_RECEIPT_LINK'),
    ('previous_checkpoint', 'BROKEN_CHAIN'),
])
def test_server_rejects_inconsistent_link(tmp_path, field, expected):
    rig = Rig(tmp_path)
    rig.anchored(1)
    try:
        assert rig.cp.records[1]['receipt'] is not None
        assert rig.cp.link is not None
        # Simulate a misconfigured recorder in this synthetic fixture only.
        if field == 'nonce':
            rig.cp.link['nonce'] = 'invalid-test-nonce'
        elif field == 'receipt_digest':
            rig.cp.link['digest'] = 'invalid-test-digest'
        else:
            rig.cp.prev_digest = 'invalid-test-chain'
        seg, writer = rig.segment()
        writer.finalize()
        rec = rig.cp.checkpoint([seg], start_utc_ms=2, end_utc_ms=3, final=True)
        rig.wait()
        export = rig.export()
        assert rec['receipt'] is None
        assert [item['seq'] for item in export['checkpoints']] == [1]
        assert any(item['code'] == expected for item in export['rejections'])
        print(f'{field}: {expected}; no new receipt; anchored count=1')
    finally:
        rig.cp.close('test', flush_timeout_s=1)
        rig.cp._worker.join(timeout=2)


def test_missing_middle_reference_is_not_verified(tmp_path):
    rig = Rig(tmp_path)
    rig.anchored(3)
    assert rig.cp.close('test') is not None
    export = rig.export()
    export['checkpoints'] = [x for x in export['checkpoints'] if x['seq'] != 2]
    result = rig.verify(export=export)
    statuses = [s['result'] for s in result['segments']]
    overall = result['summary']['evidence_integrity']
    print('Missing middle reference:', ', '.join(statuses), '| overall:', overall)
    assert statuses[0] == 'VERIFIED'
    assert statuses[1] != 'VERIFIED' and statuses[2] != 'VERIFIED'
    assert overall != 'VERIFIED' and not result['session']['complete']
