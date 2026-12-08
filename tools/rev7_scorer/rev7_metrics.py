"""AI-assisted offline candidate for MQ review. Rev7; not integrated into V5.
All rates include raw counts and percentage. Scheduled ledgers must be frozen separately.
No truth/support data is consumed by the operational decision engine.
"""
import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import Counter
from pathlib import Path

OUTCOMES = ('C', 'V', 'I', 'D', 'NA', 'E')
RULES = ('altitude', 'geofence', 'operating_time')


def rate(n, d):
    return {'numerator': n, 'denominator': d, 'percent': 100*n/d if d else None}


def truth(value):
    if value is True or value == 'true': return True
    if value is False or value == 'false': return False
    if value is None or value == 'unknown': return None
    raise ValueError(f'Invalid tri-state label: {value!r}')


def unique(rows, fields):
    keys = [tuple(r[k] for k in fields) for r in rows]
    if len(set(keys)) != len(keys): raise ValueError('Duplicate scheduled key')


def score_rules(rows):
    """One row per scheduled case/rule for ONE variant; missing output must be explicit E.
    Do not construct this ledger from outputs alone. NA must be predeclared externally.
    """
    unique(rows, ('case_id', 'rule'))
    for r in rows:
        if r['rule'] not in RULES or r['outcome'] not in OUTCOMES:
            raise ValueError('Invalid rule/outcome')
    counts = Counter(r['outcome'] for r in rows)
    n = len(rows)
    nb = [r for r in rows if truth(r['truth_breach']) is True]
    n0 = [r for r in rows if truth(r['truth_breach']) is False]
    conclusive = [r for r in rows if r['outcome'] in ('C','V')]
    supports = [truth(r['support_c' if r['outcome']=='C' else 'support_v']) for r in conclusive]
    if any(s is None for s in supports): raise ValueError('Missing independent support adjudication; M7 invalid')
    u = sum(s is False for s in supports)
    return {'N':n,'counts':{k:counts[k] for k in OUTCOMES},'N_B':len(nb),'N_0':len(n0),
            'truth_unknown':n-len(nb)-len(n0),'M3':rate(sum(r['outcome']=='C' for r in nb),len(nb)),
            'M4':rate(sum(r['outcome']=='V' for r in n0),len(n0)),
            'M5':rate(counts['I'],n),'M6':rate(len(conclusive),n),'M7_U':u,
            'M7':rate(u,n),'M7_conditional':rate(u,len(conclusive)),
            'supported_coverage':rate(len(conclusive)-u,n),
            'D':rate(counts['D'],n),'NA':rate(counts['NA'],n),'E':rate(counts['E'],n)}


def join_schedule(schedule, outputs, labels):
    """Exact-key join; missing supported result -> E; missing truth/support never fabricated.
    All sources are evaluator-only; labels are opened only after output capture.
    """
    fields=('case_id','rule')
    for rows in (schedule,outputs,labels): unique(rows,fields)
    key=lambda r: tuple(r[k] for k in fields)
    scheduled={key(r) for r in schedule}; output={key(r):r for r in outputs}; label={key(r):r for r in labels}
    if set(output)-scheduled or set(label)!=scheduled: raise ValueError('Unexpected output or incomplete labels')
    result=[]
    for r in schedule:
        k=key(r); l=label[k]; o=output.get(k)
        if r['supported'] is False:
            if o is not None and o['outcome']!='NA': raise ValueError('Unexpected supported output for NA schedule')
            outcome='NA'
        else:
            outcome=o['outcome'] if o is not None else 'E'
            if outcome=='NA': raise ValueError('NA not predeclared')
        result.append({**r,**{f:l[f] for f in ('truth_breach','support_c','support_v')},'outcome':outcome})
    return result


def opportunities(rows):
    """M1/M2 or IM1/IM2; predeclared opportunities, already scope-matched by evaluator.
    `matched` is a boolean content finding, not an availability alert. Unsupported excluded
    only if predeclared. Failed positive retained as missed; failures reported separately.
    """
    unique(rows,('id',))
    assessed=[r for r in rows if r['supported'] is True]
    for r in assessed:
        if type(r['positive']) is not bool or type(r['matched']) is not bool: raise ValueError('Invalid opportunity')
    pos=[r for r in assessed if r['positive']]; neg=[r for r in assessed if not r['positive']]
    return {'positive_detection':rate(sum(r['matched'] for r in pos),len(pos)),
            'negative_false_alarm':rate(sum(r['matched'] for r in neg),len(neg)),
            'missed':sum(not r['matched'] for r in pos),'failures':sum(r.get('failed') is True for r in assessed),
            'unsupported':len(rows)-len(assessed)}


def timing(attempts, expected=10):
    if len(attempts)!=expected: raise ValueError('Attempt ledger does not match frozen count')
    good=[x for x in attempts if x is not None]
    if any(not math.isfinite(x) or x<0 for x in good): raise ValueError('Invalid timing')
    return {'attempted':expected,'successful':len(good),'failed':expected-len(good),
            'mean_ms':statistics.mean(good) if good else None,'median_ms':statistics.median(good) if good else None,
            'max_ms':max(good) if good else None}


def im3(events):
    """Phase-specific latencies in ms, from independently recorded reference to finding."""
    phases=('live_availability','live_integrity','post_flight')
    unique(events,('id',))
    if any(r['phase'] not in phases for r in events): raise ValueError('Unknown phase')
    result={}
    for phase in phases:
        rows=[r for r in events if r['phase']==phase]
        values=[r['finding_ms']-r['reference_ms'] if r.get('finding_ms') is not None and r.get('reference_ms') is not None and not r.get('failed') else None for r in rows]
        result[phase]=timing(values,len(rows))
        result[phase]['execution_failures']=sum(r.get('failed') is True for r in rows)
        result[phase]['misses']=sum(r.get('finding_ms') is None and not r.get('failed') for r in rows)
    return result


def im4(start,end,checkpoints,grace):
    """All time values in same verified unit/timebase. Each row represents a JOINT interval;
    independent verification of authentication/completeness is upstream. No receipt -> excluded.
    """
    if start is None or end is None: return {'coverage':rate(0,0),'reason':'unknown expected interval'}
    if end<=start or grace<0: raise ValueError('Invalid expected interval or grace')
    unique(checkpoints,('id',)); counts=Counter(); intervals=[]
    for cp in checkpoints:
        a,b=cp['start'],cp['end']; t=cp.get('received')
        if b<=a: raise ValueError('Invalid checkpoint interval')
        if t is None: counts['missing']+=1; continue
        if cp['authenticated'] is not True or cp['complete'] is not True: counts['invalid']+=1; continue
        if t>b+grace: counts['late']+=1; continue
        counts['on_time']+=1
        a,b=max(a,start),min(b,end)
        if a<b: intervals.append((a,b))
    merged=[]
    for a,b in sorted(intervals):
        if merged and a<=merged[-1][1]: merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else: merged.append((a,b))
    return {'coverage':rate(sum(b-a for a,b in merged),end-start),'checkpoint_counts':{k:counts[k] for k in ('on_time','late','missing','invalid')},'merged_intervals':merged}


def im5(p,a):
    if set(p)!=set(a): raise ValueError('Unmatched resource fields')
    result={}
    for k in p:
        x,y=p[k],a[k]
        if x is None or y is None: result[k]={'P':x,'A':y,'absolute':None,'percent':None}; continue
        if not math.isfinite(x) or not math.isfinite(y) or min(x,y)<0: raise ValueError('Invalid resource')
        result[k]={'P':x,'A':y,'absolute':y-x,'percent':100*(y-x)/x if x else None}
    return result


def im6(rows):
    unique(rows,('session_id',))
    recoverable=[r for r in rows if r['recoverable'] is True]
    def restored(r):
        return all(r.get(k) is True for k in ('all_authenticated','original_sequence','no_duplicates','within_window','late_flag_preserved')) and not r.get('failed')
    return {'recovery':rate(sum(restored(r) for r in recoverable),len(recoverable)),
            'nonrecoverable':len(rows)-len(recoverable),'failed':sum(r.get('failed') is True for r in recoverable)}


def main():
    p=argparse.ArgumentParser(); p.add_argument('csv',type=Path); p.add_argument('--out',type=Path,required=True); a=p.parse_args()
    data=a.csv.read_bytes(); rows=list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
    result={'input_sha256':hashlib.sha256(data).hexdigest(),'scope':'synthetic development fixture, not A5 flight results', 'metrics':score_rules(rows),'per_rule':{rule:score_rules([r for r in rows if r['rule']==rule]) for rule in RULES}}
    a.out.write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps(result['metrics'],indent=2))

if __name__=='__main__': main()
