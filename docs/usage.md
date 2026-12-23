# AI Berkshire 使用指南

本项目用于投资研究、证据核验和事后复盘。研究流程可由研究者或外部执行端驱动，本地 Python 工具负责取数、计算、登记、检查和汇总。仅供学习研究，不提供自动交易功能。

## 本地运行

在仓库根目录执行以下命令，不需要登录桌面应用。

```bash
python3 tools/financial_rigor.py calc --expr '120/800*100'
python3 scripts/review.py status
python3 scripts/review.py due
python3 scripts/build_home.py
```

全量研究先运行 `date`，再按照[通用流程](../skills/company-analysis.md)操作。以下命令会创建一次本地运行，默认记录为 `local`。

```bash
python3 scripts/full_analysis.py start --company 格力电器 --code 000651.SZ --as-of "$(date +%F)"
```

确认标的后，取回执中的绝对目录作为 `RUN_ROOT`，执行 `python3 scripts/full_analysis.py next-work --run-root "$RUN_ROOT"` 领取任务。领取会改变状态，查询进度请用 `status`。研究者或外部执行端负责完成报告、独立分析及评审，命令本身不启动模型。原有运行目录可直接继续使用。

## 第一次使用

使用[可选 WorkBuddy 适配器](workbuddy.md)时，可直接说出需求，或输入相应短命令加上问题。原有专业命令仍可直接使用。

| 常用入口 | 自然语言示例 | 返回内容 |
|---|---|---|
| `/market` | 分析当前市场环境 | [市场宽度、流动性、估值、盈利信用与历史验证](market.md) |
| `/discover` | 寻找 AI 算力产业链值得研究的公司 | 候选、淘汰原因和数据缺口 |
| `/research` | 研究腾讯，或对比腾讯、阿里巴巴和拼多多 | 公司报告或同口径对比 |
| `/track` | 更新腾讯最新研究 | 对照此前假设，列出变化和下一次核验日期 |
| `/review` | 查看本季度研究表现和到期待办 | 分组复盘、证据缺口和离线看板 |

### 公司研究三档

| 请求 | 范围 | 交付 |
|---|---|---|
| 快速分析腾讯 | 数据核验、质量、简要业务与财务、基础估值和风险 | 摘要，HTML 可选 |
| 研究腾讯 | 默认标准档，完整业务、财务与估值，按需增加行业、治理和多视角分析 | 报告、HTML 和假设草稿，按需评审 |
| 深度研究腾讯 | 全量单元、行业、管理层、四视角、多情景、投资论文及评估 | 总结、HTML、分项报告和实际评估结果 |

示例标的仅供演示。可注明代码、市场、截止日和“只预览”。报告写入以授权范围为准。高成本全量研究需分别确认启动和收口。旧的全量命令仍可仅交付、按需评估。专业操作和复盘文件由当前执行端处理，后面的命令供维护与核验使用。

## 业务功能速查

下表均为 WorkBuddy 对话示例。使用新机器时，先按[安装与恢复说明](../README.md#2-安装与恢复-skills)配置。单独运行 Python 工具不需要启动整套投研流程。

| 场景 | 输入示例 | 主要用途 |
|---|---|---|
| 企业初筛 | `/quality-screen 沪深300` | 按七项指标批量筛选，检查未通过原因 |
| 买入前检查 | `/investment-checklist 腾讯,茅台` | 逐家公司检查六道关口和否决项 |
| 标准研究 | `/investment-research 腾讯` | 按七个模块研究生意、财务、竞争和估值 |
| 多视角研究 | `/investment-team 腾讯` | 四个独立视角并行研究，同步呈现分歧和共同盲点 |
| 管理层研究 | `/management-deep-dive 王兴 美团` | 调查关键人、治理、历史承诺和资本配置 |
| 财报精读 | `/earnings-review 腾讯 2025年报` | 追溯公司原始披露，核对财务质量 |
| 行业研究 | `/industry-analysis AI算力，只做全景` | 梳理产业链与逻辑；需要候选公司时可指定精选模式 |
| 瓶颈分析 | `/bottleneck-hunter AI基础设施` | 寻找供给约束与关键节点，形成跟踪对象 |
| 产业与资金 | `/serenity-perspective 宁德时代` | 检查产业链关键性、机构行为、趋势与估值变化 |
| A 股 IPO | `/a-share-prospectus-analysis 公司名 注册稿` | 结合招股书版本检查需求真实性、风险和同业差异 |
| A 股取数 | `/ashare-data 600519` | 查询行情、财务、公告及市场信号，记录取数时间 |
| 财务核验 | `/financial-data 腾讯，核对市值与币种` | 确认来源、单位、期间及跨来源偏差 |
| 事件跟踪 | `/news-pulse 腾讯` | 梳理异动时间线，判断是否需要重审原假设 |
| 论文跟踪 | `/thesis-tracker 腾讯 季度检查` | 跟踪假设、红线、估值依据和判断变化 |
| A 股市场情绪 | `/a-share-market-sentiment 当前市场情绪` | 汇总两融、成交、估值等市场温度指标 |
| 宏观流动性 | `/macro-liquidity 当前流动性如何` | 分别评估美元和 A 股流动性及风险信号 |

另有一个全量编排入口和一个内部参考。[行业路由](../skills/industry-routing.md)供其他技能选取行业指标和估值方法。报告和核验要求见[研究规范](../SKILLS-GUIDE.md)。

## 单公司全量分析

在 WorkBuddy 输入以下请求。需要评审与草稿时，保留第二行。

```text
/full-company-analysis-workbuddy 格力电器 000651.SZ
收口后执行结构审计、语义评审、finalize 和 doctor，并报告 research_draft 状态及文件路径。
```

1. **启动确认**。确认公司、代码和数据截止日，避免同名或跨市场混淆。
2. **分项研究**。按[运行契约](../tools/full_analysis_contract.json)处理 13 个单元。包含取数、筛选、公司、管理层、财报、行业全景与精选、供应瓶颈、事件和论文。失败项需要列出原因，不能假定每次都有 13 份成功报告。
3. **收口确认**。有失败项时先看原因和已完成报告，决定补做或停止。全部单元通过或已核实不适用后，再确认生成正式 Markdown 总结和 HTML。
4. **可选评估**。结构审计检查完整性，语义评审检查内容，`finalize` 执行准出，`doctor` 给出运行质量告警。HTML 生成与评审通过是两个不同状态。
5. **计划草稿**。仅在准出成功且正式论文包含有效的 `research-plan` 附录时，自动在本次运行的 `evidence/` 下创建草稿。回执中 `draft` 表示已生成，`skipped` 表示无可提取项，`error` 表示提取失败。草稿不参与计分。

只运行 `python3 scripts/full_analysis.py start` 会初始化运行，后续由研究者或外部执行端领取任务。查询已有运行时，在终端从仓库根目录执行，把 RUN_ROOT 换成实际目录。

```bash
RUN_ROOT='local/Company/证券代码-公司名/运行目录'
python3 scripts/full_analysis.py status --run-root "$RUN_ROOT"
python3 scripts/full_analysis.py usage --run-root "$RUN_ROOT"
python3 scripts/full_analysis.py doctor --run-root "$RUN_ROOT"
```

### 如何读状态

`status` 的 `progress` 分开显示交付和评估。公司索引与新生成的 HTML 使用相同口径。

| 显示 | 含义和下一步 |
|---|---|
| 进行中、部分完成或待总结 | 查看 `work_units` 的执行情况。优先处理失败和依赖，再确认是否收口。 |
| 已停止 | 运行记录显示已取消或停止。保留已有材料。 |
| 已交付 · 未评估 | 总结已登记，尚未做可选评估。可以直接阅读。 |
| 已交付 · 评估中 | 审计或评审已有记录，尚未确认准出。 |
| 已交付 · 评估通过 | 审计、语义评审和最终准出均已通过。发布前仍需完成数值抽检。 |
| 已交付 · 评估未通过 | 查看失败原因，修复来源后重新评估。 |
| 待核验 | 缺少可信记录、总结有变动或记录相互矛盾。核查原件和回执，避免直接覆盖历史报告。 |

`raw_status` 保留原始运行状态。历史记录中 `RUNNING` 也可能已经交付。HTML 显示生成时的状态，最新进度以 `status` 为准。运行 `python3 scripts/build_company_index.py` 可刷新 `local/Company/index.html`，保留原报告。

用量统计只反映已登记数据，缺失值不能按零计算。派发字节和实际费用分开显示，详见[用量口径](../SKILLS-GUIDE.md#报告抽检与用量统计)。比较同一标的多次运行的稳定性可用 `python3 scripts/full_analysis.py benchmark --run-roots "$RUN_A" "$RUN_B"`，其中两个变量分别指向实际运行目录。

## 本地工具和数据核验

下面的命令在**终端**运行，先切换到仓库根目录。取数需要可用的数据源和相应配置。部分来源可能延迟或不可用，应核对返回的时间、币种和单位。

```bash
date
python3 tools/ashare_data.py quote 600519
python3 tools/ashare_data.py --help
python3 tools/financial_rigor.py --help
python3 tools/equity_dcf.py --demo
```

- `financial_rigor.py` 支持精确计算、市值和估值验算、跨来源比较及三情景估值。本地运行示例使用合成数字，结果为 15。
- `equity_dcf.py` 支持现金流折现、反向估值和情景分析。演示用于了解输入与输出，实际估值需要自己的假设文件。
- `report_audit.py` 从最终报告提取样本，按原始发布方填写两组核验值，再用同一份原报告和完整清单判决。旧版抽检数组请重新执行 `extract`，保留完整 JSON 并在 `verdict` 中传入 `--report` 和 `--results-file`。转载同一报告不能当作独立来源。抽检通过的范围限于被核对的数值。详见[抽检命令](../SKILLS-GUIDE.md#报告抽检与用量统计)。

### 查询本次研究的共享数据

在 WorkBuddy 要求“复用已核验的财务数据，只补本期变化和缺口”。维护时可从同一运行读取已有事实与正式报告的重复统计。

```bash
python3 scripts/full_analysis.py shared --run-root "$RUN_ROOT" --field revenue
python3 scripts/full_analysis.py shared --run-root "$RUN_ROOT" --metrics
```

省略 `--field` 可看全部字段。只有同口径、逐来源独立记录的数值才可自动比对。`consistent` 表示通过精确计算工具的差异检查，仍须确认转载关系和时效。缺少口径、冲突或低置信信息只供查证。

`benchmark` 的 `metrics.reuse` 按运行顺序列出同一指标同一发布方的重复观测数和跨报告相同数字表格行数。前者只统计登记记录，后者忽略表头、行内单元格两端空格和同篇重复。缺失或内容变动的报告计入 `skipped_reports`。这些指标可帮助定位重复内容，无法直接推算网络请求量或费用节省。

## 登记、到期管理与看板

在 WorkBuddy 说“查看本季度研究表现和到期待办”“登记已确认的假设”或“生成质量看板”。工具会查找本地各批次清单，分别复算。确认后自动保存计划版本、生成观察模板，更新主清单、看板与研究首页。历史批次保持原样。文件规范和高级用法见[复盘指南](research-review.md)。

```bash
python3 scripts/review.py status
python3 scripts/review.py due
python3 scripts/review.py dashboard
python3 scripts/review.py register
```

- 默认查看全部批次。加 `--batch .` 仅看主清单，其他批次填相对 `local/reviews/` 的目录名。加 `--as-of YYYY-MM-DD` 指定统计截止日。各批次可能重叠，不能直接合计。
- `register` 列出可选草稿。`register --draft "$DRAFT"` 或 `register --plan "$PLAN"` 先预览，确认后追加 `--confirm`。正式登记使用当天日期，禁止倒填。回溯材料显式加 `--retrospective`。新版计划须包含公司代码和每项或共用的 `series`。
- 实际值按模板另存更新文件，保留 `plan_sha256` 和待更新条目。运行 `observe --file "$UPDATE"` 预览，再追加 `--confirm` 保存新版本。未提供的条目沿用原值。不要直接编辑受管理的计划、观察文件或主清单。归因由研究者确认后用 `dashboard --batch . --findings "$NOTES"` 核验。

- **到期**。`revise` 表示待修正，`verify` 表示缺证或口径不一致，`collect` 表示观察期已结束但结果尚未录全，`wait` 表示未到期。日期按观察期末计算，可能早于公告日期。命令按需运行，不会自动定时提醒或抓取财报。
- **核验**。把实际值、首次获知日期、实际口径和两个独立发布方写入观察文件。使用原始计划核验。保留缺口，避免用事后结果重写门槛。
- **看板**。浏览器直接打开生成的 HTML，可搜索公司、筛出区间外项目、展开人工归因。按来源及指标分别查看假设达标率、预测误差、估值覆盖率、风险预警命中率、召回率、修正用时和相对基准表现。横线代表无有效样本。页面是生成时的快照。
### 增量更新

在 WorkBuddy 说“更新腾讯研究”。按需核对上次研究之后的公告、财报和重大事件，仅重算发生变化的判断与估值。默认不触发深度重研。变化记录与正式观察分开保存。

维护时可先用 `python3 scripts/review.py track --company "$CODE"` 查看基线，再加 `--changes "$CHANGES"` 生成一份独立的变化报告。变化文件使用同一 `company`、`run_id`，附 `as_of` 及 `items`。每项提供新值 `value`、来源 `source`、来源发布日期 `published_on`（YYYY-MM-DD，不晚于变化截止日）和判断影响 `impact`。数值还要指定基线 `fact_id`、新期间 `period` 以及相同的 `currency`、`unit`、`scope`。文字判断用原总结中的逐字摘录 `excerpt`。原始证据缺失或口径变化时先说明，不能直接比较。

## 研究首页

在 WorkBuddy 输入“刷新研究首页”，或从仓库根目录运行 `python3 scripts/build_home.py`。直接用浏览器打开 `local/index.html`，无需启动服务。全量总结渲染后会自动刷新首页。`--check` 只比较当前页面，`--as-of YYYY-MM-DD` 指定复盘截止日。跨日查看待办前请刷新。

- 搜索名称、代码或关键词，可按公司、行业与专题、IPO、待办、复盘、日期和状态筛选。点击顶部的到期待办，排除未到期项目。
- 公司卡片显示结论和交付状态。展开后可查看经营指标、商业模式、财报、估值、风险、投资论文、原始登记和上次结论。选择“查看该公司历史与复盘”按代码查找相关记录。无证券代码的独立资料可按名称搜索。
- 复盘按 `local/reviews/` 内的各份 `manifest.json` 分批展示，区分事前与回溯样本。不同批次可能重叠，避免直接累加。质量指标只有存在有效样本时才显示。历史报告只链接原件，不改写。

## 成果在哪里

| 目录 | 内容 |
|---|---|
| `local/reports/` | 独立公司研究、主题和行业报告 |
| `local/Company/<代码>-<公司>/<运行目录>/` | 全量分析、总结、证据与运行记录 |
| `local/IPO/` | A 股招股书分析 |
| `local/reviews/` | 复盘计划、观察证据、清单、归因和看板 |

本仓库公开。以上目录不会随 Git 克隆或推送，请另行备份。公开文档不要放入持仓、账户、凭据或私人报告。分享看板前也需检查其中的研究内容。

## 环境检查

在仓库根目录运行 `bash scripts/check.sh` 检查测试、技能规则、仓库内编排镜像、报告索引、已生成的研究首页及全量契约。检查不访问用户级技能目录。检查通过不代表外部数据实时可用。
