# ADR-0004：Skill 管线收敛为单一目标（仅 WorkBuddy），移除 Codex 与 Claude Code 入口

**状态**：Accepted（2026-12-03，用户决策「清理 codex 环境，只保留 workbuddy 环境」）

## 背景

本仓库 fork 自 `xbtlin/ai-berkshire`，上游定位是「同时兼容 Claude Code 与 Codex」，
对应三条入库的入口链：

| 入口 | 产物 | 同步脚本 |
|---|---|---|
| Claude Code | `~/.claude/commands/*.md`（由安装脚本复制 `skills/*.md`） | `install-claude-commands.{sh,bat}` |
| Codex | `codex-skills/<name>/SKILL.md`（注入 adapter note 的生成物） | `sync-codex-skills.py`、`install-codex-skills.{sh,bat}`、`deploy-user-skills.py` |
| WorkBuddy | `workbuddy-skills/.../SKILL.md`（编排 skill 逐字节镜像）+ 仓库外用户级副本 | `sync-codex-skills.py`（顺带）、`~/.workbuddy/berkshire-skill-sync/sync.py` |

实际情况是**只有 WorkBuddy 在用**：

- `~/.codex/skills/` 下的 berkshire 副本停在 2026-08-03，落后仓库源多个版本
  （无 `industry-analysis`、`serenity-perspective`，仍含已合并删除的 `industry-research` / `industry-funnel`）。
- `~/.claude/commands/` 下的副本停在 2026-07，仍含已废弃的旧版编排命令文件（改名前、不带 `-workbuddy` 后缀的前身）。
- Codex 生成链却仍在收税：每次改 `skills/` 都要跑同步、`check.sh` 与 CI 各占一步、
  3 个测试文件（29 + 17 + 13 处引用）只为守护无人使用的产物；`codex-skills/`
  还托管着一份没有 `skills/*.md` 源的手写包 `investment-memo-craft`，是管线里的例外。

## 决策

- **WorkBuddy 是唯一支持的运行目标。** 仓库内只保留一条生成物同步链：
  `skills/full-company-analysis-workbuddy.md` → `workbuddy-skills/full-company-analysis-workbuddy/SKILL.md`。
- 删除：`codex-skills/`（19 目录 20 文件，含 Codex-only 手写包 `investment-memo-craft`）、
  `scripts/install-codex-skills.{sh,bat}`、`scripts/install-claude-commands.{sh,bat}`、
  `scripts/deploy-user-skills.py`。
- `scripts/sync-codex-skills.py` 改写并改名为 `scripts/sync-workbuddy-skills.py`：
  只做逐字节复制 + `--check`。孤儿检测随目标目录一起退役（目标固定为单一路径，不存在"源删了目标残留"的一般情形）。
- 删除只为已退役入口服务的测试：`test_install_scripts.py`、`test_deploy_user_skills.py`、
  `test_sync_orphan_detection.py`；新增 `test_sync_workbuddy_skills.py`，其中含
  **单一目标不变式**：已删除入口不得在仓库路径或活跃文档（README / SKILLS-GUIDE / AGENTS / CONTEXT / CONTRIBUTING / check.sh）中复活，并配负例证明谓词非空转。
- `skills/*.md` 作为权威源**一字未改**（含 `investment-team.md` 里对 `.claude/settings.local.json` 的一处只读 grep 提示——在 WorkBuddy 下返回空、无害，不值得为此触发用户级副本同步）。
- 用户级 WorkBuddy 副本继续由仓库外的 `~/.workbuddy/berkshire-skill-sync/sync.py` 负责；本仓库**不新增**安装脚本。

## 后果

**正面**

- 改 `skills/` 后的同步义务从两条链降为「编排 skill 改了才需跑一次」，`check.sh` 少一步跨目录一致性检查。
- 消除一份无源手写包（`investment-memo-craft`）带来的例外规则；"生成物必须能追溯到 `skills/*.md`"成为无例外的全称命题。
- 活跃文档不再描述无人使用的安装路径。

**负面 / 代价**

- **与上游偏离扩大**：`xbtlin/ai-berkshire` 后续若改动 `codex-skills/` 或同步脚本，合并时会在这些路径上冲突。处理原则：本仓库一侧直接取 `ours`（已删除），只合入 `skills/`、`tools/`、`tests/` 中与入口无关的改动。
- **`investment-memo-craft` 在仓库内不再有源**（内容仍存在于 `~/.codex/skills/` 的本地副本中，但该副本本轮按用户决策移入废纸篓前已备份）。若日后需要，从备份恢复，不要试图重建。
- 仓库内没有安装脚本：新环境部署依赖维护者本机的用户级同步器（见 `README.md` 快速开始）。这是已知缺口，不是遗漏。
- 历史 ADR（0001–0003）与 `docs/` 下的评审 HTML 仍会提到旧入口，它们是时点记录，不回改。
