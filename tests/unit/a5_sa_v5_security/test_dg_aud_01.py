import json
import pytest
from test_integrity import Rig
from droneguard.core.keys import SigningKey
from droneguard.core.canonical import digest

@pytest.fixture
def closed(tmp_path):
    r = Rig(tmp_path)
    r.anchored(2)
    assert r.cp.close('test')
    return r


def test_valid_closure(closed):
    v = closed.verify()
    assert v['session']['end'] == 'VERIFIED'
    assert v['session']['complete']
    assert v['summary']['evidence_integrity'] == 'VERIFIED'

@pytest.mark.parametrize('field,value', [('flight_id','wrong-flight'), ('session_id','wrong-session'), ('last_seq',99), ('end_digest','0'*64), ('type','receipt')])
def test_wrong_receipt_binding(closed,field,value):
    e = closed.export()
    key = SigningKey.load(closed.cfg.server_path / 'keys' / 'private.pem')
    e['end'] = key.sign({**e['end']['payload'],field:value})
    v = closed.verify(export=e)
    assert v['session']['end'] == 'INVALID'
    assert not v['session']['complete']
    assert v['summary']['evidence_integrity'] != 'VERIFIED'


def test_invalid_signature(closed):
    e = closed.export()
    e['end']['payload']['server_received_utc_ms'] += 1
    v = closed.verify(export=e)
    assert v['session']['end'] == 'INVALID'
    assert not v['session']['complete']


def test_missing_receipt(closed):
    e = closed.export()
    e['end'] = None
    v = closed.verify(export=e)
    assert v['session']['end'] == 'MISSING'
    assert v['summary']['evidence_integrity'] == 'INCOMPLETE'


def test_missing_request(closed):
    e = closed.export()
    e.pop('end_request', None)
    (closed.dir / 'metadata' / 'session_end_request.json').unlink()
    v = closed.verify(export=e)
    assert v['session']['end'] == 'UNBOUND'
    assert not v['session']['complete']
    assert v['summary']['evidence_integrity'] == 'INCOMPLETE'


def test_wrong_final_digest(closed):
    path = closed.dir / 'metadata' / 'session_end_request.json'
    p = json.loads(path.read_text())['payload']
    p['last_checkpoint_digest'] = '0'*64
    path.write_text(json.dumps(closed.m.collector.sign(p)))
    e = closed.export()
    k = SigningKey.load(closed.cfg.server_path / 'keys' / 'private.pem')
    e['end'] = k.sign({**e['end']['payload'],'end_digest':digest(p)})
    v = closed.verify(export=e)
    assert v['session']['end'] == 'INVALID'
    assert not v['session']['complete']


def test_recorder_rejects_wrong_closure_response(tmp_path):
    r = Rig(tmp_path)
    r.anchored(2)
    call = r.client.call
    k = SigningKey.load(r.cfg.server_path / 'keys' / 'private.pem')
    def wrong(method,path,body=None):
        status, response = call(method,path,body)
        if path.endswith('/end'):
            response = k.sign({**response['payload'],'flight_id':'wrong-flight'})
        return status,response
    r.client.call = wrong
    assert r.cp.close('test') is None
    assert not (r.dir / 'receipts' / 'session_end.json').exists()


def test_invalid_request_signature(closed):
    path = closed.dir / 'metadata' / 'session_end_request.json'
    env = json.loads(path.read_text())
    env['signature']['value'] = 'AA=='
    path.write_text(json.dumps(env))
    e = closed.export()
    e['end_request'] = env
    v = closed.verify(export=e)
    assert v['session']['end'] == 'INVALID'
    assert not v['session']['complete']


def test_valid_server_request_fallback(closed):
    e = closed.export()
    assert e.get('end_request')
    (closed.dir / 'metadata' / 'session_end_request.json').unlink()
    v = closed.verify(export=e)
    assert v['session']['end'] == 'VERIFIED'
    assert v['session']['complete']
