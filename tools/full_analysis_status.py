"""从登记记录和实际文件读取交付、评估进度。绝不修改运行状态或替代 finalize。"""
from __future__ import annotations

import json
from pathlib import Path

from full_analysis_snapshot import sha256_file
from run_layout import AUDIT_RESULT_REL, REVIEW_INDEX_REL, REVIEW_SUMMARY_REL, RUNTIME_STATE_REL
from substance import SUCCESS_TERMINAL_STATUSES


def summary_issue(root: Path, record: dict) -> str | None:
    """正式总结仅允许放在 run 根目录，且与登记时的字节数和摘要一致。"""
    if not isinstance(record, dict) or not record.get("formal") or not record.get("accepted"):
        return "summary_unregistered"
    name = record.get("path")
    if not isinstance(name, str) or Path(name).name != name or not name.endswith(".md"):
        return "summary_invalid_path"
    path = root / name
    try:
        if path.is_symlink() or not path.is_file():
            return "summary_missing"
        if path.stat().st_size != record.get("bytes"):
            return "summary_size_mismatch"
        if sha256_file(path) != record.get("sha256"):
            return "summary_sha256_mismatch"
    except (OSError, ValueError):
        return "summary_unreadable"
    return None


def _read(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("运行记录必须是 JSON 对象")
    return data


def _evaluation(root: Path, raw: str) -> str:
    audit, review = root / AUDIT_RESULT_REL, root / REVIEW_SUMMARY_REL
    try:
        a = _read(audit)["status"] if audit.exists() else None
        v = _read(review)["overall_verdict"] if review.exists() else None
    except (OSError, ValueError, KeyError):
        return "待核验"
    if raw == "APPROVED":
        return "通过" if a == "PASS" and v == "REVIEW_PASSED" else "待核验"
    if a == "FAIL" or v == "REVIEW_REQUIRED":
        return "未通过"
    if (audit.exists() and a != "PASS") or (review.exists() and v != "REVIEW_PASSED"):
        return "待核验"
    return "评估中" if a or v or (root / REVIEW_INDEX_REL).exists() else "未评估"


def progress(root: Path, manifest: dict, *, state: dict | None = None,
             displayed_summary: str | None = None) -> dict:
    """旧运行可以有已交付的总结和 RUNNING 原始状态。仅展示可核实的结果。"""
    result = {"raw_status": "", "delivery": "待核验", "evaluation": "待核验"}
    try:
        raw = result["raw_status"] = manifest["run"]["status"]
        summary = (manifest.get("delivery") or {}).get("summary")
        skills = manifest["skills"]
        count = (manifest.get("contract") or {}).get("skill_count", len(skills))
        complete = bool(skills) and len(skills) == count and all(
            s["status"] in SUCCESS_TERMINAL_STATUSES for s in skills
        )
        if state is None and (root / RUNTIME_STATE_REL).exists():
            state = _read(root / RUNTIME_STATE_REL)
        units = (state or {}).get("work_units", [])
        failed = any(u["status"] == "FAILED" for u in units)
        if summary or displayed_summary or raw == "APPROVED":
            issue = summary_issue(root, summary)
            if issue:
                return dict(result, reason=issue)
            if displayed_summary and summary["path"] != displayed_summary:
                return dict(result, reason="summary_path_mismatch")
            if not complete or failed or any(
                u.get("reuse_attempt") and u["status"] != "DONE" for u in units
            ):
                return dict(result, reason="units_incomplete")
            result["delivery"] = "已交付"
        elif raw in ("STOPPED", "CANCELLED", "ABORTED"):
            result["delivery"] = "已停止"
        elif failed or raw in ("PARTIAL", "FAILED") or any(s["status"] == "FAIL" for s in skills):
            result["delivery"] = "部分完成"
        elif raw == "RUNNING":
            result["delivery"] = "待总结" if complete else "进行中"
        else:
            return result
        result["evaluation"] = _evaluation(root, raw)
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return dict(result, reason="invalid_record")
    return result


def progress_label(record: dict) -> str:
    evaluation = record["evaluation"]
    if evaluation in ("通过", "未通过", "待核验"):
        evaluation = "评估" + evaluation
    return f"{record['delivery']} · {evaluation}"
