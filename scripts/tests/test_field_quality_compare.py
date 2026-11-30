"""The new evaluation cannot inflate extraction counts or lose guarded failures."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "handoff/verification/results/field-quality-20261130"


class FieldQualityEvidence(unittest.TestCase):
    def test_frozen_results_reproduce_and_preserve_denominators_and_decisions(self):
        actual = subprocess.check_output([sys.executable, str(ROOT / "handoff/verification/field_quality_compare.py"),
                                          str(RESULTS)], text=True)
        self.assertEqual(json.loads(actual), json.loads((RESULTS / "comparison.json").read_text()))
        report = json.loads(actual)
        for corpus, before, after in (("regression28", [6, 8], [8, 8]), ("independent18", [9, 13], [12, 13])):
            for app in ("savings-officer", "youth"):
                row = report[corpus][app]
                self.assertEqual(row["before"]["exact_fields"]["발급일"], before)
                self.assertEqual(row["after"]["exact_fields"]["발급일"], after)
                self.assertEqual(row["before"]["status_distribution"], row["after"]["status_distribution"])
                for field in ("성명", "생년월일"):
                    self.assertEqual(row["before"]["exact_fields"][field], row["after"]["exact_fields"][field])
                self.assertTrue(all(c["before"] is None and c["after"] is None for c in row["negative_controls"]))
                self.assertTrue(all("status" not in c["differences"] for c in row["changes"]))
                self.assertEqual(row["after"]["errors"], 0)
        self.assertEqual(report["regression28"]["savings-officer"]["after"]["exact_fields"]["성명"], [8, 16])
        self.assertEqual(report["independent18"]["savings-officer"]["after"]["normal_auto_pass"], [2, 12])

    def test_visible_source_risk_keeps_review_and_exact_subject_is_not_replaced(self):
        for app in ("savings-officer", "youth"):
            rows = [json.loads(s) for s in (RESULTS / f"after-{app}-independent18.jsonl").read_text().splitlines()][1:]
            by_id = {row["id"]: row for row in rows}
            covered = by_id["r-covered"]
            self.assertEqual(covered["status"], "NEEDS_REVIEW")
            self.assertIn("TEXT_NOT_SHOWN", covered["fallback"])
            self.assertEqual(covered["expected_fields"]["성명"], "표면인")
            self.assertEqual(covered["fields"]["초본신청인성명"], "정합성")
            delegate = by_id["r-distinct-requester"]["fields"]
            self.assertEqual(delegate["성명"], "정합성")
            self.assertEqual(delegate["초본신청인성명"], "차대리")
            self.assertNotEqual(delegate["생년월일"], delegate["초본신청인생년월일"])
            self.assertTrue(all(r["status"] != "PASS" for r in rows if r["family"] == "resident"))
