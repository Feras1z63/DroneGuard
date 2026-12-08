import csv
import unittest
from pathlib import Path
from rev7_metrics import *

class Tests(unittest.TestCase):
    def setUp(self):
        with (Path(__file__).parent/'fixture.csv').open() as f: self.rows=list(csv.DictReader(f))
    def test_mj_seven(self):
        r=score_rules(self.rows)
        self.assertEqual(r['N'],7)
        for k,n,d in [('M5',1,7),('M6',3,7),('M7',1,7),('M7_conditional',1,3),('supported_coverage',2,7)]:
            self.assertEqual((r[k]['numerator'],r[k]['denominator']),(n,d))
        self.assertEqual(r['counts'],dict(C=1,V=2,I=1,D=1,NA=1,E=1))
    def test_truth_unknown_not_dropped(self): self.assertEqual(score_rules(self.rows)['truth_unknown'],1)
    def test_false_decisions(self):
        r=score_rules([dict(self.rows[0],truth_breach='true'),dict(self.rows[1],truth_breach='false')]); self.assertEqual(r['M3']['percent'],100); self.assertEqual(r['M4']['percent'],100)
    def test_no_conclusive(self):
        r=score_rules([self.rows[3]]); self.assertIsNone(r['M7_conditional']['percent']); self.assertEqual(r['supported_coverage']['percent'],0)
    def test_empty(self): self.assertIsNone(score_rules([])['M5']['percent'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): score_rules([self.rows[0]]*2)
    def test_missing_adjudication(self):
        with self.assertRaises(ValueError): score_rules([dict(self.rows[0],support_c='unknown')])
    def test_schedule_missing_output(self):
        row=self.rows[0]; schedule=[dict(case_id=row['case_id'],rule=row['rule'],supported=True)]; self.assertEqual(join_schedule(schedule,[],[row])[0]['outcome'],'E')
    def test_na_not_predeclared(self):
        row=self.rows[0]; schedule=[dict(case_id=row['case_id'],rule=row['rule'],supported=True)]
        with self.assertRaises(ValueError): join_schedule(schedule,[dict(row,outcome='NA')],[row])
    def test_im4_union_late_missing(self):
        def cp(i,a,b,t,auth=True,complete=True): return dict(id=i,start=a,end=b,received=t,authenticated=auth,complete=complete)
        r=im4(0,100,[cp(1,0,40,40),cp(2,30,60,60),cp(3,60,100,106),cp(4,60,80,None),cp(5,80,100,100,False)],5)
        self.assertEqual(r['coverage']['percent'],60); self.assertEqual(r['checkpoint_counts'],dict(on_time=2,late=1,missing=1,invalid=1))
    def test_im4_clip(self): self.assertEqual(im4(0,100,[dict(id=1,start=-5,end=110,received=110,authenticated=True,complete=True)],0)['coverage']['percent'],100)
    def test_im4_unknown(self): self.assertIsNone(im4(None,None,[],0)['coverage']['percent'])
    def test_m8(self): self.assertEqual(timing([10]*9+[None])['mean_ms'],10); self.assertEqual(timing([10]*9+[None])['failed'],1)
    def test_opportunities(self):
        r=opportunities([dict(id=1,supported=True,positive=True,matched=True),dict(id=2,supported=True,positive=True,matched=False,failed=True),dict(id=3,supported=True,positive=False,matched=False)])
        self.assertEqual(r['positive_detection']['percent'],50); self.assertEqual(r['negative_false_alarm']['percent'],0); self.assertEqual(r['failures'],1)
    def test_im3(self): self.assertEqual(im3([dict(id=1,phase='post_flight',reference_ms=10,finding_ms=30)])['post_flight']['mean_ms'],20)
    def test_im5(self): self.assertEqual(im5({'bytes':100,'cpu':0},{'bytes':120,'cpu':2})['bytes']['percent'],20); self.assertIsNone(im5({'cpu':0},{'cpu':2})['cpu']['percent'])
    def test_im6(self):
        r=dict(session_id='a',recoverable=True,all_authenticated=True,original_sequence=True,no_duplicates=True,within_window=True,late_flag_preserved=True)
        self.assertEqual(im6([r,dict(r,session_id='b',no_duplicates=False)])['recovery']['percent'],50)

if __name__=='__main__': unittest.main()
