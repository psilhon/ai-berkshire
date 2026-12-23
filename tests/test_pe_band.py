"""Trading-day boundaries and valuation series are independent of provider ordering."""
import json
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ashare_data as data
from ashare_plugin.tushare_verification import _pe_band_fields


def row(day, pe=10, ttm=15, pb=2):
    return dict(trade_date=day, pe=pe, pe_ttm=ttm, pb=pb)


def client_for(*rows):
    client = Mock()
    client.query.return_value = dict(ok=True, data=rows)
    return client


class TestPeBand(unittest.TestCase):
    def test_exact_window_dedup_precision_and_independent_ranks(self):
        client = client_for(row("20250815", "9.9999"), row("20200816"), row("20200815"),
                            row("20250816"), row("20200816", "10.0"), row("20210101", 9, 16, 3))
        band = data._pe_band(client, "600000.SH", 5, "20250815")
        self.assertEqual(client.query.call_args.kwargs["params"], dict(
            ts_code="600000.SH", start_date="20200816", end_date="20250815"))
        self.assertEqual((band["unique_days"], band["duplicates"]), (3, 1))
        self.assertEqual(band["pe"]["current_raw"], "9.9999")
        self.assertEqual(band["pe"]["current_pct"], 66.7)
        self.assertEqual(band["pe_ttm"]["current_pct"], 66.7)
        self.assertEqual(band["pb"]["n_le"], 2)

    def test_leap_day_and_last_observed(self):
        band = data._pe_band(client_for(row("20230228"), row("20240228")), "X", 1, "20240229")
        self.assertEqual(band["start_date"], "20230301")
        self.assertEqual(band["last_trade_date"], "20240228")
        self.assertEqual(band["unique_days"], 1)

    def test_unrankable_latest_is_not_zero_percentile(self):
        client = client_for(row("20240301", None, 0, -1), row("20240228", 3, "NaN", "bad"))
        band = data._pe_band(client, "X", 1, "20240301")
        for key in ("pe", "pe_ttm", "pb"):
            self.assertIsNone(band[key]["current_pct"])
            self.assertIsNone(band[key]["n_le"])
        self.assertEqual(band["pe"]["n_days"], 1)
        self.assertEqual(band["pe_ttm"]["excluded"], 2)

    def test_conflicting_duplicate_or_malformed_day_fails(self):
        for other in (row("20240301", ttm=20), row("2024031"), row("20240230"),
                      dict(row("20240302"), ts_code="Y")):
            with self.assertRaises(ValueError):
                data._pe_band(client_for(row("20240301"), other), "X", 1, "20240302")

    def test_long_window_fails_if_later_batch_failed(self):
        client = Mock()
        client.query.side_effect = [dict(ok=True, data=[row("20060101")]), dict(ok=False)]
        with self.assertRaises(ValueError):
            data._pe_band(client, "X", 20, "20240301")

    def test_historical_cli_does_not_mix_in_live_snapshot(self):
        client = client_for(row("20240101", 10, 11), row("20240201", 9, 12))
        with patch.object(data, "_get_tushare_client", return_value=client), patch.object(data, "_curl") as fetch:
            for structured in (True, False):
                with redirect_stdout(StringIO()) as out:
                    result = data.cmd_pe_band("600000", 5, structured, "20240202")
                self.assertTrue(result.ok)
                if structured:
                    self.assertEqual(json.loads(out.getvalue())["pe_ttm"]["current_pct"], 100)
                else:
                    self.assertIn("1/2", out.getvalue())
            fetch.assert_not_called()

    def test_snapshot_compares_ttm(self):
        fields = _pe_band_fields(dict(current_pe_qq=15, current_pb_qq=2, quote_date="20240301"),
                                 {"daily_basic": {"data": [row("20240301")]}})
        self.assertEqual(fields[0]["status"], "MATCH")
