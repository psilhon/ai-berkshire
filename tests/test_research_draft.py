import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools import research_draft, research_review


class DraftTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "evidence").mkdir()
        self.artifact = dict(artifact_id="artifact.thesis-tracker", path="thesis.md",
                             accepted=True, formal=True)
        self.manifest = dict(run=dict(status="APPROVED", as_of="2026-01-01", run_id="test"),
                             company=dict(code="DEMO"), artifacts=[self.artifact])
        self.item = dict(id="A", series="margin", kind="assumption", low="30", due="2026-03-31",
                         metric="单季毛利率", availability="confirmed", evidence="季报附表及数据库",
                         basis=dict(currency="CNY", unit="%", period="quarter", start="2026-01-01",
                                    comparison="level", scope="合并"))
        self.report = self.block(self.item)
        self.write(self.report)

    def block(self, *items):
        return "```research-plan\n" + json.dumps(dict(items=items)) + "\n```\n"

    def write(self, body):
        raw = body.encode()
        (self.root / "thesis.md").write_bytes(raw)
        self.artifact["sha256"] = hashlib.sha256(raw).hexdigest()

    def generate(self):
        return research_draft.generate(self.root, self.manifest)

    def test_draft_cannot_be_scored_or_overwritten(self):
        receipt = self.generate()
        self.assertEqual(receipt, self.generate())
        path = self.root / receipt["path"]
        draft = json.loads(path.read_bytes())
        self.assertEqual(draft["origin_sha256"], self.artifact["sha256"])
        self.assertNotIn("registered_on", draft)
        with self.assertRaises(ValueError):
            research_review.plan_template(path.read_bytes())
        path.write_bytes(b"edited")
        with self.assertRaisesRegex(ValueError, "拒绝覆盖"):
            self.generate()
        self.assertEqual(path.read_bytes(), b"edited")

    def test_skip_partial_unaccepted_legacy_and_qualitative(self):
        self.manifest["run"]["status"] = "PARTIAL"
        self.assertEqual(self.generate()["status"], "skipped")
        self.manifest["run"]["status"] = "APPROVED"
        self.artifact["accepted"] = False
        self.assertEqual(self.generate()["status"], "skipped")
        self.artifact["accepted"] = True
        for body in ("普通论文", self.block()):
            self.write(body)
            self.assertEqual(self.generate()["status"], "skipped")
        self.assertFalse(list((self.root / "evidence").iterdir()))

    def test_composite_rule_is_not_a_scored_observation(self):
        rule = dict(self.item, id="R", kind="rule")
        with self.assertRaises(ValueError):
            research_draft.parse_plan(self.block(self.item, rule), self.manifest)
        text = self.report + "```json\n" + json.dumps(rule) + "\n```"
        result = research_draft.parse_plan(text, self.manifest)
        self.assertEqual(result["items"], [self.item])
        self.assertFalse(list((self.root / "evidence").iterdir()))

    def test_invalid_or_ambiguous_input(self):
        for body in (self.report * 2, self.report[:-4], self.block(self.item, self.item),
                     self.block(dict(self.item, series="")), self.block(dict(self.item, actual=33)),
                     self.block(dict(self.item, due="2025-12-31"))):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.write(body)
                self.generate()
        self.artifact["sha256"] = "bad"
        with self.assertRaisesRegex(ValueError, "摘要"):
            self.generate()
        self.artifact["path"] = "../outside.md"
        with self.assertRaises(ValueError):
            self.generate()
        self.assertFalse(list((self.root / "evidence").iterdir()))
