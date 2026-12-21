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


class RegisteredPlanTests(unittest.TestCase):
    def setUp(self):
        self.basis = dict(currency="CNY", unit="%", period="quarter", start="2026-07-01",
                          comparison="yoy", scope="产品甲全球销售额")
        self.row = dict(id="sales", metric="示例公司产品甲销售同比", kind="assumption",
                        low="30", due="2026-09-30", basis=self.basis,
                        availability="confirmed", evidence="季报产品表与行业数据库均有同口径历史值")
        self.plan = dict(schema="research-plan/v2", as_of="2026-07-15", items=[self.row])
        self.cutoff = date(2026, 12, 1)

    def prepare(self):
        raw = json.dumps(self.plan).encode()
        _, data = plan_template(raw)
        return raw, data

    def observed(self):
        raw, data = self.prepare()
        data["items"][0].update(actual=27, observed_on="2026-11-05", sources=["甲", "乙"],
                                basis=dict(self.basis, end=self.row["due"]))
        return raw, data

    def test_template_requires_independent_observation(self):
        _, data = self.prepare()
        self.assertEqual(data["items"][0]["basis"], dict.fromkeys((*self.basis, "end")))
        raw, data = self.observed()
        result = review(raw, data, self.cutoff)
        self.assertEqual(result["metrics"]["assumption_hit_pct"], dict(n=1, mean="0"))

    def test_basis_changes_cannot_improve_score(self):
        for key, value in dict(currency="USD", unit="倍", start="2026-01-01",
                               end="2026-06-30", period="ytd", comparison="qoq",
                               scope="公司合并收入").items():
            with self.subTest(field=key):
                raw, data = self.observed()
                data["items"][0].update(actual=34, requires_revision=True)
                data["items"][0]["basis"][key] = value
                result = review(raw, data, self.cutoff)
                self.assertEqual(result["counts"]["basis_mismatch"], 1)
                self.assertIn(key, result["items"][0]["differences"])
                self.assertEqual(result["metrics"]["assumption_hit_pct"]["n"], 0)
                self.assertFalse(result["awaiting_revision"])

    def test_missing_basis_does_not_inherit_plan(self):
        raw, data = self.observed()
        del data["items"][0]["basis"]
        self.assertEqual(review(raw, data, self.cutoff)["counts"]["basis_mismatch"], 1)

    def test_watch_only_and_late_disclosure(self):
        self.row.update(availability="watch_only", evidence="缺少分部季度成本")
        raw, data = self.observed()
        result = review(raw, data, self.cutoff)
        self.assertEqual(result["counts"]["watch_only"], 1)
        self.assertEqual(result["metrics"]["assumption_hit_pct"]["n"], 0)
        self.row.update(availability="confirmed")
        raw, data = self.observed()
        obs = data["items"][0]
        obs.update(actual=None, unavailable_reason="本季停止披露")
        self.assertEqual(review(raw, data, self.cutoff)["counts"]["unavailable"], 1)
        early = review(raw, data, date(2026, 10, 1))
        self.assertEqual(early["counts"]["missing"], 1)
        self.assertNotIn("本季停止披露", str(early))
        obs["actual"] = 34
        with self.assertRaises(ValueError):
            review(raw, data, self.cutoff)

    def test_period_and_missing_fields_rejected_at_registration(self):
        for patch in (dict(currency=""), dict(period="annual"), dict(period="ytd", comparison="qoq"),
                      dict(start="2026-09-30"), dict(scope=" "), dict(comparison="growth"),
                      dict(unit=None), dict(currency="人民币")):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.row["basis"] = dict(self.basis, **patch)
                self.prepare()
        self.row["basis"] = self.basis
        for field in ("evidence", "availability"):
            saved = self.row.pop(field)
            with self.assertRaises(ValueError):
                self.prepare()
            self.row[field] = saved

    def test_unrecognized_or_omitted_version_never_silently_downgrades(self):
        self.plan["schema"] = "research-plan/v3"
        with self.assertRaises(ValueError):
            self.prepare()
        del self.plan["schema"]
        with self.assertRaises(ValueError):
            self.prepare()

    def test_annual_target_cannot_be_evaluated_with_interim_roe(self):
        self.row.update(metric="年度加权 ROE", due="2026-12-31", low="6")
        self.basis.update(start="2026-01-01", period="annual", scope="合并报表加权 ROE",
                          comparison="level")
        raw, data = self.observed()
        obs = data["items"][0]
        obs.update(actual="5.79", observed_on="2026-10-31")
        obs["basis"].update(period="ytd", end="2026-09-30")
        early = review(raw, data, self.cutoff)
        self.assertEqual(early["counts"]["pending"], 1)
        # 到期后重新读取原来那条中期记录，不能把它当成全年值。
        result = review(raw, data, date(2027, 4, 1))
        self.assertEqual(result["counts"]["basis_mismatch"], 1)
        self.assertEqual(result["metrics"]["assumption_hit_pct"]["n"], 0)

    def test_documented_example_and_cli(self):
        root = Path(__file__).resolve().parents[1]
        tool = root / "tools/research_review.py"
        guide = (root / "docs/research-review.md").read_text(encoding="utf-8")
        def example(section):
            return guide.split("## " + section + "\n", 1)[1].split("```json", 1)[1].split("```", 1)[0]

        plan, observation = example("登记事前计划"), example("到期复核")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "plan.json"
            path.write_text(plan, encoding="utf-8")
            args = [sys.executable, tool, "--plan", path]
            check = json.loads(subprocess.check_output([*args, "--check-plan"]))
            self.assertEqual(check["mode"], "prospective")
            self.assertEqual(check["confirmed"], ["A1"])
            self.assertEqual(check["watch_only"], ["A2"])
            data = json.loads(subprocess.check_output([*args, "--template"]))
            self.assertEqual(data["plan_sha256"], check["plan_sha256"])
            data["items"][0] = json.loads(observation)
            obs = Path(temp) / "observations.json"
            obs.write_text(json.dumps(data), encoding="utf-8")
            result = json.loads(subprocess.check_output(
                [*args, "--observations", obs, "--as-of", "2025-11-30"]))
            self.assertEqual(result["counts"]["watch_only"], 1)
            self.assertEqual(result["metrics"]["assumption_hit_pct"], dict(n=1, mean="0"))
            self.assertEqual(result["metrics"]["revision_days"], dict(n=1, mean="3"))

    def test_cli_rejects_old_plan_for_new_registration(self):
        path = Path(__file__).resolve().parents[1] / "tools/research_review.py"
        with tempfile.TemporaryDirectory() as temp:
            plan = Path(temp) / "old.json"
            plan.write_text(json.dumps({"as_of": "2025-01-01", "items": [
                dict(id="old", kind="assumption", metric="旧指标", low="20", due="2025-03-31")
            ]}), encoding="utf-8")
            result = subprocess.run([sys.executable, path, "--plan", plan, "--check-plan"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("research-plan/v2", result.stderr)
