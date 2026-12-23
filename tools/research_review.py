#!/usr/bin/env python3
"""按截止日复盘事前计划与事后证据。只读本地数据，详见 docs/research-review.md。"""
import argparse
import hashlib
import json
import re
import sys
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


SCHEMA = "research-plan/v2"
BASIS = ("unit", "currency", "period", "start", "comparison", "scope")


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _validate_basis(row):
    key = row["id"]
    if row.get("availability") not in ("confirmed", "watch_only") or not _text(row.get("evidence")):
        raise ValueError(f"{key} 需标明 availability 和数据可得性依据 evidence")
    basis = row.get("basis")
    if not isinstance(basis, dict) or set(basis) != set(BASIS):
        raise ValueError(f"{key} 的 basis 需且仅需以下字段：{', '.join(BASIS)}")
    for field in BASIS:
        if not _text(basis[field]):
            raise ValueError(f"{key} 的 basis.{field} 不能为空")
    if not re.fullmatch(r"[A-Z]{3}|N/A", basis["currency"]):
        raise ValueError(f"{key} currency 请用三位大写币种代码或 N/A")
    period = basis["period"]
    comparison = basis["comparison"]
    if comparison not in ("level", "yoy", "qoq") or (comparison == "qoq" and period != "quarter"):
        raise ValueError(f"{key} comparison 需为 level、yoy 或单季 qoq")
    # 以含首尾的自然日数核对常见财期。非标准财期可明确指定 interval。
    days = (day(row["due"]) - day(basis["start"])).days + 1
    spans = {"point": (1, 1), "quarter": (90, 92), "ytd": (1, 366),
             "annual": (365, 366), "ttm": (365, 366), "interval": (1, None)}
    if period not in spans:
        raise ValueError(f"{key} 无效 period：{period}")
    low, high = spans[period]
    if days < low or (high is not None and days > high):
        raise ValueError(f"{key} 期间长度 {days} 天与 {period} 不符")


def _differences(row, obs):
    expected = dict(row["basis"], end=row["due"])
    actual = obs.get("basis")
    if not isinstance(actual, dict):
        actual = {}
    return {key: {"expected": expected.get(key), "observed": actual.get(key)}
            for key in sorted(expected.keys() | actual.keys())
            if key not in expected or actual.get(key) != expected[key]}


def plan_template(raw):
    plan = json.loads(raw, parse_float=Decimal)
    items = index(plan)
    registered = plan.get("schema") == SCHEMA
    if not registered and ("schema" in plan or any(
            {"basis", "availability", "evidence"} & row.keys() for row in items.values())):
        raise ValueError(f"请指定受支持的 schema：{SCHEMA}")
    if not items:
        raise ValueError("计划为空")
    start = day(plan["as_of"])
    blanks = []
    for key, row in items.items():
        if day(row["due"]) <= start or not str(row.get("metric") or "").strip():
            raise ValueError(f"{key} 需要指标名称和晚于计划日的到期日")
        kind = row["kind"]
        blank = dict(id=key, observed_on=None, actual=None, sources=[])
        if registered:
            _validate_basis(row)
            blank["basis"] = dict.fromkeys((*BASIS, "end"))
            blank["unavailable_reason"] = None
        if kind == "forecast":
            number(row["expected"])
        elif kind in ("assumption", "valuation"):
            low, high = row.get("low"), row.get("high")
            if (low is None and high is None) or (kind == "valuation" and None in (low, high)):
                raise ValueError(f"{key} 缺少区间边界")
            for bound in ("low", "high"):
                flag = row.get(bound + "_exclusive", False)
                if type(flag) is not bool or (flag and row.get(bound) is None):
                    raise ValueError(f"{key} {bound}_exclusive 需为布尔值且排除端点时必须有对应边界")
            left = number(low) if low is not None else Decimal("-Infinity")
            right = number(high) if high is not None else Decimal("Infinity")
            if left > right:
                raise ValueError(f"{key} 下限大于上限")
            if left == right and (row.get("low_exclusive") or row.get("high_exclusive")):
                raise ValueError(f"{key} 区间为空")
        elif kind == "risk":
            if type(row["flagged"]) is not bool:
                raise ValueError("风险预警 flagged 须为布尔值")
        elif kind == "relative_return":
            if not str(row.get("benchmark") or "").strip():
                raise ValueError("须事先指定基准")
            blank["benchmark_pct"] = None
            if registered:
                blank["benchmark"] = row["benchmark"]
        else:
            raise ValueError(f"未知复盘类型：{kind}")
        blanks.append(blank)
    return plan, {"plan_sha256": hashlib.sha256(raw).hexdigest(), "items": blanks}


def plan_mode(plan):
    mode = plan.get("mode", "unclassified")
    if mode == "prospective":
        if plan.get("schema") != SCHEMA or "transcribed_on" in plan:
            raise ValueError("事前登记须使用新版计划，且不得有事后转录标记")
        if not plan.get("registered_on"):
            raise ValueError("事前登记缺少 registered_on")
        registered = day(plan["registered_on"])
        if not day(plan["as_of"]) <= registered < min(day(r["due"]) for r in plan["items"]):
            raise ValueError("登记日期须在计划日及之后，且早于首个到期日")
    elif mode not in ("retrospective", "unclassified"):
        raise ValueError(f"无法识别样本来源 {mode}")
    return mode


def range_position(row, actual):
    """返回 -1、0、1，分别表示未过下界、在区间内、越过上界。"""
    if row.get("low") is not None:
        low = number(row["low"])
        if actual < low or (actual == low and row.get("low_exclusive")):
            return -1
    if row.get("high") is not None:
        high = number(row["high"])
        if actual > high or (actual == high and row.get("high_exclusive")):
            return 1
    return 0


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
    hit = range_position(row, actual) == 0
    metrics["assumption_hit_pct" if kind == "assumption" else "valuation_coverage_pct"].append(100 * hit)
    return {"in_range": hit}


def review(raw, observations, cutoff):
    return _review(*plan_template(raw), observations, cutoff)


def _check_price_returns(company, row, obs):
    """核对未复权价格收益。每一渠道须同时覆盖标的、基准及两端收盘。"""
    key = row["id"]
    basis = row["basis"]
    quotes = obs["price_quotes"]
    if (basis["unit"] != "%" or basis["comparison"] != "level"
            or not company or company == row["benchmark"] or basis["start"] >= row["due"]):
        raise ValueError(f"{key} 价格收益要求不同标的、递增日期和百分数水平值")
    if not isinstance(quotes, dict) or set(quotes) != set(obs["sources"]):
        raise ValueError(f"{key} 价格渠道与来源列表不匹配")
    expected = {(code, d) for code in (company, row["benchmark"])
                for d in (basis["start"], row["due"])}
    reference = {}
    # 指数渠道的展示精度可不同，收盘与收益都要对齐，不能只核对相对差。
    for source, rows in quotes.items():
        if not isinstance(rows, list) or len(rows) != 4:
            raise ValueError(f"{key} {source} 须有四条收盘价")
        values = {}
        for item in rows:
            pair = item["code"], item["day"]
            price = number(item["close"])
            if pair not in expected or pair in values or price <= 0:
                raise ValueError(f"{key} 收盘价代码、日期或数值不合规")
            values[pair] = price
            reference.setdefault(pair, []).append(price)
        for code, field in ((company, "actual"), (row["benchmark"], "benchmark_pct")):
            pct = (values[code, row["due"]] / values[code, basis["start"]] - 1) * 100
            if abs(pct - number(obs[field])) > Decimal("0.005"):
                raise ValueError(f"{key} {source} 的 {field} 与收盘价复算不符")
    if any(max(v) - min(v) > Decimal("0.005") for v in reference.values()):
        raise ValueError(f"{key} 同一收盘价跨渠道差异超出展示精度")


def review_items(plan, template, observations, cutoff):
    registered = plan.get("schema") == SCHEMA
    if plan_mode(plan) == "prospective" and day(plan["registered_on"]) > cutoff:
        raise ValueError("登记日晚于复盘截止日")
    observed = index(observations)
    if observations.get("plan_sha256") != template["plan_sha256"]:
        raise ValueError("计划版本不匹配，请使用当时的原始计划")
    if day(plan["as_of"]) > cutoff or observed.keys() - index(plan).keys():
        raise ValueError("计划晚于截止日或存在未登记的观察项")
    contributions = {}
    details = []
    awaiting_revision = []
    for row in plan["items"]:
        key, due = row["id"], day(row["due"])
        obs = observed.get(key, {})
        detail = {"id": key, "metric": row["metric"], "status": "pending"}
        details.append(detail)
        if registered and row["availability"] == "watch_only":
            detail.update(status="watch_only", reason=row["evidence"])
            continue
        if due > cutoff:
            continue
        detail["status"] = "missing"
        if not obs.get("observed_on"):
            if registered and obs.get("unavailable_reason") is not None:
                raise ValueError(f"{key} 需填写确认不可得的日期 observed_on")
            continue
        when = day(obs["observed_on"])
        if when > cutoff:
            continue
        # 提前披露的中期数据不能用于全年目标，也不能中断其他条目的复盘。
        if registered and obs.get("actual") is not None:
            differences = _differences(row, obs)
            if differences:
                detail.update(status="basis_mismatch", differences=differences)
                continue
        if when < due:
            raise ValueError(f"{key} 观察日早于到期日")
        if registered and obs.get("unavailable_reason") is not None:
            if not _text(obs["unavailable_reason"]) or obs.get("actual") is not None:
                raise ValueError(f"{key} 数据不可得时需填写具体原因并将 actual 留空")
            detail.update(status="unavailable", reason=obs["unavailable_reason"])
            continue
        if obs.get("actual") is None:
            continue
        if row["kind"] == "relative_return" and obs.get("benchmark_pct") is None:
            continue
        sources = obs.get("sources")
        if not isinstance(sources, list) or len({source_identity(s) for s in sources} - {None}) < 2:
            detail["status"] = "insufficient_sources"
            continue
        if registered and row["kind"] == "relative_return":
            if obs.get("benchmark") != row["benchmark"]:
                detail.update(status="basis_mismatch", differences={
                    "benchmark": {"expected": row["benchmark"], "observed": obs.get("benchmark")}})
                continue
            if "price_quotes" in obs:
                _check_price_returns(plan["company"], row, obs)
        metrics = contributions[key] = defaultdict(list)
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

    return details, contributions, awaiting_revision


def summarize_metrics(contributions):
    """按样本合并每个指标自己的分母，避免平均各组的均值。"""
    metrics = defaultdict(list)
    for sample in contributions:
        for name, values in sample.items():
            metrics[name].extend(values)
    summary = {}
    for name in ("forecast_mape_pct", "assumption_hit_pct", "risk_precision_pct",
                 "risk_recall_pct", "valuation_coverage_pct", "revision_days", "excess_pp"):
        values = metrics[name]
        summary[name] = {"n": len(values), "mean": str(sum(values, Decimal(0)) / len(values))
                         if values else None}
    return summary


def _review(plan, template, observations, cutoff):
    details, contributions, awaiting_revision = review_items(plan, template, observations, cutoff)
    summary = summarize_metrics(contributions.values())
    registered = plan.get("schema") == SCHEMA
    statuses = ("pending", "missing", "insufficient_sources", "reviewed")
    if registered:
        statuses += ("watch_only", "unavailable", "basis_mismatch")
    counts = {status: sum(d["status"] == status for d in details) for status in statuses}
    result = {"as_of": cutoff.isoformat(), "plan_sha256": template["plan_sha256"],
              "counts": counts, "metrics": summary, "awaiting_revision": awaiting_revision,
              "items": details}
    if registered:
        result["plan_schema"] = SCHEMA
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-plan", action="store_true", help="检查新版计划的口径与数据可得性声明")
    mode.add_argument("--template", action="store_true", help="展示待填观察清单")
    mode.add_argument("--observations", type=Path)
    parser.add_argument("--as-of", type=day, help="复盘截止日 YYYY-MM-DD")
    parser.add_argument("--output", type=Path, help="新建 JSON 文件，默认输出到终端")
    args = parser.parse_args()
    try:
        plan, template = plan_template(args.plan.read_bytes())
        if args.check_plan:
            if plan.get("schema") != SCHEMA:
                parser.error(f"新计划登记需要 schema={SCHEMA}，旧计划仍可原样复盘")
            result = {"schema": SCHEMA, "plan_sha256": template["plan_sha256"]}
            if "mode" in plan:
                result["mode"] = plan_mode(plan)
            for status in ("confirmed", "watch_only"):
                result[status] = [r["id"] for r in plan["items"] if r["availability"] == status]
        elif args.template:
            result = template
        else:
            if not args.as_of:
                parser.error("复盘需要 --as-of")
            data = json.loads(args.observations.read_bytes(), parse_float=Decimal)
            result = _review(plan, template, data, args.as_of)
        if "schema" not in plan:
            print("旧计划仅按原规则复算，未核对币种、期间、统计范围及数据可得性。", file=sys.stderr)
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
