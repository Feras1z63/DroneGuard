import csv,io,json,tempfile,unittest
from pathlib import Path
from frozen_gate import *
def table(rows):
    f=io.StringIO(); w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);return f.getvalue().encode()
class GateTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.s=[dict(variant=v,case_id=c,parent_id=p,rule_id=r,truth_case_id='A5-'+p,supported='true') for v in VARIANTS for c,p in CASES.items() for r in RULES]
        self.m=[dict(case_id=c,parent_id=p,v5_flight_id='F-'+p,evidence_dir=c,report_path=c+'.json',report_sha256='') for c,p in CASES.items()]
        self.g=[dict(case_id='A5-'+p,parent_id=p,rule_id=r,truth_breach='Unknown') for p in PARENTS for r in RULES]
        self.e=[dict(case_id=c,parent_id=p,rule_id=r,truth_case_id='A5-'+p,support_c='false',support_v='false') for c,p in CASES.items() for r in RULES]
    def write(self,i=0):
        m = self.m[i]
        p = self.root / m['report_path']
        p.write_text(json.dumps(dict(
            schema='droneguard.flight_report/0.4.0-a5', flight_id=m['v5_flight_id'],
            evidence_dir=m['evidence_dir'], decisions={'B3': {'rules': {'altitude': {'outcome': 'Violation'}}}},
        )), encoding='utf-8')
        m['report_sha256'] = sha(p.read_bytes())
        return p
    def cap(self): return capture(table(self.s),table(self.m),self.root)
    def scored(self): return score(table(self.s),self.cap(),table(self.g),table(self.e))
    def test_120_missing_and_unknown(self):
        self.write(); r=self.scored();self.assertEqual(sum(x['metrics']['N'] for x in r.values()),120);self.assertEqual(r['B3']['metrics']['counts']['E'],29);self.assertEqual(r['B3']['metrics']['M7_U'],1);self.assertEqual(r['B3']['metrics']['truth_unknown'],30)
    def test_schedule_deleted(self):
        self.s.pop();self.assertRaises(ValueError,self.cap)
    def test_support_deleted(self):
        self.e.pop();self.assertRaises(ValueError,self.scored)
    def test_parent_mismatch(self):
        self.e[-1]['truth_case_id']='A5-H06';self.assertRaises(ValueError,self.scored)
    def test_duplicate_schedule(self):
        self.s.append(self.s[0]);self.assertRaises(ValueError,self.cap)
    def test_tampered_capture(self):
        p=self.write();m=json.dumps(self.cap()).encode();p.write_text(p.read_text()+' ');self.assertRaises(ValueError,verify_capture,table(self.s),table(self.m),self.root,m)
    def test_disappeared_capture(self):
        p=self.write();m=json.dumps(self.cap()).encode();p.unlink();self.assertRaises(ValueError,verify_capture,table(self.s),table(self.m),self.root,m)
    def test_late_appearance(self):
        mapping = table(self.m)
        manifest = json.dumps(self.cap()).encode()
        self.write()
        self.assertRaises(ValueError, verify_capture, table(self.s), mapping, self.root, manifest)
    def test_identity(self):
        self.write();self.m[0]['evidence_dir']='wrong';self.assertRaises(ValueError,self.cap)
    def test_derived_own_support(self):
        self.write(6);self.g[0]['truth_breach']='Breach';self.e[18]['support_v']='true';r=self.scored()['B3']['metrics'];self.assertEqual(r['N_B'],2);self.assertEqual(r['M7_U'],0)

    def test_capture_requires_expected_report_digest(self):
        self.write()
        self.m[0]['report_sha256'] = ''
        with self.assertRaisesRegex(ValueError, 'V5 report .* SHA-256 missing or mismatched'):
            self.cap()

    def test_capture_rejects_missing_pinned_report(self):
        self.write().unlink()
        with self.assertRaisesRegex(ValueError, 'Pinned V5 report missing'):
            self.cap()

    def write_core(self, i=0):
        p = self.write(i)
        obj = json.loads(p.read_text())
        obj.update(schema='droneguard.rev7.core_report/1', evaluation_profile='rev7_core_local_v1',
                   remote_receipt_eligibility=False,
                   verification={'profile': 'rev7_core_local_v1', 'remote_receipt_eligibility': False,
                                 'session': {'complete': False}})
        obj['decisions'] = {v: {'schema': 'droneguard.rev7.core_decision/1', 'variant': v, 'evaluation_profile': 'rev7_core_local_v1',
                               'remote_receipt_eligibility': False,
                               'rules': {r: {'outcome': 'Inconclusive'} for r in RULES}} for v in VARIANTS}
        p.write_text(json.dumps(obj))
        self.m[i]['report_sha256'] = sha(p.read_bytes())
        return p

    def core_cap(self):
        return capture(table(self.s), table(self.m), self.root, require_rev7_core=True)

    def test_core_mode_rejects_operational_report(self):
        self.write()
        with self.assertRaisesRegex(ValueError, 'Expected Rev7 core report'):
            self.core_cap()

    def test_core_reports_need_explicit_mode(self):
        self.write_core()
        with self.assertRaisesRegex(ValueError, 'Unexpected schema'):
            self.cap()
        manifest = self.core_cap()
        self.assertEqual(manifest['evaluation_profile'], 'rev7_core_local_v1')
        self.assertEqual(len(manifest['reports'][self.m[0]['case_id']]['outputs']), 12)
        verified = verify_capture(table(self.s), table(self.m), self.root, json.dumps(manifest).encode(),
                                  require_rev7_core=True)
        self.assertEqual(verified, manifest)
        with self.assertRaises(ValueError):
            verify_capture(table(self.s), table(self.m), self.root, json.dumps(manifest).encode())

    def test_core_mode_rejects_missing_variant_or_receipt_required(self):
        p = self.write_core()
        original = json.loads(p.read_text())
        for change in ('missing', 'remote', 'fake_closure'):
            obj = json.loads(json.dumps(original))
            if change == 'missing': obj['decisions'].pop('B3')
            if change == 'remote': obj['decisions']['B3']['remote_receipt_eligibility'] = True
            if change == 'fake_closure': obj['verification']['session']['complete'] = True
            p.write_text(json.dumps(obj))
            self.m[0]['report_sha256'] = sha(p.read_bytes())
            with self.assertRaises(ValueError):
                self.core_cap()
