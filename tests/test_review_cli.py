import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from tests.test_research_summary import target

CLI = Path(__file__).resolve().parents[1] / "scripts/review.py"


class ReviewCliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.folder = self.base / "reviews"
        self.manifest = self.folder / "manifest.json"
        self.plan = dict(schema="research-plan/v2", company="EX", as_of="2025-03-31",
                         items=[target("one", series="GM"), target("two", series="GM")])
        self.source = self.put("plan.json", self.plan)

    def put(self, name, data):
        path = self.base / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
        return path

    def cli(self, *args, fail=False):
        result = subprocess.run([sys.executable, CLI, "--local", self.base, *args],
                                capture_output=True, text=True)
        if fail:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_registration_confirmation_modes_and_versioned_updates(self):
        reg = ["register", "--plan", self.source]
        self.cli(*reg, "--confirm", fail=True)
        self.assertFalse(self.manifest.exists())
        reg.append("--retrospective")
        self.assertEqual(self.cli(*reg)["status"], "preview")
        self.assertFalse(self.manifest.exists())
        receipt = self.cli(*reg, "--confirm")
        self.assertEqual(receipt["mode"], "retrospective")
        self.assertTrue(Path(receipt["dashboard"]).is_file())
        original = self.manifest.read_bytes()
        self.cli(*reg, "--confirm", fail=True)
        self.assertEqual(original, self.manifest.read_bytes())
        blank = self.folder / receipt["observations"]
        old = blank.read_bytes()
        for i in range(2):
            patch = json.loads(old)
            row = patch["items"][i]
            row.update(observed_on="2025-07-01", actual="32", sources=["A", "B"],
                       basis=dict(self.plan["items"][i]["basis"], end="2025-06-30"))
            patch["items"] = [row]
            file = self.put("update.json", patch)
            args = ["observe", "--file", file]
            self.assertEqual(self.cli(*args)["status"], "preview")
            updated = self.cli(*args, "--confirm")
            self.assertEqual(updated["review"]["counts"]["reviewed"], i+1)
        self.assertEqual(blank.read_bytes(), old)
        self.assertEqual(self.cli("due")["batches"][0]["tasks"], [])
        self.assertTrue(Path(self.cli("dashboard")["output"]).is_file())
        self.assertEqual(self.cli("status")["batches"][0]["plans"], 1)
        self.assertTrue((self.base / "index.html").is_file())
        self.assertIn(original, [p.read_bytes() for p in (self.folder/"records").glob("index-*.json")])

    def test_prospective_date_is_local_and_cannot_include_observations(self):
        today = date.today()
        self.plan["registered_on"] = "1999-01-01"
        for row in self.plan["items"]:
            row.update(due=(today+timedelta(days=3)).isoformat())
            row["basis"].update(period="interval", start=today.isoformat())
        reg = ["register", "--plan", self.put("plan.json", self.plan), "--confirm"]
        result = self.cli(*reg)
        self.assertEqual(json.loads((self.folder / result["plan"]).read_bytes())["registered_on"], today.isoformat())
        self.plan["items"][0]["actual"] = "45"
        self.put("plan.json", self.plan)
        self.assertIn("实际观察", self.cli(*reg, fail=True))

    def test_draft_keeps_source_and_rejects_changed_thesis(self):
        root = self.base / "Company/EX-示例/1"
        root.mkdir(parents=True)
        path = root / "原论文.md"
        path.write_text("论文")
        self.plan.update(schema="research-draft/v1", origin=path.name, run_id="r",
                         origin_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        draft = self.put(root/"evidence/research-draft-1.json", self.plan)
        register = ["register", "--draft", draft, "--retrospective"]
        self.assertIn(str(draft.resolve()), self.cli("register")["drafts"])
        self.assertEqual(self.cli(*register)["status"], "preview")
        path.write_text("修改")
        self.cli(*register, "--confirm", fail=True)
        self.assertFalse(self.manifest.exists())

    def test_tracking_preserves_baseline_and_validates_reference(self):
        root = self.base / "Company/EX-示例/1"
        root.mkdir(parents=True)
        md = root/"示例-总结报告.md"
        md.write_text("价格出现波动")
        record = dict(path=md.name, sha256=hashlib.sha256(md.read_bytes()).hexdigest(),
                      bytes=md.stat().st_size, accepted=True, formal=True)
        self.put(root/"evidence/00-analysis-manifest.json",
                 dict(run=dict(status="RUNNING", as_of="2025-03-31",run_id="r1"),
                      company=dict(code="EX", name="示例"), delivery=dict(summary=record),
                      skills=[dict(status="PASS")], facts=[dict(fact_id="f",field="销量",value="20",
                      source_ids=["a"], period="Q1",unit="件",scope="全店",currency="N/A")]))
        args = ["track", "--company", "EX"]
        self.assertEqual(self.cli(*args)["run_id"], "r1")
        self.assertEqual(self.cli(*args, "--run-root", root.resolve())["run_id"], "r1")
        self.cli(*args, "--run-root", self.base.parent, fail=True)
        patch = dict(company="EX",run_id="r1",as_of="2025-09-01",items=[
            dict(fact_id="f",period="Q2",value="21",unit="件",scope="全店",currency="N/A",
                 source="披露",published_on="2025-08-20",impact="增加"),
            dict(excerpt="价格出现波动",value="转稳",source="公告",published_on="2025-08-21",impact="跟踪")])
        args += ["--changes", self.put("update.json", patch)]
        page = Path(self.cli(*args)["output"])
        self.assertIn("原值（Q1）：20", page.read_text())
        self.assertIn("新值（Q2）：21", page.read_text())
        self.assertIn("披露 · 2025-08-20", page.read_text())
        self.assertIn("公告 · 2025-08-21", page.read_text())
        self.assertEqual(str(page), self.cli(*args)["output"])
        custom = self.base / "reports/example"
        custom.parent.mkdir(exist_ok=True)
        root.rename(custom)
        try:
            updated = Path(self.cli(*args, "--run-root", custom.resolve())["output"])
            self.assertEqual(updated.parent, self.base.resolve() / "reports/changes")
            self.assertEqual(page.read_text(), updated.read_text())
        finally:
            custom.rename(root)
        original = patch["items"]
        for items in ([original[0]] * 2, [dict(original[0], published_on="2025-09-02")],
                      [dict(original[1], published_on="")],
                      [{k: v for k, v in original[0].items() if k != "published_on"}],
                      [dict(original[0], source=[])],
                      [original[0], dict(original[0], period=" Q2 ")],
                      [dict(original[0], value=False)], [dict(original[0], value="NaN")],
                      [dict(original[0], period=[])], [dict(original[1], fact_id="f")]):
            self.put("update.json", dict(patch, items=items))
            self.cli(*args, fail=True)
        patch["items"][1]["excerpt"] = "不存在"
        self.put("update.json", patch)
        self.cli(*args, fail=True)
        self.assertEqual(md.read_text(), "价格出现波动")
