import contextlib
import io
import json
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ashare_data as market
import report_audit
import research_review
import screen_evidence as screen


class SourceTests(unittest.TestCase):
    def capture(self, fn, rows, *args):
        with patch.object(market, "_get_tushare_client") as get, \
                contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            client = get.return_value
            client.query.return_value = dict(ok=True, data=rows)
            fn(*args)
            return out.getvalue(), client.query

    def test_exact_annual_window(self):
        end = date.today().year - 1
        row = dict(ts_code="000001.SZ", report_type="1", end_date=f"{end}1231", ann_date=f"{end+1}0101")
        rows = [row, row, dict(row, report_type="2"), dict(row, end_date=f"{end}0930"),
                dict(row, end_date=f"{end-1}1231", ann_date="99991231")]
        for fn in (market.cmd_income_stmt, market.cmd_balance_sheet, market.cmd_cash_flow):
            output, query = self.capture(fn, rows, "000001", 2, True)
            self.assertEqual(json.loads(output), [row])
            self.assertEqual([c.kwargs["params"]["period"] for c in query.call_args_list],
                             [f"{end}1231", f"{end-1}1231"])

    def test_valuation_preserves_provider_basis(self):
        result = market._apply_market_effective_values(dict(pe="9"), dict(
            same_day=dict(total_share="1.25", pe=20, pe_ttm=10),
            fields=[dict(precedence_applied=True, field="pe", effective_value="20")]))
        self.assertEqual((result["pe"], result["pe_static"], result["pe_ttm"]), ("9", 20, 10))
        self.assertEqual(float(result["total_shares"]), 12500)

    def test_aggregate_turnover(self):
        day = "20250102"
        row = dict(name="样本", market_type=3, amount=125000000, trade_date=day)
        out, _ = self.capture(market.cmd_hsgt_top10, [row, dict(row, trade_date="20250101")], day)
        self.assertEqual(out.count("成交总额=1.2500亿元"), 1)
        self.assertIn("深股通", out)
        self.assertNotIn("净买=", out)
        self.assertEqual(market._flow_yi(12500, 10000), "1.2500亿元")
        self.assertEqual(market._flow_yi(None, 10000), "缺失")

    def test_industry_not_concept_or_stock(self):
        for source, amount in (("dc", 125000000), ("ths", 1.25)):
            row = dict(trade_date="20250102", content_type="行业", net_amount=amount,
                       industry="行业甲", name="行业甲")
            rows = [row, dict(row, name="概念乙", content_type="概念", industry=None)]
            out, query = self.capture(market.cmd_sector_flow, rows, source, "20250102")
            self.assertEqual(query.call_args.args[0], "moneyflow_ind_" + source)
            self.assertIn("+1.2500亿元", out)
            self.assertNotIn("概念乙", out)

    def test_segments_reconcile_before_percentages(self):
        rows = [dict(end_date="20241231", curr_type="CNY", bz_sales=v, bz_item=k)
                for k, v in (("产品", 100), ("甲", 90), ("乙", 10))]
        out, _ = self.capture(market.cmd_mainbz, rows, "000001")
        self.assertIn("90.0%", out)
        for invalid in (dict(bz_sales=8), dict(curr_type="USD"), dict(bz_item="甲")):
            out, _ = self.capture(market.cmd_mainbz, rows[:2]+[dict(rows[2], **invalid)], "000001")
            self.assertIn("不计算占比", out)
            self.assertNotIn("%", out)

    def test_dividend_stage_tax_and_dates(self):
        row = dict(end_date="20231231", cash_div_tax="1.25", cash_div="1",
                   ex_date="20240412", pay_date="20240415", div_proc="实施")
        rows = [row, row, dict(row, end_date="20241231", div_proc="预案"),
                dict(row, end_date="20221231", cash_div_tax=None)]
        with patch.object(market, "_safe_verification"), patch.object(market, "_print_verification"):
            out, query = self.capture(market.cmd_dividend_history, rows, "000001")
        self.assertIn("ex_date", query.call_args.kwargs["fields"])
        self.assertIn("实施  1.25", out)
        self.assertIn("20240412  20240415", out)
        self.assertIn("实施  缺失", out)
        self.assertIn("已除权）：1", out)

    @patch.object(market, "_get_tushare_client")
    def test_peers_listed_only(self, get_client):
        live = dict(ts_code="000001.SZ", l1_code="A", name="在市")
        old = dict(ts_code="000002.SZ", l1_code="A", name="已退市")
        client = get_client.return_value
        for listed in ([live], []):
            client.query.side_effect = [dict(ok=True, data=rows) for rows in
                                        [[live], [old, live, live], listed]]
            with contextlib.redirect_stdout(io.StringIO()) as out:
                result = market.cmd_peers("000001", "l1")
            self.assertEqual(bool(result), bool(listed))
            self.assertNotIn("已退市", out.getvalue())

    @patch.object(market, "_find_sw_index", return_value="SW")
    @patch.object(market, "_get_tushare_client")
    def test_comparison_omits_mismatched_day(self, get_client, index):
        base = dict(ts_code="000001.SZ", name="样本", industry="测试")
        for day in ("20260112", "20260113"):
            stock = dict(base, trade_date=day, pe=15, pe_ttm=13, pb=2)
            sector = dict(ts_code="SW", trade_date="20260113", pe=16, pb=2)
            get_client.return_value.query.side_effect = [dict(ok=True, data=[row])
                                                        for row in (base, sector, stock)]
            with contextlib.redirect_stdout(io.StringIO()) as out:
                market.cmd_industry_pe("000001", json_output=True)
            data = json.loads(out.getvalue())["stock_vs_industry"]
            self.assertEqual(bool(data), day == "20260113")
            if data:
                self.assertEqual(data["pe_ttm"], 13)
                self.assertNotIn("stock_vs_ind_pe", data)

    def test_term_dates(self):
        row = dict(name="甲", ann_date="20200101", begin_date="20200101", end_date="20990101")
        out, _ = self.capture(market.cmd_managers, [row, row, dict(row, name="乙", end_date="20200102"),
                              dict(row, name="丙", begin_date="20980101")], "000001")
        self.assertIn("筛得 1 人", out)

    def test_top_list_filter_runs_before_display_limit_and_scales_yuan(self):
        rows = [dict(ts_code="600000.SH", net_amount=None)] * 21
        rows += [dict(ts_code="000001.SZ", net_amount="-1234567.89", reason="异常波动")]
        table, _ = self.capture(market.cmd_top_list, rows, "20261222", "000001")
        self.assertIn("-123.4568万元", table)
        self.assertIn("异常波动", table)
        self.assertNotIn("600000.SH", table)
        empty, _ = self.capture(market.cmd_top_list, rows, "20261222", "000002")
        self.assertIn("匹配 0 条", empty)
        default, _ = self.capture(market.cmd_top_list, rows, "20261222")
        self.assertIn("净买=缺失", default)
        self.assertIn("仅显示前 20 条", default)

    def test_audit_preserves_link_text_without_counting_url(self):
        body = ("|项目|金额|文件|\n|---|---|---|\n"
                "|营业成本|[22万元](https://a.com/99.pdf)|[公告](https://www1.hkexnews.hk/123)|\n"
                "|销售费用|[原文](https://a.com/doc(88)) 44万元|<https://a.com/77>|")
        points, _ = report_audit.extract_data_points(body)
        self.assertEqual([p["reported_value"] for p in points], [22, 44])

    def test_audit_excludes_date_but_not_amount(self):
        points, _ = report_audit.extract_data_points("数据截止日：2025-02-01\n营收：2025亿元")
        self.assertEqual(len(points), 1)
        self.assertIn("营收", points[0]["label"])
        points, stats = report_audit.extract_data_points(
            "|指标|日期|金额|\n|---|---|---|\n|收入|2026-12-22|2026-12-22 约32亿元|")
        self.assertEqual([p["reported_value"] for p in points], [32])
        self.assertEqual(stats["filtered_year"], 1)


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.years = [dict(year=y, available=f"{y+1}-02-01", roe=9, gross=15, interest=2, shares=10,
                           net_margin=6, cfo=7, profit=10, capex=2) for y in range(2015, 2025)]

    def test_quality_windows(self):
        q = screen.quality("operating", self.years, 2024)
        self.assertEqual(q["coverage"], "7/7")
        self.assertEqual(q["values"]["fcf"], 25)
        self.assertEqual(str(q["values"]["cash_conversion"]), "0.7")
        self.assertEqual(screen.quality("bank", self.years, 2024)["coverage"], "3/3")
        self.years[-1]["profit"] = 0
        self.assertEqual(screen.quality("operating", self.years[1:], 2024)["missing"],
                         ["roe", "cash_conversion", "net_margin"])
        with self.assertRaises(ValueError):
            screen.quality("operating", self.years * 2, 2024)

    def test_cutoff(self):
        company = dict(code="EX", years=self.years, type="operating")
        with self.assertRaises(ValueError):
            screen.evaluate(dict(as_of="2025-01-01", end_year=2024, companies=[company]))

    def test_unknown_not_failure(self):
        self.assertEqual(screen.funnel(["PASS"]*2 + ["FAIL", "UNKNOWN", "UNKNOWN"]), "待补证")
        self.assertEqual(screen.funnel(["PASS"]*4 + ["NEAR"]), "标黄")
        self.assertEqual(screen.funnel(["FAIL"]*2 + ["UNKNOWN"]*3), "不足四项")

    def test_no_false_low_risk(self):
        self.assertEqual(screen.earnings({})["level"], "证据不足")
        self.assertEqual(screen.earnings({"0.2":"FAIL"})["level"], "触发硬门槛")
        data = dict.fromkeys(screen.RISK, "PASS")
        self.assertEqual(screen.earnings(data)["coverage"], "32/32")
        data.update(dict.fromkeys(["3.2", "2.3", "4.1"], "FAIL"))
        self.assertEqual(screen.earnings(data)["lower_bound"], 36)
        self.assertEqual(screen.earnings(data)["level"], "高")

    def test_registration_boundary(self):
        plan = dict(schema=research_review.SCHEMA, mode="prospective", registered_on="2025-01-15",
                    as_of="2025-01-01", items=[dict(due="2025-01-31")])
        for cutoff in (date(2025, 1, 14), date(2025, 2, 1)):
            with self.assertRaisesRegex(ValueError, "登记日"):
                research_review.review_items(plan, {}, {}, cutoff)
            plan["registered_on"] = "2025-01-31"


class ValuationScreenTests(unittest.TestCase):
    def spec(self, growth):
        return dict(pe="24", industry_pe="16", growth_pct=growth, growth_year=2025)

    def test_strict_peg(self):
        for growth, status in [(16, "FAIL"), ("16.01", "PASS"), (-2, "FAIL"),
                               (0, "FAIL"), (None, "UNKNOWN")]:
            self.assertEqual(screen.funnel_valuation(self.spec(growth), 2025)["status"], status)

    def test_missing_or_negative_pe(self):
        for field in ("pe", "industry_pe"):
            for value in (0, -1, None):
                spec = {**self.spec(20), field: value}
                self.assertEqual(screen.funnel_valuation(spec, 2025)["status"], "UNKNOWN")

    def test_year_and_finiteness(self):
        with self.assertRaises(ValueError):
            screen.funnel_valuation(self.spec(15), 2024)
        with self.assertRaises(ValueError):
            screen.funnel_valuation(self.spec("Infinity"), 2025)

    def test_turnaround_cannot_relax_valuation(self):
        for prior, status in [(None, "UNKNOWN"), (-100, "FAIL"), (0, "FAIL"), (10, "PASS")]:
            spec = dict(self.spec(110), prior_profit=prior)
            result = screen.funnel_valuation(spec, 2025)
            self.assertEqual(result["status"], status)
            self.assertEqual(result["peg"] is not None, prior == 10)

    def test_combined_funnel(self):
        company = dict(code="EX", type="operating", years=[], funnel_roe=[10, 11, 12],
                       funnel_valuation=self.spec(16), funnel=["UNKNOWN"] * 2 + ["PASS"] * 3)
        payload = dict(as_of="2026-12-01", end_year=2025, companies=[company])
        self.assertEqual(screen.evaluate(payload)[0]["funnel"], "复核未过项")
        company["funnel"][0] = "NEAR"
        with self.assertRaises(ValueError):
            screen.evaluate(payload)
