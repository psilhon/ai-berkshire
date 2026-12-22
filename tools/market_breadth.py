"""Point-in-time A-share breadth. No network unless invoked as a script."""
import argparse
import json
from datetime import datetime, timedelta
from pathlib import Path

from financial_rigor import exact


def breadth(days):
    """Oldest first. Rebase prior closes using daily ex-right reference prices."""
    if len(days) != 20:
        raise ValueError("需要连续 20 个交易日")
    series = []
    for rows in days:
        table = {}
        for r in rows:
            code = r["ts_code"]
            close, prev = exact(r["close"]), exact(r["pre_close"])
            if code in table or not close.is_finite() or not prev.is_finite() or min(close, prev) <= 0:
                raise ValueError("行情重复或价格无效")
            table[code] = close / prev
        if not table:
            raise ValueError("行情缺日")
        series.append(table)
    common = set.intersection(*(set(t) for t in series))
    if not common:
        raise ValueError("无完整 20 日样本")
    above = 0
    for code in common:
        price = total = exact(1)
        for day in reversed(series[1:]):
            price /= day[code]
            total += price
        above += total < 20
    advances = [sum(v > 1 for v in t.values()) for t in series[-5:]]
    counts = [len(t) for t in series[-5:]]
    return dict(up=advances[-1], down=sum(v < 1 for v in series[-1].values()),
                n=counts[-1], n20=len(common), above=above, advances=advances, counts=counts,
                up_pct=100 * exact(advances[-1]) / counts[-1],
                up5=sum(20 * exact(a) / n for a, n in zip(advances, counts)),
                ma20=100 * exact(above) / len(common))


def collect(date):
    from ashare_data import _get_tushare_client
    client = _get_tushare_client()
    start = datetime.strptime(date, "%Y%m%d") - timedelta(days=60)

    def query(api, **params):
        result = client.query(api, params=params, fields=["ts_code", "trade_date", "close", "pre_close"])
        if not result.get("ok") or not result.get("data"):
            raise ValueError(f"{api} 数据不足 {params}")
        return result["data"]

    dates = sorted(r["trade_date"] for r in query("index_daily", ts_code="000300.SH",
                   start_date=start.strftime("%Y%m%d"), end_date=date))[-20:]
    if not dates or dates[-1] != date or len(set(dates)) != 20:
        raise ValueError("截止日非交易日或交易日不足")
    days = []
    for d in dates:
        rows = query("daily", trade_date=d)
        if len(rows) >= 6000 or any(r["trade_date"] != d for r in rows):
            raise ValueError(f"{d} 可能截断或错期")
        days.append(rows)
    return dict(dates=dates, source="Tushare daily / index_daily", **breadth(days))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("date")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = collect(args.date)
    with args.output.open("x") as f:
        json.dump(data, f, default=str, indent=2)
