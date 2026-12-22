# AI Berkshire

在本地筛选公司、研读财报、验证投资假设。研究报告、跟踪记录和离线看板保存在本地。

**[使用指南](docs/usage.md)** · [研究复盘](docs/research-review.md) · [报告规范](SKILLS-GUIDE.md) · [更新日志](CHANGELOG.md)

## 从一个问题开始

五个入口对应 `skills/` 下的同名研究方法。支持技能的对话环境可用以下短命令。终端用户见[本地操作](docs/usage.md#本地运行)。

| 入口 | 示例 |
|---|---|
| `/market` | 分析当前市场环境 |
| `/discover` | 筛选 AI 算力产业链优质公司 |
| `/research` | 研究腾讯 |
| `/track` | 更新腾讯最新研究 |
| `/review` | 查看本季度研究表现和到期待办 |

公司研究默认为标准档，也可以说“快速分析腾讯”或“深度研究腾讯”。深度档会分别确认启动和收口。打开 `local/index.html` 查阅公司、行业、IPO、待办和复盘。首次使用运行 `python3 scripts/build_home.py`。交付和评估分别显示。每次全量分析的原始报告和证据仍保存在 `local/Company/`。

[三档范围](docs/usage.md#公司研究三档) · [专业命令](docs/usage.md#业务功能速查) · [复盘操作](docs/usage.md#登记到期管理与看板)。示例标的仅用于演示。

## 快速开始

### 1. 本地运行

准备 Git 和 Python 3.10 或更高版本。核心工具直接从仓库运行，无需安装 WorkBuddy 或同步用户级技能。

从本 fork 克隆。已有检出可直接在仓库根目录执行检查。

```bash
git clone https://github.com/psilhon/ai-berkshire.git
cd ai-berkshire
bash scripts/check.sh
python3 scripts/review.py status
python3 scripts/build_home.py
python3 scripts/full_analysis.py start --help
```

取数需要相应的数据来源。研究任务由研究者或具备所需能力的执行端完成，CLI 管理运行、证据和验收。迁移机器时单独备份本地 `local/`。

### 2. 安装与恢复 Skills

需要 WorkBuddy 时再按[可选适配说明](docs/workbuddy.md)配置。项目检查只核对仓库内文件，用户级安装独立维护。

## 维护与许可

- 方法和工作流维护在 `skills/`。仅修改 WorkBuddy 适配器源文件后用 `python3 scripts/sync-workbuddy-skills.py` 生成镜像。开发与验证见 [AGENTS.md](AGENTS.md) 和[架构决策](docs/adr/README.md)。
- 本项目基于 [xbtlin/ai-berkshire](https://github.com/xbtlin/ai-berkshire)，沿用原作者的四视角研究方法、技能设计与工具链，遵循 [MIT 许可](LICENSE)。
- 本项目仅供学习研究，不构成投资建议。仓库公开，请勿提交个人报告、持仓、账户或凭据。
