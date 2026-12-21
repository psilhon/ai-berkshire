# 研究复盘

用原始预测和后来披露的事实检验研究判断。只在本地操作，工具不会联网、发布报告或改写论文。独立使用时文件保存在 Git 忽略的 `local/reviews/`。全量运行只使用本次授权的运行目录。不要把仓位、账户、股数或交易金额放进公共仓库。

## 登记事前计划

新计划使用 `research-plan/v2`。先确认历史披露中有同口径字段，再固定目标。以下是合成示例，可保存为 `local/reviews/demo-plan.json`。示例中的发布方名称只用于演示，真实研究应记录具体发布方和可追溯出处。

```json
{
  "schema": "research-plan/v2",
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
| 假设是否兑现 | `assumption` 可设单侧或双侧边界，含端点，统计落入范围的比例。 |
| 哪些风险没想到 | `risk` 的 `flagged` 和 `actual` 都用布尔值。预警命中率以已预警项为分母，召回率以实际发生项为分母。事前也登记未预警的候选风险，计划外事件另作定性复盘。 |
| 估值区间是否覆盖 | `valuation` 需上下界。若用期末价格作参照，覆盖率仅衡量与价格的吻合程度，不能证明内在价值正确。 |
| 观点修正是否及时 | 需要修正时填 `requires_revision: true` 和实际修正日 `revised_on`。未完成或截止日后才完成的列在 `awaiting_revision`。 |
| 相对基准表现怎样 | `relative_return` 的 `actual` 和 `benchmark_pct` 填同周期、同币种和同分红口径的百分数，3.1 表示 3.1%。差值单位为百分点，均值为逐项等权，不能当作账户收益。 |

复盘时列出最重要的误判、当时可获得的反证，以及下次准备如何调整研究方法。仅供学习研究。
