import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from full_analysis_html import build_summary_page
from full_analysis_snapshot import sha256_file
from full_analysis_status import progress, summary_issue
from run_layout import AUDIT_RESULT_REL, REVIEW_SUMMARY_REL


class ProgressTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.md = self.root / "示例-总结报告.md"
        self.md.write_text("abc")
        self.summary = dict(path=self.md.name, formal=True, accepted=True,
                            sha256=sha256_file(self.md), bytes=3)
        self.manifest = {"run": {"status": "RUNNING"}, "skills": [{"status": "PASS"}],
                         "delivery": {"summary": self.summary}}

    def write(self, path, data):
        path = self.root / path
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(json.dumps(data))

    def test_early_delivery_cannot_imply_approval(self):
        self.assertEqual(progress(self.root, self.manifest)["delivery"], "已交付")
        html = build_summary_page("正文", company="示例", code="A", as_of="2026-11-11",
                                  skill_count=1, status="已交付 · 未评估")
        self.assertNotIn("APPROVED", html)
        self.write(AUDIT_RESULT_REL, {"status": "FAIL"})
        self.assertEqual(progress(self.root, self.manifest)["evaluation"], "未通过")
        self.write(AUDIT_RESULT_REL, {"status": "PASS"})
        self.write(REVIEW_SUMMARY_REL, {"overall_verdict": "REVIEW_PASSED"})
        self.assertEqual(progress(self.root, self.manifest)["evaluation"], "评估中")
        self.manifest["run"]["status"] = "APPROVED"
        self.assertEqual(progress(self.root, self.manifest)["evaluation"], "通过")
        (self.root / REVIEW_SUMMARY_REL).write_text("broken")
        self.assertEqual(progress(self.root, self.manifest)["evaluation"], "待核验")

    def test_approval_requires_the_displayed_registered_summary(self):
        self.manifest["run"]["status"] = "APPROVED"
        self.assertEqual(progress(self.root, self.manifest)["evaluation"], "待核验")
        self.assertEqual(progress(self.root, self.manifest, displayed_summary="other.md")["delivery"], "待核验")
        self.md.write_text("xyz")
        self.assertEqual(progress(self.root, self.manifest)["reason"], "summary_sha256_mismatch")
        self.md.write_text("xyz1")
        self.assertEqual(summary_issue(self.root, self.summary), "summary_size_mismatch")
        self.md.unlink()
        self.assertEqual(summary_issue(self.root, self.summary), "summary_missing")
        self.summary["path"] = "../outside.md"
        self.assertEqual(summary_issue(self.root, self.summary), "summary_invalid_path")

    def test_stopped_and_reworking(self):
        state = {"work_units": [{"status": "PENDING", "reuse_attempt": "a1"}]}
        self.assertEqual(progress(self.root, self.manifest, state=state)["delivery"], "待核验")
        self.manifest.pop("delivery")
        self.manifest["run"]["status"] = "STOPPED"
        self.assertEqual(progress(self.root, self.manifest)["delivery"], "已停止")
