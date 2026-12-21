"""抽检准出回归。所有输入均为临时合成数据。"""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import report_audit as audit
import financial_rigor
import full_analysis_audit


def verdict(**changes):
    rows = [dict(id=i, label=f"字段{i}", reported_value=100, unit="亿",
                 fetched_value=100, fetched_source="甲", fetched_value2=100,
                 fetched_source2="乙") for i in range(1, 4)]
    rows[0].update(changes)
    with contextlib.redirect_stdout(io.StringIO()):
        return audit.render_verdict(rows)


class AuditIntegrity(unittest.TestCase):
    def test_missing_table_cells_cannot_shift_year(self):
        for header in ("| 指标 | 2024 | 2025 |", "| 指标 | | 2025 |"):
            points, _ = audit.extract_data_points(header + "\n|---|---|---|\n| 营收 | | 100亿 |")
            self.assertEqual([p["label"] for p in points], ["营收 · 2025"])

    def test_source_identity(self):
        for a, b in [("", ""), (" ", "甲"), ("甲", None), ("?", "乙"), ("\u200b", "甲"),
                     (" Ａ ", "a"), ("A B", "ab"), ("甲", "甲"),
                     ("https://www.a.test/1", "https://a.test:443/2"),
                     ("东方财富", "https://data.eastmoney.com/a")]:
            with self.subTest(a=a, b=b):
                out = verdict(fetched_source=a, fetched_source2=b)
                self.assertEqual(out["verdict"], "INSUFFICIENT")
                self.assertEqual(out["single_source_count"], 1)

    def test_identity_shared_with_other_checks(self):
        self.assertIsNone(full_analysis_audit._source_identity({"url": "not a url"}))
        with self.assertRaises(ValueError):
            financial_rigor.cross_validate("营收", {" X ": 10, "ｘ": 10})
        self.assertEqual(full_analysis_audit._source_identity({"publisher": "东方财富"}),
                         full_analysis_audit._source_identity({"url": "https://data.eastmoney.com/a"}))

    def test_id_must_be_unique_positive_integer(self):
        for bad in [None, False, -1, 0, "1", 2]:
            self.assertEqual(verdict(id=bad)["verdict"], "INSUFFICIENT")

    def test_exact_boundary_both_signs(self):
        for sign in ("", "-"):
            for val, expected in [("10.201", "PASS"), ("9.999", "PASS"),
                                  ("10.201000000000000000000000000001", "FAIL")]:
                out = verdict(reported_value=sign+"10.1", fetched_value=sign+val,
                              fetched_value2=sign+val)
                self.assertEqual(out["verdict"], expected)
                if expected == "FAIL":
                    self.assertEqual(out["fail_items"][0]["diff1_pct"], ">1.00")

    def test_invalid_numbers_are_not_evidence(self):
        for value in [True, "NaN", "Infinity", "bad", None]:
            self.assertEqual(verdict(reported_value=value)["verdict"], "INSUFFICIENT")
            self.assertEqual(verdict(fetched_value=value)["verdict"], "INSUFFICIENT")

    def test_mismatch_priority(self):
        self.assertEqual(verdict(fetched_source2="甲", fetched_value=50,
                                 fetched_value2=60)["verdict"], "FAIL")


class AuditCLI(unittest.TestCase):
    def cli(self, *args, code=0):
        proc = subprocess.run([sys.executable, audit.__file__, *map(str, args)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.report = Path(tmp.name) / "报告.md"
        self.result = Path(tmp.name) / "抽检.json"
        self.report.write_text("".join(f"营收{i}：10.10000000000000000001亿\n"
                                       for i in range(40)), encoding="utf-8")
        self.cli("extract", "--report", self.report, "--output", self.result)
        self.sample = json.loads(self.result.read_text(encoding="utf-8"))
        self.assertEqual(len(self.sample["items"]), 6)
        for row in self.sample["items"]:
            self.assertEqual(Decimal(row["reported_value"]), Decimal("10.10000000000000000001"))
            row.update(fetched_source="甲", fetched_value="10.201",
                       fetched_source2="乙", fetched_value2="10.1")

    def check(self, payload, expected="INSUFFICIENT"):
        self.result.write_text(json.dumps(payload), encoding="utf-8")
        out = self.cli("verdict", "--report", self.report, "--results-file", self.result,
                       "--output-json", code={"INSUFFICIENT": 2, "FAIL": 1, "PASS": 0}[expected])
        self.assertEqual(json.loads(out)["verdict"], expected)

    def test_roundtrip_reordered_and_mismatch(self):
        self.sample["items"].reverse()
        self.check(self.sample, "PASS")
        self.sample["items"][0].update(fetched_value=1, fetched_value2=2)
        self.check(self.sample, "FAIL")

    def test_changed_report_even_outside_sample(self):
        with self.report.open("a", encoding="utf-8") as stream:
            stream.write("新增说明")
        self.check(self.sample)

    def test_no_array_shortcut_or_changed_rows(self):
        rows = self.sample["items"]
        self.check(rows)
        for altered in [rows[1:], rows+[rows[0]], rows[:-1]+[rows[0]], [None]+rows[1:]]:
            self.check(dict(self.sample, items=altered))
        for key in ("label", "unit", "line_number", "reported_value", "raw_text", "id"):
            self.check(dict(self.sample, items=[dict(rows[0], **{key: "改动"})]+rows[1:]))

    def test_parameters_and_overwrite(self):
        self.check(dict(self.sample, seed=42))
        self.check(dict(self.sample, ratio="0.01"))
        before = self.result.read_bytes()
        self.cli("extract", "--report", self.report, "--output", self.result, code=2)
        self.assertEqual(self.result.read_bytes(), before)

    def test_invalid_input(self):
        for value in ["null", "{}", "[", "[]"]:
            out = self.cli("verdict", "--report", self.report, "--results", value,
                           "--output-json", code=2)
            self.assertEqual(json.loads(out)["verdict"], "INSUFFICIENT")
