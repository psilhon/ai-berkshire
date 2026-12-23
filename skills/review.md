---
name: review
description: 研究复盘。查看本季度研究表现、到期假设、待修正判断、登记已确认计划和生成质量看板。刷新研究首页。输入期间或公司，返回待办、有效样本和证据缺口。
owner: psilhon
category: 编排层
maturity: beta
review-cadence: per-release
---

按 `SKILLS-GUIDE.md` 的入口规则处理 $ARGUMENTS。

在项目根目录运行 `python3 scripts/review.py` 对应子命令。概况用 `status`，全部待办用 `due`，生成看板用 `dashboard`。查历史批次时传 `--batch`，指定复盘截止日用 `--as-of`。刷新研究首页用 `python3 scripts/build_home.py`。

登记用 `register --draft` 或 `register --plan`，回溯加 `--retrospective`。录入实际观察用 `observe --file`，先从模板创建单独的更新文件。先预览并向用户说明版本、假设、来源和口径，获得明确确认后对同一份输入追加 `--confirm`。保留原件，禁止用事后结果重写计划。

按 `docs/research-review.md` 核对计划和证据。查待办按截止日列出待修正、待核证、到期未录。查表现分别列出事前、回溯及未标注样本和有效分母。看板返回本地路径。无计划时可按 `skills/thesis-tracker.md` 起草，等待人工确认后才能登记。禁止自动确认误判归因或把回溯材料改写为事前判断。

**实证检查**　事前样本须满足计划日 ≤ 登记日 ≤ 复盘截止日且登记日早于首次到期日。事后录入单列，未到期保持 pending，禁止计入命中率。

**核验步骤**　新版相对收益观察须回填原 benchmark，错配或缺失计 basis_mismatch。价格收益按 docs/research-review.md 提供 price_quotes 复算；不提供四个端点时只属人工录值，不能声称复算通过。
