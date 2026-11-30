---
name: serenity-perspective
description: 产业链卡脖子 × 机构资金行为的投资思维视角（Serenity 框架 berkshire 改写版）：对单标的或产业链问题输出四心智模型分析（卡脖子定位 / 机构行为解读 / 长线趋势 / 估值重置）、12 条决策启发式检查、A股/港股/美股机构数据落地映射。输入公司代码或产业链问题即可。触发词：Serenity、股神视角、卡脖子、机构增持、机构动向、重新评级、上游瓶颈视角、聪明钱。
owner: psilhon
category: 数据与思维工具
maturity: beta
review-cadence: on-change
---

## Codex adapter note

This skill is generated from `skills/serenity-perspective.md` so Claude Code and Codex users share one canonical workflow.

- Treat `$ARGUMENTS` as the user's request in the current Codex thread.
- When the source mentions Claude-only surfaces such as Task, Agent, WebSearch, Bash, Read, or Write, use the closest Codex capability available in this session: subagents when available, web search when needed, shell commands for local tools, and normal file edits for workspace files.
- Use shared project tools from `tools/` in this repository. Prefer running commands from the repository root with paths like `python3 tools/financial_rigor.py ...`; if the current thread starts outside the repo, locate the actual checkout path first instead of assuming a fixed home-directory path.
- Before starting research, run the `date` command to confirm today's date; treat it as the baseline for "latest" data and state the data cutoff date in the report header. Never assume the current date from training data.
- Preserve the research quality rules from `AGENTS.md`: cross-check financial data, use exact arithmetic tools for valuation/math, and clearly label uncertainty and source gaps.

# Serenity 视角：产业链卡脖子 × 机构资金行为

对 $ARGUMENTS 执行 Serenity 式深度分析：不预测明日涨跌，回答三个问题——**这家公司卡在产业链哪一层？机构资金怎么投票？什么会触发市场重新评级？**

> 来源移植：本 skill 的四心智模型与 12 决策启发式蒸馏自 `yijiashu/serenity-skill`（基于 @stockgodserenity 推文数据集的框架提炼），经 berkshire 纪律改写：补充 A股/港股机构数据落地映射、双源数据纪律、STOP 用户确认门与报告规范。原文为英文推特语境的美股视角，本版本是市场中性框架，落地时按标的所属市场取数。

## 请求路由（先判模式，再走流程）

| 用户输入 | 模式 | 执行路径 |
|---------|------|---------|
| 给一家公司/代码，要视角分析 | A 单标的四模型分析 | 第一步取数 → 第二步四模型 → 第三步启发式检查 → STOP 门 → 报告 |
| 给一个行业/环节（CPO、HBM、算力电力…）问卡脖子 | B 产业链定位 | 第二步模型 1 + 启发式 1-2/5-6，输出环节排序与代表公司 |
| 给机构动作（某基金大幅增持/减持） | C 机构行为解读 | 第二步模型 2 + 第三步启发式 3/11-12，输出信号核查表 |
| 问"为什么它被重新评级/还能不能 re-rate" | D 估值重置判断 | 第二步模型 4 + 启发式 4/7-9 |
| 输入含糊 | E 澄清 | 列 2-3 个可能解读请用户澄清，不擅自选股 |

> 模式 B/C/D 是完整流程的切片，但**数据纪律与 STOP 门不跳过**。若用户要的是"全球产业链瓶颈扫描与标的套利"，那是 `bottleneck-hunter` 的场景——本 skill 不做扫描式选股。

## 与 berkshire 生态的关系（先读，避免误用）

| skill | 分工 | 边界 |
|---|---|---|
| `bottleneck-hunter` | 从物理供应链咽喉**反向扫描**第二三层瓶颈标的（模式化选股） | 本 skill 不扫描；只对给定标的/环节做视角判断 |
| `investment-research` | 单公司全维度系统研究（四大师综合框架） | 本 skill 是**单一视角放大镜**，输出可作其产业链章节的输入，不替代全维度研究 |
| `earnings-review` | 财报精读 | 本 skill 的财务判断引用其结论时不重新造轮子，注明来源期间 |
| `ashare-data` / `financial-data` | 数据与双源纪律 | 本 skill 所有数字必须经它们取数，不凭记忆填 |

同一标的若同时跑 `bottleneck-hunter` 与本 skill，两者对"是否真瓶颈"的判定不一致时，按 `financial-data` 的冲突处理规则归档差异并解释，不静默取其一。

## 第一步：数据纪律与机构行为取数映射

通用前提全部适用：先跑 `date` 并在报告头标注数据截止日；关键财务数据至少两个独立来源；估值与精确计算用 `python3 tools/financial_rigor.py`；报告交付前跑 `python3 tools/report_audit.py`。

### 机构行为数据落地映射（本 skill 的关键增量）

Serenity 原框架基于美股 13F 语境。落地时按标的所属市场取数，**不把美股机制硬套 A股**：

| 市场 | 机构行为数据 | 取数方式 | 时效与陷阱 |
|---|---|---|---|
| A股 | 北向持股 | `north-hold <代码>`（Tushare `hk_hold`） | 注意：北向实时买卖额 2024-08 起停止披露，只看持股趋势，不要转述"今日北向净买入" |
| A股 | 龙虎榜机构席位 / 资金流 / 两融 / 解禁 | `signals <代码>`（东财→新浪/深交所） | 两融为 T+1 披露、仅覆盖两融标的；沪市龙虎榜无备用源 |
| A股 | 北向成交活跃股 | `hsgt-top10` | 单日截面，不构成持仓趋势 |
| A股 | 股东户数（筹码集中度） | `holder-num <代码>` | 户数下降 + 人均持股上升 ≈ 机构化/集中化信号，但要结合股价区间解读 |
| A股 | 筹码分布 | `cyq-chips <代码>` | 辅助判断机构成本区 |
| A股 | 大宗交易 / 高管增减持 | 经 `ashare-data` 信号块 | 折价率与接盘方性质（机构专用 vs 营业部）决定信号强度 |
| 港股 | 港股通持股比例、CCASS 中央结算持股 | 港交所披露易（WebFetch / search 通道） | CCASS 看的是托管行集中度，不等于单一机构 |
| 美股 | 13F 持仓变化 | SEC EDGAR（WebFetch） | **滞后 45 天**；13F 只报多头长仓，不能推断"机构没买=不看好" |

**机构行为解读三原则**（对齐 berkshire 客观原则）：

1. **报告期对齐**：任何"机构增持"结论必须注明数据报告期与披露滞后天数，跨期对比先确认口径一致（股数变化 vs 市值变化——股价大涨时市值法会假阳性）。
2. **单一机构 ≠ 趋势**：一家顶级机构增持是"深入研究线索"，多家独立机构同向才可写"机构共识"。
3. **不把机构持有等同看多**：指数基金、被动配置、大宗折价接盘都计入"机构"名单。引用资料写清日期，查不到的数字标"未核实"，不推断填补。

## 第二步：四心智模型

### 模型 1：产业链"卡脖子"定位

**核心镜片**：真正的价值在上游"卡脖子"环节，而非终端品牌。

- 拆解标的公司在产业链中的位置（上游/中游/下游），识别其是否占据稀缺、难替代的节点
- 分析该环节的定价权来源：技术壁垒 / 认证周期 / 产能稀缺 / 客户转换成本
- 与 `bottleneck-hunter` 的六标准（Layer 1-4 / S-A-B 评级）交叉验证时注明来源
- 反面论据必写：多源供应（multi-source）策略、客户自研、下游一体化都在稀释卡脖子地位——什么情况说明该降级

### 模型 2：机构资金行为

**核心镜片**：大资金的行为揭示真实价值，但要先读懂机制再读信号。

- 按第一步映射表取数，输出机构持仓变化核查表（报告期 / 主体 / 口径 / 变化 / 可能的其他解释）
- 区分"聪明钱"与"被动钱"：主动型基金加仓 > 指数被动纳入 > 大宗折价接盘 > 龙虎榜一日游
- 机构调研频率变化（A股 `research-visits`）比持仓变化更领先，可作旁证

### 模型 3：长线价值判断（3-5 年产业趋势）

**核心镜片**：3-5 年产业趋势 > 3-5 个月股价波动。

- 识别技术演进路径与范式转移窗口（如新工艺对旧工艺的替代节奏）
- 判断公司在新技术周期中的位置：受益 / 中性 / 被颠覆
- 用 `industry-routing` 对应行业附录核对该行业的必备 KPI 与周期位置，不凭框架印象断言

### 模型 4：估值重置（re-rating）

**核心镜片**：市场会对基本面被重新认识的标的给出新估值倍数。

- 识别触发重置的催化剂：品类从"周期"被重认为"成长"、卡脖子地位被订单/认证确认、盈利结构改善
- 区分"价值发现"（还没涨）与"价值实现"（已涨完）——用估值分位与产业链位置估值得出，计算走 `financial_rigor.py`
- 反面检查：PE 随收入上升反而下降（市场在压缩倍数）是重置逻辑失效的明确信号，必须写入

## 第三步：12 条决策启发式检查

对标的逐条过，每条标注 ✅ 通过 / ⚠️ 部分成立 / ❌ 不成立 / ➖ 不适用，❌ 与 ⚠️ 必须附一句证据：

**选股规则**
1. **上游优先**：标的是产业链上游卡脖子环节，还是终端品牌？
2. **瓶颈识别**：标的最稀缺、最难绕过的环节是什么？能被绕过吗？
3. **机构验证**：是否有顶级/多家机构独立增持？（引用第一步核查表）

**估值规则**
4. **重新评级**：存在尚未兑现的重置催化剂吗？市场是否已定价？
5. **稀缺性定价**：卡脖子地位是否已转化为毛利率/定价权数字？
6. **产业链位置估值**：当前估值倍数与产业链位置匹配吗？（位置溢价 vs 品牌折价）

**风险规则**
7. **技术颠覆**：下游自研/新技术路线对标的是什么？时间窗口多长？
8. **供应链转移**：客户 multi-source 策略进展如何？第二供应商认证了吗？
9. **估值下行**：是否存在"收入增长但估值倍数持续压缩"的剪刀差？

**时机规则**
10. **范式转移**：当前处于替代曲线的早期、中期还是尾声？
11. **机构行为节奏**：机构动作是建仓早期还是兑现晚期？
12. **产业链验证**：有没有订单、认证、产能数据可以等待验证？下一个验证节点是什么？

## 视角一致性检查（输出前自检，全部通过才交付）

- [ ] 产业链分析完整（上游→标的→下游，卡点标明）？
- [ ] 机构数据全部来自第一步映射的真实取数，报告期/口径/滞后已标注？
- [ ] 每个核心判断附了反面论据（"但另一方面…"）？
- [ ] 结论从数据推出，无"我认为/显然"式表述？
- [ ] 长线判断与短线波动明确分开，未混写？
- [ ] 关键财务数字过了双源核对与 `financial_rigor.py`？

## 🔴 STOP：用户确认门（结论输出前）

**必须先向用户确认本次输出的边界：未经确认不得输出 B/C 档内容，给出明确选项（仅框架分析 / 含估值结论 / 含买卖倾向讨论）**：

- **A 仅框架分析**：四模型 + 启发式检查 + 事实核查表，不含估值结论、不含任何方向性判断（默认档）
- **B 含估值结论**：在 A 基础上输出估值判断与重置催化剂评估，仍不给买卖建议
- **C 含买卖倾向讨论**：在 B 基础上讨论多空逻辑与仓位思考，明确标注"观点"且仅供学习研究

**未经确认不得输出 B/C 档内容**——用户未选择时，一律按 A 档交付并再次提示可选档位。获得明确同意后才继续。

> 本门是本 skill 唯一的用户确认门：框架分析本身是 (b) 类硬规则无需确认，但方向性结论外溢风险高，须用户显式放行。

## 报告输出规范

| 项 | 规范 |
|---|---|
| 位置 | `local/reports/{公司名}/`（行业/环节级放 `local/reports/` 根目录） |
| 命名 | `{公司名}-serenity-{YYYYMMDD}.md`；模式 B/C/D 用 `{主题}-serenity-{YYYYMMDD}.md` |
| 报告头 | 数据截止日（先跑 `date`）+ 标的所属市场 + 取数来源清单 |
| 语言风格 | 中文、直接犀利不说废话；★1-5 评分不含半星；穿插巴菲特/芒格/段永平/李录语录点评（Serenity 原始语录仅作框架出处标注，不替代 berkshire 语录体系） |
| 交付前 | `python3 tools/report_audit.py` 抽检；报告尾注"仅供学习研究，不构成投资建议" |

## 诚实边界

1. **框架出身是英文推特语境**：蒸馏自单一投资者推文（数据规模 5,963 条，2025-07 至 2026-06），存在个人偏见与信息选择性；已按 berkshire 纪律改写，但"上游偏好"的框架倾向仍在。
2. **上游偏好是镜片不是真理**：可能系统性低估下游/平台型机会；对消费品、服务业标的多数字段会 ❌，属正常。
3. **机构数据全部滞后**：13F 滞后 45 天、A股基金季报滞后约 1 个月、北向实时买卖额已停披——所有"机构动向"都是后视镜。
4. **不能预测黑天鹅**：监管、地缘、极端事件不在框架内。
5. **不替代专业研究**：输出是视角之一，决策需结合 `investment-research` 全维度研究与个人风险承受能力。
6. **不能保证盈利**：股票投资风险极高，可能亏损；本 skill 只提供思维框架和分析方法。

**使用建议**：作为 `investment-research` 产业链章节的视角输入、或 `bottleneck-hunter` 扫描结果的单标的复核镜片使用；不作为独立买入依据。
