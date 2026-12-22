# AI Berkshire Agent Guide

This repository contains investment research workflows, reports, and shared
validation tools. The Python core runs locally. WorkBuddy is an optional
integration (see `docs/adr/0005-local-core.md`).

## Project Layout

- `skills/*.md`: canonical workflow source files (16 business skills, 5 user entries,
  1 common workflow, 1 optional adapter source, 1 routing reference).
- `workbuddy-skills/`: WorkBuddy production adapter. It is a byte-for-byte
  copy of `skills/full-company-analysis-workbuddy.md`; never edit it by hand.
- `tools/*.py`: shared financial validation and data tools.
- `local/reports/`: research outputs. Do not rewrite unrelated reports while changing
  tooling or skills.
- `scripts/sync-workbuddy-skills.py`: regenerates the WorkBuddy adapter from
  `skills/full-company-analysis-workbuddy.md`.
- `docs/`: design notes and decision records.
  - `docs/adr/`: architecture decision records (read before re-proposing a refactor).
  - `docs/archive/`: superseded plans and the pre-v3.10 changelog (not part of any
    current workflow).

## Source-of-truth Rules

- Treat `skills/*.md` as the canonical workflow source.
- After changing `skills/full-company-analysis-workbuddy.md`, run:
  `python3 scripts/sync-workbuddy-skills.py`
- Do not manually edit `workbuddy-skills/.../SKILL.md`; change the source and
  regenerate.
- Maintain common orchestration in `skills/company-analysis.md`. Keep platform
  instructions in the adapter. Never sync user installations as part of
  development or checks. Only deploy on explicit request.
- Tool paths in skill docs reference the documented checkout path
  `~/ai-berkshire/tools/...`. When your checkout lives elsewhere (e.g.
  `~/WorkSpace/stock/berkshire`), resolve tools against the actual
  repository root instead of the literal path.
- Shared project conventions (report naming, research quality, privacy
  boundaries) live in `SKILLS-GUIDE.md`.

## Research Quality Rules

- Before starting any research, run the `date` command to confirm today's
  date. Treat that date as the baseline for "latest" data (prices, market cap,
  most recent filings), and state the data cutoff date in the report header.
  Never assume the current date from training data.
- Financial data must come from at least two independent sources when the skill
  requires verification.
- Use exact arithmetic tools for market cap, valuation, cross-source checks, and
  scenario analysis:
  `python3 tools/financial_rigor.py ...`
- Use report audit tooling before treating generated research as publishable:
  `python3 tools/report_audit.py ...`
- Clearly label low-confidence conclusions, incomplete data, and source gaps.
- This project is for learning and research, not investment advice.

## Privacy Boundary (public repo)

This repository is public. The following stay local-only and must never be
moved into tracked paths (already excluded via .gitignore):

- `local/` — anything not meant to be public（含 local/reports/ local/实盘记录/ 等）.
- `local/实盘记录/` contains the public weight-based view; the raw ledger
  (share counts / amounts) lives in `local/实盘记录-原始/`.

## Editing Rules

- Preserve existing report files unless the task specifically asks to change
  them.
- Keep changes scoped to the requested skill, tool, script, or documentation.
- Before finishing a skill/tool change, run the unified local check
  (unit tests + generated-artifact sync checks):
  `bash scripts/check.sh`
- To verify the generated WorkBuddy adapter is current without rewriting files, run:
  `python3 scripts/sync-workbuddy-skills.py --check`
