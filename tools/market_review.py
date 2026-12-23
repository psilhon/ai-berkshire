"""Validate a dated market snapshot, then derive signals from eligible evidence only."""
import argparse
import json
import re
from datetime import date, timedelta
from pathlib import Path
from statistics import median, quantiles

from financial_rigor import _calc_eval, exact as D
from market import assess
from source_identity import source_identity

UNITS = dict.fromkeys("fed_week yen_week margin5 margin20 pe_rank accounts funds up_pct up5 ma20 bond10".split(), "%")
UNITS.update(dict.fromkeys("sofr_gap gap_change spread_month bond_month shibor_week".split(), "bp"))
UNITS.update(move="点", move_week="点", volume_ratio="倍", pe="倍", turnover_high="标志")
CYCLES = {"earnings": 150, "credit": 65, "loan": 65, "industry": 80}
for name in CYCLES:
    UNITS[name] = UNITS[name + "_prior"] = "%"
RANGES = {"pe_rank", "up_pct", "up5", "ma20"}
CN10Y = "EMM00166466"  # 东方财富 RPTA_WEB_TREASURYYIELD，百分数


def number(value):
    v = D(value)
    if not v.is_finite():
        raise ValueError("非有限数")
    return v


def check_treasury(curve, facts, observed):
    """用同一条 10 年期序列复算水平和月变化，避免误取 30 年。"""
    last = observed.replace(day=1) - timedelta(days=1)
    target = last.replace(day=min(last.day, observed.day))
    rates = {}
    for row in curve["result"]["data"]:
        day = date.fromisoformat(row["SOLAR_DATE"][:10])
        if day > observed or day < target - timedelta(days=7):
            continue
        if day in rates:
            raise ValueError("国债序列日期重复")
        rates[day] = row.get(CN10Y)
    base = max((day for day in rates if day <= target), default=None)
    if base is None or rates.get(base) is None or rates.get(observed) is None:
        raise ValueError("缺少 10 年期国债观察日或月基期原值")
    level, prior = number(rates[observed]), number(rates[base])
    change = (level - prior) * 100
    if facts.get("bond10") != level or facts.get("bond_month") != change:
        raise ValueError("10 年国债收益率或月变化与原始曲线不一致")
    return dict(field=CN10Y, observed=observed.isoformat(), base=base.isoformat(),
                current_pct=level, prior_pct=prior, change_bp=change)


def validate(snapshot):
    cutoff = date.fromisoformat(snapshot["cutoff"])
    facts, status = {}, {}
    for key, row in snapshot["facts"].items():
        if key not in UNITS or row["unit"] != UNITS[key]:
            raise ValueError(f"{key} 非法指标或单位")
        observed = date.fromisoformat(row["observed"])
        released = date.fromisoformat(row["available"])
        if not observed <= released <= cutoff:
            raise ValueError(f"{key} 错期或含未来数据")
        if not row["scope"].strip() or not row["formula"].strip():
            raise ValueError(f"{key} 缺范围或计算依据")
        sources = set()
        values = []
        for record in row["sources"]:
            publisher = source_identity(record["origin"])
            if not publisher or not record["ref"].strip():
                raise ValueError(f"{key} 来源不明")
            if key in ("bond10", "bond_month"):
                field = record.get("field")
                refs = set(re.findall(r"EMM\d{8}", record["ref"].upper()))
                if field is not None and not isinstance(field, str):
                    raise ValueError(f"{key} field 需为字段名")
                if ((field and field.upper().startswith("EMM") and field.upper() != CN10Y)
                        or (refs and CN10Y not in refs)
                        or (len(refs) > 1 and (field or "").upper() != CN10Y)):
                    raise ValueError(f"{key} 需要 10 年期国债字段 {CN10Y}")
            sources.add(publisher)
            v = number(record["value"])
            if ((key in RANGES and not 0 <= v <= 100)
                    or (key in ("volume_ratio", "pe", "move") and v <= 0)
                    or (key == "turnover_high" and v not in (0, 1))):
                raise ValueError(f"{key} 超范围")
            values.append(v)
        expr = row["formula"]
        if values and expr.startswith("="):
            if len(expr) > 500 or "**" in expr or not re.fullmatch(r"[0-9+*/(). -]+", expr[1:]):
                raise ValueError(f"{key} 非法公式")
            calc, _, err = _calc_eval(expr[1:])
            if err or not calc.is_finite() or abs(calc-values[0]) > D("0.000001"):
                raise ValueError(f"{key} 复算不符")
        max_age = 65 if key in ("accounts", "funds") else 14 if key == "fed_week" else 7
        cycle = key.removesuffix("_prior")
        if cycle in CYCLES:
            max_age = CYCLES[cycle] + (100 if cycle == "earnings" else 35) * key.endswith("_prior")
        if not values or (cutoff-observed).days > max_age:
            status[key] = "缺失或过期"
        elif len(set(values)) > 1:
            status[key] = "同精度冲突"
        else:
            status[key] = "双源" if len(sources) >= 2 else "单源"
            facts[key] = values[0]
    for key in CYCLES:
        prior = key + "_prior"
        if key in facts and prior in facts:
            current, base = snapshot["facts"][key], snapshot["facts"][prior]
            if (date.fromisoformat(current["observed"]) <= date.fromisoformat(base["observed"])
                    or current["scope"] != base["scope"]):
                raise ValueError(f"{key} 基期或范围不一致")
    for group in (("margin5", "margin20"), ("up_pct", "up5", "ma20"), ("pe", "pe_rank"),
                  ("bond10", "bond_month"), ("sofr_gap", "gap_change")):
        if len({snapshot["facts"][key]["observed"] for key in group if key in facts}) > 1:
            raise ValueError(f"{group} 同组观察日不一致")
    return facts, status


def distribution(rows, cutoff):
    codes = {r["ts_code"] for r in rows}
    if not rows or len(rows) != len(codes) or any(date.fromisoformat(r["trade_date"]) != cutoff for r in rows):
        raise ValueError("个股截面为空、重复或错期")
    pe = [number(r["pe_ttm"]) for r in rows if r.get("pe_ttm") is not None and number(r["pe_ttm"]) > 0]
    if len(pe) < 4:
        raise ValueError("正 PE 样本不足")
    q1, _, q3 = quantiles(pe, n=4, method="inclusive")
    dividends = [number(r["dv_ttm"]) for r in rows if r.get("dv_ttm") is not None]
    return dict(total=len(rows), positive=len(pe), median=median(pe), q1=q1, q3=q3,
                under15=100*D(sum(v < 15 for v in pe))/len(pe),
                dividend_n=len(dividends), dividend_median=median(dividends) if dividends else None)


def synthesis(r):
    layers = (r["usd"], r["cn"])
    if any(x["red_range"][0] for x in layers):
        return "优先核查已触发的资金压力警报，检查是否传导至市场宽度"
    if any(x["level"] == "数据不足" for x in layers):
        return "资金证据不足，保留分层观察"
    if any(x["level"] == "偏紧" for x in layers):
        if r["greed"] >= 2:
            return "复核偏紧资金与高风险偏好的错配"
        if r["pulse"] == "普跌" or r["short"] == "偏弱":
            return "资金压力与股价走弱并存，核查杠杆反馈，因果未定"
        return "跟踪资金压力是否扩散"
    if r["fear"] >= 2 and any(x["direction"] == "改善" for x in layers):
        return "资金改善与恐慌并存，复核盈利和估值后再判断拐点"
    if r["short"] == "偏弱" or r["pulse"] == "普跌":
        return "核查盈利和风格分化，尚缺资金冲击证据"
    return "分层跟踪，未确认共同驱动"


def review(snapshot, stocks=None, *, curve=None):
    facts, status = validate(snapshot)
    if curve is not None:
        if not {"bond10", "bond_month"} <= facts.keys():
            raise ValueError("原始曲线复核须同时提供有效的 bond10 和 bond_month")
        treasury = check_treasury(curve, facts, date.fromisoformat(snapshot["facts"]["bond10"]["observed"]))
    result = assess(facts)
    required = set(UNITS) - {"turnover_high"}
    if facts.get("volume_ratio", 0) > D("1.8"):
        required.add("turnover_high")
    missing = sorted(required - facts.keys())
    out = dict(cutoff=snapshot["cutoff"], inputs=facts, verification=status, missing=missing,
               signals=result, interpretation=synthesis(result),
               audit="PARTIAL" if missing or set(status.values()) != {"双源"} else "PASS")
    if curve is not None:
        out["treasury_check"] = treasury
    out["cycle_change_pp"] = {
        name: facts[name] - facts[name + "_prior"]
        for name in CYCLES if name in facts and name + "_prior" in facts
    }
    if "bond10" in facts and "pe" in facts:
        out["earnings_yield_pct"] = 100 / facts["pe"]
        out["yield_gap_pp"] = out["earnings_yield_pct"] - facts["bond10"]
    if stocks is None:
        out["missing"].append("distribution")
        out["audit"] = "PARTIAL"
    if stocks is not None:
        out["distribution"] = distribution(stocks, date.fromisoformat(snapshot["cutoff"]))
        if out["distribution"]["dividend_n"] and "bond10" in facts:
            out["median_dividend_gap_pp"] = out["distribution"]["dividend_median"]-facts["bond10"]
        out["distribution_source"] = "Tushare daily_basic 单源"
        out["core_audit"] = out["audit"]
        out["audit"] = "PARTIAL"
    return out


def audit_table(snapshot, result):
    """为正文抽检保留原始观察日和核验状态，缺失及冲突项见 JSON。"""
    lines = ["| 指标 | 观测值 | 观察日 | 核验 |", "|---|---:|---|---|"]
    for key, value in result["inputs"].items():
        row = snapshot["facts"][key]
        lines.append(f"| {key} | {value:.6f} {row['unit']} | {row['observed']} "
                     f"| {result['verification'][key]} |")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--stocks", type=Path)
    parser.add_argument("--eastmoney-curve", type=Path, help="东方财富国债原始 JSON，复算 10 年收益率和月变化")
    parser.add_argument("--table", action="store_true", help="将有效观测值作为 Markdown 抽检底表输出")
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot.read_text(), parse_float=D)
    result = review(snapshot,
                    json.loads(args.stocks.read_text(), parse_float=D) if args.stocks else None,
                    curve=json.loads(args.eastmoney_curve.read_text(), parse_float=D)
                    if args.eastmoney_curve else None)
    print(audit_table(snapshot, result) if args.table else
          json.dumps(result, default=str, ensure_ascii=False, indent=2))
