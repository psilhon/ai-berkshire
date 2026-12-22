---
name: company-analysis
description: 单公司全量分析编排器。按 13 个工作单元研究公司、财报和行业，生成总结与 HTML，按需评估。触发词：全量分析 <公司名>、/company-analysis <公司名>、全量跑 <公司名>。
registry-schema: full-analysis-contract/lean-v1
result-schema: result-schema/v1
owner: psilhon
category: 编排层
maturity: beta
review-cadence: per-release
---

# 单公司全量分析

两条底线是内容真实、失败显式声明。报告是唯一交付物，HTML 用于展示，执行记录用于核验。主上下文负责调度、验收和向用户说明结果，研究正文由独立研究者或具备相应能力的 Agent 完成。

## 启动

本地 CLI 管理状态、派发材料和验收，研究者或外部执行端负责取数和撰写。没有独立执行者时如实报告缺口，不模拟角色。

在仓库根目录执行 `date`，核对公司、市场和数据截止日。以下命令中大写变量代表本次运行的实际值。

```bash
python3 scripts/full_analysis.py start --company "$COMPANY" --code "$CODE" --as-of "$AS_OF"
```

从回执取得 `RUN_ROOT`，后续使用其绝对路径。启动时核对 Git 发版标签。版本落后或无法判断时，先检查检出版本和标签，禁止自动跳过检查。

🔴 **STOP · 启动确认门（用户）**：首次派发前必须先向用户确认公司、代码和截止日，给出明确选项「确认启动全量研究」「修改参数后重启」「取消」。获得明确同意后再继续，未经确认不得派发。

授权仅覆盖只读研究、本次运行目录内的写入和研究结论。各单元无需重复确认这些动作。不得读取敏感信息，外部写入和发布须另获授权。

## 派发与提交

`tools/full_analysis_contract.json` 定义工作单元、依赖、角色、报告范围与正式路径。循环执行以下命令。

```bash
python3 scripts/full_analysis.py next-work --run-root "$RUN_ROOT" --methodology-mode ref
```

- 先看 `shared` 中的事实数及已完成报告索引，按 `SKILLS-GUIDE.md` 的共享研究规则查询同口径数据。独立角色先形成初判，再与已有判断比较。
- 收到 `LEASED`，把本次标识、授权、范围和方法引用交给独立 Agent。Agent 从仓库根目录读取 `methodology_ref`，核对文件 SHA-256 与 `methodology_sha256` 后执行完整方法。仅按行业路由加载所需附录。相同摘要的正文可在同一上下文复用。若 Agent 不能读仓库，派发前改用 `--methodology-mode full` 直接传完整 `methodology_text`。禁止为切换模式重复领取在途任务。行业全景与精选共用方法，按本次指引分别执行。
- `fanout_required=true` 对应 `roles.mode=independent_then_integrator`。按 `required_roles` 派出独立角色，分别写 `role-<角色>.md`。最后由整合 Agent 读取全部备忘录，保留分歧和判断依据。禁止脚本代派或一人代写多份。
- 收到 `NO_WORK` 时，只有 `ready_for_summary=true` 才能进入收口。否则查看 `reason` 与 `status`。有执行中的任务就等待结果，有失败或阻塞就报告原因。禁止把暂时无任务当作全部完成。

单元只写 `$RUN_ROOT/evidence/attempts/$SKILL_ID/$ATTEMPT_ID/`，以下记作 `$ATTEMPT_DIR`。报告标明数据截止日、直接来源和仅供学习研究，按 `SKILLS-GUIDE.md` 核验关键数据。依据本单元的报告指引组织章节，实质性检查由 `tools/substance.py` 统一执行。

```bash
python3 scripts/full_analysis.py self-check --run-root "$RUN_ROOT" \
  --skill-id "$SKILL_ID" --report "$ATTEMPT_DIR/report.md"
python3 scripts/mk_result_bundle.py --run-root "$RUN_ROOT" --skill-id "$SKILL_ID" \
  --work-unit-id "$WORK_UNIT_ID" --attempt-id "$ATTEMPT_ID" \
  --report "$ATTEMPT_DIR/report.md" --status "$RESULT_STATUS"
python3 scripts/full_analysis.py submit-result --run-root "$RUN_ROOT" --result "$ATTEMPT_DIR/result.json"
```

每一步成功后再执行下一步。按真实情况选状态，限制和不适用须按生成器要求提交依据。`result.json` 必须由生成器产生。lean 模式空账本合法，禁止编造证据。由 Gate 验收并写入正式目录。平台有真实用量回执时按 `SKILLS-GUIDE.md` 登记，缺失值不估填。

## 失败处理

🛑 **STOP · 失败显式声明点**：不静默跳过。检查失败时先修正并重验。无法继续时记录具体原因，向用户报告失败单元、受阻任务及可读的已有报告。

```bash
python3 scripts/full_analysis.py mark-failed --run-root "$RUN_ROOT" --skill-id "$SKILL_ID" --reason "$REASON"
```

确定补做时给上述命令追加 `--retry`，重新排队后再派发。只在实际派发时计次。仍有未完成或失败项时保留部分结果，不能登记正式总结。

## 收口与交付

🔴 **STOP · 收口确认门（用户）**：所有单元通过或核实不适用后，必须先向用户确认收口，给出明确选项「生成总结与 HTML」「先审阅分项报告」「暂停」。获得明确同意后再继续，未经确认不得生成或冻结总结。

派独立总结 Agent 按 `docs/delivery-summary-quality-standard.md` 提炼正式报告，保留来源、分歧与限制，禁止新增取数和推理。将总结写入 `evidence/attempts/summary/summary.md`。登记成功后执行确定性渲染并按标准检查页面。

```bash
python3 scripts/full_analysis.py register-summary --run-root "$RUN_ROOT" --summary evidence/attempts/summary/summary.md
python3 scripts/full_analysis.py render-html --run-root "$RUN_ROOT"
```

向用户提供实际存在的报告路径，分别报告交付与评估状态。渲染失败须说明，保留已登记的 Markdown。

## 按需评估

1. 执行 `audit` 检查正式产物和已登记证据。失败时处理原始问题。
2. 执行 `review prepare`，派独立评审 Agent 按材料逐项核验，经 `review ingest` 登记后使用 `review summarize` 汇总。
3. 执行 `finalize` 核对启动契约摘要、正式文件、审计快照与评审结果。仅 `APPROVED` 表示准出。报告回执中的 `doctor` 告警与 `research_draft` 状态。草稿须另行登记才进入复盘。

所有产出仅供学习研究，不构成投资建议。

**实证检查**　单独新跑时建立空的本轮证据目录，记录查询参数、可得日和原始文件校验值。分别验收取数、分析、审计和交付；组件试跑不能生成整轮通过记录。
