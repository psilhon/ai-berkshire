#!/usr/bin/env python3
"""从本机正式研究、独立报告和复盘清单生成 local/index.html。"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))
import build_company_index as company
import research_dashboard as dashboard
import research_summary
from build_report_index import _LOCAL_ONLY_NAMES
from full_analysis_status import progress, progress_label
from run_layout import MANIFEST_REL

# 阅读顺序独立于研究派发顺序。每份正式文件只出现一次。
READING = {
    "ashare-data": "关键经营指标", "financial-data": "财务数据核验",
    "quality-screen": "企业质量", "investment-research": "商业模式与竞争优势",
    "industry-research": "行业全景", "industry-funnel": "行业精选",
    "bottleneck-hunter": "产业瓶颈", "management-deep-dive": "管理层",
    "earnings-review": "财报与盈利质量", "investment-team": "估值、情景与分歧",
    "investment-checklist": "主要风险与反证", "news-pulse": "事件与变化",
    "thesis-tracker": "投资论文与验证日期",
}
ACTIONS = {"revise": "待修正", "verify": "待核证", "collect": "到期未录", "wait": "未到期"}
MARKER = "<!-- AI Berkshire local research home -->"


def inside(base, path):
    return path.is_file() and path.resolve() == Path(os.path.abspath(path)) and path.resolve().is_relative_to(base.resolve())


def link(base, path, label):
    if not inside(base, path):
        return ""
    href = quote(path.resolve().relative_to(base.resolve()).as_posix())
    return f'<a href="{href}">{escape(label)}</a>'


def item(title, kind, day, status, body, links="", key="", more=""):
    return dict(title=title, kind=kind, day=day, status=status, body=body,
                links=links, key=key, more=more)


def run_cards(base, warnings):
    folder = base / "Company"
    for run in sorted(folder.glob("*/*"), reverse=True):
        if not run.is_dir() or run.resolve() != run.absolute():
            continue
        mf = run / MANIFEST_REL
        manifest = {}
        if inside(run, mf):
            try:
                manifest = json.loads(mf.read_text(encoding="utf-8"))
                if not isinstance(manifest, dict):
                    raise ValueError()
            except ValueError:
                manifest = {}
                warnings.append(f"清单损坏 {run.relative_to(base)}")
        summaries = sorted(p for p in run.glob("*总结报告.md") if inside(run, p))
        if not summaries and not manifest:
            continue
        code, _, name = run.parent.name.partition("-")
        info = manifest.get("company") or {}
        code, name = info.get("code") or code, info.get("name") or name
        day = (manifest.get("run") or {}).get("as_of", "")
        md = summaries[-1] if summaries else None
        status = progress(run, manifest, displayed_summary=md.name if md else None)
        text, links = "", ""
        if md:
            text = md.read_text(encoding="utf-8", errors="replace")
            day = day or company.extract_asof(text)
            links = link(base, md.with_suffix(".html"), "阅读总结") + link(base, md, "Markdown")
        links += link(base, mf, "运行记录")
        units = {u["skill_id"]: u for u in manifest.get("skills", []) if isinstance(u, dict) and "skill_id" in u}
        details = []
        for sid in dict.fromkeys([*READING, *units]):
            for record in units.get(sid, {}).get("artifact_records", []):
                path = run / record.get("path", "")
                if record.get("formal") and record.get("accepted") and inside(run, path):
                    details.append(link(base, path, READING.get(sid, sid)))
        yield item(f"{name} {code}".strip(), "公司", day, progress_label(status),
                   company.extract_one(text)[:180], links, code, "".join(details))


def independent(base):
    for directory in ("reports", "IPO", "reviews"):
        root = base / directory
        for path in sorted(root.rglob("*"), reverse=True):
            if path.suffix.lower() not in (".md", ".html") or not inside(root, path):
                continue
            if not inside(base, path) or path.name in {"INDEX.md", "index.html", *_LOCAL_ONLY_NAMES}:
                continue
            if path.suffix == ".html" and inside(root, path.with_suffix(".md")):
                continue
            text = path.read_text(encoding="utf-8", errors="replace") if path.suffix == ".md" else ""
            match = re.search(r"(20\d{2})-?(\d{2})-?(\d{2})", path.stem)
            when = company.extract_asof(text) or ("-".join(match.groups()) if match else "")
            if not when:
                when = datetime.fromtimestamp(path.stat().st_mtime).date().isoformat()
            kind = {"IPO": "IPO", "reviews": "复盘"}.get(directory, "行业与专题" if
                    path.parent == root or "industry" in path.stem or "bottleneck" in str(path) else "公司")
            links = link(base, path.with_suffix(".html"), "打开页面") + link(base, path.with_suffix(".md"), "Markdown")
            title = path.stem if path.parent == root else f"{path.parent.name} · {path.stem}"
            yield item(title, kind, when, "独立报告", company.extract_one(text)[:180], links)


def reviews(base, cutoff, warnings):
    folder = base / "reviews"
    for path in sorted(folder.rglob("manifest.json")):
        if not inside(base, path):
            continue
        batch = str(path.parent.relative_to(folder)) if path.parent != folder else "主清单"
        try:
            entries = json.loads(path.read_bytes())
            for row in entries:
                for key in ("plan", "observations"):
                    if not inside(folder, path.parent / row[key]):
                        raise ValueError("引用缺失或超出复盘目录")
            data = research_summary.summarize(path, cutoff)
            agenda = research_summary.summarize(path, cutoff, agenda=True)
        except (ValueError, OSError, KeyError, TypeError, ArithmeticError, AttributeError) as exc:
            warnings.append(f"复盘批次 {batch} 待核验 · {type(exc).__name__}")
            continue
        for panel in data["panels"]:
            stats = panel["overall"]
            lines = [f'{stats["companies"]} 家公司 · {stats["items"]} 项']
            for key in ("assumption_hit_pct", "risk_recall_pct"):
                metric = stats["metrics"][key]
                if metric["n"]:
                    lines.append(f'{dashboard.METRICS[key][0]} {float(metric["mean"]):.1f}% (n={metric["n"]})')
            scope = " · ".join([batch, panel["series"], panel["period"], panel["comparison"]])
            companies = " ".join(panel["by_company"])
            yield item(scope, "复盘", data["as_of"], dashboard.MODES[panel["mode"]],
                       "　".join(lines), link(base, path, "清单"), companies)
        for task in agenda["tasks"]:
            yield item(f'{task["company"]} · {task["id"]}', "待办", task["due"], ACTIONS[task["action"]],
                       f'{batch} · {task["series"]} · {dashboard.MODES[task["mode"]]}',
                       link(base, path.parent / task["plan"], "原计划") +
                       link(base, path.parent / task["observations"], "观察记录"), task["company"])


def render(base: Path, cutoff: date):
    base = base.resolve()
    warnings = []
    rows = [*run_cards(base, warnings), *independent(base), *reviews(base, cutoff, warnings)]
    rows.sort(key=lambda r: r["day"], reverse=True)
    by_code = defaultdict(list)
    for i, row in enumerate(rows):
        if row["kind"] == "公司" and row["key"]:
            by_code[row["key"]].append(i)
    cards = []
    for i, row in enumerate(rows):
        title, kind, day, status, body, key = (escape(row[k]) for k in ("title", "kind", "day", "status", "body", "key"))
        more = row["more"]
        if row["kind"] == "公司" and row["key"]:
            versions = by_code[row["key"]]
            pos = versions.index(i)
            title += " · 最新" if pos == 0 else " · 历史"
            if pos + 1 < len(versions):
                previous = rows[versions[pos + 1]]
                more += '<p>上次结论 · ' + escape(previous["day"] + " " + (previous["body"] or "见原文")) + "</p>"
            more += f'<button data-company="{key}">查看该公司历史与复盘</button>'
        details = f'<details><summary>专项报告与历史</summary>{more}</details>' if more else ""
        cards.append(f'<article data-kind="{kind}" data-date="{day}" data-status="{status}" data-key="{key}">'
                     f'<div class="line"><span>{kind}</span><time>{day or "日期待核"}</time><b>{status}</b></div>'
                     f'<h3>{title}</h3><p>{body}</p><div class="links">{row["links"]}</div>{details}</article>')
    page = (ROOT / "tools/research_home.html").read_text(encoding="utf-8")
    stats = [("全部", len(rows))] + [(k, sum(r["kind"] == k for r in rows))
                                    for k in ("公司", "行业与专题", "IPO", "待办", "复盘")]
    counts = "".join(f'<button data-tab="{k}">{k} <b>{n}</b></button>' for k, n in stats)
    due = sum(r["kind"] == "待办" and r["status"] != ACTIONS["wait"] for r in rows)
    alerts = "".join(f"<p>{escape(s)}</p>" for s in warnings)
    page = page.replace("{{date}}", cutoff.isoformat()).replace("{{counts}}", counts).replace("{{due}}", str(due))
    links = link(base, base/"Company/index.html", "公司索引") + link(base, base/"reports/INDEX.md", "报告目录")
    return page.replace("{{links}}", links).replace("{{warnings}}", alerts).replace("{{rows}}", "\n".join(cards)), warnings


def rebuild(base, cutoff=None, *, check=False):
    base = Path(base)
    output = base / "index.html"
    page, warnings = render(base, cutoff or date.today())
    current = output.read_text(encoding="utf-8") if output.is_file() else ""
    if not check and current != page:
        if output.is_symlink() or (output.exists() and MARKER not in current[:180]):
            raise ValueError("首页已存在且不属于生成器，已保留原文件")
        company.atomic_write_text(output, page)
    return {"current": page == current if check else True, "warnings": warnings}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--as-of", type=date.fromisoformat)
    args = parser.parse_args()
    result = rebuild(ROOT / "local", args.as_of, check=args.check)
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result["current"] else 1)
