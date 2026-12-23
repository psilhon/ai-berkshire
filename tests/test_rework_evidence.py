import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import full_analysis_contract
import rework_evidence as rework
import run_store


class ReworkTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        report = self.root / "r.md"
        report.write_text("report")
        record = dict(path="r.md", accepted=True, formal=True,
                      sha256=hashlib.sha256(report.read_bytes()).hexdigest())
        skill = dict(skill_id="unit", attempts=["first", "last"], artifact_records=[record])
        self.m = dict(manifest_schema_version=next(iter(full_analysis_contract.SUPPORTED_MANIFEST_VERSIONS)),
                      run=dict(run_id="r"), delivery={}, skills=[skill],
                      facts=[dict(fact_id=v, skill_id="unit") for v in ["prior", "active", "unrelated"]],
                      calculations=[dict(calculation_id="old_calc", skill_id="unit")])
        for i, attempt in enumerate(skill["attempts"]):
            path = self.root / rework.ATTEMPTS_REL / "unit" / attempt
            path.mkdir(parents=True)
            bundle = dict(skill_id="unit", attempt_id=attempt, run_id="r", artifact_records=[record],
                          fact_updates=[self.m["facts"][i]], calculation_requests=[] if i else self.m["calculations"])
            (path / "result.json").write_text(json.dumps(bundle))
        run_store.write_manifest(self.root, self.m)
        run_store.write_runtime_state(self.root, dict(state_version=run_store.STATE_VERSION, run_id="r",
                                                      work_units=[dict(status="DONE")]))

    def test_explicit_archive_preserves_other_records(self):
        preview = rework.reconcile(self.root, ["unit"])
        self.assertEqual(preview["candidates"]["unit"], ["prior", "old_calc"])
        self.assertEqual(run_store.load_manifest(self.root), self.m)
        rework.reconcile(self.root, ["unit"], ["prior"])
        m = run_store.load_manifest(self.root)
        self.assertEqual(m["facts"], self.m["facts"][1:])
        self.assertEqual(m["superseded_evidence"][0]["records"], self.m["facts"][:1])
        self.assertEqual(m["calculations"], self.m["calculations"])

    def test_reject_current_missing_or_duplicate(self):
        for ids in [["active"], ["unrelated"], ["prior", "prior"], ["prior", "missing"]]:
            with self.assertRaises(rework.gate.GateError):
                rework.reconcile(self.root, ["unit"], ids)
            self.assertEqual(run_store.load_manifest(self.root), self.m)

    def test_stale_report(self):
        (self.root / "r.md").write_text("changed")
        with self.assertRaises(rework.gate.GateError):
            rework.reconcile(self.root, ["unit"], ["old_calc"])

    def test_referenced(self):
        self.m["judgments"] = [{"fact_ids": ["prior"]}]
        run_store.write_manifest(self.root, self.m)
        with self.assertRaises(rework.gate.GateError):
            rework.reconcile(self.root, ["unit"], ["prior"])

    def test_frozen(self):
        self.m["delivery"]["summary"] = {"path": "summary.md"}
        run_store.write_manifest(self.root, self.m)
        with self.assertRaises(rework.gate.GateError):
            rework.reconcile(self.root, ["unit"], ["prior"])
