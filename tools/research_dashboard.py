#!/usr/bin/env python3
"""按截止日重算复盘，关联人工误判归因并生成离线看板。"""
import argparse
import json
from collections import Counter
from decimal import Decimal, DecimalException
from html import escape
from pathlib import Path

if __package__:
    from . import research_review as rr, research_summary as summary
else:
    import research_review as rr
    import research_summary as summary


CAUSES = {"data": "数据错误", "assumption": "假设偏差", "valuation": "估值偏差",
          "external": "外部环境", "unknown": "原因待核"}
MODES = {"prospective": "事前登记", "retrospective": "历史回溯", "unclassified": "来源未标注"}
METRICS = {
    "assumption_hit_pct": ("假设达标率", "%"), "forecast_mape_pct": ("预测误差 MAPE", "%"),
    "valuation_coverage_pct": ("估值覆盖率", "%"), "risk_precision_pct": ("风险预警命中率", "%"),
    "risk_recall_pct": ("风险召回率", "%"), "revision_days": ("观点修正用时", " 天"),
    "excess_pp": ("相对基准", " 个百分点"),
}
STATUS = {"pending": "未到期", "missing": "到期未录", "watch_only": "仅观察",
          "unavailable": "不可得", "basis_mismatch": "口径不符",
          "insufficient_sources": "缺证", "reviewed": "已核验"}
PERIOD = {"quarter": "单季", "ytd": "年内累计", "annual": "全年", "point": "时点",
          "ttm": "滚动十二个月", "interval": "区间", "unknown": "期间未知"}
SERIES = {"gross_margin": "毛利率", "net_margin": "销售净利率",
          "attributable_net_margin": "归母净利率", "weighted_roe": "加权平均 ROE"}


def assess(row):
    """只标出可直接判定的偏差，不对连续误差设置事后阈值。"""
    if row["status"] != "reviewed":
        return STATUS[row["status"]], False
    target, actual = row["target"], row["actual"]
    if row["kind"] in ("assumption", "valuation"):
        position = rr.range_position(target, rr.number(actual))
        if position < 0:
            return ("未过下限" if target.get("low_exclusive") else "低于下限"), True
        if position > 0:
            return ("超出上界" if target.get("high_exclusive") else "高于上限"), True
        return "达标", False
    if row["kind"] == "risk" and actual != target["flagged"]:
        return ("漏报" if actual else "误报"), True
    return "已核验", False


def build(manifest, cutoff, findings=()):
    data = summary.summarize(manifest, cutoff, include_values=True)
    index = {}
    for panel in data["panels"]:
        for row in panel["items"]:
            row["verdict"], row["miss"] = assess(row)
            index[row["plan_sha256"], row["id"]] = row
    if not isinstance(findings, (list, tuple)):
        raise ValueError("归因文件应为数组")
    for note in findings:
        if not isinstance(note, dict):
            raise ValueError("归因记录须为对象")
        when = rr.day(note["reviewed_on"])
        if when > cutoff:
            continue
        key = (note["plan_sha256"], note["id"])
        row = index.get(key)
        if not row or row["status"] != "reviewed" or when < rr.day(row["observed_on"]):
            raise ValueError(f"归因未关联当时已核验的记录 {key}")
        if "finding" in row:
            raise ValueError(f"重复归因 {key}")
        if row["kind"] == "risk":
            same = note["actual"] is row["actual"]
        else:
            same = rr.number(note["actual"]) == rr.number(row["actual"])
        if not same:
            raise ValueError(f"观察值已改变，需重新归因 {key}")
        if note["cause"] not in CAUSES or note["confidence"] not in ("低", "中", "高"):
            raise ValueError(f"归因类别或置信度无效 {key}")
        for field in ("evidence", "action"):
            if not isinstance(note.get(field), str) or not note[field].strip():
                raise ValueError(f"缺少归因依据或改进措施 {key}")
        row["finding"] = note
    return data


def h(value):
    return escape(str(value))


def number(value):
    if isinstance(value, bool):
        return "是" if value else "否"
    value = rr.number(value)
    digits = max(2, min(6, -value.as_tuple().exponent))
    return f"{value:.{digits}f}"


def observation(row):
    target = row["target"]
    unit = h(row["unit"])
    labels = {"low": "&gt; " if target.get("low_exclusive") else "≥ ",
              "high": "&lt; " if target.get("high_exclusive") else "≤ ",
              "expected": "预计 ", "flagged": "预警 "}
    goal = " / ".join(labels[k] + number(target[k]) + unit for k in labels if k in target)
    if "benchmark" in target:
        goal = h(target["benchmark"])
    actual = number(row["actual"]) + unit if "actual" in row else "—"
    note = row.get("finding")
    if note:
        detail = (f'<details><summary>{CAUSES[note["cause"]]} · {note["confidence"]}置信</summary>'
                  f'<p>{h(note["evidence"])}</p><b>下次检查</b> {h(note["action"])}</details>')
    else:
        detail = "待归因" if row["miss"] else "—"
    verdict = row["verdict"] + (" · 待修正" if row["awaiting_revision"] else "")
    style = "miss" if row["miss"] else ""
    return (f'<tr class="{style}"><td>{h(row["metric"])}<small>{h(row["company"])} · {h(row["due"])}</small></td>'
            f'<td>{goal}</td><td>{actual}</td><td>{verdict}</td><td>{detail}</td></tr>')


def cards(stats):
    parts = []
    for key, (label, unit) in METRICS.items():
        metric = stats["metrics"][key]
        value = f'{Decimal(metric["mean"]):.2f}{unit}' if metric["n"] else "—"
        parts.append(f'<div>{label}<strong>{value}</strong><small>n = {metric["n"]}</small></div>')
    return '<div class="cards">' + "".join(parts) + '</div>'


def render_panel(panel):
    stats = panel["overall"]
    series = panel["series"]
    title = h(SERIES.get(series, series))
    basis = {"level": "水平值", "yoy": "同比", "qoq": "环比", "unknown": "基期未知"}
    rows = panel["items"]
    lines = [f'<article><h3>{title} · {PERIOD[panel["period"]]} · {basis[panel["comparison"]]}</h3>',
             f'<p>{stats["companies"]} 家公司　{stats["items"]} 项　旧口径 {stats["legacy_items"]} 项　'
             f'待修正 {stats["awaiting_revision"]} 项</p>', cards(stats)]
    if len(panel["by_quarter"]) > 1:
        for q, group in panel["by_quarter"].items():
            rate = group["metrics"]["assumption_hit_pct"]
            label = f'达标率 {Decimal(rate["mean"]):.2f}% · n = {rate["n"]}' if rate["n"] else ""
            lines.append(f'<p>{h(q)}　{group["companies"]} 家公司　{label}</p>')
        common = panel["matched"]
        if common:
            lines.append(f'<p>各有效季度共同公司 {len(common["companies"])} 家。样本构成变化可能影响比较。</p>')
    lines.append('<div class="scroll"><table><thead><tr><th>观察项</th><th>目标</th><th>实际</th>'
                 '<th>结果</th><th>归因与改进</th></tr></thead><tbody>')
    lines.extend(observation(r) for r in sorted(rows, key=lambda r: (not r["miss"], r["due"], r["company"])))
    return "".join(lines) + '</tbody></table></div></article>'


def _panels(data):
    parts = []
    for mode in ("retrospective", "prospective", "unclassified"):
        panels = [p for p in data["panels"] if p["mode"] == mode]
        if not panels:
            continue
        rows = [r for p in panels for r in p["items"]]
        counts = Counter(r["finding"]["cause"] for r in rows if "finding" in r)
        reviewed = sum(r["status"] == "reviewed" for r in rows)
        companies = len({r["company"] for r in rows})
        parts.append(f'<section><h2>{MODES[mode]} <span>{companies} 家 · 已核验 {reviewed}/{len(rows)} 项</span></h2>')
        if mode == "retrospective":
            parts.append('<p>事后选择的样本只能描述历史表现，不能估计事前预测能力。</p>')
        if counts:
            badges = "".join(f'<span>{label} {counts[k]}</span>' for k, label in CAUSES.items())
            parts.append(f'<p>人工归因　{badges}</p>')
        parts.extend(render_panel(p) for p in sorted(panels, key=lambda p: -len(p["items"])))
        parts.append('</section>')
    return "".join(parts)


def render_batches(batches, cutoff):
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    parts = []
    for name, data in batches:
        if name:
            parts.append(f'<h2>批次 · {h(name)}</h2>')
        parts.append(_panels(data))
    return template.replace("{{date}}", h(cutoff)).replace("{{panels}}", "".join(parts))


def render(data):
    return render_batches([("", data)], data["as_of"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--as-of", required=True, type=rr.day)
    parser.add_argument("--findings", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--json", action="store_true", help="改为导出含逐项归因的 JSON")
    args = parser.parse_args()
    try:
        notes = json.loads(args.findings.read_bytes(), parse_float=Decimal) if args.findings else []
        data = build(args.manifest, args.as_of, notes)
        content = json.dumps(data, ensure_ascii=False, indent=2, default=str) if args.json else render(data)
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(content + "\n")
    except (OSError, ValueError, KeyError, TypeError, DecimalException) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
