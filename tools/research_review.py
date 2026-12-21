#!/usr/bin/env python3
"""按截止日复盘事前计划与事后证据。只读本地数据，详见 docs/research-review.md。"""
import argparse
import hashlib
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal, DecimalException
from pathlib import Path

if __package__:
    from .source_identity import source_identity
else:
    from source_identity import source_identity


def number(value):
    if isinstance(value, bool):
        raise ValueError("布尔值不能作为金额或比例")
    n = Decimal(str(value))
    if not n.is_finite() or abs(n.adjusted()) > 100:
        raise ValueError("数值非有限或超出范围")
    return n


def day(value):
    return date.fromisoformat(str(value))


def index(data):
    rows = data.get("items") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ValueError("需要 items 数组")
    by_id = {}
    for row in rows:
        key = row.get("id") if isinstance(row, dict) else None
        if not isinstance(key, str) or not key.strip() or key in by_id:
            raise ValueError(f"无效或重复的 id：{key}")
        by_id[key] = row
    return by_id


def plan_template(raw):
    plan = json.loads(raw, parse_float=Decimal)
    items = index(plan)
    if not items:
        raise ValueError("计划为空")
    start = day(plan["as_of"])
    blanks = []
    for key, row in items.items():
        if day(row["due"]) <= start or not str(row.get("metric") or "").strip():
            raise ValueError(f"{key} 需要指标名称和晚于计划日的到期日")
        kind = row["kind"]
        blank = dict(id=key, observed_on=None, actual=None, sources=[])
        if kind == "forecast":
            number(row["expected"])
        elif kind in ("assumption", "valuation"):
            low, high = row.get("low"), row.get("high")
            if (low is None and high is None) or (kind == "valuation" and None in (low, high)):
                raise ValueError(f"{key} 缺少区间边界")
            if (number(low) if low is not None else Decimal("-Infinity")) > (
                    number(high) if high is not None else Decimal("Infinity")):
                raise ValueError(f"{key} 下限大于上限")
        elif kind == "risk":
            if type(row["flagged"]) is not bool:
                raise ValueError("风险预警 flagged 须为布尔值")
        elif kind == "relative_return":
            if not str(row.get("benchmark") or "").strip():
                raise ValueError("须事先指定基准")
            blank["benchmark_pct"] = None
        else:
            raise ValueError(f"未知复盘类型：{kind}")
        blanks.append(blank)
    return plan, {"plan_sha256": hashlib.sha256(raw).hexdigest(), "items": blanks}


def _score(row, obs, metrics):
    kind, actual = row["kind"], obs["actual"]
    if kind == "risk":
        if type(actual) is not bool:
            raise ValueError("风险事件 actual 须为布尔值")
        if row["flagged"]:
            metrics["risk_precision_pct"].append(100 * actual)
        if actual:
            metrics["risk_recall_pct"].append(100 * row["flagged"])
        return {"flagged": row["flagged"], "occurred": actual}
    actual = number(actual)
    if kind == "forecast":
        error = abs(actual - number(row["expected"]))
        pct = error * 100 / abs(actual) if actual else None
        if pct is not None:
            metrics["forecast_mape_pct"].append(pct)
        return {"absolute_error": error, "absolute_error_pct": pct}
    if kind == "relative_return":
        excess = actual - number(obs["benchmark_pct"])
        metrics["excess_pp"].append(excess)
        return {"excess_pp": excess}
    hit = ((row.get("low") is None or number(row["low"]) <= actual)
           and (row.get("high") is None or actual <= number(row["high"])))
    metrics["assumption_hit_pct" if kind == "assumption" else "valuation_coverage_pct"].append(100 * hit)
    return {"in_range": hit}


def review(raw, observations, cutoff):
    plan, template = plan_template(raw)
    observed = index(observations)
    if observations.get("plan_sha256") != template["plan_sha256"]:
        raise ValueError("计划版本不匹配，请使用当时的原始计划")
    if day(plan["as_of"]) > cutoff or observed.keys() - index(plan).keys():
        raise ValueError("计划晚于截止日或存在未登记的观察项")
    metrics = defaultdict(list)
    details = []
    awaiting_revision = []
    for row in plan["items"]:
        key, due = row["id"], day(row["due"])
        obs = observed.get(key, {})
        detail = {"id": key, "metric": row["metric"], "status": "pending"}
        details.append(detail)
        if due > cutoff:
            continue
        detail["status"] = "missing"
        if obs.get("actual") is None or not obs.get("observed_on"):
            continue
        if row["kind"] == "relative_return" and obs.get("benchmark_pct") is None:
            continue
        when = day(obs["observed_on"])
        if when > cutoff:
            continue
        if when < due:
            raise ValueError(f"{key} 观察日早于到期日")
        sources = obs.get("sources")
        if not isinstance(sources, list) or len({source_identity(s) for s in sources} - {None}) < 2:
            detail["status"] = "insufficient_sources"
            continue
        detail.update(status="reviewed", **_score(row, obs, metrics))
        if type(obs.get("requires_revision", False)) is not bool:
            raise ValueError(f"{key} requires_revision 须为布尔值")
        if obs.get("requires_revision") is True:
            revised = day(obs["revised_on"]) if obs.get("revised_on") else None
            if revised and revised < when:
                raise ValueError(f"{key} 修正日早于新证据")
            if not revised or revised > cutoff:
                awaiting_revision.append(key)
            else:
                metrics["revision_days"].append((revised - when).days)

    summary = {}
    for name in ("forecast_mape_pct", "assumption_hit_pct", "risk_precision_pct",
                 "risk_recall_pct", "valuation_coverage_pct", "revision_days", "excess_pp"):
        values = metrics[name]
        summary[name] = {"n": len(values), "mean": str(sum(values, Decimal(0)) / len(values))
                         if values else None}
    counts = {status: sum(d["status"] == status for d in details)
              for status in ("pending", "missing", "insufficient_sources", "reviewed")}
    return {"as_of": cutoff.isoformat(), "plan_sha256": template["plan_sha256"],
            "counts": counts, "metrics": summary, "awaiting_revision": awaiting_revision,
            "items": details}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--template", action="store_true", help="展示待填观察清单")
    mode.add_argument("--observations", type=Path)
    parser.add_argument("--as-of", type=day, help="复盘截止日 YYYY-MM-DD")
    parser.add_argument("--output", type=Path, help="新建 JSON 文件，默认输出到终端")
    args = parser.parse_args()
    try:
        raw = args.plan.read_bytes()
        if args.template:
            _, result = plan_template(raw)
        else:
            if not args.as_of:
                parser.error("复盘需要 --as-of")
            data = json.loads(args.observations.read_bytes(), parse_float=Decimal)
            result = review(raw, data, args.as_of)
        text = json.dumps(result, ensure_ascii=False, indent=2, default=str)
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(text + "\n")
        else:
            print(text)
    except FileExistsError:
        parser.error(f"拒绝覆盖已有文件：{args.output}")
    except (OSError, KeyError, ValueError, DecimalException) as exc:
        parser.error(f"数据无效或字段缺失：{exc}")


if __name__ == "__main__":
    main()
