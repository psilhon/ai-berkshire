"""Deterministic market rules. Percentage changes are in percent, spreads in bp."""
import argparse
import json
from pathlib import Path

from financial_rigor import exact as D


def layer(signals, trends):
    valid = [s for s in signals.values() if s is not None]
    n = len(signals)
    red, yellow = valid.count(2), valid.count(1)
    missing = n - len(valid)
    level = "紧张" if red >= 2 else "偏紧" if red or yellow >= 2 else "中性"
    observed = [t for t in trends if t is not None]
    score = sum(observed)
    direction = "恶化" if score > 0 else "改善" if score < 0 else "稳定"
    if missing > 1:
        level = direction = "数据不足"
    elif not observed:
        direction = "数据不足"
    return dict(trend_coverage=f"{len(observed)}/{len(trends)}", trends=trends,
                signals=signals, coverage=f"{len(valid)}/{n}", red_range=[red, red+missing],
                level=level, direction=direction, confidence="低" if missing or len(observed) < 2 else "中",
                alert="警报" if red else "关注" if yellow else "待核" if missing else "未触发")


def assess(values):
    x = {k: D(v) for k, v in values.items() if v is not None}
    if not all(v.is_finite() for v in x.values()):
        raise ValueError("非有限数")

    def rule(keys, fn):
        if all(key in x for key in keys.split()):
            return fn(*(x[k] for k in keys.split()))

    def band(red, watch):
        return 2 if red else 1 if watch else 0

    def trend(key, limit):
        return rule(key, lambda v: int(v > limit) - int(v < -limit))

    def either(first, second):
        if first == 2 or second == 2:
            return 2
        if first is not None and second is not None:
            return max(first, second)

    usd = layer({
        "D1": rule("fed_week", lambda v: band(v < -5, v < -1)),
        "D2": rule("sofr_gap", lambda v: band(v > 10, v >= -10)),
        "D3": rule("move", lambda v: band(v > 130, v >= 100)),
        "D4": either(rule("yen_week", lambda v: band(v < -3, v < -1)),
                     rule("spread_month", lambda v: band(v < -50, v < -20))),
    }, [rule("fed_week", lambda v: int(v < -1) - int(v > 1)), trend("gap_change", 5), trend("move_week", 10)])
    cn = layer({
        "A1": rule("margin5 margin20", lambda v, m: band(v < -3 and m < 0, v < -1)),
        "A3": rule("bond_month", lambda v: band(v > 25, v >= 10)),
        "A4": rule("shibor_week", lambda v: band(v > 50, v >= 10)),
    }, [rule("margin5", lambda v: int(v < -1) - int(v > 1)), trend("bond_month", 10), trend("shibor_week", 10)])

    pulse = rule("up_pct", lambda v: "普跌" if v < 25 else "普涨" if v > 75 else "分化")
    short = rule("up5 ma20", lambda v, m: "偏弱" if v < 45 and m < 40 else
                 "偏强" if v > 55 and m > 60 else "分化")
    votes = {
        "S1": rule("margin5 margin20", lambda v, m: -1 if v < -3 else int(v > 3 and m > 3)),
        "S3": rule("pe_rank", lambda v: int(v > 85) - int(v < 15)),
        "S4": rule("volume_ratio", lambda v: -1 if v < D(".5") else 0 if v <= D("1.8")
                   else rule("turnover_high", lambda flag: int(flag == 1))),
        "S5": rule("accounts funds", lambda v, f: 1 if v > 50 or f > 50 else
                   -1 if v < -50 and f < -50 else 0),
    }
    if any(x.get(k, 0) > 50 for k in ("accounts", "funds")):
        votes["S5"] = 1
    if x.get("margin5", 0) < -3:
        votes["S1"] = -1
    valid = list(votes.values())
    fear, greed = valid.count(-1), valid.count(1)
    mood = ("数据不足" if valid.count(None) > 1 else "多空并存" if fear and greed else
            ["中性", "谨慎", "偏恐慌", "恐慌", "恐慌"][fear] if fear else
            ["中性", "中性", "偏乐观", "贪婪", "极度贪婪"][greed])
    return dict(provisional=None in valid, usd=usd, cn=cn, pulse=pulse, short=short, votes=votes,
                mood=mood, coverage=f"{4-valid.count(None)}/4", fear=fear, greed=greed,
                north="仅成交额，净方向不可得")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    print(json.dumps(assess(json.loads(args.snapshot.read_text())), ensure_ascii=False, indent=2))
