import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from full_analysis_snapshot import sha256_file
from shared_research import shared_facts, reuse_metrics


class SharedResearchTests(unittest.TestCase):
    def setUp(self):
        self.manifest = dict(run={"as_of": "2026-12-01"}, facts=[], sources=[])
        for i, value in enumerate(["100.01", "100.02"]):
            sid = f"s{i}"
            self.manifest["sources"].append(dict(source_id=sid, publisher=f"机构{i}",
                                                 url=f"https://{i}.example"))
            self.manifest["facts"].append(dict(fact_id=f"f{i}", field="revenue", period="2025",
                unit="亿", currency="CNY", scope="合并", value=value, source_ids=[sid]))

    def check(self):
        return shared_facts(self.manifest)["facts"][0]["verification"]

    def test_requires_independent_observations(self):
        self.assertEqual(self.check(), "consistent")
        self.manifest["sources"][0]["publisher"] = "东方财富"
        self.manifest["sources"][1]["publisher"] = "eastmoney.com"
        self.assertEqual(self.check(), "conflict")
        self.manifest["facts"][1]["value"] = "100.01"
        self.assertEqual(self.check(), "single_source")
        self.assertEqual(shared_facts(self.manifest)["metrics"]["repeated_observations"], 1)
        self.manifest["facts"].pop()
        self.manifest["facts"][0]["source_ids"].append("s1")
        self.assertEqual(self.check(), "unresolved_source")

    def test_mixed_scopes_and_legacy_records(self):
        fact = self.manifest["facts"][0]
        for key in ("unit", "currency", "period", "scope", "as_of"):
            with self.subTest(key=key):
                old = fact.get(key)
                fact[key] = "other"
                self.assertEqual(len(shared_facts(self.manifest)["facts"]), 2)
                fact[key] = old
        fact.pop("scope")
        self.assertEqual(self.check(), "missing_context")
        self.assertFalse(shared_facts(self.manifest, "other")["sources"])

    def test_conflict_and_publication_cutoff(self):
        self.manifest["facts"][0]["value"] = "999"
        self.assertEqual(self.check(), "conflict")
        self.manifest["sources"][0]["published_at"] = "2026-12-03"
        self.assertEqual(self.check(), "after_cutoff")

    def test_count_identical_table_rows_across_intact_reports_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.manifest["skills"] = []
            for i in range(2):
                path = root / f"{i}.md"
                path.write_text("| 2025 | 收入 |\n|---|---|\n| 营收 | 100 |\n| 营收 | 100 |")
                rec = dict(path=path.name, sha256=sha256_file(path), accepted=True, formal=True)
                self.manifest["skills"].append(dict(skill_id=str(i), status="PASS", artifact_records=[rec]))
            self.assertEqual(reuse_metrics(root, self.manifest)["repeated_table_rows"], 1)
            path.write_text("changed")
            counts = reuse_metrics(root, self.manifest)
            self.assertEqual((counts["skipped_reports"], counts["repeated_table_rows"]), (1, 0))
