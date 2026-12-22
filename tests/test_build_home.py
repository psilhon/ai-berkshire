import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import build_home as home

DAY = date(2026, 8, 31)


class HomeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name) / "local"

    def put(self, rel, text):
        path = self.base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def test_history_search_links_and_private_boundaries(self):
        for i in (1, 2):
            path = self.put(f"Company/000001.SZ-示例/2026080{i}/示例-总结报告.md",
                            f"数据截止日：2026-08-0{i}\n一句话总结：第{i}次研究的主要判断与证据。")
        self.put("reports/行业 #1.md", "主题")
        self.put("IPO/示例/<test>.md", "首次公开")
        self.put("reviews/示例/复盘看板.html", "看板")
        self.put("reports/portfolio-latest.md", "禁止收录")
        private = self.put("其他/保密.md", "禁止收录")
        (self.base / "reports/秘密.md").symlink_to(private.parent.parent.parent / "outside.md")
        private_outside = self.base.parent / "outside.md"
        private_outside.write_text("禁止收录")
        old = path.read_bytes()
        home.rebuild(self.base, DAY)
        page = (self.base / "index.html").read_text()
        self.assertTrue(home.rebuild(self.base, DAY, check=True)["current"])
        self.assertEqual(old, path.read_bytes())
        for token in ("上次结论", "000001.SZ", "第1次研究", "最新", "历史", "行业与专题",
                      "复盘看板", "&lt;test&gt;", "%23", "查看该公司历史"):
            self.assertIn(token, page)
        for token in ("禁止收录", "portfolio-latest", "秘密.md", "<test>", str(self.base), "{{"):
            self.assertNotIn(token, page)

    def test_batch_isolation_and_bad_references(self):
        raw = json.dumps({"as_of": "2026-03-01", "items": [
            {"id": "sales", "metric": "销售", "kind": "forecast", "due": "2026-06-30", "expected": 123}]})
        self.put("reviews/a/p.json", raw)
        _, template = home.research_summary.rr.plan_template(raw.encode())
        self.put("reviews/a/o.json", json.dumps(template))
        self.put("reviews/a/manifest.json", json.dumps([{"company": "EX", "plan": "p.json",
                  "series": "sales", "observations": "o.json"}]))
        self.put("reviews/b/manifest.json", "broken")
        html, warnings = home.render(self.base, DAY)
        self.assertEqual(len(warnings), 1)
        self.assertIn("到期未录", html)
        self.assertIn("来源未标注", html)
        self.assertIn("reviews/a/p.json", html)

    def test_unowned_index_is_never_replaced(self):
        path = self.put("index.html", "用户自有首页")
        self.assertFalse(home.rebuild(self.base, DAY, check=True)["current"])
        with self.assertRaises(ValueError):
            home.rebuild(self.base, DAY)
        self.assertEqual(path.read_text(), "用户自有首页")
