import json
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import equity_dcf
import ipo_proceeds
import research_review as rr
import screen_evidence


class EvidenceTests(unittest.TestCase):
    def test_roe_either_current_or_three_year_improvement(self):
        check = screen_evidence.funnel_roe
        self.assertEqual(check([None, 11, 7]), "FAIL")
        self.assertEqual(check([11, None, 7]), "FAIL")
        self.assertEqual(check([None, 8, 9]), "UNKNOWN")
        self.assertEqual(check([11, 7, None]), "UNKNOWN")
        self.assertEqual(check([None, None, 16]), "PASS")
        self.assertEqual(check([None, None, 15]), "UNKNOWN")
        self.assertEqual(check([9, 10, 12]), "PASS")
        self.assertEqual(check([9, 9, 12]), "FAIL")
        self.assertEqual(check([10, 9, 12], threshold=11), "PASS")
        for values in ([9, 10], [1, 2, "NaN"]):
            with self.assertRaises(ValueError):
                check(values)

    def test_funnel_uses_partial_roe_history(self):
        company = dict(code="A", type="operating", years=[], funnel_roe=[None, 11, 7],
                       funnel=["UNKNOWN", "UNKNOWN", "PASS", "FAIL", "UNKNOWN"])
        payload = dict(as_of="2026-06-01", end_year=2025, companies=[company])
        self.assertEqual(screen_evidence.evaluate(payload)[0]["funnel"], "不足四项")
        self.assertEqual(company["funnel"][1], "UNKNOWN")
        company["funnel"][1] = "PASS"
        with self.assertRaises(ValueError):
            screen_evidence.evaluate(payload)

    def test_allowance_uses_gross_balance_and_excludes_target(self):
        def row(code, allowance):
            return dict(code=code, gross=100, allowance=allowance, net=100-allowance,
                        year=2025, available="2026-04-01")

        peers = [row("B", 4), row("C", 16)]
        def assess(*rows):
            return screen_evidence.allowance_check("A", rows, 2025, date(2026, 6, 1))
        result = assess(row("A", 4), *peers)
        self.assertEqual((result["median_pct"], result["status"]), (10, "FAIL"))
        self.assertEqual(assess(row("A", 5), *peers)["status"], "WARN")
        self.assertEqual(assess(row("A", 10), *peers)["status"], "PASS")
        self.assertEqual(assess(row("A", 3), row("B", 0))["status"], "SKIP")
        for broken in (dict(allowance=-1), dict(net=93), dict(code="B"),
                       dict(year=2024), dict(available="2027-05-01")):
            with self.assertRaises(ValueError):
                assess(dict(row("A", 3), **broken), *peers)

    def test_interest_expense_excludes_financing_business(self):
        row = dict(year=2025, total_profit=48, int_exp=1)
        self.assertIsNone(screen_evidence.quality("operating", [row], 2025)["values"]["interest"])
        row["fin_exp_int_exp"] = 2
        result = screen_evidence.quality("operating", [row], 2025)
        self.assertEqual(result["values"]["interest"], 25)
        self.assertIn("fin_exp_int_exp", result["derived"]["interest"])
        self.assertNotIn("interest", screen_evidence.quality("bank", [row], 2025)["values"])
        row.update(interest=26)
        self.assertEqual(screen_evidence.quality("operating", [row], 2025)["values"]["interest"], 26)

    def test_full_card_is_not_full_coverage(self):
        rows = [dict(rule=k, status="PASS", source="附注", reason="已核") for k in screen_evidence.RISK]
        rows[-1].update(status="SKIP", reason="缺少单列的资本化金额")
        result = screen_evidence.scorecard(rows)
        self.assertEqual(result["coverage"], "31/32")
        self.assertEqual(result["level"], "证据不足")
        for invalid in (rows[:-1], rows + rows[:1], rows[:-1] + [dict(rows[-1], reason=" ")]):
            with self.assertRaises(ValueError):
                screen_evidence.scorecard(invalid)

    def test_gordon_reverse_horizon(self):
        flows = [10, 11, 12]
        price = equity_dcf.dcf_value(flows, .09, .03, 10, 2)["per_share"]
        result = equity_dcf.reverse_dcf(price, 2, 10, .09, .03, flows, [.1], 100)
        self.assertEqual(result["required_year"], 4)
        self.assertAlmostEqual(result["fcf_required"], 12 * 1.03)
        self.assertAlmostEqual(100 * (1 + result["rows"][0]["implied_cagr"])**4, 123.6)
        self.assertIsNone(equity_dcf.reverse_dcf(1, 1, 0, .09, .03, flows, [.1], 100)
                          ["rows"][0]["implied_cagr"])

    def test_invalid_scenarios(self):
        for item in (dict(revenue=[2, 3], fcf_margin=[.1], prob=1),
                     dict(fcf=[1], prob=-.1), dict(fcf=[1], prob=float("nan"))):
            with self.assertRaises(SystemExit):
                equity_dcf.run_scenarios([item], .10, .02, 0, 1)

    def test_missing_supply_data_is_not_green(self):
        result = screen_evidence.bottleneck(["YELLOW"] + ["UNKNOWN"] * 5)
        self.assertEqual(result, dict(level="待补证", coverage="1/6", red_range=[0, 5]))
        for n, grade in enumerate(["非瓶颈", "B", "B", "A", "S", "S", "S"]):
            self.assertEqual(screen_evidence.bottleneck(["RED"]*n + ["GREEN"]*(6-n))["level"], grade)
        self.assertEqual(screen_evidence.bottleneck(["RED"]*4 + ["UNKNOWN"]*2)["level"], "S")
        with self.assertRaises(ValueError):
            screen_evidence.bottleneck(["RED"]*5)

    def test_ipo_net_and_rounding(self):
        data = dict(shares=10004, price=10, gross_wan="10.00", fees_wan="0.50",
                    net_wan="9.51", step_wan=".01", projects=[
                        dict(kind="planned", name="设备", wan=9),
                        dict(kind="cash_management", name="现金", wan=5),
                        dict(kind="replacement", name="置换", wan=2)])
        result = ipo_proceeds.reconcile(data)
        self.assertEqual(result["net_excess_wan"], Decimal(".51"))
        self.assertEqual(result["planned_wan"], 9)
        for invalid in (dict(shares=10004.5), dict(net_wan="9.52"), dict(step_wan="2"),
                        dict(projects=data["projects"]*2), dict(projects=data["projects"][1:])):
            with self.assertRaises(ValueError):
                ipo_proceeds.reconcile(dict(data, **invalid))


class PriceTests(unittest.TestCase):
    def setUp(self):
        self.end = date(2026, 12, 1)
        start, end = "2026-11-02", self.end.isoformat()
        basis = dict(start=start, comparison="level", period="interval", unit="%", currency="CNY",
                     scope="两端收盘价")
        row = dict(id="p", kind="relative_return", metric="超额", benchmark="I", basis=basis,
                   due=end, availability="confirmed", evidence="每日收盘行情")
        self.raw = json.dumps(dict(schema=rr.SCHEMA, company="A", items=[row], as_of=start)).encode()
        _, self.data = rr.plan_template(self.raw)
        self.obs = self.data["items"][0]
        quotes = {s: [dict(code=c, day=d, close=v) for c, d, v in
                      [("A", start, 10), ("A", end, 11), ("I", start, 100), ("I", end, 99)]]
                  for s in ("甲", "乙")}
        self.obs.update(basis=dict(basis, end=end), sources=list(quotes), price_quotes=quotes,
                        actual=10, benchmark_pct=-1, observed_on=end)

    def test_prices_and_benchmark(self):
        self.assertEqual(rr.review(self.raw, self.data, self.end)["metrics"]["excess_pp"]["n"], 1)
        self.obs["benchmark"] = "J"
        self.assertEqual(rr.review(self.raw, self.data, self.end)["counts"]["basis_mismatch"], 1)

    def test_wrong_prices_or_dates(self):
        for invalid in (dict(day="2026-11-03"), dict(close="0"), dict(close=11), dict(code="I")):
            self.obs["price_quotes"]["甲"][0] = dict(code="A", day="2026-11-02", close=10) | invalid
            with self.assertRaises(ValueError):
                rr.review(self.raw, self.data, self.end)

    def test_same_returns_different_prices(self):
        for row in self.obs["price_quotes"]["乙"]:
            row["close"] *= 2
        with self.assertRaisesRegex(ValueError, "跨渠道"):
            rr.review(self.raw, self.data, self.end)
