import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from v5_adapter import KEYS, RULES, capture, read_table, score, sha256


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
        self.schedule = self.csv("schedule.csv", [
            {name: row[name] for name in KEYS} for row in self.support
        ])
        self.schedule_sha = sha256(self.schedule.read_bytes())
        self.case_map = self.root / "case_map.csv"
        self.captured = self.root / "capture.json"
        self.result = self.root / "score.json"

    def csv(self, name, rows):
        path = self.root / name
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
        return path

    def write_report(self, row, decisions):
        data = json.dumps({
            "schema": "droneguard.flight_report/0.4.0-a5",
            "flight_id": row["v5_flight_id"], "evidence_dir": row["evidence_dir"],
            "decisions": decisions,
        }).encode("utf-8")
        (self.root / row["report_path"]).write_bytes(data)
        row["report_sha256"] = sha256(data)

    def capture(self):
        self.csv(self.case_map.name, self.mapping)
        return capture(self.schedule, self.schedule_sha, self.case_map, self.captured)

    def score(self):
        digest = self.capture()
        truth = self.csv("truth.csv", self.truth)
        support = self.csv("support.csv", self.support)
        return score(self.schedule, self.schedule_sha, self.captured, digest, truth, support, self.result)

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
        self.mapping[1]["report_sha256"] = ""
        result = self.score()["variants"]
        metrics = result["B3"]["metrics"]
        self.assertEqual((metrics["N"], metrics["truth_unknown"], metrics["counts"]["E"]), (6, 2, 3))
        self.assertEqual(metrics["M5"]["denominator"], 6)
        self.assertEqual(result["B0"]["metrics"]["counts"]["E"], 6)

    def test_missing_case_cannot_drop_from_frozen_schedule(self):
        self.mapping.pop()
        self.support = self.support[:3]
        with self.assertRaisesRegex(ValueError, "Case map must match the frozen cases"):
            self.capture()
        self.assertFalse(self.captured.exists())

    def test_missing_support_cannot_drop_from_frozen_schedule(self):
        self.support.pop()
        with self.assertRaisesRegex(ValueError, "sufficiency must match the frozen"):
            self.score()

    def test_report_bytes_must_match_supplied_digest(self):
        report = self.root / self.mapping[0]["report_path"]
        report.write_bytes(report.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "V5 report .* SHA-256 missing or mismatched"):
            self.capture()
        self.assertFalse(self.captured.exists())

    def test_report_requires_expected_digest(self):
        self.mapping[0]["report_sha256"] = ""
        with self.assertRaisesRegex(ValueError, "V5 report .* SHA-256 missing or mismatched"):
            self.capture()

    def test_schedule_requires_pinned_digest(self):
        self.schedule.write_bytes(self.schedule.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "Frozen schedule SHA-256"):
            self.capture()

    def test_changed_capture_fails_before_opening_labels(self):
        digest = self.capture()
        self.captured.write_bytes(self.captured.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "Captured output SHA-256"):
            self.score_without_label_reads(digest)

    def test_changed_schedule_fails_before_opening_labels(self):
        digest = self.capture()
        self.schedule.write_bytes(self.schedule.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "Frozen schedule SHA-256"):
            self.score_without_label_reads(digest)

    def test_capture_for_different_schedule_fails_before_opening_labels(self):
        digest = self.capture()
        self.schedule.write_bytes(self.schedule.read_bytes() + b"\n")
        self.schedule_sha = sha256(self.schedule.read_bytes())
        with self.assertRaisesRegex(ValueError, "Captured output does not match the frozen schedule"):
            self.score_without_label_reads(digest)

    def score_without_label_reads(self, digest):
        truth_path, support_path = self.root / "truth.csv", self.root / "support.csv"
        original_read = Path.read_bytes

        def guard_read(path):
            if path in (truth_path, support_path):
                self.fail("Attempted to open labels before verifying the capture and schedule")
            return original_read(path)

        with patch.object(Path, "read_bytes", guard_read):
            score(self.schedule, self.schedule_sha, self.captured, digest, truth_path, support_path, self.result)

    def test_rejects_wrong_parent_label(self):
        self.support[3]["truth_case_id"] = "A5-H02"
        with self.assertRaisesRegex(ValueError, "Ground Truth parent or rule mismatch"):
            self.score()

    def test_rejects_report_with_wrong_evidence_identity(self):
        self.mapping[1]["report_path"] = "parent.json"
        self.mapping[1]["report_sha256"] = self.mapping[0]["report_sha256"]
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
