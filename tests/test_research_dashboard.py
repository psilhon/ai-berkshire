import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from tools import research_dashboard as dash, research_review as rr


class DashboardTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.manifest = self.root / 'manifest.json'
        self.cutoff = date(2026, 5, 1)
        rows = [dict(kind='assumption', low=10), dict(kind='valuation', low=1, high=2),
                dict(kind='forecast', expected=11), dict(kind='risk', flagged=False),
                dict(kind='risk', flagged=True), dict(kind='relative_return', benchmark='指数')]
        plan = dict(as_of='2026-01-01', mode='retrospective', items=[
            dict(r, id=str(i), due='2026-03-31', metric='<示例>', series=r['kind'])
            for i, r in enumerate(rows)])
        raw = json.dumps(plan).encode()
        (self.root / 'plan').write_bytes(raw)
        _, obs = rr.plan_template(raw)
        for row, actual in zip(obs['items'], [9, 3, 10, True, False, 8]):
            row.update(observed_on='2026-04-01', actual=actual, sources=['甲', '乙'])
        obs['items'][0].update(requires_revision=True, revised_on='2026-04-04')
        obs['items'][-1].update(benchmark_pct=5)
        (self.root / 'obs').write_text(json.dumps(obs))
        self.manifest.write_text(json.dumps([dict(company='ABC', plan='plan', observations='obs')]))
        self.note = dict(id='0', actual='9.0', plan_sha256=obs['plan_sha256'], reviewed_on='2026-04-05',
                         cause='external', evidence='<script>bad()</script>', confidence='低', action='查价格')

    def test_direction_risk_metrics_and_html_escaping(self):
        data = dash.build(self.manifest, self.cutoff, [self.note])
        verdicts = {r['id']: r['verdict'] for p in data['panels'] for r in p['items']}
        self.assertEqual([verdicts[k] for k in '0134'], ['低于下限', '高于上限', '漏报', '误报'])
        html = dash.render(data)
        for label in ['&lt;示例&gt;', '查价格', '10.00%', '0.00%', '3.00 天', '3.00 个百分点', 'n = 0']:
            self.assertIn(label, html)
        self.assertNotIn('<script>bad()', html)

    def test_exclusive_endpoints_agree_with_scores(self):
        path = self.root / "plan"
        plan = json.loads(path.read_bytes())
        plan["items"][0].update(low=9, low_exclusive=True)
        plan["items"][1].update(high=3, high_exclusive=True)
        path.write_bytes(json.dumps(plan).encode())
        obs = json.loads((self.root / "obs").read_bytes())
        obs["plan_sha256"] = rr.plan_template(path.read_bytes())[1]["plan_sha256"]
        (self.root / "obs").write_text(json.dumps(obs))
        panels = dash.build(self.manifest, self.cutoff)["panels"]
        rows = {r["id"]: r for panel in panels for r in panel["items"]}
        for k in ("0", "1"):
            self.assertTrue(rows[k]["miss"])
            self.assertEqual(list(rows[k]["scores"].values())[0], [0])
        for patch in [dict(low_exclusive="false"), dict(low=None, high=10), dict(high=9)]:
            invalid = dict(plan, items=[dict(plan["items"][0], **patch)])
            with self.assertRaises(ValueError):
                rr.plan_template(json.dumps(invalid).encode())

    def test_no_future_observation_or_finding(self):
        for cutoff in [date(2026, 3, 1), date(2026, 4, 2)]:
            data = dash.build(self.manifest, cutoff, [self.note])
            for panel in data['panels']:
                for row in panel['items']:
                    self.assertNotIn('finding', row)
                    self.assertEqual('actual' in row, cutoff.month == 4)

    def test_reject_stale_early_duplicate_or_invalid_notes(self):
        for patch in [dict(actual=8), dict(reviewed_on='2026-03-01'), dict(plan_sha256='wrong'),
                      dict(cause='other'), dict(action=''), dict(confidence=''), dict(id='new')]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                dash.build(self.manifest, self.cutoff, [dict(self.note, **patch)])
        with self.assertRaises(ValueError):
            dash.build(self.manifest, self.cutoff, [self.note, self.note])

    def test_cli_does_not_overwrite(self):
        out = self.root / 'dashboard.html'
        args = [sys.executable, dash.__file__, '--manifest', self.manifest,
                '--as-of', str(self.cutoff), '--output', out]
        subprocess.run(args, check=True)
        before = out.read_bytes()
        self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
        self.assertEqual(out.read_bytes(), before)
