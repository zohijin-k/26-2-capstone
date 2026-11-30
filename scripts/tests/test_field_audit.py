"""Frozen evidence reconciliation: never credit aliases as exact extraction."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("field_audit", ROOT / "handoff/verification/field_audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class FrozenFieldAudit(unittest.TestCase):
    def test_all_misses_accounted_for_without_changing_original_metrics(self):
        reports = [audit.audit(ROOT / "handoff/verification/results" / f"independent-20261130-{app}.jsonl")
                   for app in ("officer", "youth")]
        for report in reports:
            self.assertEqual(report["exact_fields"]["성명"], [8, 16])
            self.assertEqual(report["exact_fields"]["생년월일"], [8, 15])
            self.assertEqual(report["normal_exact_fields"]["성명"], [3, 6])
            self.assertEqual(len(report["mismatches"]), 20)
            self.assertNotIn("unclassified_requires_review", report["causes"])
            self.assertEqual(sum(report["causes"].values()), 20)
            self.assertEqual(report["review_aid_proxy"]["gold_slots"], 28)
            self.assertIsNone(report["review_aid_proxy"]["time_saved"])
            missing_dates = [r for r in report["excluded_gold_slots"]
                             if r["reason"] == "source_date_intentionally_absent"]
            self.assertEqual(len(missing_dates), 4)
            self.assertTrue(all(r["observed"] is None for r in missing_dates))
        # Business applicability and findings differ; extraction observations do not.
        keys = ("id", "field", "expected", "actual", "cause", "alias_value")
        observations = lambda report: [tuple(row[k] for k in keys) for row in report["mismatches"]]
        self.assertEqual(observations(reports[0]), observations(reports[1]))
