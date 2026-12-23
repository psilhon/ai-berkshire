---
name: full-company-analysis-workbuddy
description: WorkBuddy 单公司全量分析编排器。按 13 个工作单元研究公司、财报和行业，生成总结与 HTML，按需评估。触发词：全量分析 <公司名>、/full-company-analysis-workbuddy <公司名>、全量跑 <公司名>。
platform: workbuddy
registry-schema: full-analysis-contract/lean-v1
result-schema: result-schema/v1
owner: psilhon
category: 编排层
maturity: beta
review-cadence: per-release
---

# WorkBuddy 全量分析适配器

从当前检出目录读取并完整执行 `skills/company-analysis.md`。如果无法读取，停止并说明缺少的文件。使用相同的 `tools/full_analysis_contract.json`、启动确认和收口确认。

- 执行公共流程的 `start` 时追加 `--platform workbuddy`，后续使用返回的运行目录。
- 将 `next-work` 任务交给 WorkBuddy 原生 Agent。保留角色独立性，按公共流程执行 `submit-result` 或声明失败。禁止用脚本代派。

**实证检查**　用户要求独立新跑时，向各任务传入同一新建的证据目录与截止日，逐项核查本轮产物。适配器同步校验仅证明文件一致，平台任务完成状态须另验。

**核验步骤**　先确认当前检出路径、单独的运行目录和 platform。公告只使用 HTTPS。平台返回任务已开始、已完成时，仍需核对同一 run_id 的派发记录、正式文件、独立角色稿及 Gate 状态。没有原生执行记录时不得以本地模拟代替。等待权限时列出具体来源，保留默认权限。

需整轮验收时，原生任务按公共流程启用 `--for-audit`，把本单元事实、出处和可重放计算随结果提交。首项完成即核对归属。平台时间和费用只采用实际回执，报告中的预计结束时间不能用作运行记录。
