#!/usr/bin/env python3
"""全量分析契约的读取、查找和依赖校验。"""
from __future__ import annotations

import json
from pathlib import Path

CONTRACT_PATH = Path(__file__).resolve().parent / "full_analysis_contract.json"

SUPPORTED_SCHEMA_VERSIONS = (
    "full-analysis-contract/v2",
    "full-analysis-contract/lean-v1",
)

SUPPORTED_MANIFEST_VERSIONS = tuple(
    version.replace("contract/", "manifest/") for version in SUPPORTED_SCHEMA_VERSIONS
)
EXPECTED_SKILL_COUNT = 13


class ContractError(Exception):
    """契约读取/结构错误。code 语义对齐 Gate 退出码：2=结构/参数类错误。"""

    def __init__(self, message: str, code: int = 2):
        self.code = code
        super().__init__(message)


def load_contract(path: Path | None = None, *, strict: bool = True) -> dict:
    """读取并校验契约。

    strict=True（生产默认）：文件可读、顶层为对象、schema_version 受支持、
    恰好 13 个 skill；任一不满足抛 ContractError（消息与 gate 历史口径逐字一致）。
    strict=False 保留只读工具的容错模式，运行时按严格模式派发。
    """
    contract_path = Path(path) if path is not None else CONTRACT_PATH
    try:
        raw = contract_path.read_text(encoding="utf-8")
        registry = json.loads(raw)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        if not strict:
            return {"skills": []}
        raise ContractError(
            f"注册表 不可读或非法 JSON: {contract_path}: {exc}") from exc
    if not isinstance(registry, dict):
        if not strict:
            return {"skills": []}
        raise ContractError(f"注册表 顶层必须为对象: {contract_path}")
    if not strict:
        return registry
    sv = registry.get("schema_version")
    if sv not in SUPPORTED_SCHEMA_VERSIONS:
        raise ContractError(f"不支持的注册表 schema_version: {sv}")
    if len(registry.get("skills", [])) != EXPECTED_SKILL_COUNT:
        raise ContractError("注册表必须恰好包含 13 个 skill")
    return registry


def find_skill(registry: dict, skill_id: str) -> dict:
    """按 skill_id 精确查找契约单元；未找到抛 ContractError。"""
    for item in registry.get("skills", []):
        if item.get("skill_id") == skill_id:
            return item
    raise ContractError(f"未知 skill_id: {skill_id}")


def get_skill_or_none(registry: dict, skill_id: str) -> dict | None:
    """按 skill_id 查找；未找到返回 None（供容错调用点使用）。"""
    for item in registry.get("skills", []):
        if item.get("skill_id") == skill_id:
            return item
    return None


# ---------------------------------------------------------------------------
# depends_on 依赖图（候选⑨第二步：环检测单一真源）
# ---------------------------------------------------------------------------


def find_dep_cycle(graph: dict) -> list | None:
    """三色 DFS 检测 depends_on 依赖环，返回环路径节点列表（无环返回 None）。

    本函数是 contract 自身语义（depends_on 结构完整性）的一部分，故归属
    契约模块而非执行模块——runtime（派发门禁）与
    scripts/check-full-analysis-contract.py（离线校验器）共同委托此实现，
    此前三份 DFS 各写一遍（2026-08-30 候选⑨）。
    """
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {node: WHITE for node in graph}

    def _has_cycle(node: str, stack: list) -> list | None:
        color[node] = GRAY
        stack.append(node)
        for dep in graph.get(node, []):
            if dep not in color:
                continue
            if color[dep] == GRAY:
                return stack[stack.index(dep):] + [dep]
            if color[dep] == WHITE:
                found = _has_cycle(dep, stack)
                if found:
                    return found
        stack.pop()
        color[node] = BLACK
        return None

    for node in graph:
        if color[node] == WHITE:
            cycle = _has_cycle(node, [])
            if cycle:
                return cycle
    return None
