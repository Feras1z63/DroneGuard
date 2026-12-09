import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from v5_adapter import KEYS, RULES, read_table, score_outputs, sha256


class V5AdapterTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.truth = [dict(case_id="A5-H01", parent_id="H01", rule_id=rule,
                           truth_breach=label) for rule, label in zip(RULES, ("Breach", "No breach", "Unknown"))]
        self.support = [
            dict(case_id=case, parent_id="H01", rule_id=rule, truth_case_id="A5-H01",
                 support_c="true", support_v="true" if case == "A5-H01" else "false")
            for case in ("A5-H01", "A5-H01-COV") for rule in RULES
        ]
        self.mapping = [
            dict(case_id=case, parent_id="H01", v5_flight_id="F-development", evidence_dir=evidence,
                 report_path=path)
            for case, evidence, path in (("A5-H01", "F-development", "parent.json"),
                                         ("A5-H01-COV", "F-development__coverage", "derived.json"))
        ]
        for row in self.mapping:
            self.write_report(row, {"B3": {"rules": {
                "altitude": {"outcome": "Violation", "reason_code": "RULE_BREACH_CONFIRMED"},
                "geofence": {"outcome": "Compliant"}, "operating_time": {"outcome": "Inconclusive"},
            }}})

    def write_report(self, row, decisions):
        (self.root / row["report_path"]).write_text(json.dumps({
            "schema": "droneguard.flight_report/0.4.0-a5",
            "flight_id": row["v5_flight_id"], "evidence_dir": row["evidence_dir"],
            "decisions": decisions,
        }), encoding="utf-8")

    def score(self):
        return score_outputs(self.truth, self.support, self.mapping, self.root)

    def test_derived_inherits_truth_and_keeps_its_own_support(self):
        result = self.score()["variants"]["B3"]
        self.assertEqual(result["metrics"]["N_B"], 2)
        self.assertEqual(result["metrics"]["M7_U"], 1)
        derived = result["decisions"][3]
        self.assertEqual(derived["truth_case_id"], "A5-H01")
        self.assertEqual(derived["reason_code"], "RULE_BREACH_CONFIRMED")
        self.assertEqual(derived["report_sha256"], sha256((self.root / "derived.json").read_bytes()))

    def test_unknown_keeps_denominator_and_missing_results_stay_scheduled(self):
        self.mapping[1]["report_path"] = ""
        result = self.score()["variants"]
        metrics = result["B3"]["metrics"]
        self.assertEqual((metrics["N"], metrics["truth_unknown"], metrics["counts"]["E"]), (6, 2, 3))
        self.assertEqual(metrics["M5"]["denominator"], 6)
        self.assertEqual(result["B0"]["metrics"]["counts"]["E"], 6)

    def test_rejects_wrong_parent_label(self):
        self.support[3]["truth_case_id"] = "A5-H02"
        with self.assertRaisesRegex(ValueError, "Ground Truth parent or rule mismatch"):
            self.score()

    def test_rejects_report_with_wrong_evidence_identity(self):
        self.mapping[1]["report_path"] = "parent.json"
        with self.assertRaisesRegex(ValueError, "V5 report identity mismatch"):
            self.score()

    def test_rejects_report_from_different_native_parent(self):
        self.mapping[1]["v5_flight_id"] = "F-other"
        with self.assertRaisesRegex(ValueError, "V5 parent flight ID mismatch"):
            self.score()

    def test_rejects_missing_adjudication_for_conclusive_output(self):
        self.support[0]["support_v"] = ""
        with self.assertRaisesRegex(ValueError, "Missing independent support adjudication"):
            self.score()

    def test_reads_sheet_header_with_preamble_and_blank_rows(self):
        export = b',Instructions\n\n,Ground truth,case_id,parent_id,rule_id\n,Breach,A5-H01,H01,altitude\n,\n'
        rows = read_table(export, (*KEYS, "truth_breach"), {"Ground truth": "truth_breach"})
        self.assertEqual(rows, self.truth[:1])
