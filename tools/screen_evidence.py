"""快筛、精选与财报风险的可判定范围。只评估证据覆盖，不代替投资判断。"""
import argparse
import json
from datetime import date
from pathlib import Path

from financial_rigor import exact

QUALITY = ("roe", "fcf", "interest", "gross", "cash_conversion", "net_margin", "dilution")
WINDOWS = dict(zip(QUALITY, (10, 5, 1, 5, 5, 10, 6)))
FINANCIAL = {"bank", "broker", "insurance"}
RISK = {f"{layer}.{i}": layer for layer, count in enumerate((2, 6, 3, 5, 5, 9, 2))
        for i in range(1, count + 1)}
WEIGHTS = ((0, 0), (2, 5), (3, 6), (2, 5), (3, 7), (1, 3), (1, 3))


def quality(company_type, years, end):
    if company_type not in FINANCIAL | {"operating"}:
        raise ValueError("必须明确行业口径")
    by_year = {r["year"]: r for r in years}
    if len(by_year) != len(years) or any(type(y) is not int or y > end for y in by_year):
        raise ValueError("年报重复或超出截止年度")

    def series(key, n, positive=False):
        values = []
        for year in range(end-n+1, end+1):
            v = by_year.get(year, {}).get(key)
            if v is None:
                return None
            value = exact(v)
            if not value.is_finite() or (positive and value <= 0):
                return None
            values.append(value)
        return values

    result = {}
    for key, n in WINDOWS.items():
        if company_type in FINANCIAL and key not in ("roe", "net_margin", "dilution"):
            continue
        value = None
        if key == "dilution":
            base, latest = by_year.get(end-5, {}).get("shares"), by_year.get(end, {}).get("shares")
            if all(v is not None and exact(v).is_finite() and exact(v) > 0 for v in (base, latest)):
                value = (exact(latest)/exact(base)-1)*100
        elif key in ("fcf", "cash_conversion"):
            cf = series("cfo", n)
            other = series("capex" if key == "fcf" else "profit", n, positive=key == "cash_conversion")
            if cf and other:
                if key == "cash_conversion":
                    value = sum(a/b for a, b in zip(cf, other))/n
                elif min(other) >= 0:
                    value = sum(cf)-sum(other)
        else:
            values = series(key, n)
            if values:
                value = sum(values)/n
        result[key] = value
    missing = [key for key, value in result.items() if value is None]
    return dict(values=result, missing=missing, coverage=f"{len(result)-len(missing)}/{len(result)}",
                status="待补证" if missing else "待核验来源与豁免")


def funnel(checks):
    """未知不充作不及格；合格四项且一项明确失败须单列复核。"""
    if len(checks) != 5 or not set(checks) <= {"PASS", "NEAR", "FAIL", "UNKNOWN"}:
        raise ValueError("精选需要五项状态")
    passed = checks.count("PASS")
    possible = passed + checks.count("UNKNOWN")
    if possible < 4:
        return "不足四项"
    if "UNKNOWN" in checks:
        return "待补证"
    if passed == 5:
        return "保留"
    return "标黄" if "NEAR" in checks else "复核未过项"


def earnings(checks):
    if checks.keys() - RISK.keys() or not set(checks.values()) <= {"PASS", "SKIP", "WARN", "FAIL"}:
        raise ValueError("未知规则编号或状态")
    missing = sorted(k for k in RISK if checks.get(k, "SKIP") == "SKIP")
    failed = {k for k, status in checks.items() if status == "FAIL"}
    score = sum(WEIGHTS[RISK[k]][int(status == "FAIL")] for k, status in checks.items()
                if status in ("WARN", "FAIL"))
    score += sum(points for group, points in (({"3.2"}, 10), ({"2.3", "4.1"}, 8), ({"1.2", "3.1"}, 6))
                 if group <= failed)
    if failed & {"0.1", "0.2"}:
        level = "触发硬门槛"
    elif missing:
        level = "证据不足"
    else:
        level = "低" if score <= 10 else "中" if score <= 25 else "高" if score <= 45 else "极高"
    return dict(lower_bound=score, level=level, missing=missing, coverage=f"{len(RISK)-len(missing)}/{len(RISK)}")


def evaluate(data):
    cutoff = date.fromisoformat(data["as_of"])
    end = data["end_year"]
    if end >= cutoff.year:
        raise ValueError("不能使用尚未结束的年度")
    result = []
    seen = set()
    for company in data["companies"]:
        code = company["code"]
        if not code or code in seen:
            raise ValueError("公司代码缺失或重复")
        seen.add(code)
        for r in company["years"]:
            if not date(r["year"], 12, 31) <= date.fromisoformat(r["available"]) <= cutoff:
                raise ValueError("年报可得日不在有效范围")
        row = dict(code=code, quality=quality(company["type"], company["years"], end))
        if "funnel" in company:
            if company["type"] in FINANCIAL:
                raise ValueError("金融业不能套用通用五项精选")
            row["funnel"] = funnel(company["funnel"])
        if "earnings" in company:
            row["earnings"] = earnings(company["earnings"])
        result.append(row)
    if not result:
        raise ValueError("候选池为空")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(json.loads(args.input.read_bytes(), parse_float=exact)),
                     ensure_ascii=False, default=str, indent=2))
