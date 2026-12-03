"""Design fixture checks, not an adapter or a benchmark."""
import argparse
import copy
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / 'fixtures/raw'
EXPECTED = ROOT / 'fixtures/expected'
NATIVE = {'Compliant':'compliant', 'Violation':'violation', 'Insufficient data':'insufficient_data'}
RULES = {'altitude', 'geofence', 'operating_time'}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def check(doc):
    require(doc['data_provenance']['kind']=='synthetic_example','Fixture provenance must be illustrative')
    require(bool(doc.get('inputs')), 'Missing input provenance')
    for inp in doc['inputs']:
        require(inp['source_id'].startswith(doc['run_id']+':'), 'Input/run association mismatch')
        require(bool(re.fullmatch('[a-f0-9]{64}',inp['sha256'])), 'Invalid input hash')
    for row in doc['rule_outputs']:
        require(row['rule_id'] in RULES, 'Unknown rule')
        kind = row['output_kind']
        require(kind in {'warning','observation','decision','not_applicable'}, 'Unknown output kind')
        if kind == 'decision':
            require(doc['baseline']['name']=='single_log_check','Unexpected native decision capability')
            require(NATIVE.get(row['original_output'])==row.get('baseline_decision') and row['original_output'] in NATIVE,'Invalid native decision mapping')
        else:
            require('baseline_decision' not in row,'Non-decision contains a verdict')
    require({r['rule_id'] for r in doc['rule_outputs']}==RULES,'Missing rule coverage in fixture')
    if doc['baseline']['name']=='single_log_check':
        require(any(r['rule_id']=='operating_time' and r['output_kind']=='not_applicable' for r in doc['rule_outputs']),'Operating time must be N/A')
        require(not any(r['rule_id']=='operating_time' and r['output_kind']=='decision' for r in doc['rule_outputs']),'Unexpected time decision')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--schema-dir',type=Path,help='Shared team interfaces/v0.1/schemas directory')
    args=ap.parse_args()
    docs={p.stem:json.loads(p.read_text()) for p in sorted(EXPECTED.glob('*.json'))}
    by_run={}
    for name,doc in docs.items():
        check(doc)
        h=doc['inputs'][0]['sha256']
        require(by_run.setdefault(doc['run_id'],h)==h,'Different hashes for same fixture run')
        if name.startswith('single_log'):
            fn=name+'.csv' if not name.endswith('insufficient') else 'single_log_insufficient_synthetic.csv'
            with (RAW/fn).open(newline='') as f: data=list(csv.DictReader(f))
            require(len(data)==1,'Fixture must have exactly one raw CSV row')
            native=data[0]
            decisions={r['rule_id']:r['original_output'] for r in doc['rule_outputs'] if r['output_kind']=='decision'}
            require(decisions=={'altitude':native['altitude_result'],'geofence':native['geofence_result']},'CSV decision mismatch')
            if native['max_altitude_m']:
                require(any(r['output_kind']=='observation' and r['original_output']==native['max_altitude_m'] for r in doc['rule_outputs']),'CSV altitude mismatch')
        if name.startswith('gryphon'):
            line=(RAW/'gryphon_timeline_excerpt.txt').read_text().rstrip('\n')
            require(any(r['output_kind']=='observation' and r['original_output']==line for r in doc['rule_outputs']),'Timeline record not preserved')
        if name.startswith('mission_planner'):
            raw=json.loads((RAW/'mp_tc5.json').read_text())
            require({r['original_output'] for r in doc['rule_outputs'] if r['output_kind']=='observation'}=={r['value'] for r in raw['readings']},'MP readings mismatch')
            require(any(r['output_kind']=='warning' and r['original_output']==raw['recorded_warning'] for r in doc['rule_outputs']),'MP warning mismatch')
        print('PASS:',name)
    base=docs['single_log_tc5']
    bad=[]
    d=copy.deepcopy(base); d['rule_outputs'][-1]['baseline_decision']='compliant';bad.append(('verdict on N/A',d))
    d=copy.deepcopy(docs['mission_planner_tc5']);next(r for r in d['rule_outputs'] if r['output_kind']=='warning')['baseline_decision']='violation';bad.append(('verdict on warning',d))
    d=copy.deepcopy(base);next(r for r in d['rule_outputs'] if r['output_kind']=='decision')['baseline_decision']='inconclusive';bad.append(('inconclusive conversion',d))
    d=copy.deepcopy(base);next(r for r in d['rule_outputs'] if r['output_kind']=='decision')['original_output']='UNKNOWN';bad.append(('unknown native verdict',d))
    d=copy.deepcopy(base);d['inputs']=[];bad.append(('missing input provenance',d))
    for name,d in bad:
        try:check(d)
        except ValueError:print('PASS reject:',name)
        else:raise ValueError('Unexpectedly accepted '+name)
    if args.schema_dir:
        from jsonschema import Draft202012Validator, FormatChecker
        from referencing import Registry, Resource
        schemas=[json.loads((args.schema_dir/f).read_text()) for f in ('common.schema.json','baseline_result.schema.json')]
        registry=Registry().with_resources((s['$id'], Resource.from_contents(s)) for s in schemas)
        v=Draft202012Validator(schemas[1],registry=registry,format_checker=FormatChecker())
        for name,d in docs.items():v.validate(d);print('SCHEMA PASS:',name)
    else:print('Shared schema validation not run (supply --schema-dir).')
    print(f'{len(docs)} fixture checks and {len(bad)} rejection checks passed.')
if __name__=='__main__':main()
