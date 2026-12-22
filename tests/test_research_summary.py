import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from tools import research_review as review
from tools.research_summary import summarize


def target(key="A", quarter=2, **changes):
    start, due = {2: ("04-01", "06-30"), 3: ("07-01", "09-30")}[quarter]
    item = dict(id=key, metric="产品毛利率", kind="assumption", low="30", due="2025-" + due,
                basis=dict(period="quarter", comparison="level", unit="%", currency="CNY",
                           scope="产品甲", start="2025-" + start),
                availability="confirmed", evidence="附录中可核对")
    item.update(changes)
    return item


class SummaryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.manifest = Path(directory.name) / "manifest.json"
        self.entries = []

    def write(self, name, data):
        path = self.manifest.parent / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def add(self, company, samples, legacy=False, **meta):
        plan = dict(as_of="2025-04-01", company=company, items=[i for i, _ in samples], **meta)
        if not legacy:
            plan["schema"] = review.SCHEMA
        prefix = str(len(self.entries))
        path = self.write(prefix + ".plan", plan)
        _, data = review.plan_template(path.read_bytes())
        for obs, (item, fields) in zip(data["items"], samples):
            obs.update(observed_on=item["due"], sources=["甲", "乙"], actual="30")
            if not legacy:
                obs["basis"] = dict(item["basis"], end=item["due"])
            obs.update(fields)
        observations = self.write(prefix + ".obs", data)
        entry = dict(company=company, series="margin", plan=path.name, observations=observations.name)
        self.entries.append(entry)
        return entry

    def panels(self, cutoff=date(2025, 10, 31)):
        return summarize(self.write(self.manifest.name, self.entries), cutoff)["panels"]

    def test_pool_individual_scores_and_compare_same_companies(self):
        self.add("a", [(target(), {}), (target("B", 3), dict(actual=29, requires_revision=True))])
        self.add("b", [(target(quarter=3), dict(actual=28)), (target("B", 3), dict(actual=20))])
        self.add("c", [(target(), dict(sources=["甲"]))])
        panel, = self.panels()
        self.assertEqual(panel["overall"]["counts"], {"reviewed": 4, "insufficient_sources": 1})
        self.assertEqual(panel["overall"]["metrics"]["assumption_hit_pct"], {"n": 4, "mean": "25"})
        self.assertEqual(panel["overall"]["awaiting_revision"], 1)
        self.assertEqual(panel["by_company"]["A"]["metrics"]["assumption_hit_pct"]["mean"], "50")
        self.assertEqual(panel["by_quarter"]["2025Q3"]["items"], 3)
        self.assertEqual(panel["matched"]["companies"], ["A"])
        self.assertEqual(panel["matched"]["by_quarter"]["2025Q3"]["items"], 1)

    def test_mode_period_comparison_and_item_series_are_separated(self):
        self.add("a", [(target(), {})], mode="prospective", registered_on="2025-04-05")
        self.add("b", [(target(), {})], mode="retrospective")
        ytd, yoy = target("Y"), target("D")
        ytd["basis"].update(start="2025-01-01", period="ytd")
        yoy["basis"]["comparison"] = "yoy"
        self.add("c", [(target(), {}), (ytd, {}), (yoy, {}), (target("B", series="other"), {})])
        panels = self.panels()
        self.assertEqual(len(panels), 6)
        self.assertEqual({p["mode"] for p in panels}, {"prospective", "retrospective", "unclassified"})
        self.assertTrue(all(p["overall"]["items"] == 1 for p in panels))

    def test_cutoff_and_missing_do_not_count_as_misses(self):
        self.add("a", [(target(), dict(observed_on="2025-08-01")), (target("B", 3), {}),
                       (target("C", availability="watch_only"), {}), (target("D"), dict(basis={}))])
        panel, = self.panels(date(2025, 7, 1))
        self.assertEqual(panel["overall"]["counts"],
                         {"missing": 1, "pending": 1, "watch_only": 1, "basis_mismatch": 1})
        self.assertEqual(panel["overall"]["metrics"]["assumption_hit_pct"], {"n": 0, "mean": None})
        self.assertIsNone(panel["matched"])

    def test_agenda_priorities_and_cutoff(self):
        self.add("a", [
            (target("future", 3), {}),
            (target("due"), dict(observed_on="2025-07-01")),
            (target("basis"), dict(basis={})),
            (target("single"), dict(sources=["甲"])),
            (target("revise"), dict(requires_revision=True, revised_on="2025-07-01")),
            (target("closed"), dict(actual="25")),
            (target("watch", availability="watch_only"), {}),
            (target("unavailable"), dict(actual=None, unavailable_reason="停报")),
        ], mode="prospective", registered_on="2025-04-01")
        self.write(self.manifest.name, self.entries)
        tool = Path(__file__).resolve().parents[1] / "tools/research_summary.py"
        args = [sys.executable, tool, "--manifest", self.manifest, "--agenda", "--as-of", "2025-06-30"]
        result = json.loads(subprocess.check_output(args))
        self.assertEqual(result["counts"], dict(revise=1, verify=2, collect=1, wait=1))
        tasks = result["tasks"]
        self.assertEqual([t["id"] for t in tasks], ["revise", "basis", "single", "due", "future"])
        self.assertIn("period", tasks[1]["differences"])
        self.assertEqual(tasks[3]["days_to_due"], 0)
        self.assertEqual(tasks[4]["days_to_due"], 92)
        self.assertTrue(all(t["mode"] == "prospective" for t in tasks))
        later = summarize(self.manifest, date(2025, 7, 1), agenda=True)
        self.assertEqual(later["counts"], dict(revise=0, verify=2, collect=0, wait=1))
        self.assertEqual(later["tasks"][0]["days_to_due"], -1)

    def test_combined_summary_and_agenda_match_separate_queries(self):
        self.add("A", [(target(), {"sources": ["甲"]})])
        self.write(self.manifest.name, self.entries)
        day = date(2025, 10, 31)
        result = summarize(self.manifest, day, include_agenda=True)
        self.assertEqual(result.pop("agenda"), summarize(self.manifest, day, agenda=True))
        self.assertEqual(result, summarize(self.manifest, day))

    def test_no_shared_companies(self):
        self.add("a", [(target(), {})])
        self.add("b", [(target(quarter=3), {})])
        panel, = self.panels()
        self.assertEqual(panel["matched"], dict(companies=[], quarters=["2025Q2", "2025Q3"],
                                                 by_quarter={}))

    def test_reject_invalid_registration_and_unknown_mode(self):
        for meta in [{}, dict(registered_on="2025-03-30"), dict(registered_on="2025-06-30"),
                     dict(registered_on="2025-04-08", transcribed_on="2025-07-01"),
                     dict(registered_on="2025-05-15"), dict(mode="other")]:
            with self.subTest(meta=meta):
                self.entries.clear()
                meta.setdefault("mode", "prospective")
                self.add("a", [(target(), {})], **meta)
                with self.assertRaises(ValueError):
                    self.panels(date(2025, 5, 1))

    def test_legacy_is_flagged_without_modifying_evidence(self):
        old = dict(id="A", metric="毛利率", due="2025-06-30", kind="assumption", low="25")
        entry = self.add("a", [(old, {})], legacy=True)
        panel, = self.panels()
        self.assertEqual(panel["items"][0]["schema"], "legacy")
        self.assertEqual(panel["period"], "unknown")
        entry.update(legacy_period="quarter", legacy_comparison="level")
        self.add("b", [(target(), {})])
        panel, = self.panels()
        self.assertEqual(panel["overall"]["companies"], 2)
        self.assertEqual(panel["overall"]["legacy_items"], 1)
        self.add("c", [(old, {})], legacy=True, mode="prospective", registered_on="2025-04-01")
        with self.assertRaisesRegex(ValueError, "新版计划"):
            self.panels()

    def test_reject_duplicates_wrong_company_and_swapped_observations(self):
        entry = self.add("a", [(target(), {})])
        self.entries.append(entry.copy())
        with self.assertRaisesRegex(ValueError, "重复计划"):
            self.panels()
        self.entries.pop()
        second = self.add("A", [(target(low="42"), {})])
        with self.assertRaisesRegex(ValueError, "ID 重复"):
            self.panels()
        second["company"] = "b"
        with self.assertRaisesRegex(ValueError, "公司不符"):
            self.panels()
        second.update(company="a", observations=entry["observations"])
        with self.assertRaisesRegex(ValueError, "版本不匹配"):
            self.panels()

    def test_preflight_requires_registration_date_for_prospective_plans(self):
        entry = self.add("a", [(target(), {})], mode="prospective")
        args = [sys.executable, review.__file__, "--plan", self.manifest.parent / entry["plan"],
                "--check-plan"]
        result = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("registered_on", result.stderr)

    def test_cli_relative_paths_and_exclusive_write(self):
        self.add("a", [(target(), {})])
        self.write(self.manifest.name, self.entries)
        output = self.manifest.with_name("out.json")
        args = [sys.executable, Path(__file__).resolve().parents[1] / "tools/research_summary.py",
                "--manifest", self.manifest, "--as-of", "2025-09-30", "--output", output]
        subprocess.run(args, check=True)
        self.assertEqual(json.loads(output.read_bytes())["plans"], 1)
        output.write_bytes(b"original")
        self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
        self.assertEqual(output.read_bytes(), b"original")

    def test_documented_manifest(self):
        guide = (Path(__file__).resolve().parents[1] / "docs/research-review.md").read_text(encoding="utf-8")
        section = guide.split("## 跨公司、跨季度复盘\n", 1)[1]
        entries = json.loads(section.split("```json", 1)[1].split("```", 1)[0])
        self.add("DEMO-A", [(target(), {})], mode="prospective", registered_on="2025-04-01")
        old = dict(id="A", metric="毛利率", due="2025-06-30", kind="assumption", low="25")
        self.add("DEMO-B", [(old, {})], legacy=True, mode="retrospective")
        for fixture, example in zip(self.entries, entries):
            for key in ("plan", "observations"):
                (self.manifest.parent / fixture[key]).rename(self.manifest.parent / example[key])
        self.entries = entries
        panels = self.panels(date(2025, 11, 30))
        self.assertEqual([p["mode"] for p in panels], ["prospective", "retrospective"])
        self.assertTrue(all(p["period"] == "quarter" and p["comparison"] == "level" for p in panels))


if __name__ == "__main__":
    unittest.main()
