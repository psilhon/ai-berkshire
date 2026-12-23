#!/usr/bin/env python3
"""全量分析运行时负责按依赖派发、显式重试和预算。正式产物由 Gate 登记。"""

from __future__ import annotations

import hashlib
import json
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows compatibility
    fcntl = None
    import msvcrt


TOOLS_DIR = Path(__file__).resolve().parent
from full_analysis_contract import (  # noqa: E402
    CONTRACT_PATH,
    find_dep_cycle,
    ContractError,
    find_skill,
    load_contract,
)
DEFAULT_REGISTRY = CONTRACT_PATH
# Run 目录布局（2026-08-30 架构评审候选②）：路径常量与 gate 共用同一真源，
# 此前 gate 与 runtime 各自定义一遍（改目录要追两处）。所有权不变：
# state/usage 由 runtime 写，manifest/events 由 gate 写。
from run_layout import (  # noqa: E402
    EVENTS_REL,
    LOCK_REL,
    MANIFEST_REL,
    RUNTIME_STATE_REL as STATE_REL,
    USAGE_REL,
)
# 状态文件 I/O 单一所有者（2026-08-30 候选②·完整版）：原子写/状态/账本收进 run_store，
# runtime 只保留"何时写、写什么策略"（状态机流转、预算扣减等）。
import run_store  # noqa: E402
import full_analysis_usage as usage
from shared_research import references
from substance import SUCCESS_TERMINAL_STATUSES, SUBSTANTIVE_MIN_CHARS

PARTIAL_REPORT = "PARTIAL_REPORT.md"
SUMMARY_REPORT = "SUMMARY.md"
TZ_SHANGHAI = timezone(timedelta(hours=8))

AUTHORIZATION_DIRECTIVE = """
本次 run 的启动请求已满足只读外部研究、run_root（{run_root}）内写入及研究结论的授权。
同范围不重复确认。不得据此执行 push、PR、publish、send 或其他外部写入，
不得越界写入、读取凭据或私人账本。未授权动作交回主上下文。
"""

SUBMISSION_DIRECTIVE = f"""
按 report_guidance 组织章节，标明数据截止日、直接来源和仅供学习研究。
每个实质章节至少 {SUBSTANTIVE_MIN_CHARS} 字，数量见 min_substantive_sections。多角色保留分歧和交锋。
仅写本次 attempt。先 self-check，再用 scripts/mk_result_bundle.py 生成 result.json，禁止手写。
lean-v1 下数组可为空，"capability_records": []、"not_applicable": null，晋级前 "accepted": false。
如有事实则成对传 --extra-evidence 和 --extra-sources。不适用须有证据。成功才 submit-result，
失败修正后重验或 mark-failed。执行回执由 scripts/run_evidence_command.py 签发。
"""


class RuntimeErrorState(Exception):
    def __init__(self, message: str = "", *, code: int = 1):
        super().__init__(message)
        self.code = code


@contextmanager
def runtime_lock(run_root: Path):
    """Serialize every runtime-state read-modify-write across processes."""
    path = Path(run_root) / LOCK_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        else:  # pragma: no cover - Windows compatibility
            handle.seek(0)
            if handle.read(1) == b"":
                handle.write(b"\0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            else:  # pragma: no cover - Windows compatibility
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def now() -> datetime:
    return datetime.now(TZ_SHANGHAI)


def iso(value: datetime) -> str:
    return value.isoformat()


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


def load_state(run_root: Path) -> dict:
    try:
        return run_store.load_runtime_state(run_root)
    except run_store.RunStoreError as exc:
        raise RuntimeErrorState(str(exc), code=exc.code) from exc


def save_state(run_root: Path, state: dict) -> None:
    run_store.write_runtime_state(run_root, state)


def event(run_root: Path, kind: str, **payload: object) -> None:
    run_store.append_event(run_root, {"type": kind, **payload})


def budget_adjust(run_root: Path, *, stop_dispatch_at: int | None = None,
                  hard_max: int | None = None, reason: str = "") -> dict:
    """调高派发预算（budget 触顶 CHECKPOINT 的「调高预算继续」分支）。

    只允许上调（防静默降标），且强制 stop_dispatch_at < hard_max（防倒置配置）；
    调整成功后清除 PARTIAL_REPORT.md/SUMMARY.md（恢复派发后不得残留 PARTIAL 状态声明），
    调整结果写入 events.jsonl 可追溯。
    """
    with runtime_lock(run_root):
        state = load_state(run_root)
        budget = state["budget"]
        changes: dict[str, tuple[int, int]] = {}
        # 先求生效后的值，统一做交叉校验（防 stop=133/hard=33 倒置）
        new_stop = stop_dispatch_at if stop_dispatch_at is not None else budget.get("stop_dispatch_at", 0)
        new_hard = hard_max if hard_max is not None else budget.get("hard_max", 0)
        if new_stop >= new_hard:
            raise RuntimeErrorState(
                f"预算配置倒置：stop_dispatch_at({new_stop}) 必须 < hard_max({new_hard})")
        if stop_dispatch_at is not None:
            if stop_dispatch_at <= budget.get("stop_dispatch_at", 0):
                raise RuntimeErrorState(
                    f"stop_dispatch_at 只能上调（当前 {budget.get('stop_dispatch_at')}，收到 {stop_dispatch_at}）")
            old = budget.get("stop_dispatch_at")
            budget["stop_dispatch_at"] = stop_dispatch_at
            changes["stop_dispatch_at"] = (old, stop_dispatch_at)
        if hard_max is not None:
            if hard_max <= budget.get("hard_max", 0):
                raise RuntimeErrorState(
                    f"hard_max 只能上调（当前 {budget.get('hard_max')}，收到 {hard_max}）")
            old = budget.get("hard_max")
            budget["hard_max"] = hard_max
            changes["hard_max"] = (old, hard_max)
        if not changes:
            raise RuntimeErrorState("budget-adjust 至少提供 stop_dispatch_at 或 hard_max 之一")
        # 清除 PARTIAL 残留：预算恢复派发后，PARTIAL_REPORT.md/SUMMARY.md 不得继续宣称 PARTIAL
        cleared = []
        for stale in (PARTIAL_REPORT, SUMMARY_REPORT):
            p = Path(run_root) / stale
            if p.exists():
                p.unlink()
                cleared.append(stale)
        save_state(run_root, state)
        event(run_root, "budget_adjusted",
              **{k: {"from": v[0], "to": v[1]} for k, v in changes.items()},
              reason=reason or "budget 触顶人工调高",
              cleared_partial=cleared)
        return {"status": "OK", "adjusted": {k: {"from": v[0], "to": v[1]} for k, v in changes.items()},
                "cleared_partial": cleared}


def log_event(run_root: Path, *, kind: str, note: str = "") -> dict:
    """受支持的人工事件写入入口（doctor CHECKPOINT 复核结论等）。

    仅允许写入受信任的事件类型（拒绝任意注入），note 为复核结论文本。
    """
    allowed = {"human_review", "manual_rework", "doctor_checkpoint"}
    if kind not in allowed:
        raise RuntimeErrorState(
            f"event-log 类型 {kind!r} 不在白名单 {sorted(allowed)} 内，请用受支持类型")
    if not note or not note.strip():
        raise RuntimeErrorState(f"event-log --note 必填且非空（{kind} 的结论/说明不可留空）")
    with runtime_lock(run_root):
        event(run_root, kind, note=note.strip(), source="orchestrator")
        return {"status": "OK", "kind": kind, "note": note.strip()}


def initialize(run_root: Path) -> dict:
    with runtime_lock(run_root):
        return _initialize_locked(run_root)


def _initialize_locked(run_root: Path) -> dict:
    state = load_state(run_root)
    if state["budget"].get("preflight_count", 0) == 0:
        state["budget"]["preflight_count"] = 1
        state["budget"]["used"] += 1
        event(run_root, "preflight_completed", budget_used=state["budget"]["used"])
        save_state(run_root, state)
    return state


def _active_units(state: dict) -> list[dict]:
    return [unit for unit in state["work_units"] if unit.get("status") in {"LEASED", "RUNNING"}]


# 依赖图单一所有者：contract depends_on → 拓扑依赖图 → depends_on 门禁（next_work）。
# 这两个纯函数是依赖图的单一所有者，gate.cmd_init（持久化）与
# check-full-analysis-contract.py（校验环）均复用，避免多处各自解析漂移。
PIPELINE_ROOT = "ashare-data"


def build_dependency_graph(skills: list) -> dict:
    """从 contract skills 构建 {skill_id: [dep_skill_id,...]}。

    缺省 depends_on 视为仅依赖 ashare-data（向后兼容旧契约）；ashare-data 自身为根，
    无论契约是否声明，其依赖强制为空（防止自环/依赖下游）。
    依赖中引用未知 skill_id 抛 ValueError（init 前即暴露契约错误）。
    """
    ids = {s["skill_id"] for s in skills}
    graph: dict[str, list] = {}
    for skill in skills:
        sid = skill["skill_id"]
        if sid == PIPELINE_ROOT:
            graph[sid] = []
            continue
        deps = skill.get("depends_on")
        if deps is None:
            deps = [PIPELINE_ROOT]
        deps = [d for d in deps if d != sid]
        unknown = [d for d in deps if d not in ids]
        if unknown:
            raise ValueError(f"{sid} depends_on 引用未知 skill: {unknown}")
        graph[sid] = list(deps)
    return graph


def detect_dependency_cycle(graph: dict) -> list | None:
    """DFS 检测依赖环，返回构成环的节点列表（无环返回 None）。

    v3.10.15 起委托 contract.find_dep_cycle 单一真源（候选⑨第二步）；
    本函数保留名字与签名，gate 的既有调用零改动。
    """
    return find_dep_cycle(graph)


def next_work(run_root: Path, *, methodology_mode: str = "full") -> dict:
    """领取下一个可派发 work unit（lean：无租约、无波次白名单）。

    依赖由 depends_on 拓扑门禁决定就绪性；并发上限内可连续领取多个就绪单元。
    """
    with runtime_lock(run_root):
        return _next_work_locked(run_root, methodology_mode)


def _next_work_locked(run_root: Path, methodology_mode: str = "full") -> dict:
    state = load_state(run_root)
    budget = state["budget"]
    cooldown = parse_time(state["concurrency"].get("cooldown_until"))
    if cooldown and cooldown > now():
        return {"status": "NO_WORK", "reason": "RATE_LIMIT_COOLDOWN", "ready_for_summary": False, "cooldown_until": iso(cooldown)}
    active = _active_units(state)
    if len(active) >= state["concurrency"]["max"]:
        return {"status": "NO_WORK", "reason": "CONCURRENCY_LIMIT", "ready_for_summary": False}
    # 依赖门禁：只有 depends_on 全 DONE 的单元才就绪可派发；FAILED 依赖不放行。
    done_skills = {u["skill_id"] for u in state["work_units"] if u["status"] == "DONE"}
    candidates = []
    current = now()
    for unit in state["work_units"]:
        if unit["status"] not in {"PENDING", "RETRY_WAIT"}:
            continue
        retry_at = parse_time(unit.get("next_retry_at"))
        if retry_at and retry_at > current:
            continue
        if budget["used"] >= budget["stop_dispatch_at"] and not unit.get("core", True):
            continue
        deps = unit.get("depends_on")
        if deps is None:
            deps = [] if unit["skill_id"] == PIPELINE_ROOT else [PIPELINE_ROOT]
        if any(dep not in done_skills for dep in deps):
            continue
        candidates.append(unit)
    if not candidates:
        units = state["work_units"]
        failed = [u["skill_id"] for u in units if u["status"] == "FAILED"]
        pending = [u["skill_id"] for u in units if u["status"] in {"PENDING", "RETRY_WAIT"}]
        if pending:
            reason = "DEPENDENCIES_PENDING"
        elif active:
            reason = "IN_PROGRESS"
        elif failed:
            reason = "FAILED_UNITS"
        else:
            reason = "QUEUE_EMPTY"
        return {"status": "NO_WORK", "reason": reason, "failed": failed, "pending": pending,
                "active": [u["skill_id"] for u in active],
                "ready_for_summary": bool(units) and all(u["status"] == "DONE" for u in units)}
    if budget["used"] >= budget["hard_max"]:
        render_partial(run_root, "JOB_LIMIT")
        raise RuntimeErrorState(f"硬预算已达 {budget['hard_max']}，停止新派发")
    unit = candidates[0]
    material = _dispatch_material(run_root, state, unit, done_skills, methodology_mode)
    attempt = unit["attempts"] + 1
    attempt_id = f"attempt-{unit['work_unit_id']}-{attempt}"
    unit.update({"status": "LEASED", "attempts": attempt})
    budget["used"] += 1
    state["concurrency"]["current"] = len(active) + 1
    save_state(run_root, state)
    event(run_root, "work_leased", work_unit_id=unit["work_unit_id"], attempt_id=attempt_id,
          methodology_mode=methodology_mode, methodology_bytes=len(material["methodology_text"].encode()))
    return {
        "status": "LEASED",
        "work_unit_id": unit["work_unit_id"],
        "skill_id": unit["skill_id"],
        "attempt_id": attempt_id,
        **material,
    }


def _dispatch_material(run_root, state, unit, done_skills, methodology_mode):
    """准备可序列化的只读派发材料。所有字段就绪后才允许改变调度状态。"""
    try:
        registry = load_contract(Path(state.get("registry_path") or DEFAULT_REGISTRY))
        skill = find_skill(registry, unit["skill_id"])
        spec = skill["spec_source"]
        path = (TOOLS_DIR.parent / spec).resolve()
        path.relative_to((TOOLS_DIR.parent / "skills").resolve())
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        formal_path = skill["artifact"]["formal_path"]
        roles = skill["roles"]
        if not isinstance(roles, dict) or not formal_path:
            raise ValueError("缺少角色或正式报告路径")
    except (ContractError, KeyError, OSError, ValueError, TypeError) as exc:
        raise RuntimeErrorState(f"无法派发 {unit['skill_id']}：{exc}", code=2) from exc
    if not text.strip() or not skill.get("report_guidance"):
        raise RuntimeErrorState(f"{unit['skill_id']} 缺少方法论或报告指引", code=2)
    authorization = state.get("authorization") or registry["authorization_profile"]
    guidance = skill["report_guidance"]
    methodology_text = AUTHORIZATION_DIRECTIVE.format(run_root=Path(run_root))
    methodology_text += f"\n【本次报告范围】{guidance}\n"
    methodology_ref = methodology_sha256 = None
    if methodology_mode == "ref":
        methodology_ref = spec
        methodology_sha256 = hashlib.sha256(raw).hexdigest()
    else:
        methodology_text += text + SUBMISSION_DIRECTIVE
    try:
        manifest = run_store.load_manifest(run_root)
    except run_store.RunStoreError as exc:
        raise RuntimeErrorState(str(exc), code=exc.code) from exc
    shared = {"fact_count": len(manifest.get("facts", [])),
              "reports": references(manifest, done_skills)}
    methodology_text += "\n按 SKILLS-GUIDE.md 的共享研究规则使用 shared。先查已有事实，只补缺口，独立复核和反证照常进行。\n"
    return {
        "methodology_path": spec,
        "report_guidance": guidance,
        "formal_path": formal_path,
        "shared": shared,
        "methodology_text": methodology_text,
        "methodology_ref": methodology_ref,
        "methodology_sha256": methodology_sha256,
        "methodology_mode": methodology_mode,
        "min_bytes": None,  # 保留旧字段，避免把拒收下限误当作写作目标
        "length_policy": "以数据、对比与论证决定篇幅，禁止凑字数。",
        "skill_type": skill.get("skill_type"),
        "min_substantive_sections": skill.get("min_substantive_sections"),
        "roles": roles,
        "fanout_required": bool(roles.get("mode") == "independent_then_integrator"),
        # rework 重置的单元带可复用基准 attempt，编排器按此复用 report/role-memo/raw
        "reuse_base_attempt": unit.get("reuse_attempt"),
        "authorization": authorization,
    }


def _unit(state: dict, work_unit_id: str) -> dict:
    for unit in state["work_units"]:
        if unit["work_unit_id"] == work_unit_id:
            return unit
    raise RuntimeErrorState(f"未知 work_unit_id: {work_unit_id}")


def _validate_result_lease(state: dict, bundle: dict) -> dict:
    """在 Gate 产生任何副作用前，将 Result Bundle 绑定到当前活动单元。

    lean（v3.7+）：已无租约身份机（无 nonce / 无 expiry / 无 agent_job_id）。
    仅校验 Result Bundle 与当前单元的强身份一致：run_id / work_unit_id /
    skill_id / attempt_id（attempt_id 由 `attempt-{work_unit_id}-{attempts}` 派生）。
    """
    if bundle.get("run_id") != state.get("run_id"):
        raise RuntimeErrorState("Result Bundle run_id 与 Runtime 不匹配")
    work_unit_id = bundle.get("work_unit_id")
    if not isinstance(work_unit_id, str):
        raise RuntimeErrorState("Result Bundle work_unit_id 缺失")
    unit = _unit(state, work_unit_id)
    if unit.get("skill_id") != bundle.get("skill_id"):
        raise RuntimeErrorState("Result Bundle skill_id 与 work unit 不匹配")
    if unit.get("status") not in {"RUNNING", "LEASED"}:
        raise RuntimeErrorState(f"submit-result 状态非法: {unit.get('status')}")
    expected_attempt = f"attempt-{work_unit_id}-{unit['attempts']}"
    if bundle.get("attempt_id") != expected_attempt:
        raise RuntimeErrorState(
            f"Result Bundle attempt_id 与当前单元不匹配: "
            f"{bundle.get('attempt_id')} != {expected_attempt}")
    return unit


def _accept_result(run_root: Path, registry: Path, result: Path) -> dict:
    bundle = json.loads(result.read_text(encoding="utf-8"))
    current_state = load_state(run_root)
    unit = _validate_result_lease(current_state, bundle)
    import full_analysis_gate as gate_mod  # 延迟 import：gate 顶层已 import 本模块
    try:
        receipt = gate_mod.ingest_result(run_root, registry, result)
    except gate_mod.GateError as exc:
        raise RuntimeErrorState(str(exc)) from exc
    unit["status"] = "DONE" if bundle["status"] in SUCCESS_TERMINAL_STATUSES else "FAILED"
    current_state["concurrency"]["current"] = len(_active_units(current_state))
    save_state(run_root, current_state)
    event(run_root, "result_submitted", work_unit_id=unit["work_unit_id"],
          attempt_id=bundle["attempt_id"], status=unit["status"])
    return {"status": unit["status"], "gate": json.dumps(receipt, ensure_ascii=False)}


def submit_result(run_root: Path, registry: Path, result: Path) -> dict:
    with runtime_lock(run_root):
        return _accept_result(run_root, registry, result)


def render_partial(run_root: Path, reason: str) -> None:
    root = Path(run_root)
    state = load_state(root)
    pending = [u["skill_id"] for u in state["work_units"] if u["status"] not in {"DONE", "FAILED"}]
    (root / PARTIAL_REPORT).write_text(
        "# PARTIAL_REPORT\n\n未准出；本次运行不产生投资结论。\n\n"
        f"停止原因：`{reason}`\n\n未完成工作单元：{', '.join(pending) or '无'}\n",
        encoding="utf-8",
    )
    (root / SUMMARY_REPORT).write_text(
        "# SUMMARY\n\n状态：PARTIAL（未准出）\n\n"
        f"停止原因：`{reason}`\n\n已使用 Agent job：{state['budget']['used']}\n",
        encoding="utf-8",
    )
    event(root, "partial_rendered", reason=reason)

# ---------------------------------------------------------------- 失败声明（lean 核心）
def mark_failed(run_root: Path, skill_id: str, reason: str, *, retry: bool = False) -> dict:
    """声明一个单元失败（lean 模式核心：允许失败，必须显式声明）。

    - retry=False：将该单元置 FAILED 并记录 reason；依赖它的下游保持阻塞，
      由编排器报告缺口并暂停收口。
    - retry=True：重新置 PENDING（下次成功派发才计次），供编排器重新派发。
    """
    with runtime_lock(run_root):
        state = load_state(run_root)
        unit = next((u for u in state["work_units"] if u["skill_id"] == skill_id), None)
        if unit is None:
            raise RuntimeErrorState(f"未知 skill_id: {skill_id}")
        if retry:
            unit["status"] = "PENDING"
            # 次数只在实际派发时递增，避免重排时跳号。
            unit.pop("failure", None)
            unit.pop("next_retry_at", None)
            state["concurrency"]["current"] = len(_active_units(state))
            event(run_root, "unit_retried", skill_id=skill_id, attempts=unit["attempts"])
            save_state(run_root, state)
            return {"status": "RETRIED", "skill_id": skill_id}
        unit["status"] = "FAILED"
        state["concurrency"]["current"] = len(_active_units(state))
        unit["failure"] = {"reason": reason, "declared_at": iso(now())}
        event(run_root, "unit_failed", skill_id=skill_id, reason=reason)
        save_state(run_root, state)
        return {"status": "FAILED", "skill_id": skill_id, "reason": reason}


# ---------------------------------------------------------------- usage 计量
def usage_summary(run_root: Path) -> dict:
    """查询只读原始回执，旧清单中缓存的合计可能把缺失值当作零。"""
    try:
        manifest = run_store.load_manifest(run_root)
        return usage.from_run(run_root, manifest)
    except (run_store.RunStoreError, OSError, ValueError, KeyError, TypeError) as exc:
        raise RuntimeErrorState(f"usage 账本读取失败：{exc}") from exc


def record_usage(
    run_root: Path,
    *,
    phase: str,
    attempt_id: str,
    skill_id: str,
    input_tokens: int | None,
    output_tokens: int | None,
    input_bytes: int,
    output_bytes: int,
    duration_ms: int | None,
    cache_hit: bool = False,
    cost_usd: str | None = None,
) -> dict:
    """记录一次 Agent 阶段的真实 usage，写入 evidence/usage.jsonl 并刷新 manifest 汇总。"""
    state = load_state(run_root)
    run_id = state.get("run_id") or state.get("run", {}).get("run_id", "")
    receipt = {
        "schema_version": "usage-receipt/v1",
        "run_id": run_id,
        "phase": phase,
        "skill_id": skill_id,
        "attempt_id": attempt_id,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "input_bytes": input_bytes,
        "output_bytes": output_bytes,
        "duration_ms": duration_ms,
        "cache_hit": cache_hit,
        "cost_usd": cost_usd,
        "recorded_at": iso(now()),
    }
    # 持锁校验新旧回执后再追加，避免损坏已有账本或并发重复计量。
    with runtime_lock(run_root):
        try:
            manifest = run_store.load_manifest(run_root)
            records = run_store.read_usage(run_root)
            receipt["cost_usd"] = usage.cost_usd(cost_usd)
            summary = usage.ledger_summary(records, manifest, receipt)
        except (run_store.RunStoreError, OSError, ValueError, KeyError, TypeError) as exc:
            raise RuntimeErrorState(f"无法登记用量：{exc}") from exc
        run_store.append_usage(run_root, receipt)
        event(run_root, "usage_recorded", phase=phase, skill_id=skill_id, attempt_id=attempt_id)
        manifest["usage_summary"] = summary
        run_store.write_manifest(run_root, manifest)
    return {"status": "RECORDED", "receipt": receipt, "usage_summary": summary}


def rework(run_root: Path, work_unit_id: str, reason: str = "") -> dict:
    """报告正文/artifact 类返工：DONE/PARTIAL → PENDING + 重置复用指引 + 事件。

    与 submit-correction 分工：确定性证据错误走 correction（不耗 attempt）；
    缺章节/缺正文/实质校验失败才走本命令（耗一次 attempt）。
    防呆：未派发/PENDING/LEASED 单元与无被 Gate 接受产物的单元拒绝。
    """
    with runtime_lock(run_root):
        return _rework_locked(run_root, work_unit_id, reason)


def _rework_locked(run_root: Path, work_unit_id: str, reason: str) -> dict:
    state = load_state(run_root)
    unit = next((u for u in state["work_units"] if u["work_unit_id"] == work_unit_id), None)
    if unit is None:
        raise RuntimeErrorState(f"未知 work_unit_id: {work_unit_id}", code=1)
    if unit["status"] not in {"DONE", "PARTIAL"}:
        raise RuntimeErrorState(
            f"rework 只接受 DONE/PARTIAL 单元（{work_unit_id} 当前 {unit['status']}）；"
            f"PENDING/LEASED/未派发单元请走正常 next-work",
            code=1,
        )
    # 防呆：必须已有被 Gate 接受的 attempt（manifest.skills[].attempts 非空）
    accepted: list[str] = []
    if run_store.manifest_path(run_root).exists():
        try:
            manifest = run_store.load_manifest(run_root)
            entry = next(
                (item for item in manifest.get("skills", []) if item["skill_id"] == unit["skill_id"]),
                None,
            )
            accepted = list((entry or {}).get("attempts") or [])
        except run_store.RunStoreError:
            accepted = []
    if not accepted:
        raise RuntimeErrorState(
            f"{work_unit_id} 无被 Gate 接受的 attempt，不能 rework（先提交合格产物）",
            code=1,
        )
    base = accepted[-1]
    # 返工期间旧报告和事件供追溯，不能沿用旧批准，也不能提前登记总结。
    previous_summary = (manifest.get("delivery") or {}).get("summary")
    entry["status"] = "PENDING"
    manifest["run"].update(status="RUNNING", updated_at=now().isoformat())
    if previous_summary:
        manifest["delivery"]["summary"] = None
    run_store.write_manifest(run_root, manifest)
    unit["reuse_attempt"] = base  # next-work 据此下发 reuse_base_attempt 指引
    unit["status"] = "PENDING"
    state.setdefault("rework_count", 0)
    state["rework_count"] += 1
    save_state(run_root, state)
    event(
        run_root, "rework_initiated",
        work_unit_id=work_unit_id, reason=reason,
        base_attempt=base, previous_summary=previous_summary,
    )
    return {
        "status": "REWORKED",
        "work_unit_id": work_unit_id,
        "base_attempt": base,
        "reuse_base_attempt": base,
    }
