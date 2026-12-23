---
name: track
description: 持续跟踪。更新腾讯最新研究、检查新财报和公告、解释个股异动。输入已有标的，输出发生变化的事实、估值和假设。
owner: psilhon
category: 编排层
maturity: beta
review-cadence: per-release
---

按 `SKILLS-GUIDE.md` 的入口规则处理 $ARGUMENTS。

先运行 `python3 scripts/review.py track --company "$CODE"` 读取最近已交付总结、论文和共享事实。对照 `python3 scripts/review.py due` 核查原计划，用户要求更新时按需取数，先复用同口径的有效证据。

按 `skills/news-pulse.md` 查此后公告与事件，按需用 `skills/earnings-review.md` 核实新财报。按 `skills/thesis-tracker.md` 对照原假设，重算受影响的估值。逐项写明原值、新值、来源、判断变化和下一验证日，另存新版本。无历史记录时说明缺口，可转 `skills/research.md` 建立基线。重大变化时建议深度重研，获得启动确认再运行。

按 `docs/usage.md` 的增量格式生成变化清单，在原命令上加 `--changes` 写入版本化变化报告。数字需独立核验，按原模型用 `tools/financial_rigor.py` 重算受影响的估值，列明假设和计算依据。未确认的观察只写变化报告，确认后再按 `skills/review.md` 录入。没有实质变化时如实报告，不重复生成全量报告。

**实证检查**　变化清单每项只引用 fact_id 或 excerpt 之一，附 published_on（ISO 日期），不得晚于清单截止日。同一事实同一期间合并多源后再提交。缺基线时只交付当期事实。

**核验步骤**　使用自定义运行目录时在 track 后追加 --run-root 指向 --local 内已交付的具体目录。数值事实使用有限数，同期更正需明示口径或来源差异。无新证据时仅核实基线，不制造变更。
