# 研究复盘

用原始预测和后来披露的事实检验研究判断。只在本地操作，工具不会联网、发布报告或改写论文。独立使用时文件保存在 Git 忽略的 `local/reviews/`。全量运行只使用本次授权的运行目录。不要把仓位、账户、股数或交易金额放进公共仓库。

## 首次登记

在研究结论确定时保存计划，例如 `local/reviews/demo-plan.json`。以下为合成数据。每个 ID 在本计划内唯一。用 `metric` 标明标的、期间、单位、币种、财务口径及验证方法。`due` 是观察期末，必须晚于 `as_of`。预测改变时保留旧计划，另建新版。

```json
{
  "as_of": "2025-01-01",
  "items": [
    {"id":"F1","kind":"forecast","due":"2025-12-31","metric":"示例公司全年归母利润（亿元）","expected":"110"},
    {"id":"A1","kind":"assumption","due":"2025-12-31","metric":"全年营收同比（%）","low":"15"},
    {"id":"R1","kind":"risk","due":"2025-12-31","metric":"年内是否失去第一大客户","flagged":true},
    {"id":"V1","kind":"valuation","due":"2025-12-31","metric":"期末收盘价（元）","low":"80","high":"100"},
    {"id":"B1","kind":"relative_return","due":"2025-12-31","metric":"同期含息回报（人民币，%）","benchmark":"事先选定的全收益指数"}
  ]
}
```

在仓库根目录执行以下命令。先创建本地目录并保存计划。`--output` 只新建文件，重复执行时保留已有记录。

```bash
python3 tools/research_review.py --plan local/reviews/demo-plan.json --template --output local/reviews/demo-obs.json
```

保留模板里的 `plan_sha256` 和各项 ID。摘要用于发现计划版本不一致，无法证明实际登记时间。请保留带日期的原报告和计划备份。没有当时的记录，就不回填预测。

## 到期复核

按下列示例填写模板中的一项。用 `observed_on` 记录期末结果首次可获知的日期，可能晚于期末。每项至少两个独立发布方，原始链接或出处保留在研究记录中。工具只能识别部分同源情况，仍需核查转载关系、币种和周期。未核实项目留空。

```json
{"id":"F1","observed_on":"2026-03-20","actual":"100","sources":["发布方甲","发布方乙"],"requires_revision":true,"revised_on":"2026-03-23"}
```

```bash
python3 tools/research_review.py --plan local/reviews/demo-plan.json \
  --observations local/reviews/demo-obs.json --as-of 2026-03-31
```

示例中，利润绝对误差为 10 亿元，绝对百分比误差为 10%，观点修正用了 3 天。其余四项留空时均计入 `missing`。以 `counts` 查看覆盖情况，各均值同时给出有效分母 `n`。没有样本时均值为 `null`。已到期但证据晚于截止日的项目记为缺失。退出码 0 仅表示计算完成。

| 研究问题 | 录入方法与指标解释 |
|---|---|
| 预测误差多大 | `forecast` 填预测值和实际值。MAPE 为绝对误差除以实际值绝对值的百分比均值。实际为零时只列绝对误差。 |
| 假设是否兑现 | `assumption` 可设单侧或双侧边界，含端点，统计落入范围的比例。 |
| 哪些风险没想到 | `risk` 的 `flagged` 和 `actual` 都用布尔值。预警命中率以已预警项为分母，召回率以实际发生项为分母。事前也登记未预警的候选风险，计划外事件另作定性复盘。 |
| 估值区间是否覆盖 | `valuation` 需上下界。若用期末价格作参照，覆盖率仅衡量与价格的吻合程度，不能证明内在价值正确。 |
| 观点修正是否及时 | 需要修正时填 `requires_revision: true` 和实际修正日 `revised_on`。未完成或截止日后才完成的列在 `awaiting_revision`。 |
| 相对基准表现怎样 | `relative_return` 的 `actual` 和 `benchmark_pct` 填同周期、同币种和同分红口径的百分数，3.1 表示 3.1%。差值单位为百分点，均值为逐项等权，不能当作账户收益。 |

复盘时列出最重要的误判、当时可获得的反证，以及下次准备如何调整研究方法。仅供学习研究。
