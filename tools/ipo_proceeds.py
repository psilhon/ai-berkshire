"""按发行公告股数和验资表（万元）复算募集资金。"""
import argparse
import json
from decimal import Decimal
from pathlib import Path

from financial_rigor import exact


def reconcile(data):
    """金额以原始展示精度输入，项目金额只取本次拟用募集资金。"""
    def amount(value):
        x = exact(value)
        if not x.is_finite() or x < 0:
            raise ValueError("金额须为非负有限数")
        return x

    shares = data["shares"]
    if type(shares) is not int or shares <= 0:
        raise ValueError("必须填写本次新发行的实际股数")
    price = amount(data["price"])
    if price == 0:
        raise ValueError("发行价须为正")
    gross = price * shares / 10000
    unit = amount(data["step_wan"])
    stated, fees, net = (amount(data[k]) for k in ("gross_wan", "fees_wan", "net_wan"))
    if unit not in [Decimal(10) ** -i for i in range(9)] or any(x % unit for x in (stated, fees, net)):
        raise ValueError("须使用验资表统一的万元舍入精度")
    if abs(gross-stated) > unit/2 or abs(gross-fees-net) > unit or fees > gross or net > stated:
        raise ValueError("股数、毛额、费用或净额无法按展示精度勾稽")
    projects = {}
    excluded = []
    seen = set()
    for row in data["projects"]:
        name = row["name"].strip()
        if not name or name in seen:
            raise ValueError("项目名称缺失或重复")
        seen.add(name)
        value = amount(row["wan"])
        if row["kind"] == "planned":
            projects[name] = value
        elif row["kind"] in {"cash_management", "replacement"}:
            excluded.append(name)
        else:
            raise ValueError("须核实资金用途类别")
    plan = sum(projects.values())
    if not plan:
        raise ValueError("须提供有效的拟使用募集资金")
    return dict(calculated_gross_wan=gross, planned_wan=plan, excluded=excluded,
                rounding_delta_wan=stated-fees-net, net_excess_wan=net-plan,
                net_excess_pct=(net/plan-1)*100, gross_excess_pct=(gross/plan-1)*100)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    print(json.dumps(reconcile(json.loads(args.file.read_bytes(), parse_float=Decimal)),
                     ensure_ascii=False, default=str, indent=2))
