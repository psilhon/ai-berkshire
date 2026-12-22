# 筛选证据覆盖检查

运行 `python3 tools/screen_evidence.py input.json`。保存输入与输出到本地本轮目录，另留来源、查询参数、版本、可得日和单位。输出检查计算条件，不能自动批准投资动作或替代原始披露核验。

以下为刻意缺期的格式例子。只有利息覆盖可算，五项精选待补证，财报风险只有一个已判定项。

```json
{
  "as_of": "2026-06-30",
  "end_year": 2025,
  "companies": [{
    "code": "EX", "type": "operating",
    "years": [{"year": 2025, "available": "2026-04-01", "interest": "3.5"}],
    "funnel": ["UNKNOWN", "PASS", "PASS", "FAIL", "UNKNOWN"],
    "earnings": {"0.1": "PASS"}
  }]
}
```

- 同一截止日、同一完整会计年度为终点。每年仅一条合并记录，available 取所用字段实际公开日的最晚值。缺失留空或 null，禁补零。使用统一币种和单位，百分数用百分点数值。股本统一用股。
- roe、net_margin 取连续十年均值，gross 取五年均值，interest 为最近年 EBIT/利息支出（分母非正留空）。cfo 减正数口径的 capex 后累计五年，cfo/profit 逐年算再平均五年，任一年净利润非正则待核查。shares 比较终点及五年前两个年末，另查并购及拆股。bank、broker、insurance 仅计 ROE、净利率、稀释，其他指标按快筛规则另列。
- funnel 仅用于一般企业，按行业分析第 4.1 节顺序输入五项。只有明确临界值才能填 NEAR。未知项可能改变结果时先补证。不得把筛选结果当作护城河评级。
- earnings 按财报核查 A.1 的规则编号逐项填 PASS、WARN、FAIL、SKIP，保留证据和跳过理由。缺项按 SKIP。硬门槛优先，分数含组合加分。下界为已判定项贡献，缺证时禁止按低风险展示。输入的判断仍须人工查证。
- 同一份公告的多个镜像只计一个上游。用于发布的报告另跑 report_audit，按报告抽取样本并回填可追溯来源。
