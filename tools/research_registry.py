"""管理本地复盘计划和观察版本。每次写入保留原始文件，只有清单指向当前版本。"""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

if __package__:
    from . import research_review as rr, run_store
else:
    import research_review as rr
    import run_store

# 同一份清单的更新需要由调用方持有目录锁。
def manifests(folder: Path):
    return sorted(p for p in folder.rglob("manifest.json") if p.is_file()
                  and p.resolve() == p.absolute())


def entries(path: Path, folder: Path) -> list:
    data = json.loads(path.read_bytes())
    if not isinstance(data, list) or not data:
        raise ValueError("复盘清单须为非空列表")
    for row in data:
        for key in ("plan", "observations"):
            target = path.parent / row[key]
            if not target.is_file() or target.is_symlink() or not target.resolve().is_relative_to(folder.resolve()):
                raise ValueError("复盘引用缺失或越出本地目录")
    return data


def _encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def _store(folder: Path, prefix: str, raw: bytes) -> str:
    digest = hashlib.sha256(raw).hexdigest()
    path = folder / "records" / f"{prefix}-{digest}.json"
    if path.resolve() != path.absolute():
        raise ValueError("复盘记录目录禁止符号链接")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as handle:
            handle.write(raw)
    except FileExistsError:
        if path.read_bytes() != raw:
            raise ValueError("已有同名记录内容不同，已保留")
    return path.relative_to(folder).as_posix()


def _save(path, rows):
    if path.is_symlink():
        raise ValueError("不能替换清单链接")
    if path.exists():
        _store(path.parent, "index", path.read_bytes())
    run_store.atomic_write_json(path, rows)


def _prepare(source: Path, today, retrospective):
    data = json.loads(source.read_bytes(), parse_float=str)
    if data.get("schema") == "research-draft/v1":
        if not isinstance(data.get("run_id"), str) or not data["run_id"]:
            raise ValueError("缺少草稿来源运行标识")
        root = source.parent.parent.resolve()
        original = (root / data["origin"]).resolve()
        original.relative_to(root)
        if hashlib.sha256(original.read_bytes()).hexdigest() != data["origin_sha256"]:
            raise ValueError("草稿与来源论文版本不符")
        data["schema"] = rr.SCHEMA
    if data.get("schema") != rr.SCHEMA or not isinstance(data.get("company"), str) or not data["company"].strip():
        raise ValueError("请提供含公司代码的新版计划或已准出的论文草稿")
    if rr.day(data["as_of"]) > today:
        raise ValueError("不能登记未来计划")
    if any(k in data for k in ("actual", "observations", "plan_sha256")):
        raise ValueError("实际观察必须单独录入")
    for item in data["items"]:
        series = item.get("series", data.get("series"))
        if not isinstance(series, str) or not series.strip():
            raise ValueError("需为每项指定 series 或在计划上指定统一 series")
        if {"actual", "observed_on", "revised_on", "benchmark_pct", "unavailable_reason"} & item.keys():
            raise ValueError("登记计划不能包含实际观察")
    if retrospective:
        data.pop("registered_on", None)
        data.update(mode="retrospective", transcribed_on=today.isoformat())
    else:
        if data.get("mode", "prospective") != "prospective" or "transcribed_on" in data:
            raise ValueError("历史材料须使用 --retrospective，不能事前登记")
        data.update(mode="prospective", registered_on=today.isoformat())
    raw = _encode(data)
    plan, template = rr.plan_template(raw)
    rr.plan_mode(plan)
    return plan, raw, template


def register(folder, source, *, confirm=False, retrospective=False):
    plan, raw, template = _prepare(source, date.today(), retrospective)
    company = plan["company"].strip().upper()
    result = dict(company=company, mode=plan["mode"], plan_sha256=template["plan_sha256"],
                  items=plan["items"], status="preview")
    path = folder / "manifest.json"
    rows = entries(path, folder) if path.exists() else []
    if any(not all(isinstance(row.get(k), str) and row[k].strip() for k in
                   ("company", "plan", "observations")) for row in rows):
        raise ValueError("已有主清单条目不完整，已保留原件")
    keys = {(i["due"], i["id"].strip()) for i in plan["items"]}
    if len(keys) != len(plan["items"]):
        raise ValueError("观察项 ID 去除空格后重复")
    for row in rows:
        if row["company"].strip().upper() == company:
            old = json.loads((folder / row["plan"]).read_bytes())
            if any((i["due"], i["id"].strip()) in keys for i in old["items"]):
                raise ValueError("同一公司、到期日与 ID 已登记，保留原计划")
    if not confirm:
        return result
    row = dict(company=company, plan=_store(folder, "plan", raw),
               observations=_store(folder, "observations", _encode(template)))
    if plan.get("series"):
        row["series"] = plan["series"]
    rows.append(row)
    _save(path, rows)
    return dict(result, status="registered", **row)


def observe(folder, source, *, confirm=False):
    """把用户提供的观测项并入新版本，未提供的条目沿用原值。"""
    path = folder / "manifest.json"
    rows = entries(path, folder)
    patch = json.loads(source.read_bytes(), parse_float=str)
    updates = rr.index(patch)
    if not updates:
        raise ValueError("观察更新为空")
    today = date.today()
    for row in rows:
        raw = (folder / row["plan"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != patch.get("plan_sha256"):
            continue
        current = json.loads((folder / row["observations"]).read_bytes(), parse_float=str)
        if current.get("plan_sha256") != patch["plan_sha256"]:
            raise ValueError("清单和原计划版本不符")
        previous = rr.index(current)
        for key, record in updates.items():
            if key not in previous:
                raise ValueError("观察项未登记")
            if record == previous[key]:
                continue
            if not record.get("observed_on") or rr.day(record["observed_on"]) > today:
                raise ValueError("缺少实际观察日或日期在未来")
            if record.get("actual") is None and not record.get("unavailable_reason"):
                raise ValueError("需提供实际值或不可得原因")
            if record.get("revised_on") and rr.day(record["revised_on"]) > today:
                raise ValueError("不能提前完成修正")
        current["items"] = list({**previous, **updates}.values())
        result = rr.review(raw, current, today)
        if not confirm:
            return dict(status="preview", review=result)
        row["observations"] = _store(folder, "observations", _encode(current))
        _save(path, rows)
        return dict(status="recorded", review=result, observations=row["observations"])
    raise ValueError("没有匹配的计划版本")
