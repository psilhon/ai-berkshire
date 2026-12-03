#!/usr/bin/env bash
# 统一本地检查入口：改 tools/ 或 skills/ 后必跑
#   1) tests/ 单元测试（financial_rigor / report_audit 行为回归）
#   2) WorkBuddy 生产适配器是否与权威源 skills/full-company-analysis-workbuddy.md 逐字节一致
#   3) local/reports/INDEX.md 报告索引同步（仅本地：该目录已 gitignore，CI 不检出故跳过）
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

echo "== 全量分析注册表校验 =="
python3 "$ROOT/scripts/check-full-analysis-contract.py"

echo "✅ 全部检查通过"
