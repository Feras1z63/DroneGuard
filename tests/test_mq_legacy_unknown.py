import unittest
from droneguard.evaluation.metrics import score

class LegacyUnknownTests(unittest.TestCase):
    def test_unknown_in_general_denominator_only(self):
        rows = [dict(case=str(i),parent=str(i),kind='development',variant='B3',rule='altitude',truth_breached=t,outcome=o) for i,(t,o) in enumerate([(True,'Violation'),(False,'Compliant'),(None,'Inconclusive')])]
        result=score(rows)['B3']
        self.assertEqual(result['instances'],3)
        self.assertEqual(result['truth_unknown'],1)
        self.assertEqual(result['inconclusive_decision_rate']['denominator'],3)
        self.assertEqual(result['decision_coverage']['denominator'],3)
        self.assertEqual(result['false_compliance_rate']['denominator'],1)
        self.assertEqual(result['false_violation_rate']['denominator'],1)
        self.assertEqual(result['per_rule']['altitude']['instances'],3)
    def test_only_unknown(self):
        result=score([dict(case='x',parent='x',kind='development',variant='B0',rule='geofence',truth_breached=None,outcome='Inconclusive')])['B0']
        self.assertEqual(result['instances'],1)
        self.assertIsNone(result['false_compliance_rate']['value'])
        self.assertIsNone(result['false_violation_rate']['value'])
        self.assertEqual(result['inconclusive_decision_rate']['value'],1)
