"""Development candidate: independent schedule + capture/score gate for MJ adapter.
AI-assisted; not approved for held-out use. All files supplied by evaluator.
"""
import argparse, csv, json, io, hashlib
from pathlib import Path
from v5_adapter import (
    VARIANTS, RULES, KEYS, index_by, read_verified, reference_label, support_label, OUTCOMES,
)
from rev7_metrics import join_schedule, score_rules

PARENTS = tuple(f'H{i:02}' for i in range(1,7))
CASES = {f'A5-{p}':p for p in PARENTS} | {'A5-H01-COV':'H01','A5-H02-REF':'H02','A5-H03-DIS':'H03','A5-H04-SIG':'H04'}
def sha(b): return hashlib.sha256(b).hexdigest()
def csv_rows(b): return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
def checked(path, expected):
    b=Path(path).read_bytes()
    if sha(b)!=expected: raise ValueError(f'Hash mismatch: {path}')
    return b

def schedule_rows(data):
    rows=csv_rows(data); keys=index_by(rows,('variant','case_id','rule_id'))
    expected={(v,c,r) for v in VARIANTS for c in CASES for r in RULES}
    if set(keys)!=expected: raise ValueError('Frozen core schedule differs from Rev7 full pilot')
    for (v,c,r),row in keys.items():
        if row['parent_id']!=CASES[c] or row['truth_case_id']!='A5-'+CASES[c] or row['supported']!='true': raise ValueError('Invalid scheduled identity/applicability')
    return rows

def capture(schedule_bytes,map_bytes,root,*,require_rev7_core=False):
    schedule_rows(schedule_bytes)
    mapping=index_by(csv_rows(map_bytes),('case_id',)); root=Path(root).resolve()
    if set(mapping)!={(c,) for c in CASES}: raise ValueError('Case map not exact')
    reports={}; seen=set()
    for (c,),m in mapping.items():
        parent=mapping[('A5-'+CASES[c],)]
        if m['parent_id']!=CASES[c] or (m['v5_flight_id'] and m['v5_flight_id']!=parent['v5_flight_id']): raise ValueError('Parent mismatch')
        path=m['report_path']; rec={'case_id':c,'status':'missing','path':path,'sha256':None,'outputs':{}}
        report_sha = m.get('report_sha256', '')
        if not path and report_sha:
            raise ValueError(f'Report SHA-256 without a path for {c}')
        if path:
            p=(root/path).resolve()
            if not p.is_relative_to(root): raise ValueError('Report outside root')
            try:
                b = read_verified(p, report_sha, f'V5 report for {c}')
            except FileNotFoundError as error:
                if report_sha:
                    raise ValueError(f'Pinned V5 report missing for {c}') from error
            else:
                obj=json.loads(b); identity=(m['v5_flight_id'],m['evidence_dir'])
                if not all(identity) or identity!=(obj.get('flight_id'),obj.get('evidence_dir')) or identity in seen: raise ValueError('Report identity mismatch/reuse')
                if require_rev7_core:
                    if (obj.get('schema') != 'droneguard.rev7.core_report/1'
                            or obj.get('evaluation_profile') != 'rev7_core_local_v1'
                            or obj.get('remote_receipt_eligibility') is not False):
                        raise ValueError('Expected Rev7 core report with receipt eligibility disabled')
                    verification = obj.get('verification', {})
                    if (verification.get('profile') != 'rev7_core_local_v1'
                            or verification.get('remote_receipt_eligibility') is not False
                            or verification.get('session', {}).get('complete') is not False):
                        raise ValueError('Rev7 core verification profile mismatch')
                    if set(obj.get('decisions', {})) != set(VARIANTS):
                        raise ValueError('Rev7 core report must contain all four variants')
                    for v, decision in obj['decisions'].items():
                        if (decision.get('schema') != 'droneguard.rev7.core_decision/1'
                                or decision.get('evaluation_profile') != 'rev7_core_local_v1'
                                or decision.get('remote_receipt_eligibility') is not False
                                or decision.get('variant') != v or set(decision.get('rules', {})) != set(RULES)):
                            raise ValueError('Rev7 core decision profile or rule mismatch')
                elif obj.get('schema')!='droneguard.flight_report/0.4.0-a5':
                    raise ValueError('Unexpected schema; use --require-rev7-core for core reports')
                seen.add(identity); decisions=obj['decisions']
                for v in VARIANTS:
                    rules=decisions.get(v,{}).get('rules',{})
                    if set(rules)-set(RULES): raise ValueError('Unexpected rule')
                    for r,d in rules.items():
                        if d['outcome'] not in OUTCOMES: raise ValueError('Unexpected outcome')
                        rec['outputs'][v+'/'+r]=dict(outcome=OUTCOMES[d['outcome']],reason_code=d.get('reason_code'))
                rec.update(status='captured',sha256=sha(b))
        reports[c]=rec
    manifest = {'scope':'development capture only','schedule_sha256':sha(schedule_bytes),'case_map_sha256':sha(map_bytes),'reports':reports}
    if require_rev7_core: manifest['evaluation_profile'] = 'rev7_core_local_v1'
    return manifest

def verify_capture(schedule_bytes,map_bytes,root,manifest_bytes,*,require_rev7_core=False):
    manifest=json.loads(manifest_bytes)
    # Recompute from exact report bytes; detect replacement, disappearance, or late appearance.
    if capture(schedule_bytes,map_bytes,root,require_rev7_core=require_rev7_core)!=manifest: raise ValueError('Capture manifest/report mismatch')
    return manifest

def score(schedule_bytes,manifest,gt_bytes,es_bytes):
    rows=schedule_rows(schedule_bytes)
    if manifest['schedule_sha256']!=sha(schedule_bytes): raise ValueError('Schedule hash mismatch')
    gt=index_by(csv_rows(gt_bytes),('case_id','rule_id')); es=index_by(csv_rows(es_bytes),('case_id','rule_id'))
    if set(gt)!={(f'A5-{p}',r) for p in PARENTS for r in RULES} or set(es)!={(c,r) for c in CASES for r in RULES}: raise ValueError('Evaluator keys differ from independent schedule')
    labels=[]
    for (c,r),e in es.items():
        p=CASES[c]; t=gt[('A5-'+p,r)]
        if e['parent_id']!=p or e['truth_case_id']!='A5-'+p or t['parent_id']!=p: raise ValueError('Evaluator parent mismatch')
        labels.append(dict(case_id=c,rule=r,truth_breach=reference_label(t['truth_breach']),support_c=support_label(e['support_c']),support_v=support_label(e['support_v'])))
    result={}
    for v in VARIANTS:
        sched=[dict(row,rule=row['rule_id'],supported=True) for row in rows if row['variant']==v]; outs=[]
        for row in sched:
            c,r=row['case_id'],row['rule']; d=manifest['reports'][c]['outputs'].get(v+'/'+r)
            if d: outs.append(dict(case_id=c,rule=r,outcome=d['outcome']))
        joined=join_schedule(sched,outs,labels)
        result[v]={'metrics':score_rules(joined),'per_rule':{r:score_rules([x for x in joined if x['rule']==r]) for r in RULES},'decisions':[{k:x[k] for k in ('case_id','parent_id','truth_case_id','rule_id','outcome')} for x in joined]}
    return result

def main():
    p=argparse.ArgumentParser(); p.add_argument('stage',choices=['capture','score']); p.add_argument('--schedule',required=True); p.add_argument('--schedule-sha',required=True); p.add_argument('--case-map',required=True); p.add_argument('--root',required=True); p.add_argument('--out',required=True); p.add_argument('--manifest'); p.add_argument('--manifest-sha'); p.add_argument('--ground-truth'); p.add_argument('--gt-sha'); p.add_argument('--sufficiency'); p.add_argument('--es-sha'); p.add_argument('--require-rev7-core', action='store_true'); a=p.parse_args()
    s=checked(a.schedule,a.schedule_sha); m=Path(a.case_map).read_bytes()
    if a.stage=='capture': result=capture(s,m,a.root,require_rev7_core=a.require_rev7_core)
    else:
        if not all([a.manifest,a.manifest_sha,a.ground_truth,a.gt_sha,a.sufficiency,a.es_sha]): p.error('Score requires sealed manifest and both evaluator files/hashes')
        manifest=verify_capture(s,m,a.root,checked(a.manifest,a.manifest_sha),require_rev7_core=a.require_rev7_core)
        # No evaluator file access before successful capture verification.
        gt=checked(a.ground_truth,a.gt_sha); es=checked(a.sufficiency,a.es_sha)
        result={'scope':'development only','evaluation_profile':manifest.get('evaluation_profile', 'legacy_operational'),'manifest_sha256':a.manifest_sha,'gt_sha256':a.gt_sha,'es_sha256':a.es_sha,'variants':score(s,manifest,gt,es)}
    with open(a.out,'x',encoding='utf-8') as f: json.dump(result,f,indent=2); f.write('\n')
if __name__=='__main__': main()
