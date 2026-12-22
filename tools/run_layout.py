#!/usr/bin/env python3
"""全量分析目录布局和路径判定。读写由 run_store 负责。"""

from __future__ import annotations

from pathlib import Path

# ---- 产出物目录 ----
# evidence 根目录：账本种子文件（facts/sources/calculations/artifacts.json）等
# 散文件的父目录；此前 gate:788 直拼 "evidence"/name，是全仓最后一处字面量。
EVIDENCE_REL = Path("evidence")
# attempt 目录：每个业务单元一次的尝试产物（report.md / result.json …）
ATTEMPTS_REL = EVIDENCE_REL / "attempts"
AUDIT_RESULT_REL = EVIDENCE_REL / "audit/audit-result.json"
REVIEW_INDEX_REL = EVIDENCE_REL / "review/review-index.json"
REVIEW_SUMMARY_REL = EVIDENCE_REL / "review/semantic-review-summary.json"
# 总结专属子目录：deep-summary 的熔炼产物必须先落在这里才被 Gate 接受
SUMMARY_ATTEMPTS_REL = ATTEMPTS_REL / "summary"

# ---- 运行时状态四件套（路径在此单点定义，I/O 归 run_store，时机归 gate / runtime）----
MANIFEST_REL = Path("evidence/00-analysis-manifest.json")   # gate 写（经 ingest-result 等）
RUNTIME_STATE_REL = Path("evidence/runtime-state.json")     # runtime 写（work unit 状态机）
EVENTS_REL = Path("evidence/events.jsonl")                  # 双方追加
USAGE_REL = Path("evidence/usage.jsonl")                    # runtime 写（token/预算台账）
# 运行时状态跨进程互斥锁（runtime_lock 持有；路径归属布局层，I/O 归 run_store）
LOCK_REL = Path("evidence/locks/runtime-state.lock")


def _as_posix(rel: str | Path) -> str:
    return rel.as_posix() if isinstance(rel, Path) else str(rel)


def in_attempts(rel: str | Path) -> bool:
    """rel 是否位于 attempt 目录下（artifact 准入的硬约束）。"""
    return _as_posix(rel).startswith(ATTEMPTS_REL.as_posix() + "/")


def in_summary_attempts(rel: str | Path) -> bool:
    """rel 是否位于总结专属子目录下。"""
    return _as_posix(rel).startswith(SUMMARY_ATTEMPTS_REL.as_posix() + "/")
