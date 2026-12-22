# 研究与报告规范

操作步骤见[使用指南](docs/usage.md)。全量运行遵循[编排流程](skills/full-company-analysis-workbuddy.md)和[运行契约](tools/full_analysis_contract.json)。具体研究方法以各技能正文为准。

## 入口规则

WorkBuddy 通过五个入口的描述识别自然语言请求。用户明确指定专业命令时优先按原命令执行。只加载当前任务需要的方法正文，传递原问题、标的、代码、市场、期间和已确认的保存范围。先按下文核对日期及数据质量。

遇到同名证券、市场或范围有重大歧义时先澄清。可以一次列清本次取数、分析及本地保存范围供选择，保留明确同意的记录。已确认且范围未变时沿用授权，遵循专业方法的停止条件。全量启动、收口分别确认。登记假设、访问敏感信息和外发须另获相应授权。只向用户汇报结果、缺口和必要决策，工具由 WorkBuddy 执行。

用户要求查看或刷新研究首页时，在仓库根目录执行 `python3 scripts/build_home.py`，返回本机 `local/index.html` 路径并报告警告。独立报告或复盘文件更新后也用此命令刷新。

## 研究与写作

- 研究开始前执行 `date`。报告头标明数据截止日。历史研究只用当时可获得的信息。
- 使用中文，区分事实、估计和判断。先列证据再下结论，每个核心判断都要写出反面证据，标明缺口和不确定性。
- 评分使用整数 ★1–5。引用巴菲特、芒格、段永平或李录的观点时核对原意和出处。报告注明仅供学习研究，不构成投资建议。
- 按[行业路由](skills/industry-routing.md)选择指标，按[财务数据规范](skills/financial-data.md)取数。列明来源、币种、单位和期间。关键财务数据至少核对两个独立来源并解释差异。
- 用 `tools/financial_rigor.py` 精确计算市值、估值、PE、ROE 和情景结果。市值用股价乘总股本复核。
- 发布前完成数值抽检。全量单元另须通过 `self-check` 和 Gate。可选的运行审计与语义评审各有独立结果。

## 共享研究

同一运行先查 `shared --field <字段>`，按公司、期间、币种、单位、统计范围和截止日匹配。确认来源确实独立、数值一致且仍有效后，引用 `fact_id`、原始出处和正式报告路径。遇到缺口、冲突、过期或重大结论要独立复核。其他角色的判断不能代替自己的初判。

| 上游 | 下游如何复用 |
|---|---|
| `ashare-data` | 登记公司、股价、股本、市值、历年财务、分部、财报和公告。由 `financial-data` 复核原始来源、补充缺项并调用精确计算工具。 |
| `quality-screen` | `investment-checklist` 复用筛选指标，专注否决项和买入条件。 |
| `investment-research` | 负责商业模式和估值依据。`investment-team` 独立检验风险、反证和情景，保留不同判断。 |
| `industry-research` | `industry-funnel` 引用行业全景与竞争格局，只增加公司筛选和淘汰依据。 |
| `bottleneck-hunter` | `serenity-perspective` 可引用瓶颈清单，补充关键环节、机构与趋势验证。 |
| `earnings-review`、`management-deep-dive` | 分别负责盈利质量与治理。其他报告引用相关指标和证据，避免整表重复。 |
| `news-pulse` | `thesis-tracker` 以事件、财报和原假设为基础，更新验证日期和失效条件。总结负责综合判断。 |

用既有 `fact_updates` 和 `source_records` 登记，每个发布方的原始观测用不同的 `fact_id`，仅关联该次观测的 `source_id`。同指标各次观测统一 `field`、`period`、`unit`、`currency`（非货币填 N/A）、`scope`、`as_of`（默认运行截止日）。保留原始发布方、链接、发布日期和查询时间。来源不同的值即使相同也分开保存。既有证据只引用，禁止抢用原 ID 或复制成新事实。

## 报告抽检与用量统计

发布前确定最终报告路径 `REPORT` 和新清单路径 `AUDIT`。独立研究的清单保存在 `local/` 内。全量运行只用本次 attempt 目录。以下示例由仓库根目录执行。

```bash
python3 tools/report_audit.py extract --report "$REPORT" --output "$AUDIT"
# 仅填 items 中的 fetched_source、fetched_value、fetched_source2、fetched_value2
python3 tools/report_audit.py verdict --report "$REPORT" --results-file "$AUDIT" --output-json
```

默认随机抽 15%，最少 3 点，最多 30 点。清单会保留种子、比例和报告摘要。核验时重建样本并逐项核对，行序可变。十进制金额可用字符串保留精度。旧版裸数组无法证明原抽检范围，请重新提取。`--results` 也接受完整清单对象。0 表示双源通过，1 表示打回，2 表示证据不足或输入错误。报告改动后重抽，补证时沿用原清单。摘要只检查文件一致性，不能防止重新生成清单。规范填写原始发布机构，同一数据的转载不计独立来源。

平台提供真实回执时可按调用登记用量。下面的参数是示例占位符，`phase` 取 `work`、`summary` 或 `review`。同一 attempt 和阶段只登记一次。缺少输入或输出字节数时跳过登记，其余未知选项省略。

```bash
python3 scripts/full_analysis.py record-usage --run-root "$RUN_ROOT" \
  --attempt-id "$ATTEMPT_ID" --phase work --skill-id "$SKILL_ID" \
  --input-bytes "$IN_BYTES" --output-bytes "$OUT_BYTES" \
  --input-tokens "$IN_TOKENS" --output-tokens "$OUT_TOKENS" \
  --duration-ms "$DURATION_MS" --cost-usd "$COST_USD"
python3 scripts/full_analysis.py usage --run-root "$RUN_ROOT"
```

`usage` 只读已登记的回执，按阶段和 Skill 汇总。时长是各次调用耗时之和，包括并行重叠。金额仅填平台实报美元费用。字段有缺口时对应合计为 `null`，`missing_records` 统计缺失字段的回执数，未登记的调用无法计入。`benchmark` 比较不同运行，按同一口径重算用量。回执重复、跨运行混入、损坏或少于原汇总条数时，`usage` 报错并拒绝继续登记，`benchmark` 在对应行标出 `error`，不影响研究稳定性判决。

全量编排优先使用方法引用模式。工作单元读取项目源文件，核对 SHA-256 后再执行，只有无法读取本地方法的环境才传完整正文。按需加载适用的行业附录，先查共享事实再决定补取哪些数据。

`usage` 和 `benchmark` 的 `dispatch` 来自派发事件。`records` 为派发次数，`references` 为使用引用的次数，`methodology_bytes` 为派发中方法文本的 UTF-8 总字节数。旧事件缺字段时保留未知。指标不包含执行端另行加载的文件，也不用于估算 Token 或实际费用。

长期研究效果用 [研究复盘](docs/research-review.md) 跟踪。

## 报告目录与命名规范

公司相关报告放 `local/reports/{公司名}/` 文件夹内。行业、主题和多公司报告放 `local/reports/` 根目录。全量运行使用契约指定的路径，独立研究按下表命名。

| Skill | 文件命名格式 | 位置 |
|------|---------|------|
| /investment-team | 目录含 README + 01-04 四视角（段永平商业模式/巴菲特财务估值/芒格行业竞争/李录风险管理层）+ `最终报告.md` | `local/reports/{公司名}/` |
| /investment-research | `{公司名}-research-{YYYYMMDD}.md` | 公司文件夹 |
| /investment-checklist | `{公司名}-checklist-{YYYYMMDD}.md` | 公司文件夹 |
| /earnings-review | `{公司名}-earnings-{期间}.md`（如 `腾讯-earnings-2025Q4.md`） | 公司文件夹 |
| /management-deep-dive | `{公司名}-management-{YYYYMMDD}.md` | 公司文件夹 |
| /serenity-perspective | `{公司名}-serenity-{YYYYMMDD}.md`（环节/机构行为主题用 `{主题}-serenity-{YYYYMMDD}.md`） | 公司文件夹（主题级放根目录） |
| /thesis-tracker | `{公司名}-thesis.md`（长期维护） | 公司文件夹 |
| /news-pulse | `{公司名}-news-{YYYYMMDD}.md` | 公司文件夹 |
| /industry-analysis | `{行业名}-industry-analysis-{YYYYMMDD}.md`（全景模式 A / 精选模式 B） | 根目录 |
| /bottleneck-hunter | master-map / watchlist / daily / `{趋势名}-bottleneck-{YYYYMMDD}.md` | `local/reports/bottleneck-map/` |
| /a-share-market-sentiment | `A股市场情绪-{YYYYMMDD}.md`（情绪评级 + 仓位分档） | 根目录 |
| /macro-liquidity | `宏观流动性-{YYYYMMDD}.md`（美元层 + A股层双水位） | 根目录 |
| /a-share-prospectus-analysis | `{公司名}-招股书-{YYYYMMDD}.md`（独立归档于 `local/IPO/{公司名}-{代码}/`） | `local/IPO/{公司名}-{代码}/` |
| /full-company-analysis-workbuddy | 使用启动时返回的 `run_root` | `local/Company/<code>-<公司>/` |

## 公开仓库与隐私边界

个人研究、持仓、原始账本及其他非公开材料仅存于 `local/`。禁止把这些内容或凭据写入受 Git 跟踪的文件。分享报告和看板前单独检查内容。
