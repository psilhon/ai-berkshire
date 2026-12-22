---
name: research
description: 公司研究。快速分析腾讯、研究腾讯、深度研究腾讯或对比腾讯和阿里巴巴。输入公司或代码，返回三档研究之一或同口径比较。
owner: psilhon
category: 编排层
maturity: beta
review-cadence: per-release
---

按 `SKILLS-GUIDE.md` 的入口规则处理 $ARGUMENTS。

明确指定专项时仅执行相应方法。招股书用 `skills/a-share-prospectus-analysis.md`，财报用 `skills/earnings-review.md`，管理层用 `skills/management-deep-dive.md`。A 股原始数据用 `skills/ashare-data.md`。常规研究按下列范围执行。

- **快速**。使用 `skills/financial-data.md` 和 `skills/quality-screen.md`，简述商业模式、财务质量、基础估值、核心风险与缺失数据。默认直接答复，按需生成 HTML。
- **标准（默认）**。按 `skills/investment-research.md` 完成数据核验、企业质量、商业模式、财务、估值与反证。按 `skills/thesis-tracker.md` 提炼可检验假设与日期，先给草稿。需要行业或独立视角时分别调用 `skills/industry-analysis.md` 或 `skills/investment-team.md`。按需评审。
- **深度**。只交给 `skills/company-analysis.md`，沿用启动和收口确认，要求完整行业、治理、四视角、多情景估值、论文、HTML 和全部评估步骤。检查实际评估结果后反馈。
- **多公司对比**。默认按标准口径分别核验，统一期间和货币单位，输出一张差异表、分歧和缺证项。未明确请求时不批量启动深度研究。

标准档在授权的本地报告目录内保存带标题的 Markdown，执行 `python3 tools/full_analysis_html.py --report "$REPORT" --company "$COMPANY" --code "$CODE" --as-of "$AS_OF"` 生成同名 HTML，返回实际路径。若用户选择只预览，保留对话内结果。

**实证检查**　独立新跑先列待验证问题、必要字段和截止日，从原始来源重新取数。缺公司基线时允许单项事实核查，不声明已完成全量研究或增量比较。
