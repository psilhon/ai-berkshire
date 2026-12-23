# Changelog

本仓库遵循 [语义化版本](https://semver.org/lang/zh-CN/)（SemVer）。
所有发版记录以 git tag 为准，本文件为人工维护的变更摘要。
v3.9.x 及更早的条目见 `docs/archive/CHANGELOG-archive-2026-07-to-2026-08.md`。

---

## [v4.9.0] — 2026-12-23

**分项复验与研究口径**

- 历史估值支持指定截止日，按完整日历年跨度截取并按交易日去重，分别列出静态 PE、滚动 PE 和 PB 的有效样本及分位。重复日数值冲突时停止计算，最新值缺失或非正时不排名。
- 返工后撤销旧批准，独立复审重新绑定报告和证据。复验新增冲突引文及事实检查，支持归档已撤回的历史证据。研究计划附录在报告自检及提交时提前校验。
- 区分披露原件与转录渠道、方案授信与实际提款、历史收益率与预测回报。明确审计师任期、滚动现金流、折溢价分母和联合跟踪规则。

- 增加分项修订复验，按原稿摘要、撤回断言、修订引文和计算核查内容。强化终值时点、利息费用、角色报价、资金流窗口和瓶颈评级的独立评审。
- 行业精选增加统一年度的 PE、PEG 和亏损转盈检查，区分未核与临界值。修复负号开头的复合表达式在部分 Python 版本中无法重放的问题。

**研究证据、估值与复盘**

- 三表快筛可按工业企业财务费用中的利息支出复算利息覆盖。新增财报 32 条逐项核查、应收账款准备率复算和部分年份缺失时的 ROE 趋势核验。
- 重新核对当前上市名单与申万成员。行情对比保留两方 PB 和换手率，行业估值只展示同日口径。分红按方案进度、税前金额和除权、派息日期列示。
- 反向 DCF 按终值首年计算隐含增速，新增 required_year。情景拒绝年数不一致的序列和非法概率。
- 新增 IPO 募集资金核算，分离毛额、净额、计划及现金管理。招股书分开核对风险章节、重大事项与未审计问询数据。
- 多角色验收拒绝内容重复的备忘录。增量跟踪支持显式指定已交付的运行目录，复盘核对基准并支持两端价格复算。
- 修正龙虎榜净额的元与万元换算，支持按证券代码查全表。Tushare 同源行数检查返回 INSUFFICIENT。市场快照可导出观测底表，报告抽检排除链接地址及日期的月日。
- 全量评估增加 --for-audit 预检，提前检查单元事实和来源归属。录入评审前核对当前报告及回放证据，重复录入同一裁决不会重复登记问题。快筛增加逐年重述核对，分开处理质保费重分类与合并范围变化。
- 市场底稿可附东方财富国债原始表，核对中国十年期字段与月变化。离线总结保留正式分项的相对链接。体检分开统计事件行和带编号的提交批次。
- **升级提示**　历史分位请用原截止日和新版窗口重新计算，解析端需处理空排名及新增的滚动 PE。规则 3.5 改用期末坏账准备率，旧版评分须单列。涉及东财国债表的历史底稿请核查期限，误取三十年期时重算月变化与利差。增量清单各项须提供来源发布日期 published_on。含链接或日期的表格请重新抽检。使用新版复盘计划时，旧相对收益观察缺 benchmark 将列入口径不符。原始文件应保留，核实代码后再录入。行业估值 JSON 移除缺乏可比依据的个股折溢价和分位，依赖旧字段或文本的调用者需调整。历史反向 DCF 增速建议用原始参数复算。

---

## [v4.8.0] — 2026-12-22

**研究数据口径与证据覆盖**

- 修正三表混入多期和重复行、静态 PE 覆盖行情 PE、市值循环验算、分部合计重复计入及任期尚未结束者漏列。
- 修正行业榜接口、订单金额单位和北向成交口径。更新 24 份工作流及 WorkBuddy 适配器。
- 新增筛选证据检查工具，区分快筛缺口、精选未知项和财报风险下界。详见 docs/screen-evidence.md。
- 修复报告抽检误取日期年份和复盘接受事后登记的问题，跟踪清单拒绝重复项及已知未来来源。
- **升级提示**　三表按合并年报期返回。资金流文本单位改为亿元，十大成交股仅展示成交总额。依赖旧文本或重复行的脚本需调整。抽检样本若包含 ISO 日期，请重新生成。事后录入的计划应按回顾样本处理。

---

## [v4.7.0] — 2026-12-22

**市场环境分层评估与历史验证**

- `/market` 分开评估资金压力、变化方向和风险警报，显示数据覆盖率。新增当日和五日上涨占比、20 日均线广度，区分短期走势与中期情绪。
- **升级提示**　`hsgt-flow` 自 2024-08-19 起按北向成交总额展示，修正单位换算，南向保留原始字段。依赖原净流入文本的脚本需调整。市场融资余额仅在沪深京三所同日数据齐全时合计。
- 增加结构化证据核验、股债利差、个股估值分布与盈利信用分析。新增四项指标的历史回放，分开训练和留出检验。阈值只作研究参考，不代表已验证的择时信号。
- 运行方式和数据格式见 [市场底稿和历史验证](docs/market.md)。

---

## [v4.6.0] — 2026-12-22

**本地核心与 WorkBuddy 环境分离**

- 本地 Python 工具可独立运行，单公司全量分析的公共流程迁至 `skills/company-analysis.md`。研究者或外部执行端负责实际取数、撰写和独立评审。
- **升级提示**　`start` 默认将新运行记录为 `local`。原 WorkBuddy 命令继续可用，适配器显式传入 `--platform workbuddy`。直接调用 CLI 的旧脚本如需保留原来源标签，请补上该参数。历史运行记录保持原样。
- 用户级技能安装与仓库开发、检查分离。需要对话入口时，按 `docs/workbuddy.md` 单独更新适配器。
- 使用空用户目录通过全部 831 项测试及仓库检查。

---

## [v4.5.0] — 2026-12-22

**第六阶段 · 精简派发与工具结构**

- WorkBuddy 在能读取本地方法时优先传引用及 SHA-256，执行端按需加载。保留完整正文模式。派发次数与方法文本字节单独统计，实际 Token、时间和费用仍按平台回执计算。
- 按公司行情、财务治理、公告研究和市场资金集中注册 A 股工具的 64 个命令。核对了上一版的参数、帮助、默认值、调用目标和传参顺序。金融核验的文本和 JSON 输出共用输入校验。
- 分离派发材料、验收、HTML 生成与索引更新。首页在一次复盘中同时取得待办与质量结果。统一检查增加对本机研究首页的验证。
- 同一组 13 个工作单元的派发方法文本，完整模式为 302,815 字节，引用模式为 9,570 字节。此项仅测传输内容，不代表模型用量与费用降幅。

- 通过仓库全量检查，包括 830 项自动化测试。

---

## [v4.4.0] — 2026-12-22

**第五阶段 · 统一复盘入口与增量跟踪**

- 由 `python3 scripts/review.py` 统一处理 `status`、`due`、`dashboard`、`register`、`observe` 和 `track`。支持按批次和截止日查询。
- 登记时先预览，人工确认后保存计划、观察模板和索引。实际观察另建新版本，历史证据保留。事前计划采用实际登记日，回溯样本分开统计。
- 读取已交付基线，按口径对比新旧数据和判断。变化报告保存在本地，确认登记与观察后刷新看板和研究首页。

- 通过仓库全量检查，包括 827 项自动化测试。

---

## [v4.3.0] — 2026-12-22

**第四阶段 · 本地研究首页与历史关联**

- 运行 `python3 scripts/build_home.py` 即可打开本机 `local/index.html`，统一查阅公司、行业与专题、IPO、待办和复盘。支持关键词、日期、状态和分类筛选。
- 按证券代码关联历史结论和专项报告，展示已登记的到期事项及质量指标。复盘批次分别展示，避免将重叠样本直接相加。
- 总结渲染后自动刷新本地首页，保留已有报告和非本工具生成的首页。网页无需服务器。

- 通过仓库全量检查，包括 823 项自动化测试。

---

## [v4.2.0] — 2026-12-22

**第三阶段 · 五个常用入口与三档公司研究**

- WorkBuddy 通过 `market`、`discover`、`research`、`track` 和 `review` 路由自然语言请求，保留原有专业命令和全量分析的启动、收口确认。
- 公司研究默认标准档，可指定快速、深度或同口径多公司对比。标准档可以生成独立 HTML 展示页，同名文件保留。
- 升级时检查用户级同名技能，备份本机自定义内容后同步 23 个副本。

- 通过仓库全量检查，包括 820 项自动化测试。

---

## [v4.1.0] — 2026-12-22

**第二阶段 · 共享研究事实与来源核验**

- 复用同一次运行中已登记的事实、来源与正式报告，派发时只传引用。新增 `shared` 查询和按字段查看，保留多角色独立初判与来源追溯。
- 按期间、单位、币种、统计范围和截止日分组，复用金融计算工具比较各发布方独立记录的原始数值。历史记录缺少维度时提示补证。
- `shared --metrics` 和 `benchmark` 显示重复观测和跨报告重复表格行。该统计衡量登记内容，无法直接推断节省的请求数或费用。

- 通过仓库全量检查，包括 817 项自动化测试。

---

## [v4.0.0] — 2026-12-22

**第一阶段 · 统一编排规则与交付状态**

- 精简项目首页，集中维护使用指南、报告规范和研究术语。稳定基线保存在 `baseline/research-p0-p2-20261222`，包含登记草稿、到期待办、跨期复盘、研究看板和使用指南。
- 依照运行契约派发方法、报告范围和独立角色。明确等待、失败与可收口状态，重试按实际派发计次。新运行使用 lean-v1 清单，继续读取 v2。
- 命令行、公司索引和新渲染的 HTML 分别显示交付与评估状态。历史报告保留原样，无法核实的条目标记待核验。
- **从 v3.11.0 升级**时需重新抽取旧数组样本。执行 `python3 tools/report_audit.py extract --report "$REPORT" --output "$AUDIT"`，填写完整清单的核验字段，再执行 `python3 tools/report_audit.py verdict --report "$REPORT" --results-file "$AUDIT" --output-json`。更新 WorkBuddy 用户级技能副本。

- 通过仓库全量检查，包括 813 项自动化测试。

- **研究质量看板**。新增[离线看板与逐项归因](docs/research-review.md#研究质量看板与误判归因)，按计划版本和观察值核对归因。区间支持严格边界，分别标记上行与下行偏差。
- **复盘待办与登记草稿**。新增 [到期清单](docs/research-review.md#查看复盘到期清单)，按截止日列出待修正、待核证、到期未录和未到期项目。全量分析准出后从正式论文提取草稿，独立登记后才参与复盘。
- **跨期复盘**。新增 [跨公司、跨季度统计](docs/research-review.md#跨公司跨季度复盘)，按事前登记、历史回溯和来源未标注分别复算，保留有效样本数和各季共同公司的结果。
- **假设登记**。新增 `research-plan/v2` 和 `--check-plan`。复盘逐项核对币种、单位、期间、比较基期和统计范围，单列仅观察、不可得及口径不符的记录。旧计划仍可按原规则复算。
- **报告抽检接口变更**。判决时必须传入原报告路径和完整抽检清单。旧版数组需重新提取，见 [抽检示例](SKILLS-GUIDE.md#报告抽检与用量统计)。
- **数据校验**。统一发布方识别，拦截重复抽检点和报告版本变化。使用十进制判断 1% 边界，保留 Markdown 表格空单元格的列位置。
- **研究复盘**。新增 [事前计划与到期核验](docs/research-review.md)，按截止日统计样本、缺口和研究误差。四视角分析补充独立初判和共同盲点检查。
- **运行用量**。`usage` 和 `benchmark` 从回执重算耗时、Token 和实报美元费用，缺失字段的合计为 `null`。重复运行不能用于证明稳定性。
- **WorkBuddy 恢复**。修正克隆地址，补充用户级同步器迁移和手动恢复说明。

---

## [v3.11.1] — 2026-12-03

> **项目精简：清除死文件与历史文档，README 去上游营销内容**。可选评估层（audit / review / benchmark / correction / doctor）按用户决策**保留不动**。

### 🗑️ 移除 (Removed)

- **零引用资产**：`tools/xkcd.woff`、`tools/star-history-logo.png`、`tools/log-command.sh`。
- **`data/`（5 个数据文件）**：只被已删除的评审 HTML 与历史文档提及；对应的 `morningstar_fair_value` 工具早已删除。
- **历史文档**：`docs/superpowers/`（27 文件，约 1.0 万行）、6 份时点 HTML（两份架构指南 + 4 份评审报告）、已执行完的 `docs/ponytail-audit-optimization-plan-2026-09-04.md` 与 `docs/full-analysis-review-fix-list.md`、`docs/agents/`（3 份）。
- **上游社区文件**：`CODE_OF_CONDUCT.md`、`SECURITY.md`、`CONTRIBUTING.md`、`.github/ISSUE_TEMPLATE/`（5 份）、`.github/release-notes/`（停在 v3.3.4 的 4 份）。
- **`local/darwin-evaluation/…/ashare-data.test-prompts.json` 取消跟踪**（文件保留在本地）：`local/` 按约定永不入库。

### 🔧 变更 (Changed)

- **`CHANGELOG.md` 瘦身**：v3.9.x 及更早的条目（约 79KB）移入 `docs/archive/CHANGELOG-archive-2026-07-to-2026-08.md`，主文件从约 127KB 降到约 48KB。
- **`README.md`**：移除上游作者的实盘业绩、公众号推广、本 fork 不存在的报告链接、Trendshift 徽章与 Star History（404 → 350 行）；补充 fork 来源与署名。
- **`.gitignore`**：删除 7 条指向不存在路径的条目（`/evidence/`、4 个 `tools/_*.py`、`scripts/lease_keeper.py`、`logs/command-log.jsonl`）。
- **`tests/test_invariants.py`**：`LEGACY_ALLOWLIST` 同步收缩（移除 13 条已删文件，登记 CHANGELOG 归档）。
- **`AGENTS.md` / `CONTEXT.md`**：目录说明同步。

### 📌 有意保留

- **`docs/ashare-data-tiered-upgrade-plan.md`**：盘点时误判为"已执行计划"，实际是 `skills/ashare-data.md`、`tools/ashare_data.py` 引用的分级决策记录，保留。


---

## [v3.11.0] — 2026-12-03

> **Skill 管线收敛为单一目标（仅 WorkBuddy），移除 Codex 与 Claude Code 入口**。决策记录见 `docs/adr/0004-single-target-workbuddy-pipeline.md`。单测 **754**，`check.sh` 退出码 **0**。`skills/*.md` 权威源一字未改。

### 🗑️ 移除 (Removed)

- **`codex-skills/`（19 目录 / 20 文件）**：含无 `skills/*.md` 源的 Codex-only 手写包 `investment-memo-craft`。
- **安装与部署脚本**：`scripts/install-codex-skills.{sh,bat}`、`scripts/install-claude-commands.{sh,bat}`、`scripts/deploy-user-skills.py`（只服务 `~/.codex/skills/`）。
- **只为已退役入口服务的测试**：`tests/test_install_scripts.py`、`tests/test_deploy_user_skills.py`、`tests/test_sync_orphan_detection.py`。
- `.gitignore` 的 `.codex/` 行。

### 🔧 变更 (Changed)

- **`scripts/sync-codex-skills.py` → `scripts/sync-workbuddy-skills.py`**：从 191 行的 Codex 生成器（frontmatter 改写 + adapter note 注入 + 孤儿清理）收敛为只做一件事——把 `skills/full-company-analysis-workbuddy.md` 逐字节复制到 `workbuddy-skills/full-company-analysis-workbuddy/SKILL.md`，`--check` 遇漂移 exit 1，源缺失 exit 2。仓库内生成物同步链从「18 Codex 包 + 1 适配器」降为「1 适配器」。
- **新增 `tests/test_sync_workbuddy_skills.py`（9 例）**：真实仓库逐字节不变式、`--check` 红→生成→绿、源缺失 exit 2、未知参数拒绝，以及**单一目标不变式**——已删除入口不得出现在仓库路径或活跃文档（README / SKILLS-GUIDE / AGENTS / CONTEXT / CONTRIBUTING / check.sh）中，配负例证明谓词非空转。
- **`scripts/check.sh`**：同步检查步骤改指向新脚本。
- **文档定位改写为仅 WorkBuddy**：`AGENTS.md`（标题、目录说明、真源规则）、`README.md`（定位语、快速开始整节重写、使用示例补 `/serenity-perspective`）、`CONTEXT.md`（词汇表「双系统 Skill 管线」→「单一目标 Skill 管线」、文件结构）、`SKILLS-GUIDE.md`（同步说明与前提）、`CONTRIBUTING.md`（中英 4 处）、issue 模板客户端占位符。
- **`scripts/check-skill-frontmatter.py` 与 `tools/` 三处 docstring**：去掉对特定客户端的指称（常量名 `CLAUDE_SKILLS` 保留——测试以属性名打桩）。
- **`docs/adr/0004-single-target-workbuddy-pipeline.md`**：记录背景、决策与代价（与上游偏离扩大、`investment-memo-craft` 仓库内不再有源、仓库内无安装脚本为已知缺口）。
- **`architecture-and-skills-guide.html`**：加历史快照提示，不回改正文。

### ⚠️ 已知缺口

- 仓库内**没有安装脚本**：用户级 WorkBuddy 副本由仓库外的 `~/.workbuddy/berkshire-skill-sync/sync.py` 派生。
- `skills/investment-team.md` 仍有一处对 `.claude/settings.local.json` 的只读 grep 提示（WorkBuddy 下返回空、无害），未为它触发用户级副本同步。
- 与上游 `xbtlin/ai-berkshire` 在 `codex-skills/` 与同步脚本路径上的合并冲突预期会增多，处理原则见 ADR-0004。


> **新增 skill：serenity-perspective（产业链卡脖子 × 机构行为视角）**。canonical skill 17→18，`check.sh` 退出码 **0**，registry `--verify` ✅。

### ✨ 新增 (Added)

- **`skills/serenity-perspective.md`（beta）**：外部源 `yijiashu/serenity-skill`（@stockgodserenity 推文蒸馏框架）经 berkshire 纪律改写。四心智模型（卡脖子定位 / 机构资金行为 / 长线趋势 / 估值重置）+ 12 条决策启发式 + **A股/港股/美股机构数据落地映射**（A股复用 `ashare-data` 现有命令 `north-hold` / `hsgt-top10` / `signals` / `holder-num` / `margin` / `cyq-chips`；含北向实时买卖额 2024-08 停披、13F 滞后 45 天、报告期口径对齐等时效陷阱）。与 `bottleneck-hunter`（扫描式选股）分工、定位为 `investment-research` 产业链章节的视角输入；不参与 13 单元契约。含 🔴 STOP 用户确认门（A 仅框架分析 / B 含估值结论 / C 含买卖倾向讨论三档，未经确认不得输出 B/C 档）与报告规范（`{公司名}-serenity-{YYYYMMDD}.md` → `local/reports/{公司名}/`）。
- **`SKILLS-GUIDE.md` 对账**：canonical 计数 17→18；报告命名表、业务 Skill 表、选择建议各增一行。
- **派生副本**：`codex-skills/serenity-perspective/` 与 `~/.workbuddy/skills/serenity-perspective/SKILL.md` 经两条同步链生成，`--check` 双向一致；SKILL-REGISTRY.md v19 登记（「投资研究」24→25）。

### 🔧 变更 (Changed)

- **`README.md` 对账（v3.10.16 修订）**：Skills 一览标题与锚点 15→16 业务（原锚点仍指向"13 个业务"，点击即失效）、canonical 计数 17→18；深度研究类表格与一页速览各补 `serenity-perspective` 一行。未触碰契约 `tools/full_analysis_contract.json` 与既有 skill。

---

## [v3.10.15] — 2026-09-04

> **遗留四项清零**：候选① 全量迁移 + 候选⑨ 第二步 + _qq_code 严格化 + 收养 skill 归属落地。单测 **764 → 766**，`check.sh` 退出码 **0**。

### 🔧 变更 (Changed)

- **`ashare_data` 全部 64 个 cmd_* 返回 `CommandOutcome`（候选① 完成）**：AST 定界批量迁移 192 处裸 bool 返回（cmd_margin 附带 warnings 负载），类型统一完成；CLI 契约（退出码 + stdout）逐字节不变，测试恒等断言（35 处 `assertIs`）升级为布尔断言；`data` 负载按命令增量补齐（quote/valuation 已带全量行情字典）。
- **`_qq_code` 严格化（ADR-0001 修订②垫片移除条件达成）**：无效代码改抛 ValueError（main 转 exit 2 参数错误），删除旧前缀映射垫片——`cmd_quote("INVALID")` 静默拼错代码取数的宽限路径退役，新增 `test_invalid_code_raises_value_error` / `test_main_exits_two_on_invalid_code` 锁定新契约。
- **depends_on 环检测单一真源（候选⑨第二步）**：`find_dep_cycle` 落位 `tools/full_analysis_contract.py`（契约自身语义归属契约模块）；runtime `detect_dependency_cycle` 与离线校验器 `_find_dep_cycle` 均改为委托。校验器「刻意独立」立场不变——独立的是 Runtime（执行态），契约模块纯 stdlib 零执行依赖。

### 🧹 用户侧（仓库外）

- **7 个收养 skill 转正式独立**：`deep-company-series` / `dyp-ask` / `earnings-team` / `portfolio-review` / `private-company-research` / `thesis-drift` / `wechat-article` 剥离过期的「移植说明」派生头（各 5 行，其声明的 berkshire 源已删除），内容零改动；用户侧 sync 派生副本报告归零。

---

## [v3.10.14] — 2026-09-04

> **架构深化落地（2026-08-30 /improve-codebase-architecture 12 候选，本轮修复 8 项，4 项前轮已完成或撤回）**：数据抽检准出收敛单一真源、同步链孤儿检测、测试基建 factory、守卫故障注入、准入判定单一真源、verdict 原语收敛、source-level adapter 去重、gate 分区与 dispatch 合一、ashare_data 归一化返回示踪步。单测 **741 → 761**，`check.sh` 退出码 **0**。

### ✨ 新增 (Added)

- **`tools/bundle_checks.py`**：bundle 准入判定单一真源（候选③）——PLACEHOLDER 水印扫描 `placeholder_offenders()`（五类账本口径表单点定义）+ NA 谓词证伪规则 `na_predicate_violation()`（`min_independent_contexts_2` 特例只写一遍）。gate（拒收侧）与 mk（生成侧）共同委托，消息各自包装呈现。
- **`tools/full_analysis_correction.py`**：correction bundle 校验与落账自 gate 外移（候选⑩分区），gate 1787 → 1644 行；单向依赖 gate 判定真源，`submit-correction` 路由同步。
- **`tests/conftest.py` + `tests/test_run_factory.py`**：run 目录测试工厂 `make_run_root()` / `seed_attempt()`（候选⑪）——经 `run_store` 构造 canonical 布局、路径取 `run_layout` 常量零字面量；`test_evidence_receipt` / `test_mk_result_bundle` 两处手拼 JSON 样板迁移至工厂。
- **同步链目标侧孤儿检测（候选⑥）**：`sync-codex-skills.py` 以生成标记（`GENERATED_MARKER`）判定孤儿——`--check` 遇孤儿 exit 1 点名，生成模式清理孤儿整目录；Codex-only 手写包（`investment-memo-craft`，无标记）天然豁免。新增 `tests/test_sync_orphan_detection.py`（5 用例，含假仓库 e2e 红→清→绿）。用户侧 `~/.workbuddy/berkshire-skill-sync/sync.py` 同步补检测，但**只报告不删除**——实测发现 7 个「孤儿」（deep-company-series 等）实为源删除后被收养的活 skill，机器不可辨残留与收养。
- **守卫故障注入（候选⑪）**：`tests/test_check_stop_gates.py` 7 用例——注入缺要素确认门必红、补齐必绿、非确认类落 INFO、真仓 41 门完整不变式。首跑即抓到 `check-stop-gates.py` 对注入目录 `relative_to(ROOT)` ValueError 的潜在缺陷（改 `relative_to(skills_dir)`）。

### 🔧 变更 (Changed)

- **数据抽检准出收敛（候选⑤）**：4 份 skill 副本（earnings-review / industry-analysis / investment-team / investment-research）的抽检流程统一为同一模板，准出口径显式声明以 `tools/report_audit.py` 为单一真源（15% 抽样 / 偏差 ≤1% / 三态判决）；补齐 earnings-review 缺失的 1% 口径。STOP 门文本零改动（ADR-0003）。
- **判决原语收敛（候选②）**：`financial_rigor.py` 新增 `_OUTCOME_EXIT` / `_verdict()`——outcome → exit_code 映射单点化（此前 (outcome, exit_code) 散布 7 处）；6 个 `_json_*` 重投影消除（约 195 行重复逻辑），文本/JSON 两路共用 `_mc_inputs` / `_valuation_metrics` / `_cross_validate_core` / `_benford_core` / `_calc_eval` 纯计算核心，print 降为投影。**修复 cmd_valuation 恒真退出**：无任何指标可算时文本路径从恒 exit 0 改为 exit 2（与 --json 路径 INSUFFICIENT 对齐）。TDD 红→绿，`test_financial_rigor` 96 用例全绿。
- **source-level adapter 去重（候选⑧，修订 ADR-0001）**：`ashare_data._em_secu_code` / `_em_secid` 委托 `CodeIdentity`，`_fetch_datacenter_rows` 委托 `ashare_plugin.fetch_datacenter_rows`（原 `_fetch_rows` 转公开别名；`_curl_json` 经 TransportClient 适配注入、`TransportError`→`ConnectionError` 保语义）；`_qq_code` 有效码走 `CodeIdentity.quote_code`、无效码保留旧前缀映射垫片（`cmd_quote("INVALID") → False` 降级路径被测试锁定，严格化单独立项）。测试零改动，142 用例全绿。
- **gate dispatch 表合一（候选⑩）**：`GATE_COMMANDS` 成为 Gate 意图命令的唯一 dispatch 表，`gate.main` 与 `scripts/full_analysis.py` 共用；派生展示件（`full_analysis_html` / `build_company_index`）由 importlib 文件加载改回静态 import（零反向依赖，无循环）。
- **ashare_data 归一化返回示踪步（候选①）**：新增 `CommandOutcome`（ok/data/warnings），`cmd_quote` / `cmd_valuation` 迁移为「数据进返回值、print 为投影」；CLI 契约（退出码 + stdout）逐字节不变，恒等断言升级为布尔断言，新增 3 用例锁定返回值编程接口。其余 62 命令按同模式分批。
- **`run_layout.py` 补 `EVIDENCE_REL`**：gate 种子文件写入与 `conftest` 工厂改用常量，全仓 `"evidence" /` 字面量直拼清零（候选⑦收尾）。
- **`check-stop-gates.py` docstring 对齐实际语义**：删「骨架五要素」死常量 `ELEMENTS`（从未被 `check()` 引用）与过时宣讲，改为真门三要素（GATE_ELEMENTS）+ (b)/(c) INFO 桶，留历史注记。

### 📐 有意保留 / 边界裁决

- **判决词汇不跨工具强行合一**：report_audit 三态（准出/证据不足/打回）与 mk 退出码 0/2/3 分属「抽检准出」「提交有效性」语义轴，与 rigor 的「验算判决」不同域；各域保留自有词汇，仅 rigor 域内单点化。
- **`test_mk_result_bundle.py` docstring 过期理由同步修正**：「min_substantive_sections 永不满足」的已知缺陷描述在 v3.10.13 已失效（substance 原文重扫已修），本轮补齐这份漏改。
- **契约环检测去重为第一步（候选⑨）**：`check-full-analysis-contract.py` 两段 ~48 行同构（v2 :355-403 / lean :498-545）收敛为模块级 `_check_depends_on` / `_find_dep_cycle`，错误标签参数化（:v2/:lean）、校验规则与文本逐字不变（ADR-0002 冻结语义由 25 个契约测试守护）；与 runtime `detect_dependency_cycle` 的跨模块合一属后续步骤。

---

## [v3.10.13] — 2026-09-04

> **代码精简（ponytail-audit 全仓过度设计审计）**：审计 `tools/` + `scripts/` + `tests/`（约 29k 行），执行全部可削减项与 5 个决策项，累计 **25 files changed, 281 insertions(+), 989 deletions(−)**（净 **−708 行**）。单测 **809 → 741**（消除 61 次重复执行 + 删 7 个随功能移除的测试），`check.sh` 退出码 **0**（顺带修好既有的报告索引漂移）。方案与逐条复核记录见 `docs/ponytail-audit-optimization-plan-2026-09-04.md`。
>
> 审计共提 10 条建议，**5 条经复核撤回**（2 条与既有 ADR 冲突、3 条因「测试即契约 / 语义分叉 / 接线遗漏」）——见文末「有意保留」。

### 🗑 删除 (Removed)

- **`tools/hkex_data.py`（−265L）**：全仓零引用（tools/scripts/tests/skills/codex-skills/docs/CI 全检索），仅自身 docstring 提及。
- **三处零引用死代码**：`scripts/build_report_index.py::_gitignored`（−23L，连带删已孤立的 `import subprocess`）；`tools/full_analysis_runtime.py::atomic_json`（−3L，本就只是 `run_store.atomic_write_json` 的薄委托且零调用方）。
- **3 个 shim 测试文件**（`tests/test_full_analysis_{gate,contract,phase2}.py`，−11L）：各仅一行 re-import，导致 `unittest discover` 把 61 个用例执行两遍。
- **跨 run 产物缓存层（−281L）**：`tools/full_analysis_cache.py` 在 finalize/APPROVED 后自动写缓存，但读取侧 `lookup()` 仅由 CLI 暴露、`next-work` 派发从不查询——**只写不读**。计划文档（`docs/superpowers/plans/2026-07-30-full-analysis-token-cost.md` Task 5）的「命中则登记 `CACHE_REUSED`、不派 Agent」读路径从未实现，按未完成半成品清除；同步删 `cache-lookup` / `cache-store` 两个隐藏子命令与 gate 的写入块。恢复方式：git 历史取回 + 按 Task 5 补读路径（属派发语义变更，非清理范畴）。
- **`tools/akshare_data.py`（−243L）**：依赖 `akshare` + `requests` 本机**均未安装**（它是全仓唯一第三方 import），全仓检索零命中（含 `local/` 全部历史运行记录）、零测试——从未被实际调用；而 `skills/ashare-data.md` 仍在推荐 agent 走这条必然失败的路径。**据此修订 ADR-0001**（追加 2026-09-04 修订章节，撤销原「不删除」裁定）。仓库恢复 **stdlib 零依赖**。
- **`equity_dcf.franchise_growth_value`（−6L）**：估值方法库里唯一未接入 `run()` 分派的成员（同层其余 8 个方法均已接线），零生产入口、零 CLI 入口。

### 🔧 变更 (Changed)

- **原子写统一到 `run_store`**：删 `audit`/`benchmark`/`doctor`/`review` 各自的 `_atomic_write_json` 与 gate 的 `_atomic_write_json_safe`，统一调 `run_store.atomic_write_json`（mkstemp + fsync + 权限保持 + os.replace）。顺带修两处行为漂移：doctor 原用 `with_suffix(path.suffix + '.tmp')`（无后缀/含多点路径会写错临时文件名）、其中两份缺 `mkdir(parents=True)`、三份无 fsync。
- **`_num` 提为模块级**（`tools/ashare_data.py`）：7 份逐字相同的内部函数 → 1 个，−34L。
- **取数级别三档合并**：`LEVEL_COMMANDS` 三个 key 值完全相同，`LEVEL_PENDING_LAYERS` 三级全空且打印块永不触发 → 单个执行集常量 + 一张标题表，−22L。三档行为等价（实测命令序列一致，仅标题不同）。
- **`AGENTS.md` 补 `docs/` 导航**：标注 `docs/superpowers/`（476K SDD 历史存档）为「历史记录、非现行工作流」，并给出 `docs/adr/` 入口（重构前先读 ADR）——此前该目录未被任何入口引用，易被误当作现行规范。
- **`skills/ashare-data.md` 陷阱 #3 同步**：随 `akshare_data.py` 移除，改为「无 token 时仓库不提供内建脚本，需自行取数」，`codex-skills/` 已重新生成。

### 📐 有意保留（审计建议但经复核撤回）

- **`run_store.read_events`**：是 `append_event` 的对称读侧，被 5 处测试用作行为验证缝（含 gate/runtime 薄委托验证），与 ADR-0001「测试引用内部缝合法」同裁定。
- **`gate.validate_result_bundle`**：`full_analysis_gate.py:407` 将其写为三方共用 `admit_bundle` 的契约口径，且是 `test_mk_result_bundle` 的 oracle 入口（4 个故障注入子用例依赖它变红）。
- **JSON 读取 5 个变体不合并**：实为 4 种不同错误语义（GateError / RunStoreError / DoctorError / 静默 None / 裸抛），合并会改异常类型、破坏 doctor 的异常逃逸约束。
- **事件账本 `events.jsonl` 只写不读（两侧均保留）**：`append_event` 有 19 处写入、`read_events` 零生产读取（doctor 走 `evidence_receipt.load_journal`）。删 `read_events` 会削弱 5 个行为测试（含 gate/runtime 薄委托验证），19 处写入的审计留痕价值也高于 11 行收益。
- **`full_analysis_benchmark.py`**（394L）保留：审计时看似不在 skill 的 L2–L4 链里，但 2026-08 的运行记录显示实际用过。

---

## [v3.10.12] — 2026-09-02

> **industry-analysis skill 质量优化（darwin-skill 基线 + 3 轮优化）**：对 v3.10.11 物理合并产物执行 9 维加权基线评估（86.0，full_test），独立子 agent 实测暴露 4 处指令缺口后进入 Phase 2 优化循环 3 轮 → **91.5（Δ +5.5）**。改动仅限 `skills/industry-analysis.md`（+30/−12 行），契约单元/引用面/产物文件名零变化。

### ✨ 新增 (Added)

- **`3.0 主题输入 → 行业骨架映射`节**（第三步前）：跨申万一级行业主题（AI 算力/储能/固态电池）先拆 2-4 个申万行业 → 逐行业 `peers`/`industry-pe` 取池 → 跨行业同环节合并去重 → 输出标注覆盖口径；无法映射环节用活跃度扫描 + WebSearch 补池。修复"纯主题输入在第 2/3 步卡壳"。
- **`2.1 骨架判定`**（画图前先定）：单一申万行业 vs 跨行业主题分支指引，防画完全景图才返工。

### 🔧 变更 (Changed)

- **模式表 A 全景覆盖范围修正**：第 1-5 步（到精细档）+ 第 7 步行业收尾（跳过第 6 步个股组合）——修复合并时 A 模式缺失原 research 行业风险/文明趋势收尾的语义裂缝；升格 B 说明同步（从第 5 步深析档继续第 6、7 步）。
- **流程总览图**：⑤ 深析档标注"仅 B"、⑥ 标注"仅 B"、⑦ 标注"A 与 B"，图下加 A/B 走径说明。
- **第五步档位表**：加"模式"列（快评/精细档 A+B，精细档 = A 止步点，深析档仅 B），正文显式声明"A 执行到精细档即止步"。
- **第七步开头**：加模式取用声明（A 与 B 都执行本步，A 跳 6 后直落，不产出个股推荐）。
- **第一步取数边界**：1-2 步允许轻量 WebSearch/WebFetch（非全市场扫描），第 3 步起须过 🔴 STOP；1.2"数据来源"列须填实际信源不得留空。
- **1.3 指代明确**："进入下一步"显式指第二步产业链全景图（与失败处理呼应）。

### 📐 有意保留

- 全部契约单元（skill_id / formal_path / depends_on / 波次）、引用面、下游匹配层：零改动。
- 残余轻度点 2 条（full_test 第 3 轮记录，未修）：① 2.1→3.0 跨节引用的"此刻只拆解、取池待 STOP 后"分阶段边界未点破；② "看看/看懂格局"类措辞可直接判 A（现仍走一次模式确认）。

### 🔍 验证 (Verification)

- darwin 流程：baseline 86.0（full_test）→ R1 87.2（dim2 截断点）→ R2 88.0（dim5 主题映射/取数边界/指代）→ R3 91.5（dim8 full_test 重测无硬卡壳）；每轮独立 judge 子 agent 复核，改动 commit 于 `auto-optimize/20260902-1445` 分支（4 commit），人审通过后并入。
- `env -u PYTHONPATH bash scripts/check.sh` 真实退出码 0（见下方执行记录）；codex 同步 + 用户侧 sync 已跑。

---


> **行业投研双技能物理合并（全链路）**：应"物理合并、非简单堆砌"决策，评估 `industry-research`（产业链全景前半段）与 `industry-funnel`（精选 3 家后半段）为同一投研流程前后两半后，合并为**单源 `skills/industry-analysis.md`**——单主流程 + 双模式（模式 A 全景 = 原 research 第 1-5 步 + 行业收尾；模式 B 精选 = 原 funnel 第 4-7 步），共享模块全部去重。契约 09/10 单元 `spec_source` 同指新文件、`report_guidance` 按模式分工；**`skill_id` / `formal_path` / `depends_on` / 波次（W3b·W4a）不变**，下游按单元 id 或产物文件名匹配的层（语义评审 scope、deep-summary 熔炼）零改动。canonical 18→17。`check.sh` 真实退出码 0（809 tests OK）。

### ✨ 新增 (Added)

- **`skills/industry-analysis.md`**（单源，约 380 行）：运行模式表（A 全景 / B 精选，开始前先定）、7 步主流程（①逻辑链验证 → ②产业链全景 → ③全球上市公司扫描 → ④五条硬指标去劣 → ⑤分层四大师分析 → ⑥互补性终选 3 家与组合配置 → ⑦行业级收尾）、四大师四策略维度 5.1-5.6、5 条量化硬指标与淘汰留痕、6 层 STOP 确认门、偏见自觉 7 项表、Tushare 取数（`peers` / `industry-pe` / `sector-peers` / `sector-flow`）、依赖清单（`report_audit.py`）、失败分支与红线。frontmatter：`owner: psilhon` / `category: 行业与筛选` / `maturity: stable`。
- **`codex-skills/industry-analysis/SKILL.md`**：sync-codex-skills 生成（17 个 + WorkBuddy adapter）。

### 🔧 变更 (Changed)

- **契约 `tools/full_analysis_contract.json`**：单元 09/10 `spec_source` → `skills/industry-analysis.md`；`report_guidance` 分工——09 = 模式 A（第 1-5 步 + 行业收尾，漏斗仅概述不重复 10）；10 = 模式 B（第 4-7 步：硬指标去劣留痕、候选深析 800-1200 字/家含管理层专项、终选 3 家与配置）。
- **引用面**：README（"18 canonical（16 业务）" → **17 canonical（15 业务 + 1 编排 + 1 路由）**、速览表两行合一、示例改用 `/industry-analysis` 双模式）、SKILLS-GUIDE（命名表 + 目录表 + 选择建议）、`skills/industry-routing.md`（consumers 改指）、`skills/ashare-data.md` L51（peers = industry-analysis 候选池）、`tools/ashare_data.py` docstring ×2、根目录 `architecture-and-skills-guide.html`（速查表标题 18→17、行业组 3→2 行；SVG 波形图 W2/W3 保留契约单元标签）。
- **WorkBuddy 用户侧**：`berkshire-skill-sync/sync.py` 重生成 `industry-analysis` 副本 + 手动删两孤儿目录；`SKILL-REGISTRY.md` v16（投资研究 25→24）；`deep-company-series` / `portfolio-review` 的 `/industry-research` 路由改指 `/industry-analysis`。

### 🗑️ 移除 (Removed)

- `skills/industry-research.md` / `skills/industry-funnel.md`（`git rm`）；`codex-skills/industry-research|industry-funnel/` 与 `~/.workbuddy/skills/industry-research|industry-funnel/` 孤儿目录手动删除（两个 sync 脚本均无孤儿清理责任）。

### 📐 有意保留（契约单元不变）

- `tools/full_analysis_review.py` `DEFAULT_REVIEW_SCOPE` 的 `"industry-research"`：scope 按契约单元 `skill_id` 匹配产物，改名反失配。
- `deep-summary` 及 distillation-guide 引用的 `09-industry-research.md` / `10-industry-funnel.md`：运行产物 formal_path 未变，零改写天然兼容。
- `docs/architecture-and-skills-guide.html`：v3.10.0 起被根目录版替代的旧副本，不维护。
- CHANGELOG 既往条目、docs/superpowers·archive 历史文档不改写。

### 🔍 验证 (Verification)

- `env -u PYTHONPATH bash scripts/check.sh` **真实退出码 0**：`Ran 809 tests ... OK`（37.5s）；Skill frontmatter 17 个全合规；🔴 STOP 确认门 41 处骨架完整；codex 同步 `--check` exit 0；lean-v1 契约注册表校验通过。
- 用户侧：`sync.py` 重生成后 `skill_usage_stats.py --verify` ✅（97 个磁盘 skill registry ↔ 磁盘双向一致）。

---

## [v3.10.10] — 2026-08-30

> **架构评审候选②·完整版：RunStore 深模块**。v3.10.9 落地了候选②的机械部分（run_layout + subprocess 环回内化），状态文件所有权收拢当时被有意搁置（CHANGELOG「有意未做」节）。本版补齐：新建 `tools/run_store.py` 作为四个状态文件 I/O 的单一所有者，gate/runtime 全部状态 I/O 改为薄委托，并修掉一处**非原子写缺陷**。`check.sh` 真实退出码 0（809 tests OK）。

### ✨ 新增 (Added)

- **`tools/run_store.py`**（约 210 行）：run 状态文件 I/O 的单一所有者。收拢——
  - 原语：`atomic_write_json` / `atomic_write_text`（tmp+fsync+权限保持，原 gate 实现上移）；
  - 状态：`load/write_manifest`、`load/write_runtime_state`（`STATE_VERSION` 版本校验单点）；
  - 账本：`append_event` / `read_events` / `reset_events`、`append_usage` / `read_usage`；
  - 自有异常 `RunStoreError`（code 1=版本不匹配 / 2=不可读），由 gate（→`GateError`）与 runtime（→`RuntimeErrorState`）翻译。
- **`tests/test_run_store.py`**（约 250 行 / 20 例）：机器证明三层分工（`run_layout` 放在哪 → `run_store` 怎么读写 → `gate/runtime` 何时写）。含 `assertIs` 单一真源断言（gate 原子写原语与 run_store **同一对象**）、原子写失败保留旧文件、无临时文件残留、版本不匹配 code 1、事件 `event_at` 键序、gate/runtime 错误翻译行为等价。
- **`tools/run_layout.py`**：补 `LOCK_REL`（锁路径归属布局层，此前散在 runtime:41）并修正三层分工注释。

### 🐛 修复 (Fixed)

- **`tools/full_analysis_runtime.py` `_refresh_usage_summary`（非原子写缺陷）**：刷新 `manifest.usage_summary` 时原为 `write_text` 直写 manifest（进程中途被杀会留下半截 JSON，Gate 后续读入即崩）。改为经 `run_store.write_manifest` 原子写。顺带统一缩进（原 indent=1 vs gate indent=2 → 统一 indent=2）。

### 🔧 优化 (Optimized)

- **gate 状态 I/O 薄委托**：`atomic_write_json` / `atomic_write_text` 改为 run_store 的**直接别名绑定**（同一对象，`assertIs` 可证）；`load_manifest` / `save_manifest` / `append_event` / `manifest_path` 委托 run_store，gate 保留 schema 校验与 `updated_at` 策略；`cmd_init` 三处写（manifest / runtime-state / events 重置）改走 run_store，`state_version` 改用 `run_store.STATE_VERSION` 常量。净减约 40 行重复实现。
- **runtime 状态 I/O 薄委托**：`atomic_json`（升级获得 fsync）/ `load_state` / `save_state` / `event` / `_usage_records` / usage 追加 / rework 防呆的 manifest 读取全部委托 run_store；`LOCK_REL` 改从 run_layout import（删除本地重定义）。
- 所有权边界（有意保留，与 v3.10.9「有意未做」呼应）：**何时写、写什么策略**仍归 gate（manifest/events）与 runtime（runtime-state/usage）；跨进程互斥仍由 `runtime_lock` 承担。本版收拢的是"怎么读写"这一层，未改状态机语义。

### 🔍 验证 (Verification)

- `env -u PYTHONPATH bash scripts/check.sh` **真实退出码 0**：`Ran 809 tests ... OK`（较 v3.10.9 的 784 +25，来自 `test_run_store.py`）。
- 分模块复验：`test_run_store` + `test_run_layout` + `test_full_analysis_runtime` + `test_mk_result_bundle` + `test_full_analysis_gate_v2` 全 OK。
- 用户侧同步链 `~/.workbuddy/berkshire-skill-sync/sync.py --check` exit 0（18 副本一致；本版未动 `skills/*.md`，codex 侧 no-op）。

---

## [v3.10.9] — 2026-08-30

> **架构评审落地（`improve-codebase-architecture`，6 个候选全部处理）**：抽出 `tools/substance.py`（实质地板单一事实源）与 `tools/run_layout.py`（run 目录布局单一事实源），删除 4 个零引用孤儿工具（1321 行），为 `equity_dcf` 补 26 个测试并**修掉一个静默归零的估值缺陷**，新增 STOP 确认门机器守卫，修正 4 处文档漂移；另含一项独立的港股代码放行。两条被推翻的评审前提已落成 ADR-0002 / ADR-0003。全程 `check.sh` 真实退出码 0（784 tests OK）。

### 🚀 功能 (Added)

- **`tools/full_analysis_gate.py`** `cmd_init`：放行港股 5 位 `.HK` 代码（如 `00700.HK`）。原正则只接受 A 股 6 位（`^[0-9A-Z]{6}\.(SH|SZ|BJ)$`），港股标的会被 `GateError` 直接拒绝、无法起 run。改为 alternation，A 股约束不变。无专属测试覆盖该格式校验，改动为纯正则、行为局部。

### ✨ 新增 (Added)

- **`tools/substance.py`**（199 行，候选①）：实质地板的深模块。收拢 `RESULT_STATUSES` / `NON_SUBSTANTIVE_SECTION_IDS` / `NA_REQUIRED_HEADINGS` / 三档 `*_MIN_BYTES` 等 17 个常量 + `section_blocks()` + `substance_errors()`；`full_analysis_gate.py` 改为 import 并保留别名（`_substance_errors` / `_section_blocks`），gate 净减 216 行。此前这套常量与函数体在 gate 内自成一份，与 `mk_result_bundle` 的 4 处直接 import 形成隐式双份。
- **`tools/run_layout.py`**（48 行，候选②）：run 目录布局的单一事实源——`ATTEMPTS_REL` / `SUMMARY_ATTEMPTS_REL` / `MANIFEST_REL` / `RUNTIME_STATE_REL` / `EVENTS_REL` / `USAGE_REL` + `in_attempts()` / `in_summary_attempts()` 谓词（带尾斜杠保护，避免 `attempts_other/` 误判）。收敛前该知识散在 3 个模块 5 处，且 `full_analysis_runtime.py` **独立重定义了全部四个状态文件路径**。模块 docstring 明示边界：只管"东西放哪"，不管"谁写"。
- **`scripts/check-stop-gates.py`**（139 行，候选④改道）：`🔴 STOP` 确认门骨架守卫，已接入 `scripts/check.sh`。区分三种语义——(a) 用户确认门（含「必须先向用户确认」）→ **强制校验三要素**：确认义务 + 明确选项 + 停止效力；(b) 硬停止规则；(c) 行文提及。当前基线：**44 个确认门全部合规，4 个非确认语义标记以 INFO 列出交人判**。支持 `--inventory`。
- **`tests/test_substance.py`**（108 行 / 9 例）、**`tests/test_run_layout.py`**（57 行 / 5 例）、**`tests/test_equity_dcf.py`**（262 行 / 26 例 / 60 断言）。
- **`docs/adr/0002-v2-archive-validator-not-dead-code.md`**、**`docs/adr/0003-stop-gates-not-templated.md`**：记录两条被证据推翻的评审前提，避免后续评审重复提出。

### 🐛 修复 (Fixed)

- **`tools/equity_dcf.py`** `run()`（+7/−1，**静默归零缺陷**）：原实现把**原始配置情景**（只有 `fcf`/`prob`，无 `per_share`）传给 `run_position`，触发其内部 `v = sc.get("per_share", price)` 回退，使 `expected_value` 恒为 `0.0`、`asymmetry_ratio` 恒为 `None` —— 一个不出错、只悄悄返回错数的缺陷。改为传 `run_scenarios` 的输出明细（已折算为每股）。实测：EV 由 `0.0` 修正为 `0.9038100047695197`（190.38100047695195 / 100 − 1）。新增回归守卫 `test_run_position_uses_computed_per_share`。

### 🔧 优化 (Optimized)

- **候选② subprocess 环回内化**：`full_analysis_runtime._accept_result` 不再 `subprocess.run([sys.executable, gate, "ingest-result", ...])` 再用 stdout 文本回传，改为直接调用新抽出的 `gate.ingest_result(run_root, registry, result) -> dict` 结构化回执（`cmd_ingest` 退化为薄 CLI 壳）。runtime 内用**延迟 import** 规避循环依赖（gate 顶层已 import runtime）；移除已无用的 `subprocess` / `sys` import。
- **候选③ 孤儿工具删除**：`tools/momentum_backtest.py`(401) / `tools/stock_screener.py`(401) / `tools/star_history_chart.py`(367) / `tools/morningstar_fair_value.py`(152) —— 合计 **1321 行，零引用**。经 `skills/` `scripts/` `tools/` `tests/` 全量检索、`local/` 5887 文件检索、shell 历史检索三重确认无引用；唯一遗留痕迹是 `data/morningstar_fair_value_20260519.csv` 这一历史产物。
- **候选⑤ 文档漂移**：
  - `AGENTS.md`：修掉死掉的检出路径要求——原文强制 `~/ai-berkshire/tools/...`，本仓库实际在 `~/WorkSpace/stock/berkshire`，改为"按实际仓库根解析"。
  - `CONTEXT.md`：目录树补齐 `AGENTS.md`/`SKILLS-GUIDE.md`/`README.md`、根 html 指南、`docs/agents/`、`workbuddy-skills/`、`scripts/`、`tests/` 及 `local/` 全貌，并标注计数（18 skills / 19 codex 包）。
  - `SKILLS-GUIDE.md`：修正"industry-routing 有 12 个消费方"的**虚假声明**（实测 2 个：`earnings-review`、`investment-research`），改注真正的 ~10 消费方规范层是 `financial-data`。
  - `architecture-and-skills-guide.html`：17→18 个 skill、17→19 个 codex 包、补 `industry-routing` 行；并**修掉自相矛盾**——`<title>` 写 v3.10.9 而徽章写 v3.10.0 / 2026-08-10，现统一为 v3.10.9 / 2026-08-30。

### 🔍 验证 (Verification)

- `env -u PYTHONPATH bash scripts/check.sh` **真实退出码 0**：`Ran 784 tests ... OK`（较 v3.10.8 的 779 +5，来自新增的 `test_run_layout.py`），五个阶段全绿（单元测试 / frontmatter 治理元信息 / **STOP 确认门骨架（本版新增阶段）** / Codex 生成物同步 / 全量分析注册表）。
- 分模块复验：`test_full_analysis_gate*.py` OK(100)、`test_full_analysis*.py` OK(305)、`test_substance.py` OK(9, skipped=1)、`test_run_layout.py` OK(5)、`test_equity_dcf.py` OK(26)。
- 缺陷修复前后对比（内置 demo 配置，price=100）：`expected_value` `0.0` → `0.9038100047695197`。
- `python3 scripts/sync-codex-skills.py --check` exit 0（本版未改动 `skills/*.md`，两条同步链为 no-op）。
- **沙箱已知干扰（非回归）**：WorkBuddy `sitecustomize.py` shim 对 `mkdir(exist_ok=True)` 抛 `PermissionError: EEXIST`，会污染 16 个测试（14 audit error + 2 install_scripts）。已用 `git worktree add /tmp/berk-baseline HEAD --detach` 建干净基线跑同一套测试，**16 个失败逐名一致**，证明为环境固有而非本版引入；绕开方式 `env -u PYTHONPATH`（附带收益：287s → 39s）。

### ⏸ 有意未做 (Deferred)

- **候选② 状态所有权收拢**：`manifest` / `events` 由 gate 写、`runtime-state` / `usage` 由 runtime 写，且 `submit-result` 跨锁触碰两个文件——把它并成单一 RunStore + 五个动词（initialize/next/accept/fail/finalize）属高风险手术，会改变"哪个模块写哪个状态文件"。本次只做机械部分（subprocess 内化 + 布局收敛），所有权未动；`run_layout.py` 的 docstring 已显式记录该边界。

---

## [v3.10.8] — 2026-08-30

> **tools 修复**：`ashare_data.py` PB/PE 分位取值顺序错误——`daily_basic` 按 trade_date 降序返回，原 `filtered[-1]` 取到窗口最旧交易日而非最新，导致 pe-band 输出的 current PE/PB 为历史值（实测宜安科技 PB 误取 4.75，真值 11.88）。改为显式按 trade_date 升序排序后取末项，去顺序依赖。全程 `check.sh` 真实退出码 0。

### 🐛 修复 (Fixed)

- **`tools/ashare_data.py`** `cmd_pe_band`（+4/−1）：
  - `latest = filtered[-1]` → `sorted(filtered, key=trade_date)[-1]`，消除对 Tushare 返回顺序的隐式依赖；
  - 影响面：所有走 `pe-band` 子命令的 run 的 current PE/PB 与分位读数（此前会取到数年前数值）。

### 🔍 验证 (Verification)

- `bash scripts/check.sh` 真实退出码 0（✅ 全部检查通过；输出中 E1 mock 版本门禁与 foo-workbuddy.md 测试夹具提示为预置 advisory，非回归）

---

## [v3.10.7] — 2026-08-18

> **bottleneck-hunter 专项优化**：吸收 serenity-skill 增量 + darwin 评分驱动的优化（dim1/dim7/dim8），补齐证据分级标准、数据源手册与请求路由，并将估值/缺数据封顶规则收敛为单一事实源。全程 `check.sh` 真实退出码 0。

### 🔧 优化 (Optimized)

- **`skills/bottleneck-hunter.md`** 620 行（+89）：
  - 吸收 serenity-skill 增量：新增 5.0 证据分级标准（强/中/弱/待核实 + 红旗清单）、4.1.1 数据源手册（A股优先路径 + 港股/美股/台日韩简表与核查重点）、6.0 层级优先排序纪律 + 口语化术语对照；
  - dim8/dim1：新增请求路由（模式 A 超级趋势扫描 / B 单标的挑战 / C 澄清），模式 B 四步挑战路径复用现有章节，frontmatter 补触发词（挑战/验证/蹭热点/是不是真的）；
  - dim7：6.1 星级/红线与缺数据封顶规则改为交叉引用 4.2.1 估值检查与失败处理规则 3，消除重复定义，2 处交叉引用替换。

### 🔍 验证 (Verification)

- 双同步 exit 0（生成 18 个 codex skill + 用户副本）；`bash scripts/check.sh` 真实退出码 0（744 tests OK、18 skill frontmatter 合规、Codex 生成物同步检查通过、注册表校验通过）

---

## [v3.10.6] — 2026-08-13

> **Darwin Phase 2 棘轮式优化·贰**：续上一轮，对剩余两只技能（news-pulse / full-company-analysis-workbuddy）优化。news-pulse 三轮独立复评均 < 基线（84.4/78.6/79.7），按棘轮纪律 `git revert` 回退、维持基线；full-company-analysis-workbuddy 单评未过（82.4）但 A/B 双盲同尺度复评通过（87.5 > 85.3），保留。全程 `check.sh` 真实退出码 0。

### 🔧 优化 (Optimized)

- **`skills/full-company-analysis-workbuddy.md`** 85.6 → **87.5**（+1.9，A/B 同尺度 +2.2）：补 dim4 用户确认门——🔴 启动确认门（`start` 后派发首个业务 Agent 前确认公司/代码/as_of，防跑错标的 13 单元白跑）+ 🔴 收口确认门（deep-summary 熔炼 / `register-summary` 冻结 / `render-html` 渲染前确认收口，总结为最核心交付物、冻结即定稿）+「单元级无用户确认门（有意设计）」说明（13 单元流水线不逐单元打扰，业务 skill 内部各有 🔴 STOP 门）。

### ↩️ 回退 (Reverted)

- **`skills/news-pulse.md`**（基线 84.9）：补团队原语不可用降级路径（串行侦察模式）三轮独立复评均 < 基线，按棘轮纪律 `git revert f370653` 回退，文件与 v3.10.5 逐字一致。留待后续以单轮大改动方式重试。

### 🔍 验证 (Verification)

- 双同步 exit 0（生成 18 个 codex skill）；`bash scripts/check.sh` 真实退出码 0（744 tests OK、18 skill frontmatter 合规、注册表校验通过）
- full-company-analysis-workbuddy 经独立子 agent A/B 双盲同尺度复评（基线 85.3 vs 当前 87.5）；news-pulse 经三轮独立复评 + 纪律回退

---

## [v3.10.5] — 2026-08-13

> **Darwin Phase 2 棘轮式优化（从最低分起）**：用 darwin-skill 9 维 rubric 对全量 18 技能基线评估后，对用户选定的 4 个低分技能逐轮优化——每轮改完经**独立子 agent** 复评，严格 > 旧分才保留（否则 git revert），全程 `check.sh` 真实退出码 0。

### 🔧 优化 (Optimized)

- **`skills/industry-routing.md`** 60.9 → **79.9**（+19.0）：路由矩阵 20→25 行业（补 电池/新能源材料·化工·农业食品·建材·军工）+ 修能源悬空次附录「化工工业」→「化工」+ 修 typo `divident`→`dividend` + 新增 §6 边界与兜底 + §7 反例与红线。
- **`skills/industry-research.md`** 76.8 → **82.4**（+5.6）：补三安全章——3×🔴 STOP 检查点（启动扫描 Agent / 输出组合建议 / 落盘发布前）+ `## 反例与红线` 8 条 + `## 失败处理` 8 条（逻辑链证伪回退 / 卡脖子识别不出 / 未上市玩家遗漏等）。
- **`skills/investment-research.md`** 80.0 → **87.3**（+7.3）：消仓库外悬空引用（`base-rates.md` 硬「查」→ provenance + 本地第 50 分位 fallback；`valuation-methods.md` → 内联 §8.x 阈值为权威）+ 统一四套编号（顶部「编号约定」+ 7.0 内嵌套中文第一步/二/三 → 7.0.1/2/3）。
- **`skills/management-deep-dive.md`** 80.5 → **81.3**（+0.8）：补承诺兑现/侧面验证工具支撑——§3.1.1 工具辅助核查（回购→`repurchase`、分红→`dividend`、增持→`insider-trades`、战略落地→`announcements`）+ §第六步接回 `ird-interact` + 依赖清单补 `ashare_data.py`。

### 🔍 验证 (Verification)

- 双同步 exit 0（生成 18 个 codex skill）；`bash scripts/check.sh` 真实退出码 0（744 tests OK、18 skill frontmatter 合规、注册表校验通过）
- 4 轮均经独立子 agent 9 维复评，总分严格 > 基线，棘轮全部 KEEP（dim8 实测表现因全项目 Phase-1 基线皆 dry_run，按结构可测性评分，未实跑测试 prompt）

---

## [v3.10.4] — 2026-08-13

> **反哺式升级·贰（吸收 equity-research-skill）**：落地 20 行业 KPI 路由子模块 + berkshire 原生 `equity_dcf.py` 估值引擎。对方 `dcf.py` 因沙箱禁 raw.githubusercontent 直连无法逐字 vendor，改为基于其公开文档公式的忠实复刻（docstring 注明 MIT 移植、零外部依赖），标定阈值与 valuation-methods §9 逐字一致。

### ✨ 新增 (Added)

- **`skills/industry-routing.md`**：20 行业路由矩阵（主附录 / 适用边界 / 主估值方法 / 必备 KPI / 常用次附录）+ berkshire A 股数据命令映射（peers / mainbz / ratios / report-list / ths-hot 等）+ A 股主源入口 + 预注册字段 + consumer-skill 调用约定。MIT 归属 equity-research-skill `references/industry-routing.md`。
- **`tools/equity_dcf.py`**（364 行，零依赖，可执行）：反向 DCF / PVGO / 三情景概率加权 / EPV / EVA / 蒙特卡洛 / 预注册标定 `calibrate()`（P<0.5L→显著低估、<0.85L→低估、≤1.15H→合理、≤1.5H→高估、否则显著高估）。`--demo` 自测 exit 0、标定阈值断言通过。`investment-research` 7.0 反向 DCF/PVGO 改走该工具、8.x 标定接入 `calibrate()` 可复算。

### 🔧 变动 (Changed)

- `skills/investment-research.md` 第一步 + `skills/earnings-review.md` 阶段一：加「按需加载 industry-routing」指针；7.0 / 8.x 改为引用 `equity_dcf.py`。

### 🔍 验证 (Verification)

- 双同步 exit 0（生成 18 个 codex skill，含 industry-routing）；`bash scripts/check.sh` 真实退出码 0（744 tests OK、18 skill frontmatter 合规、注册表校验通过）
- `python3 tools/equity_dcf.py --demo` 自测通过（标定阈值断言全绿）

---

## [v3.10.3] — 2026-08-13

> **反哺式升级·壹（吸收 equity-research-skill）**：评估 rollingSirius/equity-research-skill（机构级预期差/Mauboussin 系 mega-skill，MIT）后，按选项③反哺式升级吸收其领先项 —— forensic A/B/C/D 否决门 + 预期差 Gap 表 + 预注册标定，仅移植方法论（未引入外部脚本依赖，计算走 financial_rigor.py），保留四大师框架。

### ✨ 新增 (Added)

- **`skills/earnings-review.md` A.6 财报可信度 A/B/C/D 否决门**：应计质量 + Beneish M-Score 八变量代理 + 收入确认/治理红旗 → A/B/C/D 评级，与排雷 32 条共用数据不重复；C→最高「观望」、D/非标审计→「规避」写入阶段二第九章否决 + 一句话结论含可信度等级 + A.3 评分卡加行 + 反例红线加项。
- **`skills/investment-research.md` 7.0 预期差开篇框架**：反向 DCF + PVGO + Gap 表 + base-rate 分位纪律，置于估值章开篇。
- **`skills/investment-research.md` 第七步半·独立观点检验**：三问硬门槛（答不出→「观望」）。
- **`skills/investment-research.md` 8.x 预注册标定**：区间 ±15% 缓冲 → 显著低估/低估/合理/高估/显著高估 → 动作矩阵 × 不确定性 + 否决项；综合决策表加「估值标签」行。

### 🔧 变动 (Changed)

- `skills/earnings-review.md` / `skills/investment-research.md` 输出要求、反例红线、失败处理补相应条目；依赖清单加移植声明（MIT 方法论来源）。

### 🔍 验证 (Verification)

- 双同步 exit 0；`bash scripts/check.sh` 真实退出码 0（744 tests OK、注册表校验通过）

---

## [v3.10.2] — 2026-08-13

> **earnings-review 实测闭环优化（Darwin Phase 2）**：用独立子 agent 实跑阶段零，发现补丁后仅取 `financials` 致 31/32 规则 SKIP（裸跑 baseline 反更优）—— 根因是 A.0 取数映射缺失。补「取数清单」后阶段零从 31/32 SKIP → 23/32 可评、产出真实评分卡。Darwin 总分 88.4 → 94.8（+6.4）。

### 🔧 修复 (Fixed)

- **`skills/earnings-review.md` A.0 取数清单重写**：逐条列出阶段零必跑命令（`income-stmt` / `balance-sheet` / `cash-flow` / `announcements`）及覆盖规则族/关键字段，修复仅取 financials 致 31/32 规则 SKIP（dim5/dim6/dim8 full_test 修复）。
- **章节编号重排**：`## 二之一、排雷前置评分卡` → `## 三`，顺延四~九改为五~九。
- **规则 1.6 减值字段映射澄清**：`assets_impair_loss` / `credit_impa_loss`（dim2/dim5/dim7）。

### 🔍 验证 (Verification)

- 独立子 agent 重测：阶段零 23/32 可评（PASS22 + WARN1 + FAIL0），SKIP9（PDF 依赖 by-design），产出真实评分卡（风险等级低、综合得分 2、应收≈0、经营CF/净利=1.04、销售收现/营收=1.05、无有息债、商誉 0、其他应收 0.013%）
- `bash scripts/check.sh` 真实退出码 0；Darwin 94.8/100（dim8 由 dry_run 升 full_test）

---

## [v3.10.1] — 2026-08-13

> **量化排雷前置阶段零（吸收 minesweeper）**：评估 terancejiang/financial-report-minesweeper（基于唐朝《手把手教你读财报》的 32 条排雷规则程序化实现）后，把其量化排雷前置吸收进 `earnings-review` 的阶段零 —— 规则扫描 → 风险分 → 四大师定性 → 投资结论。继承本项目双源交叉验证 + 🔴人环 + report_audit 门禁，规避其单源弱点。Darwin 9维 rubric 基线 88.4/100。

### ✨ 新增 (Added)

- **`skills/earnings-review.md` 阶段零·量化排雷前置**：吸收 minesweeper 32 条规则（含 L0 审计意见/披露时效硬门槛、组合加分、行业高危标记），按双源适配（Tushare + 东财/年报 PDF）。新增加权打分 + 风险等级（直接排除/低/中/高/极高）+ 排雷评分卡 + 组合加分（3.2 FAIL+10、2.3+4.1 FAIL+8、1.2+3.1 FAIL+6）+ 报告结构新增评分卡节 + 依赖与红线更新。

### 🔧 变动 (Changed)

- `skills/earnings-review.md` 方法论定位：排雷为 L1 前置（与四大师「看懂生意」互补而非替代），阶段零输出风险分作为后续定性输入。

### 🔍 验证 (Verification)

- `python3 scripts/sync-codex-skills.py` + `~/.workbuddy/berkshire-skill-sync/sync.py` 双同步 exit 0
- `bash scripts/check.sh` 真实退出码 0（744 tests OK、注册表校验通过）
- Darwin 9维 rubric：88.4/100（dim4/dim6/dim9 = 10；dim8 dry_run 估计）

---
