"""按需投影本次运行的事实、引用与重复统计。唯一持久来源是 Gate 的 manifest。"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from decimal import DecimalException
from pathlib import Path
import re

from financial_rigor import cross_check, exact
from full_analysis_snapshot import sha256_file
from source_identity import publisher_identity
from substance import REPORTABLE_STATUSES

DIMENSIONS = ("field", "period", "unit", "currency", "scope", "as_of")


def _key(fact, cutoff):
    return tuple(str(fact.get(k) or (cutoff if k == "as_of" else "")).strip()
                 for k in DIMENSIONS)


def _check(row, sources, cutoff):
    """一条合并事实挂多个链接不等于两次独立观测。只比较可逐源重放的数值。"""
    values, urls = {}, {}
    if not all(row[k] for k in DIMENSIONS):
        return "missing_context"
    try:
        if date.fromisoformat(row["as_of"]) > date.fromisoformat(cutoff):
            return "after_cutoff"
        for fact in row["observations"]:
            refs = fact.get("source_ids") or []
            source = sources.get(refs[0]) if len(refs) == 1 else None
            if not source or not publisher_identity(source):
                return "unresolved_source"
            if fact.get("confidence") == "low":
                return "low_confidence"
            if source.get("published_at") and date.fromisoformat(source["published_at"][:10]) > date.fromisoformat(row["as_of"]):
                return "after_cutoff"
            publisher = publisher_identity(source)
            url = source.get("url", "").strip()
            if not url or urls.setdefault(url, publisher) != publisher:
                return "unresolved_source"
            value = exact(fact["value"])
            if not value.is_finite():
                return "unverified"
            if publisher in values and values[publisher] != value:
                return "conflict"
            values[publisher] = value
        if len(values) < 2:
            return "single_source"
        row["check"] = cross_check(row["field"], values, row["unit"])["result"]
        return "consistent" if row["check"]["all_consistent"] else "conflict"
    except (KeyError, TypeError, ValueError, DecimalException):
        return "unverified"


def shared_facts(manifest: dict, field: str | None = None) -> dict:
    cutoff = (manifest.get("run") or {}).get("as_of", "")
    sources = {s["source_id"]: s for s in manifest.get("sources", []) if s.get("source_id")}
    groups = defaultdict(list)
    for fact in manifest.get("facts", []):
        if field is None or fact.get("field") == field:
            groups[_key(fact, cutoff)].append(fact)
    rows, used = [], set()
    duplicates = 0
    for key, observations in groups.items():
        row = dict(zip(DIMENSIONS, key), observations=observations)
        row["verification"] = _check(row, sources, cutoff)
        rows.append(row)
        counts = Counter()
        for fact in observations:
            for sid in fact.get("source_ids") or []:
                used.add(sid)
                publisher = publisher_identity(sources.get(sid, {}))
                if publisher:
                    counts[publisher] += 1
        duplicates += sum(n - 1 for n in counts.values())
    return {"company": manifest.get("company"), "as_of": cutoff, "facts": rows,
            "sources": [s for sid, s in sources.items() if sid in used],
            "metrics": {"groups": len(rows), "observations": sum(map(len, groups.values())),
                        "consistent": sum(r["verification"] == "consistent" for r in rows),
                        "repeated_observations": duplicates}}


def references(manifest: dict, done: set[str]) -> list[dict]:
    """传索引，不在派发时复制其他角色的分析正文。"""
    return [{"skill_id": unit["skill_id"], "path": a["path"], "sha256": a.get("sha256")}
            for unit in manifest.get("skills", [])
            if unit.get("status") in REPORTABLE_STATUSES and unit.get("skill_id") in done
            for a in unit.get("artifact_records", []) if a.get("formal") and a.get("accepted") and a.get("path")]


def reuse_metrics(root: Path, manifest: dict) -> dict:
    metrics = shared_facts(manifest)["metrics"]
    rows, skipped = Counter(), 0
    ids = {s.get("skill_id") for s in manifest.get("skills", [])}
    for ref in references(manifest, ids):
        path = root / ref["path"]
        try:
            path.resolve().relative_to(root.resolve())
            if path.is_symlink() or sha256_file(path) != ref["sha256"]:
                skipped += 1
                continue
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, ValueError):
            skipped += 1
            continue
        # 同一报告内只计一次。忽略表头、分隔行及没有数字的行。
        rows.update({tuple(cell.strip() for cell in line.strip().strip("|").split("|"))
                     for i, line in enumerate(lines) if line.lstrip().startswith("|")
                     and re.search(r"\d", line) and not (
                         i + 1 < len(lines) and re.match(r"^\s*\|\s*:?-{2,}", lines[i+1]))})
    return dict(metrics, table_rows=sum(rows.values()), skipped_reports=skipped,
                repeated_table_rows=sum(n - 1 for n in rows.values()))
