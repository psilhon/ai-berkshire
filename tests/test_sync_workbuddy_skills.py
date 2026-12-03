"""sync-workbuddy-skills.py 回归测试（v3.11.0，ADR-0004）。

Codex / Claude Code 入口移除后，仓库只剩一条生成物同步链：
skills/full-company-analysis-workbuddy.md → workbuddy-skills/.../SKILL.md。
本测试守住四件事：
1. 适配器是权威源的逐字节副本（真实仓库不变式）；
2. `--check` 遇漂移必须变红（exit 1），点名目标路径；
3. 生成模式把漂移修回逐字节一致，随后 `--check` 转绿；
4. 源缺失时 exit 2（不是静默成功，也不是难懂的 traceback）；
5. 单一目标不变式：已删除的 Codex / Claude Code 入口不得在仓库或活跃文档中复活。
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "sync-workbuddy-skills.py"
SOURCE_REL = Path("skills") / "full-company-analysis-workbuddy.md"
TARGET_REL = Path("workbuddy-skills") / "full-company-analysis-workbuddy" / "SKILL.md"


def _run(script: Path, *args: str):
    return subprocess.run([sys.executable, str(script), *args],
                          capture_output=True, text=True)


class RealRepoInvariantTests(unittest.TestCase):
    def test_adapter_is_byte_identical_to_canonical_source(self):
        source = (REPO / SOURCE_REL).read_bytes()
        target = (REPO / TARGET_REL).read_bytes()
        self.assertEqual(source, target, "WorkBuddy 适配器落后于权威源，先重跑 sync-workbuddy-skills.py")

    def test_check_is_green_on_real_repo(self):
        proc = _run(SCRIPT, "--check")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class SyncScriptCliTests(unittest.TestCase):
    """在假仓库（tmp/scripts + tmp/skills + tmp/workbuddy-skills）里实跑脚本 CLI。"""

    def _fake_repo(self, root: Path) -> Path:
        (root / "scripts").mkdir(parents=True)
        script = root / "scripts" / "sync-workbuddy-skills.py"
        shutil.copy2(SCRIPT, script)
        return script

    def _seed_source(self, root: Path, body: str = "# Orchestrator\nplatform: workbuddy\n") -> None:
        source = root / SOURCE_REL
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(body, encoding="utf-8")

    def test_check_red_on_drift_then_green_after_generate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            script = self._fake_repo(root)
            self._seed_source(root)
            target = root / TARGET_REL
            target.parent.mkdir(parents=True)
            target.write_text("# 旧内容\n", encoding="utf-8")

            red = _run(script, "--check")
            self.assertEqual(red.returncode, 1, red.stdout + red.stderr)
            self.assertIn(str(TARGET_REL), red.stdout, "漂移必须点名目标路径")

            done = _run(script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(target.read_bytes(), (root / SOURCE_REL).read_bytes(),
                             "生成后适配器必须与权威源逐字节一致")

            green = _run(script, "--check")
            self.assertEqual(green.returncode, 0, green.stdout + green.stderr)

    def test_generate_creates_missing_adapter(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            script = self._fake_repo(root)
            self._seed_source(root)
            self.assertFalse((root / TARGET_REL).exists())

            done = _run(script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue((root / TARGET_REL).is_file())

    def test_missing_source_exits_two(self):
        with tempfile.TemporaryDirectory() as td:
            script = self._fake_repo(Path(td))
            proc = _run(script, "--check")
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)

    def test_unknown_argument_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            script = self._fake_repo(Path(td))
            proc = _run(script, "--force")
            self.assertNotEqual(proc.returncode, 0)


# v3.11.0（ADR-0004）起仓库只有 WorkBuddy 一个运行目标。这些入口已删除，
# 活跃文档与仓库里都不允许再出现——防止"删了又被文档指路"的僵尸入口。
REMOVED_ENTRY_POINTS = (
    "codex-skills",
    "sync-codex-skills",
    "install-codex-skills",
    "install-claude-commands",
    "deploy-user-skills",
)
REMOVED_PATHS = (
    Path("codex-skills"),
    Path("scripts/install-codex-skills.sh"),
    Path("scripts/install-codex-skills.bat"),
    Path("scripts/install-claude-commands.sh"),
    Path("scripts/install-claude-commands.bat"),
    Path("scripts/deploy-user-skills.py"),
    Path("scripts/sync-codex-skills.py"),
)
ACTIVE_DOCS = (
    "README.md",
    "SKILLS-GUIDE.md",
    "AGENTS.md",
    "CONTEXT.md",
    "CONTRIBUTING.md",
    "scripts/check.sh",
)


def _removed_entry_points_in(text: str) -> list[str]:
    return sorted(token for token in REMOVED_ENTRY_POINTS if token in text)


class SingleTargetPipelineInvariantTests(unittest.TestCase):
    def test_removed_paths_are_gone(self):
        present = [str(p) for p in REMOVED_PATHS if (REPO / p).exists()]
        self.assertEqual(present, [], f"已删除的入口又出现了: {present}")

    def test_active_docs_do_not_reference_removed_entry_points(self):
        offenders = {}
        for rel in ACTIVE_DOCS:
            hits = _removed_entry_points_in((REPO / rel).read_text(encoding="utf-8"))
            if hits:
                offenders[rel] = hits
        self.assertEqual(offenders, {}, "活跃文档仍在指路已删除的入口")

    def test_predicate_detects_removed_entry_points(self):
        """负例先行：谓词必须真能识别每一个已删除入口，否则上面的守卫是空转。

        子串关系是有意的（`sync-codex-skills` / `install-codex-skills` 必然同时命中
        `codex-skills`），所以断言"至少命中该入口"而非"恰好只命中它"。
        """
        for token in REMOVED_ENTRY_POINTS:
            self.assertIn(token, _removed_entry_points_in(f"run {token} --check"), token)
        self.assertEqual(_removed_entry_points_in("python3 scripts/sync-workbuddy-skills.py --check"), [])


if __name__ == "__main__":
    unittest.main()
