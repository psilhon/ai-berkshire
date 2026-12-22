#!/usr/bin/env python3
"""按样本来源、指标系列、期间口径分别复盘。只读取清单明确列出的计划与观察文件。"""
import argparse
import json
from collections import Counter, defaultdict
from decimal import Decimal, DecimalException
from pathlib import Path

if __package__:
    from . import research_review as rr
else:
    import research_review as rr


def _label(row, key):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"清单缺少 {key}")
    return value.strip()


def _stats(rows):
    return {
        "items": len(rows),
        "legacy_items": sum(r["schema"] == "legacy" for r in rows),
        "companies": len({r["company"] for r in rows}),
        "counts": dict(Counter(r["status"] for r in rows)),
        "awaiting_revision": sum(r["awaiting_revision"] for r in rows),
        "metrics": rr.summarize_metrics(r["scores"] for r in rows),
    }


def _groups(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[row[key]].append(row)
    return {name: _stats(group) for name, group in sorted(groups.items())}


def _matched(rows):
    """只比较至少两个已有结果的季度，未披露的未来季度不影响交集。"""
    companies = defaultdict(set)
    for row in rows:
        if row["status"] == "reviewed":
            companies[row["quarter"]].add(row["company"])
    if len(companies) < 2:
        return None
    common = set.intersection(*companies.values())
    matched = [row for row in rows if row["company"] in common and row["quarter"] in companies]
    return {"companies": sorted(common), "quarters": sorted(companies),
            "by_quarter": _groups(matched, "quarter")}


def _read_plans(manifest, entries, cutoff):
    """读取每对计划与观察，核对批次、公司、版本和登记日。"""
    seen_plans = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("清单每项须为对象")
        company = _label(entry, "company").upper()
        raw = (manifest.parent / _label(entry, "plan")).read_bytes()
        plan, template = rr.plan_template(raw)
        if "company" in plan and _label(plan, "company").upper() != company:
            raise ValueError(f"{company} 与计划中的公司不符")
        digest = template["plan_sha256"]
        if digest in seen_plans:
            raise ValueError(f"{company} 重复计划")
        seen_plans.add(digest)
        mode = rr.plan_mode(plan)
        if mode == "prospective" and rr.day(plan["registered_on"]) > cutoff:
            raise ValueError("登记日晚于统计截止日")
        data = json.loads((manifest.parent / _label(entry, "observations")).read_bytes(),
                          parse_float=Decimal)
        yield entry, company, plan, template, mode, data


def _next_action(detail, awaiting):
    if detail["id"] in awaiting:
        return "revise"
    return {"missing": "collect", "insufficient_sources": "verify",
            "basis_mismatch": "verify", "pending": "wait"}.get(detail["status"])


def _agenda(tasks, cutoff, plans):
    order = ("revise", "verify", "collect", "wait")
    tasks.sort(key=lambda t: (order.index(t["action"]), t["due"], t["company"], t["id"]))
    counts = Counter(t["action"] for t in tasks)
    return {"as_of": cutoff.isoformat(), "plans": plans,
            "counts": {k: counts[k] for k in order}, "tasks": tasks}


def summarize(manifest, cutoff, *, agenda=False, include_values=False, include_agenda=False):
    manifest = Path(manifest)
    entries = json.loads(manifest.read_bytes())
    if not isinstance(entries, list) or not entries:
        raise ValueError("清单必须是非空数组")
    panels = defaultdict(list)
    tasks = []
    seen_items = set()
    for entry, company, plan, template, mode, data in _read_plans(manifest, entries, cutoff):
        digest = template["plan_sha256"]
        details, scores, awaiting = rr.review_items(plan, template, data, cutoff)
        observed = rr.index(data) if include_values else {}
        awaiting = set(awaiting)
        for item, detail in zip(plan["items"], details):
            due = rr.day(item["due"])
            key = (company, due, item["id"].strip())
            if key in seen_items:
                raise ValueError(f"同一公司、到期日及 ID 重复：{key}")
            seen_items.add(key)
            series = _label(item if "series" in item else entry, "series")
            if plan.get("schema") == rr.SCHEMA:
                period = item["basis"]["period"]
                comparison = item["basis"]["comparison"]
            else:
                period = entry.get("legacy_period", "unknown")
                if period not in ("point", "quarter", "ytd", "annual", "ttm", "interval", "unknown"):
                    raise ValueError("旧计划的 legacy_period 无效")
                comparison = entry.get("legacy_comparison", "unknown")
                if comparison not in ("unknown", "level", "yoy", "qoq"):
                    raise ValueError("旧计划的 legacy_comparison 无效")
            quarter = f"{due.year}Q{(due.month - 1) // 3 + 1}"
            if agenda or include_agenda:
                action = _next_action(detail, awaiting)
                if action:
                    tasks.append(dict(detail, action=action, company=company, mode=mode,
                                      series=series, due=due.isoformat(), days_to_due=(due - cutoff).days,
                                      plan=entry["plan"], observations=entry["observations"],
                                      plan_sha256=digest))
            if agenda:
                continue
            panels[mode, series, period, comparison].append({
                "company": company, "quarter": quarter, "due": due.isoformat(),
                "id": item["id"], "metric": item["metric"], "kind": item["kind"],
                "plan_sha256": digest, "schema": plan.get("schema", "legacy"),
                "status": detail["status"], "scores": scores.get(item["id"], {}),
                "awaiting_revision": item["id"] in awaiting,
            })
            if include_values:
                row = panels[mode, series, period, comparison][-1]
                row["target"] = {k: item[k] for k in ("low", "high", "expected", "flagged", "benchmark",
                                                        "low_exclusive", "high_exclusive")
                                 if k in item and item[k] is not None}
                row["unit"] = item.get("basis", {}).get("unit", "")
                if detail["status"] == "reviewed":
                    row["actual"] = observed[item["id"]]["actual"]
                    row["observed_on"] = observed[item["id"]]["observed_on"]
    if agenda:
        return _agenda(tasks, cutoff, len(entries))
    result = []
    for (mode, series, period, comparison), rows in sorted(panels.items()):
        result.append({"mode": mode, "series": series, "period": period,
                       "comparison": comparison, "matched": _matched(rows),
                       "overall": _stats(rows), "by_quarter": _groups(rows, "quarter"),
                       "by_company": _groups(rows, "company"), "items": rows})
    report = {"as_of": cutoff.isoformat(), "plans": len(entries), "panels": result}
    if include_agenda:
        report["agenda"] = _agenda(tasks, cutoff, len(entries))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--as-of", type=rr.day, required=True)
    parser.add_argument("--output", type=Path, help="只新建结果文件")
    parser.add_argument("--agenda", action="store_true", help="只列待修正、待核证、到期未录和未到期项目")
    args = parser.parse_args()
    try:
        result = summarize(args.manifest, args.as_of, agenda=args.agenda)
        text = json.dumps(result, ensure_ascii=False, indent=2, default=str)
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(text + "\n")
        else:
            print(text)
    except FileExistsError:
        parser.error(f"拒绝覆盖已有文件：{args.output}")
    except (OSError, ValueError, KeyError, DecimalException) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
