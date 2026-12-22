#!/usr/bin/env bash
# 统一本地检查入口：改 tools/ 或 skills/ 后必跑
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "== 单元测试 =="
python3 -m unittest discover -s "$ROOT/tests"

echo "== Skill frontmatter 治理元信息校验 =="
python3 "$ROOT/scripts/check-skill-frontmatter.py"

echo "== Skill 用户确认门（🔴 STOP）骨架校验 =="
python3 "$ROOT/scripts/check-stop-gates.py"

echo "== WorkBuddy 适配器同步检查 =="
python3 "$ROOT/scripts/sync-workbuddy-skills.py" --check

echo "== 报告索引同步检查（仅本地）=="
if [ -d "$ROOT/local/reports" ]; then
  python3 "$ROOT/scripts/build_report_index.py" --check
else
  echo "（local/reports 未检出：目录已 gitignore，CI 不校验，跳过）"
fi

if [ -f "$ROOT/local/index.html" ] && grep -q 'AI Berkshire local research home' "$ROOT/local/index.html"; then
  echo "== 研究首页检查（仅本地）=="
  if ! python3 "$ROOT/scripts/build_home.py" --check; then
    echo "研究首页需要刷新，请运行 python3 scripts/build_home.py" >&2
    exit 1
  fi
fi

echo "== 全量分析注册表校验 =="
python3 "$ROOT/scripts/check-full-analysis-contract.py"

echo "✅ 全部检查通过"
