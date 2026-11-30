"""Metric denominators must retain missed fields, deferrals and wrong passes."""
from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("independent_eval", Path(__file__).resolve().parents[2] / "handoff/verification/independent_eval.py")
evaluation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluation)


class EvaluationMetrics(unittest.TestCase):
    def output(self, rows, expected_count=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.jsonl"
            meta = {"meta": True, "app": "synthetic", "cases": len(rows) if expected_count is None else expected_count}
            path.write_text("\n".join(json.dumps(r) for r in [meta, *rows]))
            stream = io.StringIO()
            with redirect_stdout(stream): evaluation.summarize([path])
            return json.loads(stream.getvalue())["synthetic"]

    def row(self, id, suitability, status, expected_type=None, detected=None, expected_fields=None, fields=None):
        return dict(id=id, suitability=suitability, status=status, family="synthetic", seconds=.1,
                    process_peak_rss_mib=100, expected_type=expected_type, detected=detected,
                    expected_fields=expected_fields or {}, fields=fields or {})

    def test_false_pass_false_fail_and_missing_field_are_not_hidden_by_review(self):
        rows = [self.row("a", "suitable", "PASS", "T", "T", {"x": "N"}, {"x": "N"}),
                self.row("b", "suitable", "FAIL", "T", "T", {"x": "N"}),
                self.row("c", "incomplete", "PASS", "T", "U", {"x": "Q"}, {"x": "wrong"}),
                self.row("d", "unsuitable", "NEEDS_REVIEW"),
                self.row("e", "unreadable", "NOT_ASSESSED")]
        result = self.output(rows)
        for key in ("pass_suitability", "false_pass", "false_fail", "normal_auto_processing"):
            self.assertEqual(result[key], {"n": 1, "denominator": 2, "rate": .5})
        self.assertEqual(result["classification"]["n"], 2)
        self.assertEqual(result["classification"]["denominator"], 3)
        self.assertEqual(result["fields"]["x"]["n"], 1)
        self.assertEqual(result["fields"]["x"]["denominator"], 3)
        self.assertEqual(result["needs_review"]["denominator"], 5)
        self.assertEqual(result["not_assessed"]["rate"], .2)

    def test_no_passes_has_undefined_precision(self):
        result = self.output([self.row("a", "suitable", "NEEDS_REVIEW")])
        self.assertEqual(result["pass_suitability"], {"n": 0, "denominator": 0, "rate": None})
        self.assertEqual(result["normal_auto_processing"]["rate"], 0)

    def test_processing_error_remains_in_normal_automation_denominator(self):
        failed = self.row("failed", "suitable", "NOT_ASSESSED")
        failed.update(applicable=True, error="SyntheticReadError")
        result = self.output([self.row("ok", "suitable", "PASS"), failed])
        self.assertEqual(result["normal_auto_processing"], {"n": 1, "denominator": 2, "rate": .5})
        self.assertEqual(result["errors"], {"SyntheticReadError": 1})

    def test_incomplete_or_duplicate_results_are_rejected(self):
        row = self.row("a", "suitable", "PASS")
        with self.assertRaisesRegex(AssertionError, "incomplete"):
            self.output([row], expected_count=2)
        with self.assertRaisesRegex(AssertionError, "duplicate"):
            self.output([row, row])


if __name__ == "__main__": unittest.main()
