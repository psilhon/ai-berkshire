"""Non-overlapping five-session CSI300 event study, with a frozen holdout."""
import argparse
import csv
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from financial_rigor import exact as D


def load_data(root):
    def rows(file):
        return json.loads(file.read_text(), parse_float=D)

    def series(name, column):
        data = rows(root / (name + ".json"))
        values = {date.fromisoformat(r["trade_date"]): D(r[column]) for r in data}
        if len(data) != len(values) or any(x <= 0 for x in values.values()):
            raise ValueError(f"重复日期或无效值 {name}")
        return values

    balances = defaultdict(dict)
    for file in sorted(root.glob("margin????.json")):
        for row in rows(file):
            day = date.fromisoformat(row["trade_date"])
            exchange = row["exchange_id"]
            if exchange in balances[day]:
                raise ValueError("重复交易所")
            balances[day][exchange] = D(row["rzye"])
    margin = {d: sum(b.values()) for d, b in balances.items()
              if b.keys() == {"SSE", "SZSE", "BSE"} and min(b.values()) > 0}

    def fred(key):
        with (root / (key + ".csv")).open() as f:
            return {date.fromisoformat(d): D(v) for d, v in csv.reader(f)
                    if d != "observation_date" and v not in ("", ".")}

    assets, tga, repo, sofr, ceiling = map(fred, ("WALCL", "WDTGAL", "RRPONTSYD", "SOFR", "DFEDTARU"))
    fed = {d: assets[d]-tga[d]-1000*repo[d] for d in assets.keys() & tga.keys() & repo.keys()}
    gap = {d: (sofr[d]-ceiling[d])*100 for d in sofr.keys() & ceiling.keys()}
    return series("index", "close"), series("pe", "pe_ttm"), margin, fed, gap


def observations(close, pe, margin, fed, gap, start, end, split):
    days = sorted(d for d in close if d <= end)
    if not days or days[0] > start.replace(year=start.year-5):
        raise ValueError("需要五年估值预热数据")
    first = next(i for i, d in enumerate(days) if d >= start)
    for i in range(first, len(days)-5, 5):
        d = days[i]
        if d < split <= days[i+5]:
            continue
        features = {}
        # Historical releases are proxied by conservative lags, not by same-date closes.
        prev = days[i-1]
        if prev in margin and days[i-6] in margin:
            features["margin5"] = (margin[prev]/margin[days[i-6]]-1)*100
        window = [pe[t] for t in days[:i+1] if t in pe and (t.year+5, t.month, t.day) >= (d.year, d.month, d.day)]
        if len(window) >= 1100 and d in pe:
            features["pe_rank"] = D(sum(v <= pe[d] for v in window))*100/len(window)
        w = max((t for t in fed if 4 <= (d-t).days <= 10), default=None)
        if w and w-timedelta(days=7) in fed:
            features["fed_week"] = (fed[w]/fed[w-timedelta(days=7)]-1)*100
        g = max((t for t in gap if 4 <= (d-t).days <= 8), default=None)
        if g:
            features["sofr_gap"] = gap[g]
        event = min(close[t] for t in days[i+1:i+6]) <= close[d]*D(".98")
        yield d, features, event


def evaluate(rows, name, threshold):
    valid = [(x[name], event) for _, x, event in rows if name in x]
    alarms = [event for value, event in valid if (value < threshold if name in ("fed_week", "margin5")
                                                 else value >= threshold if name == "sofr_gap" else value > threshold)]
    def pct(a, b):
        return round(100*D(a)/b, 2) if b else None
    return dict(n=len(valid), events=sum(e for _, e in valid), alerts=len(alarms), hits=sum(alarms),
                base_pct=pct(sum(e for _, e in valid), len(valid)),
                alert_pct=pct(sum(alarms), len(alarms)), recall_pct=pct(sum(alarms), sum(e for _, e in valid)))


def calibrate(rows, split):
    rows = list(rows)
    train = [r for r in rows if r[0] < split]
    test = [r for r in rows if r[0] >= split]
    if not train or not test:
        raise ValueError("训练或验证样本为空")
    output = {}
    for name, grid in dict(margin5=[-1, -2, -3], fed_week=[-1, -2, -5],
                           sofr_gap=[-10, -5, 0], pe_rank=[85, 75, 90]).items():
        scores = {t: evaluate(train, name, t) for t in grid}
        eligible = [t for t in grid if scores[t]["alerts"] >= 10]
        best = max(eligible, key=lambda t: scores[t]["alert_pct"], default=None)
        output[name] = dict(train=scores, candidate=best, baseline=grid[0],
                            holdout={t: evaluate(test, name, t) for t in grid if t in (grid[0], best)})
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("end", type=date.fromisoformat)
    args = parser.parse_args()
    split = date(2025, 1, 1)
    data = observations(*load_data(args.root), date(2023, 1, 3), args.end, split)
    print(json.dumps(calibrate(data, split), default=str, indent=2))
