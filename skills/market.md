---
name: market
description: 市场分析。分析当前市场环境、A股情绪、流动性和风险信号。输入市场或日期，返回环境摘要与证据。
owner: psilhon
category: 编排层
maturity: beta
review-cadence: per-release
---

按 `SKILLS-GUIDE.md` 的入口规则处理 $ARGUMENTS。

判断范围。A 股情绪读 `skills/a-share-market-sentiment.md`，美元或 A 股资金环境读 `skills/macro-liquidity.md`。综合环境合并两项，分别说明观察日、方向、分歧和数据缺口。单家公司异动转 `skills/track.md`。
