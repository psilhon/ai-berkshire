# 研究复盘

用原始预测和后来披露的事实检验研究判断。只在本地操作，工具不会联网、发布报告或改写论文。独立使用时文件保存在 Git 忽略的 `local/reviews/`。全量运行只使用本次授权的运行目录。不要把仓位、账户、股数或交易金额放进公共仓库。

## 登记事前计划

新计划使用 `research-plan/v2`。先确认历史披露中有同口径字段，再固定目标。以下是合成示例，可保存为 `local/reviews/demo-plan.json`。示例中的发布方名称只用于演示，真实研究应记录具体发布方和可追溯出处。

```json
{
  "schema": "research-plan/v2",
  "company": "DEMO-A",
  "mode": "prospective",
  "registered_on": "2025-07-15",
  "as_of": "2025-07-15",
  "items": [
    {
      "id": "A1", "kind": "assumption", "metric": "示例公司产品甲全球销售额同比",
      "due": "2025-09-30", "low": "30",
      "basis": {
        "currency": "CNY", "unit": "%", "period": "quarter",
        "start": "2025-07-01", "comparison": "yoy", "scope": "产品甲全球销售额"
      },
      "availability": "confirmed",
      "evidence": "上年同季及最近一期均可由公司季报产品表和行业数据库的人民币销售额复算"
    },
    {
      "id": "A2", "kind": "assumption", "metric": "示例公司设备分部单季毛利率",
      "due": "2025-09-30", "low": "45",
      "basis": {
        "currency": "CNY", "unit": "%", "period": "quarter",
        "start": "2025-07-01", "comparison": "level", "scope": "设备分部毛利除以该分部收入"
      },
      "availability": "watch_only",
      "evidence": "季报未列分部成本，合并毛利率无法验证该假设"
    }
  ]
}
```

每个 ID 只对应一个观察期。`as_of` 是提出判断的日期，`due` 是晚于该日期的观察期末。请在 `metric` 标明标的及指标，在 `basis` 中锁定以下口径。

| 字段 | 如何填写 |
|---|---|
| `currency` | 三位大写币种代码，如 `CNY`、`USD`。金额增速也要写明计算所用币种。无币种的实物量或事件用 `N/A`。 |
| `unit` | 计量单位和数量级，如 `亿元`、`元/股`、`%`、`事件`。百分数按 30 表示 30%。 |
| `period`、`start` | 统计周期和起始日。单季 `quarter`，财年累计 `ytd`，全年 `annual`，滚动十二个月 `ttm`，时点 `point`，其他区间 `interval`。工具按含首尾的天数检查单季 90–92 天、全年或滚动十二个月 365–366 天、时点 1 天。非标准财期使用 `interval` 并注明边界。 |
| `comparison` | 水平值 `level`、同比 `yoy` 或单季环比 `qoq`。复合增速需在指标中另写公式及基期。 |
| `scope` | 产品、地区、合并或分部、会计准则和必要的分子分母。相对收益须写清标的与基准共同的起止日、币种及分红处理。 |

**核验频率与考核周期分开。** 全年 ROE 底线只在全年数据披露后评分，季度累计 ROE 可单独登记为观察项。连续两季的条件需分两个 ID 记录，联合结论另行核对。临时更换单位、统计范围或目标会造成事后偏差，需保留旧计划并从下一观察期另建新版。

每项都填 `availability` 和具体的 `evidence`。能找到同口径历史数据和独立复核途径才标 `confirmed`。缺少依据时标 `watch_only`，说明缺口。此类记录只供观察，即使后来补了数值，也不加入该计划的计分分母。

在仓库根目录执行以下命令。先创建本地目录并保存计划。`--check-plan` 列出可计分和仅观察的 ID，只检查登记信息，不会联网验证数据是否可得。`--output` 只新建文件。

```bash
python3 tools/research_review.py --plan local/reviews/demo-plan.json --check-plan
python3 tools/research_review.py --plan local/reviews/demo-plan.json --template --output local/reviews/demo-obs.json
```

保留模板里的 `plan_sha256` 和各项 ID。摘要用于发现计划版本不一致，无法证明实际登记时间。保存带日期的原报告和计划备份。没有当时的记录，就不回填预测。

## 到期复核

按实际披露填写观察模板中的 A1。模板将实际口径留空，以免自动继承预期口径。核对来源后再填写各字段，实际结束日写入 `basis.end`，首次获知结果的日期填在 `observed_on`。每项至少两个独立发布方，原始链接或出处保留在研究记录中。工具无法识别全部转载关系。

```json
{
  "id": "A1", "observed_on": "2025-11-05", "actual": "27",
  "basis": {
    "currency": "CNY", "unit": "%", "period": "quarter", "start": "2025-07-01",
    "end": "2025-09-30", "comparison": "yoy", "scope": "产品甲全球销售额"
  },
  "sources": ["发布方甲", "发布方乙"],
  "requires_revision": true, "revised_on": "2025-11-08"
}
```

```bash
python3 tools/research_review.py --plan local/reviews/demo-plan.json \
  --observations local/reviews/demo-obs.json --as-of 2025-11-30
```

本例只有 A1 可核验。27% 低于 30%，达标率为 0%，有效样本数为 1，观点修正用了 3 天。A2 保持仅观察。若 A1 的现有证据是美元同比 34%，应如实填 `USD`，该项将列为口径不一致，此时达标率为 `null`。

### 如何解读结果

| 状态 | 处理 |
|---|---|
| `pending` / `missing` | 未到期，或已到期但没有截止日前可用的记录。 |
| `watch_only` | 事前已注明无法确认数据可得性，保留原因。 |
| `unavailable` | 事前可核验，但到期后确认不再披露。填确认日期 `observed_on` 和具体的 `unavailable_reason`，`actual` 留空。 |
| `basis_mismatch` | 已填数值，但实际口径缺失或不同。查看 `differences` 的预计值与实际值。所有字段逐字比较，含起止日及统计范围。 |
| `insufficient_sources` | 缺两个可区分的发布方，需补证。 |
| `reviewed` | 进入相应指标统计。是否达到阈值看 `in_range`，不能只看状态。 |

只有 `reviewed` 项参与统计。以 `counts` 查看覆盖情况，各均值同时给出有效分母 `n`，没有样本时为 `null`。退出码 0 仅表示计算完成。没有 `schema` 的旧计划仍能按原规则复算，命令行会提示口径未经校验。不要给旧计划补填结果公布之后才确定的字段。

## 评价指标

| 研究问题 | 录入方法与指标解释 |
|---|---|
| 预测误差多大 | `forecast` 填预测值和实际值。MAPE 为绝对误差除以实际值绝对值的百分比均值。实际为零时只列绝对误差。 |
| 假设是否兑现 | `assumption` 可设单侧或双侧边界，默认含端点。严格大于或小于时分别设置 `low_exclusive: true` 或 `high_exclusive: true`，统计落入范围的比例。 |
| 哪些风险没想到 | `risk` 的 `flagged` 和 `actual` 都用布尔值。预警命中率以已预警项为分母，召回率以实际发生项为分母。事前也登记未预警的候选风险，计划外事件另作定性复盘。 |
| 估值区间是否覆盖 | `valuation` 需上下界。若用期末价格作参照，覆盖率仅衡量与价格的吻合程度，不能证明内在价值正确。 |
| 观点修正是否及时 | 需要修正时填 `requires_revision: true` 和实际修正日 `revised_on`。未完成或截止日后才完成的列在 `awaiting_revision`。 |
| 相对基准表现怎样 | `relative_return` 的 `actual` 和 `benchmark_pct` 填同周期、同币种和同分红口径的百分数，3.1 表示 3.1%。差值单位为百分点，均值为逐项等权，不能当作账户收益。 |

复盘时列出最重要的误判、当时可获得的反证，以及下次准备如何调整研究方法。仅供学习研究。

## 跨公司、跨季度复盘

把要比较的计划和观察文件列入本地清单。工具只读取列出的原始文件，按同一截止日重新计分。不要拼接以前导出的结果，也不要把不同季度的百分比直接取平均。

**事前登记。** 新建计划时，在顶层填写稳定的 `company` 代码、`"mode": "prospective"` 和实际登记日期 `registered_on`。登记日应在 `as_of` 当天或之后，早于最早的 `due`，且不能晚于汇总截止日。用 `--check-plan` 检查，再生成观察模板。计划摘要绑定这些字段，但无法证明登记时间。保留原件及实际登记凭证。

**历史回溯。** 从旧论文转录时，另存计划，写入 `"mode": "retrospective"`、转录日期 `transcribed_on`、原文位置和口径解释。带转录标记的计划不能归入事前组。没有 `mode` 的计划单列为 `unclassified`，不按文件日期推断来源。不要为了分组重写原计划。

以下是 `local/reviews/manifest.json` 的格式示例。路径相对于清单所在目录。每份计划列一次，每条观察的 ID 与计划一致。

```json
[
  {
    "company": "DEMO-A", "series": "product_gross_margin",
    "plan": "a-plan.json", "observations": "a-obs.json"
  },
  {
    "company": "DEMO-B", "series": "product_gross_margin",
    "plan": "b-plan.json", "observations": "b-obs.json",
    "legacy_period": "quarter", "legacy_comparison": "level"
  }
]
```

```bash
python3 tools/research_summary.py --manifest local/reviews/manifest.json \
  --as-of 2025-11-30 --output local/reviews/summary.json
```

- `series` 表示口径可比的一组指标。若一份计划包含多组指标，在每个计划项中填写各自的 `series`，优先于清单。使用者需核对单位、币种、分部范围、观察期限和基准，分开标注不可比项目。
- `panels` 按来源、指标组、期间类型和比较方式分开。单季与累计、同比与环比各自统计。新版从计划读取期间和比较方式。旧版可在清单中人工标注 `legacy_period` 和 `legacy_comparison`，缺省为 `unknown`。各组的 `legacy_items` 提醒有多少项未经过新版口径校验。
- `by_quarter` 按观察期末所在的自然季度分组，和披露日无关。`by_company` 按公司分组。`overall` 逐项等权合并，每个指标有自己的有效分母。例如一季度达标 1/1，二季度达标 1/3，合计 2/4。缺证、未到期和口径冲突仍列入 `counts`。
- `matched` 列出在每个已有可计分结果的季度中都有可计分项的公司，再按季重算。只有一个季度有结果时返回 `null`，没有共同公司时 `companies` 为空。交集可以帮助判断公司构成变化的影响。仍需检查各期的门槛、样本量和缺失情况。
- `items` 保留每条记录的计划摘要、ID、状态和对各指标的贡献。重复计划、同公司同到期日重复 ID、公司代码冲突或观察文件与计划不符都会终止汇总。同一事实使用不同 ID 登记时仍需人工排重。`--output` 只新建文件。

## 查看复盘到期清单

给同一份汇总清单加上 `--agenda`，即可按截止日生成待办。清单中尚未披露的计划应引用由 `--template` 创建的空观察文件。命令只读取本地文件，不会联网确认公告、修改记录或设置定时提醒。

```bash
python3 tools/research_summary.py --manifest local/reviews/manifest.json \
  --as-of 2025-11-30 --agenda
```

按以下顺序处理，每类按到期日从早到晚排列。用 `mode` 区分样本来源，按清单所在目录解析 `plan` 和 `observations` 路径。

| 待办 | 何时出现 | 下一步 |
|---|---|---|
| `revise` | 已核验且明确要求修正，但截止日还没有已完成的修正记录 | 复核原判断，完成后填写实际修正日。仅未达标不会自动要求修正。 |
| `verify` | 来源不足或统计口径不符 | 补充独立发布方，或查看 `differences` 并找回同口径数据。 |
| `collect` | 观察期已结束，截止日尚无完整结果 | 检查是否已披露。观察期末不等于公告日，等待披露不算预测失败。 |
| `wait` | 观察期尚未结束 | 保留原始门槛，等待到期。 |

`days_to_due` 为观察期末减截止日，当天为零，负数表示已经过了期末。完成、仅观察和明确不可得的项目留在普通汇总中。清单只反映所列计划，不会扫描其他公司或自动纳入草稿。可用 `--output` 另存新的日期快照。

## 全量分析生成登记草稿

全量分析的论文末尾使用 [thesis-tracker 的结构化附录](../skills/thesis-tracker.md#全量运行的复盘草稿)。围栏语言为 `research-plan`，内部只含一个带 `items` 数组的 JSON 对象，每项必须有 `series`。公司代码、研究基准日和原文摘要取自本次运行。只收录论文里的未来判断，不能填写结果。

通过准出后，检查 `finalize` 回执中的 `research_draft`。

- `draft` 给出相对运行目录的 `path`、项数和原文摘要。相同论文重复准出只比对已有文件。
- `skipped` 表示没有可提取的正式论文、附录或条目。历史论文不会自动补写。
- `error` 给出草稿校验或写入错误。草稿失败不会撤销已完成的论文评审。先检查原因，保留原件，不要把失败当成登记成功。

草稿使用 `research-draft/v1`，不能直接送入复盘。需要登记时，获得写入授权后另存副本，逐项核对原文、门槛、周期及证据。将副本的 `schema` 改为 `research-plan/v2`，填写 `mode` 和实际登记日，保留来源字段。若已有项目到期，不得将其补登记为事前样本。使用本文开头的 `--check-plan` 和 `--template` 验证新计划、生成空观察文件，再加入清单。

## 研究质量看板与误判归因

从跨期清单直接重算 HTML 看板。首次运行省略 `--findings`，并加 `--json` 导出明细，取得原始计划的 `plan_sha256`、项目 `id` 和完整精度的 `actual`。复核后在独立的本地 JSON 数组中为每个项目保存一条主因记录。不要覆盖原论文或观察证据。

```bash
python3 tools/research_dashboard.py --manifest local/reviews/manifest.json \
  --as-of 2025-11-30 --json --output local/reviews/details.json
python3 tools/research_dashboard.py --manifest local/reviews/manifest.json \
  --as-of 2025-11-30 --findings local/reviews/findings.json \
  --output local/reviews/dashboard.html
```

以下为合成示例。请从明细原样复制摘要和实际值，勿从页面上抄取舍入结果。

```json
[
  {
    "plan_sha256": "替换为计划文件摘要",
    "id": "A1",
    "actual": "27",
    "reviewed_on": "2025-11-08",
    "cause": "assumption",
    "confidence": "中",
    "evidence": "原文只依据上季度促销增长外推。公司季报产品表与独立渠道数据均显示促销结束后增速回落。",
    "action": "下次按上年同季促销天数匹配基期，并登记常态销量。"
  }
]
```

| 主因 | 需要的依据 |
|---|---|
| `data` 数据错误 | 核对原始字段、单位、复权和计算过程，记录更正依据。仅缺第二来源不能认定数据错误。 |
| `assumption` 假设偏差 | 指出原判断忽略的反证、错用的期间或不成立的前提。 |
| `valuation` 估值偏差 | 检验估值方法和输入。价格偏离估值区间本身不能证明模型错误。 |
| `external` 外部环境 | 记录事件、发生日期、传导路径和其他可能解释，避免把同时出现当成因果。 |
| `unknown` 原因待核 | 列明已排除的解释、缺口和下一次取证动作。 |

置信度选低、中、高。归因日期不得早于观察日期，晚于截止日的归因不会展示。工具核对计划版本、条目、实际值并拒绝重复归因。实际值更正后需要重新核验。人工归因不会更改得分，也不会把观点自动标为已修正。

看板可离线打开，按公司、代码或指标查找明细并展开归因。区间外、漏报和误报自动标出，连续预测误差由研究者结合情境判断。筛选只影响明细行。各组按原分母显示误差、达标率、估值覆盖率、风险命中率与召回率、观点修正天数和超额收益，空样本显示横线。不要把不同来源或不同指标组的百分比再平均。看板及明细含研究内容，只留在本地。

## 价格收益复算

research-plan/v2 相对收益观察项的 benchmark 必须与登记代码一致，旧观察若未填代码将列为口径不匹配，核对后按版本录入。basis 的 unit 用 %、comparison 用 level，scope 明示两端未复权收盘、不含分红和费用。

在观察项内附 price_quotes 对象，键与 sources 的渠道名逐一相同。每个渠道给出四条形如 `{"code":"EX","day":"2026-05-06","close":"10.00"}` 的记录，覆盖 company 和 benchmark 在 start 和 due 两个交易日的价格。跨渠道收盘价允许绝对差 0.005，逐渠道复算 actual 和 benchmark_pct 的容差分别为 0.005 个百分点。手工录入或全收益口径不附此对象，须另存核验底稿。多个报价渠道可能依赖同一交易所，复算只验证算术与一致性。

自定义运行目录可用 `python3 scripts/review.py --local LOCAL track --company CODE --run-root RUN_ROOT` 核对已交付基线。使用位于 LOCAL 内的真实路径。自定义目录位于常规 Company 层级之外时，增量页写入 `LOCAL/reports/changes/`。

验收本轮真实总结时，在独立检出目录执行 `BERKSHIRE_SMOKE_RUN="/本次运行的绝对目录" bash scripts/check.sh`。测试将校验登记摘要、单元数量、公司信息和 HTML 结构。指定目录缺少已登记总结时测试失败。
