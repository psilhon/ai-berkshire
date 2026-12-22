import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class EntryTests(unittest.TestCase):
    def test_five_entries_reference_existing_methods(self):
        for entry in ("market", "discover", "research", "track", "review"):
            with self.subTest(entry=entry):
                text = (ROOT / "skills" / f"{entry}.md").read_text()
                self.assertIn(f"name: {entry}\n", text)
                self.assertIn("$ARGUMENTS", text)
                self.assertIn(f"/{entry}", (ROOT / "docs/usage.md").read_text())
                methods = re.findall(r"`(skills/[a-z-]+\.md)`", text)
                self.assertTrue(methods)
                for method in methods:
                    self.assertTrue((ROOT / method).is_file(), method)

    def test_research_scopes_and_legacy_entry(self):
        text = (ROOT / "skills/research.md").read_text()
        for token in ("快速", "标准（默认）", "深度", "多公司对比",
                      "skills/investment-research.md", "skills/full-company-analysis-workbuddy.md"):
            self.assertIn(token, text)

    def test_standalone_html_preserves_source_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "示例.md"
            source = "导言\n## 核心结论\n独立分析\n```svg\n<svg>示例</svg>\n```"
            path.write_text(source)
            command = [sys.executable, str(ROOT / "tools/full_analysis_html.py"), "--report",
                       str(path), "--company", "测试", "--code", "EX", "--as-of", "2026-07-31"]
            subprocess.run(command, capture_output=True, check=True)
            page = path.with_suffix(".html").read_text()
            for word in ("独立分析", "导言", "未评估", "独立报告", "2026-07-31"):
                self.assertIn(word, page)
            for word in ("<svg>示例", "全量公司分析", "APPROVED"):
                self.assertNotIn(word, page)
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(path.read_text(), source)
            self.assertEqual(path.with_suffix(".html").read_text(), page)
