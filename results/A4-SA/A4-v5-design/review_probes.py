"""Independent design probes on the supplied synthetic v0.4 fixtures only.
Usage: python review_probes.py /path/to/DroneGuard_Interfaces_v0.4
No source or fixture writes. Not runtime security testing.
"""
import copy, json, pathlib, sys
root=pathlib.Path(sys.argv[1]).resolve(); sys.path.insert(0,str(root/'tools'))
from verify_anchoring import verify_checkpoints, verify_segments
from build_v04_delta import keypair, sign_doc
ex=root/'examples'; load=lambda n:json.loads((ex/n).read_text())
cps=load('checkpoints.example.json'); rcs=load('server_receipts.example.json'); keys=load('test_public_keys.json')
rpub=keys['recorder']['public_key_hex']; spub=keys['server']['public_key_hex']
# Use the package's public synthetic test seeds, never operational keys.
# Recover recorder seed literal from supplied builder, with a fixed matching value.
import re
source=(root/'tools/build_v04_delta.py').read_text()
seeds=re.findall(r'keypair\("([^"]+)"\)',source)
rs,_,rid=next(k for k in (keypair(s) for s in seeds) if k[1].hex()==rpub)
ss,_,sid=next(k for k in (keypair(s) for s in seeds) if k[1].hex()==spub)
def resign(cs,rr):
    prev='GENESIS'
    for i,c in enumerate(cs):
        c['prev_checkpoint_hash']=prev;sign_doc(c,rs,rid,'checkpoint_hash','signature');prev=c['checkpoint_hash']
        rr[i]['session_id']=c['session_id'];rr[i]['checkpoint_hash']=prev;sign_doc(rr[i],ss,sid,'receipt_hash','server_signature')
def check(label,cs,rr):
    out=verify_segments(cs,ex/'segments',rr,rpub,spub)
    print(f'{label}: chain={verify_checkpoints(cs,rpub)} verified={sum(x["status"]=="verified" for x in out)}/{len(out)}')
check('P0 original synthetic positive control',cps,rcs)
cs,rr=copy.deepcopy(cps),copy.deepcopy(rcs)
for c in cs:c['run_id']='RUN-EX-OTHER'
resign(cs,rr);check('P1 internally consistent different run (no independent expected-run argument)',cs,rr)
cs,rr=copy.deepcopy(cps),copy.deepcopy(rcs);cs[0]['segments'][0]['stream_id']='SES-EX-999:telemetry';resign(cs,rr);check('P2 segment stream prefix differs from checkpoint session',cs,rr)
cs,rr=copy.deepcopy(cps),copy.deepcopy(rcs);cs[0]['segments'].append(copy.deepcopy(cs[0]['segments'][0]));resign(cs,rr);check('P3 duplicate segment identity in signed checkpoint',cs,rr)
print('P1-P3 exercise reference-sketch semantic limits, not a demonstrated production exploit. All altered documents use synthetic test keys.')

# P4: unauthenticated reference must not establish segment modification.
cs=copy.deepcopy(cps); cs[0]["segments"][0]["sha256"]="0"*64
print("P4 altered unsigned hash reference:", verify_segments(cs,ex/"segments",rcs,rpub,spub)[0])
