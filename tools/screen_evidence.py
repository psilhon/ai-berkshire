"""快筛、精选与财报风险的可判定范围。只评估证据覆盖，不代替投资判断。"""
import argparse
import json
from datetime import date
from pathlib import Path
from statistics import median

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
    derived = {}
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
            if key == "interest" and not values:
                profit = series("total_profit", 1)
                expense = series("fin_exp_int_exp", 1, positive=True)
                if profit and expense:
                    values = [(profit[0] + expense[0]) / expense[0]]
                    derived[key] = "(total_profit + fin_exp_int_exp) / fin_exp_int_exp"
            if values:
                value = sum(values)/n
        result[key] = value
    missing = [key for key, value in result.items() if value is None]
    return dict(values=result, derived=derived, missing=missing, coverage=f"{len(result)-len(missing)}/{len(result)}",
                status="待补证" if missing else "待核验来源与豁免")


def funnel_roe(years, threshold=15):
    """三年加权 ROE 从早到晚排列。无可比值或未决冲突用 None。"""
    if not isinstance(years, list) or len(years) != 3:
        raise ValueError("请按顺序提供三个年度 ROE")
    known = [exact(v) for v in years if v is not None]
    limit = exact(threshold)
    if not all(n.is_finite() for n in [*known, limit]):
        raise ValueError("ROE 与门槛必须为有限数值")
    if years[-1] is None:
        return "UNKNOWN"
    if known[-1] > limit:
        return "PASS"
    # 已知两年没有严格递增时，补上其余年份也无法改变趋势判断。
    if any(a >= b for a, b in zip(known, known[1:])):
        return "FAIL"
    return "PASS" if len(known) == 3 else "UNKNOWN"


def funnel_valuation(spec, end):
    """同口径正 PE 低于行业或上年正增长 PEG 严格低于 1.5。"""
    if spec["growth_year"] != end:
        raise ValueError("PEG 增速年度必须与筛选年度一致")
    pe, industry, growth = (exact(spec[k]) if spec[k] is not None else None
                            for k in ("pe", "industry_pe", "growth_pct"))
    if any(n is not None and not n.is_finite() for n in (pe, industry, growth)):
        raise ValueError("估值参数必须为有限值")
    if pe is None or pe <= 0 or industry is None or industry <= 0:
        return {"status": "UNKNOWN", "peg": None}
    # 亏损转盈的正同比不能用作 PEG 的分母。
    if "prior_profit" in spec:
        prior = spec["prior_profit"]
        if prior is None:
            growth = None
        elif not exact(prior).is_finite():
            raise ValueError("上年归母利润必须为有限值")
        elif exact(prior) <= 0:
            growth = exact(0)
    peg = pe / growth if growth is not None and growth > 0 else None
    if pe < industry or (peg is not None and pe < growth * exact("1.5")):
        status = "PASS"
    else:
        status = "UNKNOWN" if growth is None else "FAIL"
    return {"status": status, "peg": peg}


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


def bottleneck(checks):
    """供给集中度、扩产周期、替代难度、产能利用率、需求增速、客户验证周期。"""
    if not isinstance(checks, list) or len(checks) != 6 or not set(checks) <= {
            "RED", "YELLOW", "GREEN", "UNKNOWN"}:
        raise ValueError("瓶颈核查须列出六项状态")

    def grade(n):
        return "S" if n >= 4 else "A" if n == 3 else "B" if n else "非瓶颈"

    low = checks.count("RED")
    missing = checks.count("UNKNOWN")
    high = low + missing
    return dict(red_range=[low, high], coverage=f"{6-missing}/6",
                level=grade(low) if grade(low) == grade(high) else "待补证")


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


def allowance_check(code, rows, end, cutoff):
    """按年末合并应收账款原值计算准备率，损益表的净转回不参与比较。"""
    rates = {}
    for row in rows:
        issuer = row["code"]
        if not isinstance(issuer, str) or not issuer.strip() or issuer in rates:
            raise ValueError("准备率样本代码缺失或重复")
        if row["year"] != end or not date(end, 12, 31) <= date.fromisoformat(row["available"]) <= cutoff:
            raise ValueError("准备率比较的年度或可得日有误")
        gross, allowance, net = (exact(row[k]) for k in ("gross", "allowance", "net"))
        if (not all(x.is_finite() for x in (gross, allowance, net))
                or gross <= 0 or allowance < 0 or net < 0 or gross - allowance != net):
            raise ValueError("应收账款原余额减坏账准备须等于账面净额")
        rates[issuer] = allowance / gross * 100
    own = rates.pop(code, None)
    benchmark = median(rates.values()) if rates else None
    status = "SKIP"
    if own is not None and benchmark is not None and benchmark > 0:
        status = "FAIL" if own < benchmark / 2 else "WARN" if own < benchmark else "PASS"
    return dict(rate_pct=own, peers_pct=rates, median_pct=benchmark, status=status)


def scorecard(entries):
    """逐条核查模式要求覆盖全部规则。跳过必须保留具体原因。"""
    checks = {}
    for entry in entries:
        key = entry["rule"]
        if key in checks:
            raise ValueError(f"{key} 重复判定")
        if any(not isinstance(entry.get(k), str) or not entry[k].strip() for k in ("source", "reason")):
            raise ValueError(f"{key} 缺核查来源或判定依据")
        checks[key] = entry["status"]
    if checks.keys() != RISK.keys():
        raise ValueError("完整核查须逐条列出全部规则，未判定项填写 SKIP")
    return dict(earnings(checks), entries=entries)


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
        if "funnel_valuation" in company and "funnel" not in company:
            raise ValueError("估值复算需要五项精选")
        if "funnel_roe" in company and "funnel" not in company:
            raise ValueError("funnel_roe 必须与五项精选一起提供")
        if "funnel" in company:
            if company["type"] in FINANCIAL:
                raise ValueError("金融业不能套用通用五项精选")
            checks = company["funnel"]
            if "funnel_roe" in company:
                checks = list(checks)
                if len(checks) != 5 or checks[1] != "UNKNOWN":
                    raise ValueError("复算 ROE 时请保留五项并将第二项设为 UNKNOWN")
                checks[1] = row["roe_check"] = funnel_roe(company["funnel_roe"])
            if "funnel_valuation" in company:
                checks = list(checks)
                if len(checks) != 5 or checks[0] != "UNKNOWN":
                    raise ValueError("复算估值时请保留五项并将第一项设为 UNKNOWN")
                row["valuation_check"] = funnel_valuation(company["funnel_valuation"], end)
                checks[0] = row["valuation_check"]["status"]
            row["funnel"] = funnel(checks)
        if "bottlenecks" in company:
            row["bottlenecks"] = {name: bottleneck(states)
                                  for name, states in company["bottlenecks"].items()}
        if "scorecard" in company:
            if "earnings" in company:
                raise ValueError("不得同时提交简表与逐条核查表")
            row["earnings"] = scorecard(company["scorecard"])
        elif "earnings" in company:
            row["earnings"] = earnings(company["earnings"])
        if "allowances" in company:
            comparison = allowance_check(code, company["allowances"], end, cutoff)
            row["allowance_check"] = comparison
            if "scorecard" in company:
                entry = next(item for item in company["scorecard"] if item["rule"] == "3.5")
                if entry["status"] not in ("SKIP", comparison["status"]):
                    raise ValueError("3.5 判定和应收账款准备率复算不符")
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
