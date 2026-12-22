# AI Berkshire

在 WorkBuddy 中筛选公司、研读财报、验证投资假设。研究报告、跟踪记录和离线看板保存在本地。

**[使用指南](docs/usage.md)** · [研究复盘](docs/research-review.md) · [报告规范](SKILLS-GUIDE.md) · [更新日志](CHANGELOG.md)

## 从一个问题开始

已配置 WorkBuddy 时，在对话框输入一条请求即可。多轮研究和多角色评审会增加耗时和用量。

| 需要解决的问题 | WorkBuddy 输入 |
|---|---|
| 哪些公司值得继续看 | `/quality-screen 格力电器,美的集团` |
| 公司如何盈利，有哪些风险 | `/investment-research 格力电器 000651.SZ` |
| 一次完成公司、财报和行业研究 | `/full-company-analysis-workbuddy 格力电器 000651.SZ` |
| 下一次财报如何检验判断 | `/thesis-tracker 格力电器 建立论文，起草量化复盘计划` |

全量分析需要确认标的与截止日，完成后再确认是否生成总结。报告在 `local/Company/` 下，打开 `index.html` 查阅。交付和评估分别显示。需要正式评估时，在请求中说明。

查看[全部功能与输入示例](docs/usage.md#业务功能速查)或[登记、到期管理与看板](docs/usage.md#登记到期管理与看板)。示例标的仅用于演示。

## 快速开始

### 1. 环境

- [WorkBuddy](https://www.workbuddy.cn)——本仓库唯一支持的运行环境（`docs/adr/0004-single-target-workbuddy-pipeline.md`）
- Python 3（`tools/`、`scripts/` 的运行依赖）

### 2. 安装与恢复 Skills

从本 fork 克隆。已有检出可直接在仓库根目录执行检查。

```bash
git clone https://github.com/psilhon/ai-berkshire.git
cd ai-berkshire
bash scripts/check.sh
```

按 [ADR-0004](docs/adr/0004-single-target-workbuddy-pipeline.md)，用户级同步器保存在仓库外。新机器可从备份恢复 `~/.workbuddy/berkshire-skill-sync/`，将其中 `sync.py` 的 `REPO_ROOT` 设为当前 `pwd -P` 所示绝对路径。先查看目标，备份同名自定义 Skill，再生成并校验。

```bash
python3 ~/.workbuddy/berkshire-skill-sync/sync.py --list
python3 ~/.workbuddy/berkshire-skill-sync/sync.py
python3 ~/.workbuddy/berkshire-skill-sync/sync.py --check
```

**无同步器时可手动恢复**。将需要的 `skills/<name>.md` 复制到 `~/.workbuddy/skills/<name>/SKILL.md`，目录名使用源文件头部的 `name`。编排 Skill 必须逐字复制，其余副本保留头部 `name` 和 `description`，将正文的 `$ARGUMENTS` 替换为「用户在本次对话中提出的标的/主题/请求」，在正文开头注明实际仓库根目录、运行工具前切换到该目录、按同名 Skill 解释斜杠引用。手动副本需自行跟进源文件变更。可让 WorkBuddy 只列出可用的研究 Skill，检查发现结果。

仓库内的 `python3 scripts/sync-workbuddy-skills.py --check` 只检查编排镜像。迁移时单独备份和恢复私有的 `local/`，克隆不会带回报告与复盘记录。

### 3. 验证安装

在 WorkBuddy 输入上表的初筛请求，检查它能否识别技能并列出数据来源、日期和缺失项。数据工具依赖外部来源及本机配置。仓库自检仅验证代码和本地文件。

## 维护与许可

- 方法和工作流维护在 `skills/`。修改编排源文件后用 `python3 scripts/sync-workbuddy-skills.py` 生成镜像。开发与验证见 [AGENTS.md](AGENTS.md) 和[架构决策](docs/adr/README.md)。
- 本项目基于 [xbtlin/ai-berkshire](https://github.com/xbtlin/ai-berkshire)，沿用原作者的四视角研究方法、技能设计与工具链，遵循 [MIT 许可](LICENSE)。
- 本项目仅供学习研究，不构成投资建议。仓库公开，请勿提交个人报告、持仓、账户或凭据。
