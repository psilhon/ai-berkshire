import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from research_review import plan_template, review


class ReviewTests(unittest.TestCase):
    def setUp(self):
        rows = [
            dict(kind="forecast", expected="110"),
            dict(kind="assumption", low="15"),
            dict(kind="valuation", low=80, high=100),
            dict(kind="risk", flagged=True), dict(kind="risk", flagged=False),
            dict(kind="relative_return", benchmark="指数"),
        ]
        self.raw = json.dumps(dict(as_of="2025-01-01", items=[
            dict(id=str(i), metric="指标", due="2025-12-31", **row) for i, row in enumerate(rows)
        ])).encode()
        _, self.data = plan_template(self.raw)
        self.rows = self.data["items"]
        for row, actual in zip(self.rows, [100, 15, 110, True, True, "3.1"]):
            row.update(actual=actual, observed_on="2026-01-01", sources=["甲", "乙"])
        self.rows[-1]["benchmark_pct"] = "1.9"
        self.rows[2].update(requires_revision=True, revised_on="2026-01-04")
        self.cutoff = date(2026, 1, 5)

    def test_cli_template_and_review_never_overwrite_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            plan = Path(temp) / "plan.json"
            obs = Path(temp) / "obs.json"
            result = Path(temp) / "result.json"
            plan.write_bytes(self.raw)
            tool = Path(__file__).resolve().parents[1] / "tools/research_review.py"
            args = [sys.executable, tool, "--plan", plan]
            create = [*args, "--template", "--output", obs]
            subprocess.run(create, check=True)
            self.assertEqual(json.loads(obs.read_bytes())["plan_sha256"], self.data["plan_sha256"])
            obs.write_text(json.dumps(self.data), encoding="utf-8")
            before = obs.read_bytes()
            duplicate = subprocess.run(create, capture_output=True)
            self.assertEqual(duplicate.returncode, 2)
            self.assertEqual(obs.read_bytes(), before)
            subprocess.run([*args, "--observations", obs, "--as-of", str(self.cutoff),
                            "--output", result], check=True)
            self.assertEqual(json.loads(result.read_bytes())["counts"]["reviewed"], 6)

    def test_scores_and_denominators(self):
        result = review(self.raw, self.data, self.cutoff)
        self.assertEqual(result["counts"]["reviewed"], 6)
        scores = result["metrics"]
        self.assertEqual(scores["risk_recall_pct"], {"n": 2, "mean": "50"})
        for key, mean in dict(forecast_mape_pct="10", assumption_hit_pct="100",
                              valuation_coverage_pct="0", risk_precision_pct="100",
                              revision_days="3", excess_pp="1.2").items():
            self.assertEqual(scores[key], {"n": 1, "mean": mean})

    def test_missing_zero_and_future(self):
        self.rows[0]["actual"] = 0
        self.rows[1]["sources"] = [" A ", "a"]
        self.rows[3]["observed_on"] = "2026-02-01"
        self.rows.pop()
        result = review(self.raw, self.data, date(2026, 1, 2))
        self.assertEqual(result["counts"], dict(reviewed=3, pending=0, insufficient_sources=1, missing=2))
        self.assertEqual(result["awaiting_revision"], ["2"])
        self.assertEqual(result["metrics"]["forecast_mape_pct"], {"n": 0, "mean": None})
        self.assertEqual(result["items"][0]["absolute_error"], 110)
        self.assertEqual(review(self.raw, self.data, date(2025, 5, 1))["counts"]["pending"], 6)

    def test_missing_benchmark_is_not_zero(self):
        self.rows[-1]["benchmark_pct"] = None
        result = review(self.raw, self.data, self.cutoff)
        self.assertEqual(result["metrics"]["excess_pp"], {"n": 0, "mean": None})
        self.assertEqual(result["counts"]["missing"], 1)

    def test_wrong_plan_duplicate_and_invalid_dates(self):
        with self.assertRaises(ValueError):
            review(self.raw+b" ", self.data, self.cutoff)
        self.rows.append(self.rows[0])
        with self.assertRaises(ValueError):
            review(self.raw, self.data, self.cutoff)
        self.rows.pop()
        self.rows[0]["observed_on"] = "2025-01-01"
        with self.assertRaises(ValueError):
            review(self.raw, self.data, self.cutoff)
