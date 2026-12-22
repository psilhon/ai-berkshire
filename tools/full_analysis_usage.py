"""从真实 usage 回执汇总观测值。缺少回执字段时不把未知成本计成零。"""
from collections import defaultdict
from decimal import Decimal, InvalidOperation

if __package__:
    from . import run_store
else:
    import run_store


def cost_usd(value):
    if value is None:
        return None
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("cost_usd 必须是非负美元金额") from exc
    if not amount.is_finite() or amount < 0 or abs(amount.adjusted()) > 100:
        raise ValueError("cost_usd 必须是有限的非负美元金额")
    return str(amount)


def _validate(records, run_id):
    seen = set()
    for i, row in enumerate(records, 1):
        if not isinstance(row, dict):
            raise ValueError(f"第 {i} 条回执必须是对象")
        if not run_id or row.get("run_id") != run_id:
            raise ValueError(f"第 {i} 条回执的 run_id 与运行清单不一致")
        for key in ("attempt_id", "skill_id"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"第 {i} 条回执缺少 {key}")
        if row.get("phase") not in ("work", "summary", "review"):
            raise ValueError(f"第 {i} 条回执 phase 无效")
        pair = row["attempt_id"], row["phase"]
        if pair in seen:
            raise ValueError(f"重复 usage 记录：attempt_id={pair[0]} phase={pair[1]}")
        seen.add(pair)
        for key in ("input_tokens", "output_tokens", "input_bytes", "output_bytes", "duration_ms"):
            value = row.get(key)
            if value is None and key not in ("input_bytes", "output_bytes"):
                continue
            if type(value) is not int or value < 0:
                raise ValueError(f"第 {i} 条回执 {key} 需为整数且不能为负数")
        if type(row.get("cache_hit", False)) is not bool:
            raise ValueError(f"第 {i} 条回执 cache_hit 须为布尔值")
        cost_usd(row.get("cost_usd"))


def _aggregate(records):
    totals = {"records": len(records), "cache_hits": sum(bool(r.get("cache_hit")) for r in records)}
    for key in ("input_tokens", "output_tokens", "input_bytes", "output_bytes", "duration_ms", "cost_usd"):
        values = [r[key] for r in records if r.get(key) is not None]
        totals[key] = None
        if values and len(values) == len(records):
            if key == "cost_usd":
                totals[key] = str(sum(Decimal(str(v)) for v in values))
            else:
                totals[key] = sum(values)
    return totals


def ledger_summary(records, manifest, receipt=None):
    """读、写、对比均按同一运行清单核对账本，不能用新回执掩盖整本丢失。"""
    cached = manifest.get("usage_summary")
    count = cached.get("total_records") if isinstance(cached, dict) else None
    if isinstance(count, int) and count > len(records):
        raise ValueError(f"缓存记录 {count} 条，原始回执仅 {len(records)} 条，请核对账本")
    rows = records if receipt is None else [*records, receipt]
    return summarize(rows, manifest["run"]["run_id"])


def from_run(root, manifest):
    """仅从原始回执和派发事件算实际登记量。指令字节数与模型用量分开。"""
    summary = ledger_summary(run_store.read_usage(root), manifest)
    try:
        events = [e for e in run_store.read_events(root) if e.get("type") == "work_leased"]
    except (OSError, ValueError, AttributeError) as exc:
        summary["dispatch_error"] = str(exc)
        return summary
    if events:
        sizes = [e.get("methodology_bytes") for e in events]
        complete = all(type(n) is int and n >= 0 for n in sizes)
        summary["dispatch"] = {
            "records": len(events),
            "references": sum(e.get("methodology_mode") == "ref" for e in events) if complete else None,
            "methodology_bytes": sum(sizes) if complete else None,
        }
    return summary


def summarize(records, run_id):
    """时长为已登记调用的累加值。并行调用重叠，不能解释为用户等待时间。"""
    _validate(records, run_id)
    totals = _aggregate(records)
    summary = {
        "schema_version": "usage-summary/v1",
        "total_records": len(records),
        "total_tokens": (totals["input_tokens"] + totals["output_tokens"]
                         if None not in (totals["input_tokens"], totals["output_tokens"]) else None),
        "total_duration_ms": totals["duration_ms"],
        "total_cost_usd": totals["cost_usd"],
        "missing_records": {
            key: sum(r.get(key) is None for r in records)
            for key in ("input_tokens", "output_tokens", "duration_ms", "cost_usd")
        },
    }
    for group, field in (("by_phase", "phase"), ("by_skill", "skill_id")):
        groups = defaultdict(list)
        for rec in records:
            groups[rec.get(field, "?")].append(rec)
        summary[group] = [{field: name, **_aggregate(rows)} for name, rows in sorted(groups.items())]
    return summary
