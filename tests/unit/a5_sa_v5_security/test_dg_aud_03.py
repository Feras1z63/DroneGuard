"""Offline receipt-link regression tests using synthetic local fixtures."""
import json
import pytest
from test_integrity import Rig
from droneguard.core.canonical import digest
from droneguard.core.keys import SigningKey


@pytest.fixture
def closed(tmp_path):
    r = Rig(tmp_path)
    r.anchored(3)
    assert r.cp.close('test')
    return r


def change_link(r, export, seq, link, status=None):
    # Construct an internally signed synthetic reference, not a real server record.
    item = export['checkpoints'][seq-1]
    cp = r.m.collector.sign({**item['checkpoint']['payload'], 'anchor_link': link})
    k = SigningKey.load(r.cfg.server_path / 'keys' / 'private.pem')
    rp = {**item['receipt']['payload'], 'checkpoint_digest': digest(cp['payload'])}
    if status is not None:
        rp['anchoring_status'] = status
    item.update(checkpoint=cp, receipt=k.sign(rp))
    (r.dir / 'checkpoints' / f'cp_{seq:06d}.json').write_text(json.dumps(cp))


def test_valid_chain(closed):
    v = closed.verify()
    assert v['summary']['evidence_integrity'] == 'VERIFIED'
    assert v['session']['complete']


@pytest.mark.parametrize('seq,field', [(1,'nonce'),(2,'nonce'),(2,'digest')])
def test_invalid_link(closed,seq,field):
    e = closed.export()
    link = dict(e['checkpoints'][seq-1]['checkpoint']['payload']['anchor_link'])
    link[field] = 'invalid-fixture-value'
    change_link(closed,e,seq,link)
    v = closed.verify(export=e)
    assert v['chain'][str(seq)]['chain'] == 'BROKEN_CHAIN'
    assert v['segments'][seq-1]['result'] != 'VERIFIED'
    assert v['summary']['evidence_integrity'] != 'VERIFIED'


@pytest.mark.parametrize('link,status', [({'type':'none','reason':'no_receipt_available'},'on_time'),({'type':'unknown'},'after_reconnect'),(None,'after_reconnect'),({'type':'receipt'},'on_time')])
def test_invalid_link_shape_or_status(closed,link,status):
    e = closed.export()
    change_link(closed,e,2,link,status)
    v = closed.verify(export=e)
    assert v['chain']['2']['chain'] == 'BROKEN_CHAIN'
    assert v['segments'][1]['result'] != 'VERIFIED'


def test_missing_previous_reference(closed):
    e = closed.export()
    e['checkpoints'].pop(1)
    v = closed.verify(export=e)
    assert v['segments'][0]['result'] == 'VERIFIED'
    assert v['segments'][2]['result'] != 'VERIFIED'


def test_invalid_previous_signature(closed):
    e = closed.export()
    e['checkpoints'][0]['receipt']['payload']['next_nonce'] = 'invalid-fixture-value'
    v = closed.verify(export=e)
    assert v['segments'][0]['result'] == 'INVALID_RECEIPT'
    assert v['segments'][1]['result'] != 'VERIFIED'
