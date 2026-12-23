import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from datetime import date
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ashare_data
from market import assess
from market_review import distribution, review, validate
from market_breadth import breadth


class MarketTests(unittest.TestCase):
    def test_turnover(self):
        with patch.object(ashare_data, "_get_tushare_client") as client, redirect_stdout(StringIO()) as out:
            row = dict(trade_date="20240819", north_money="12345.67", south_money="0")
            client.return_value.query.return_value = dict(ok=True, data=[row])
            result = ashare_data.cmd_hsgt_flow("20240819")
            self.assertEqual(result.data["north_turnover_million"], "12345.67")
        self.assertIn("北向成交总额 123.4567亿元", out.getvalue())
        self.assertIn("缺失", out.getvalue())
        self.assertNotIn("净流入", out.getvalue())
        self.assertNotIn("南向净额", out.getvalue())

    def test_watch_not_green(self):
        usd = assess(dict(fed_week=-4.9, sofr_gap=9, move=129, yen_week=-2.9, spread_month=-40))["usd"]
        self.assertEqual((usd["level"], usd["direction"], usd["alert"]), ("偏紧", "恶化", "关注"))
        self.assertEqual(usd["red_range"], [0, 0])

    def test_missing(self):
        self.assertEqual(assess({"move": 50})["usd"]["level"], "数据不足")
        self.assertEqual(assess({"move": 150})["usd"]["alert"], "警报")
        cn = assess(dict(shibor_week=51, bond_month=10))["cn"]
        self.assertEqual(cn["red_range"], [1, 2])
        self.assertEqual(cn["confidence"], "低")
        self.assertEqual(assess({})["mood"], "数据不足")

    def test_limits_and_conflict(self):
        result = assess(dict(fed_week=-5, move=130, sofr_gap=10, yen_week=-4,
                             spread_month=-60, pe_rank=90, margin5=-4, margin20=2,
                             volume_ratio=1, up_pct=10, up5=42, ma20=54))
        self.assertEqual(result["usd"]["red_range"], [1, 1])
        self.assertEqual(result["mood"], "多空并存")
        self.assertEqual((result["pulse"], result["short"]), ("普跌", "分化"))

    def test_breadth_sample(self):
        day = [dict(ts_code="A", close=11, pre_close=10), dict(ts_code="B", close=5, pre_close=5)]
        series = [day]*19 + [day+[dict(ts_code="C", close=4, pre_close=5)]]
        b = breadth(series)
        self.assertEqual((b["n20"], b["ma20"], b["down"]), (2, 50, 1))
        with self.assertRaises(ValueError):
            breadth(series[:-1])



class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(observed="2024-01-01", available="2024-01-02", unit="倍",
                        scope="HS300", formula="TTM", sources=[dict(origin="Tushare", ref="a", value=10)])
        self.data = dict(cutoff="2024-01-03", facts={"pe": self.row})

    def test_future_or_wrong_unit(self):
        for field, bad in [("available", "2024-01-04"), ("unit", "%"), ("scope", "")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate(dict(self.data, facts={"pe": dict(self.row, **{field: bad})}))

    def test_conflict_stale_same_source(self):
        self.row["sources"].append(dict(origin="tushare", ref="b", value=10))
        self.assertEqual(review(self.data)["verification"]["pe"], "单源")
        self.row["sources"][1].update(origin="other", value=20)
        self.assertNotIn("pe", review(self.data)["inputs"])
        self.data["cutoff"] = "2024-03-03"
        self.assertEqual(review(self.data)["verification"]["pe"], "缺失或过期")

    def test_audit_table_includes_only_accepted_values(self):
        import market_review
        import report_audit
        self.data["facts"]["bond10"] = dict(self.row, unit="%", sources=[
            dict(origin="a", ref="a", value=1), dict(origin="b", ref="b", value=2)])
        table = market_review.audit_table(self.data, review(self.data))
        self.assertNotIn("bond10", table)
        self.assertIn("单源", table)
        points, _ = report_audit.extract_data_points(table)
        self.assertEqual([p["reported_value"] for p in points], [10])

    def test_value(self):
        self.data["facts"]["bond10"] = dict(self.row, unit="%", sources=[dict(origin="ChinaBond", ref="b", value=2)])
        self.assertEqual(review(self.data)["yield_gap_pp"], 8)
        rows = [dict(ts_code=str(i), trade_date="20240103", pe_ttm=v)
                for i, v in enumerate([None, -1, 10, 15, 20, 30])]
        dist = distribution(rows, date(2024, 1, 3))
        self.assertEqual((dist["positive"], dist["under15"], dist["median"]), (4, 25, 17.5))

    def test_ten_year_curve_checks_level_and_monthly_change(self):
        curve = {"result": {"data": [
            dict(SOLAR_DATE="2024-01-02 00:00:00", EMM00166466="2.00", EMM00166469="2.50"),
            dict(SOLAR_DATE="2023-12-04", EMM00166466="2.10"),
            dict(SOLAR_DATE="2023-12-01", EMM00166466="2.05", EMM00166469="2.52")]}}
        for key, unit, value in (("bond10", "%", 2), ("bond_month", "bp", -5)):
            self.data["facts"][key] = dict(self.row, unit=unit, observed="2024-01-02",
                sources=[dict(origin="东方财富", ref="EMM00166466", value=value)])
        result = review(self.data, curve=curve)
        self.assertEqual(result["yield_gap_pp"], 8)
        self.assertEqual(result["treasury_check"]["base"], "2023-12-01")
        for key, wrong in (("bond10", "2.50"), ("bond_month", "-2")):
            item = self.data["facts"][key]["sources"][0]
            prior, item["value"] = item["value"], wrong
            with self.assertRaises(ValueError):
                review(self.data, curve=curve)
            item["value"] = prior
        rows = curve["result"]["data"]
        for bad in (rows[:2], rows + [rows[0]], [dict(rows[0], EMM00166466=None), rows[-1]]):
            with self.assertRaises(ValueError):
                review(self.data, curve={"result": {"data": bad}})

    def test_reject_thirty_year_column_without_raw_curve(self):
        for key, unit in (("bond10", "%"), ("bond_month", "bp")):
            self.data["facts"] = {key: dict(self.row, unit=unit,
                sources=[dict(origin="东方财富", ref="RPTA_WEB_TREASURYYIELD EMM00166469", value=2)])}
            with self.assertRaisesRegex(ValueError, "10 年"):
                review(self.data)

    def test_formula_and_comparable_cycles(self):
        self.row["formula"] = "=10+1"
        with self.assertRaises(ValueError):
            review(self.data)
        self.row.update(formula="同比", unit="%")
        self.data["facts"] = {"credit": self.row, "credit_prior": self.row}
        with self.assertRaises(ValueError):
            review(self.data)
        self.data["facts"]["credit_prior"] = dict(self.row, observed="2023-12-01")
        self.assertEqual(review(self.data)["cycle_change_pp"]["credit"], 0)


class RegressionTests(unittest.TestCase):
    def test_partial_independent_alert(self):
        r = assess(dict(yen_week=-4, accounts=51, margin5=-4))
        self.assertEqual(r["usd"]["signals"]["D4"], 2)
        self.assertEqual((r["votes"]["S1"], r["votes"]["S5"]), (-1, 1))

    def test_margin_scope(self):
        with patch.object(ashare_data, "_get_tushare_client") as client, redirect_stdout(StringIO()) as out:
            rows = [dict(trade_date="20250102", rzye=100000000, exchange_id=e)
                    for e in ("SSE", "SZSE", "BSE")]
            client.return_value.query.return_value = dict(ok=True, data=rows)
            ashare_data.cmd_margin(trade_date="20250102")
            rows[-1]["exchange_id"] = "SZSE"
            ashare_data.cmd_margin(trade_date="20250102")
        self.assertEqual(out.getvalue().count("合计=3.0000"), 1)
        self.assertIn("禁止", out.getvalue())

    def test_time_split(self):
        from market_replay import calibrate, evaluate
        train = [(date(2024, 1, 1), {"margin5": -4}, True)]*10
        test = [(date(2025, 1, 1), {"margin5": -4}, False)]*20
        result = calibrate(train+test, date(2025, 1, 1))["margin5"]
        self.assertEqual(result["train"][-1]["alert_pct"], 100)
        self.assertEqual(result["holdout"][-1]["alert_pct"], 0)
        self.assertIsNone(evaluate(test, "pe_rank", 85)["alert_pct"])

    def test_no_future_input(self):
        from market_replay import observations
        from datetime import timedelta
        start = date(2023, 1, 3)
        dates = [start+timedelta(days=i) for i in range(-1900, 12)]
        close = dict.fromkeys(dates, 100)
        close[dates[-1]] = 50
        obs = list(observations(close, close, {}, {}, {start: 999}, start,
                                start+timedelta(days=10), date(2025, 1, 1)))
        self.assertEqual(len(obs), 2)
        self.assertNotIn("sofr_gap", obs[0][1])
        self.assertFalse(any(r[2] for r in obs))
