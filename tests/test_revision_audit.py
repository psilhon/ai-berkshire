import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.revision_audit import verify


class RevisionAuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.old = Path(tmp.name) / "before"
        self.new = Path(tmp.name) / "after"
        self.old.mkdir()
        self.new.mkdir()
        original = "两组资金异号"
        (self.old / "a.md").write_text(original)
        self.quote = "同日同号，净额 1.23 亿元"
        (self.new / "a.md").write_text(self.quote)
        self.calc = dict(expr="(100+22.5)/100", display="1.23", quote=self.quote)
        self.item = dict(id="flow", report="a.md", remove=[original], require=[self.quote],
                         baseline_sha256=hashlib.sha256(original.encode()).hexdigest(),
                         calculations=[self.calc])

    def run_case(self):
        return verify(self.old, self.new, {"issues": [self.item]})["status"]

    def test_rounding(self):
        self.assertEqual(self.run_case(), "PASS")

    def test_append_only(self):
        (self.new / "a.md").write_text("两组资金异号\n" + self.quote)
        self.assertEqual(self.run_case(), "FAIL")

    def test_new_contradiction_is_not_required_in_original(self):
        self.item["forbid"] = ["净额 1.22 亿元"]
        self.assertEqual(self.run_case(), "PASS")
        (self.new / "a.md").write_text(self.quote + "\n小结净额 1.22 亿元")
        result = verify(self.old, self.new, {"issues": [self.item]})
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["issues"]["flow"]["forbidden_lines"], [[2]])
        self.item["forbid"] = []
        with self.assertRaises(ValueError):
            self.run_case()

    def test_deletion(self):
        (self.new / "a.md").write_text("待核")
        self.assertEqual(self.run_case(), "FAIL")

    def test_wrong_baseline(self):
        self.item["baseline_sha256"] = "wrong"
        with self.assertRaises(ValueError):
            self.run_case()

    def test_absent_original(self):
        self.item["remove"] = ["未出现的论断"]
        self.assertEqual(self.run_case(), "FAIL")

    def test_bad_arithmetic(self):
        self.calc["expr"] = "1.1+0.1"
        self.assertEqual(self.run_case(), "FAIL")

    def test_numeric_boundaries(self):
        for token in ["11.23", "1.234", "−1.23", "-1.23"]:
            self.calc["quote"] = self.item["require"][0] = token
            with self.assertRaises(ValueError):
                self.run_case()

    def test_invalid_plan(self):
        for items in [[], [self.item, self.item]]:
            with self.assertRaises(ValueError):
                verify(self.old, self.new, {"issues": items})

    def test_bad_expression(self):
        for expr in ["1/0", "2**9", "__import__('os')"]:
            self.calc["expr"] = expr
            with self.assertRaises(ValueError):
                self.run_case()

    def test_escape(self):
        self.item["report"] = "../before/a.md"
        with self.assertRaises(ValueError):
            self.run_case()

    def test_fact_binding(self):
        self.item["facts"] = {"f": {"field": "terminal", "period": "year3", "value": "8"}}
        row = dict(path="a.md", sha256=hashlib.sha256(self.quote.encode()).hexdigest(),
                   formal=True, accepted=True)
        fact = dict(skill_id="a", fact_id="f", field="terminal", period="year3", value=8)
        ledger = dict(skills=[dict(skill_id="a", artifact_records=[row])], facts=[fact])
        file = self.new / "evidence/00-analysis-manifest.json"
        file.parent.mkdir()
        file.write_text(json.dumps(ledger))
        self.assertEqual(self.run_case(), "PASS")
        self.item["forbid"] = ["净额 1.22 亿元"]
        fact["scope"] = "净额 1.22 亿元"
        file.write_text(json.dumps(ledger))
        self.assertEqual(self.run_case(), "FAIL")
        del fact["scope"]
        file.write_text(json.dumps(ledger))
        self.assertEqual(self.run_case(), "PASS")
        for obj, key, wrong in [(row, "accepted", False), (row, "sha256", "stale"),
                                (fact, "skill_id", "other"), (fact, "period", "today"),
                                (fact, "field", "present_value"), (fact, "value", 10)]:
            with self.subTest(key=key):
                saved = obj[key]
                obj[key] = wrong
                file.write_text(json.dumps(ledger))
                self.assertEqual(self.run_case(), "FAIL")
                obj[key] = saved
        ledger["facts"].append(fact)
        file.write_text(json.dumps(ledger))
        self.assertEqual(self.run_case(), "FAIL")
