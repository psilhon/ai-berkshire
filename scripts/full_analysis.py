#!/usr/bin/env python3
"""全量分析公共 CLI。由研究者或外部执行端领取并提交任务。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import full_analysis_gate as gate  # noqa: E402
import full_analysis_correction as correction  # noqa: E402  # correction 分区（候选⑩外移）
import shared_research
import full_analysis_runtime as runtime  # noqa: E402
import full_analysis_audit as audit_tool  # noqa: E402
import full_analysis_doctor as doctor  # noqa: E402
import full_analysis_review as review  # noqa: E402
import full_analysis_benchmark as benchmark  # noqa: E402
# run 目录布局（2026-08-30 架构评审候选②）：attempts 路径不再本地硬编码
from full_analysis_status import progress  # noqa: E402
from run_layout import ATTEMPTS_REL  # noqa: E402


def emit(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False))


class PublicParser(argparse.ArgumentParser):
    """隐藏内部桥接命令，避免把 Runtime 协议误当成用户 API。"""

    INTERNAL = ("next-work", "audit", "submit-result", "record-usage", "submit-correction", "rework", "mark-failed", "self-check")

    def format_help(self):
        text = super().format_help()
        # 从 positional choices 行中移除内部命令（不依赖注册顺序）
        def _strip_internal(m: re.Match) -> str:
            names = [n.strip() for n in m.group(1).split(",") if n.strip() not in self.INTERNAL]
            return "{" + ",".join(names) + "}"
        text = re.sub(r"\{([^}]+)\}", _strip_internal, text)
        # 移除内部命令的帮助行
        text = "\n".join(line for line in text.splitlines()
                         if not any(f"    {name} " in line for name in self.INTERNAL)) + "\n"
        return text


def parser() -> argparse.ArgumentParser:
    p = PublicParser(description="单公司全量分析与验收")
    sub = p.add_subparsers(dest="command", required=True)
    start = sub.add_parser("start", help="启动单公司运行")
    start.add_argument("--platform", choices=gate.PLATFORMS, default="local",
                       help="记录执行来源，默认 local。此选项不会启动外部应用")
    start.add_argument("--registry", default=gate.DEFAULT_REGISTRY)
    start.add_argument("--repo-root", default=Path.cwd())
    start.add_argument("--company", required=True)
    start.add_argument("--code", required=True)
    start.add_argument("--as-of", required=True)
    start.add_argument("--run-root")
    # v3.4.10：E1 机器门禁三态（fail-close）——stale=True（HEAD 落后最新 tag）与
    # stale=None（无 git 环境 / 无任何 tag / git 命令异常，不可判定）均拒绝启动；
    # 仅 stale=False（HEAD 为最新 tag 或领先）放行。显式 --allow-stale 是唯一覆盖路径。
    start.add_argument("--allow-stale", action="store_true",
                       help="跳过 E1 版本门禁（HEAD 落后最新 tag，或无 git/tag/命令异常导致不可判定时仍启动；"
                            "仅在人工确认目标版本无误后使用）")
    sub.add_parser("status", help="查看交付、评估和单元进度").add_argument("--run-root", required=True)
    shared = sub.add_parser("shared", help="查询同一运行的事实、来源和重复情况")
    shared.add_argument("--run-root", required=True)
    filters = shared.add_mutually_exclusive_group()
    filters.add_argument("--field", help="只查看指定字段")
    filters.add_argument("--metrics", action="store_true", help="统计同源观测和重复表格行")
    sub.add_parser("usage", help="查看本次运行已登记的耗时、Token 和费用").add_argument("--run-root", required=True)
    cleanup = sub.add_parser("cleanup", help="只读清理预览")
    cleanup.add_argument("--run-root", required=True); cleanup.add_argument("--dry-run", action="store_true")
    doc = sub.add_parser("doctor", help="执行完整性体检（advisory，非阻断）")
    doc.add_argument("--run-root", required=True); doc.add_argument("--registry", default=gate.DEFAULT_REGISTRY)
    doc.add_argument("--json", action="store_true"); doc.add_argument("--strict", action="store_true")
    doc.add_argument("--write", action="store_true")
    # v3.4.2 fix（MEDIUM）：CHECKPOINT 可执行闭环
    reconcile = sub.add_parser("reconcile-evidence", help="列出返工后未沿用的事实和计算，按编号归档")
    reconcile.add_argument("--run-root", required=True)
    reconcile.add_argument("--skills", nargs="+", required=True)
    reconcile.add_argument("--withdraw", nargs="+", default=[])
    badj = sub.add_parser("budget-adjust", help="调高派发预算（budget 触顶 CHECKPOINT 用，只允许上调）")
    badj.add_argument("--run-root", required=True)
    badj.add_argument("--stop-dispatch-at", type=int, default=None, help="新的 stop_dispatch_at（仅上调）")
    badj.add_argument("--hard-max", type=int, default=None, help="新的 hard_max（仅上调）")
    badj.add_argument("--reason", default="", help="调整原因（写入 events.jsonl 可追溯）")
    elog = sub.add_parser("event-log", help="人工事件写入（doctor CHECKPOINT 复核结论用）")
    elog.add_argument("--run-root", required=True)
    elog.add_argument("--kind", required=True, choices=["human_review", "manual_rework", "doctor_checkpoint"])
    elog.add_argument("--note", default="", help="复核结论/说明文本")
    cmd = sub.add_parser("next-work", help=argparse.SUPPRESS)
    cmd.add_argument("--run-root", required=True)
    cmd.add_argument("--methodology-mode", default="full", choices=["full", "ref"])
    mf = sub.add_parser("mark-failed", help=argparse.SUPPRESS)
    mf.add_argument("--run-root", required=True)
    mf.add_argument("--skill-id", required=True)
    mf.add_argument("--reason", required=True)
    mf.add_argument("--retry", action="store_true", help="不置 FAILED，改为重新置 PENDING 供重派")
    aud = sub.add_parser("audit", help=argparse.SUPPRESS)
    aud.add_argument("--run-root", required=True); aud.add_argument("--registry", default=gate.DEFAULT_REGISTRY)
    fin = sub.add_parser("finalize", help="核验正式产物、审计和语义评审结果")
    fin.add_argument("--run-root", required=True); fin.add_argument("--registry", default=gate.DEFAULT_REGISTRY)
    usage = sub.add_parser("record-usage", help=argparse.SUPPRESS)
    usage.add_argument("--run-root", required=True)
    usage.add_argument("--phase", required=True, choices=["work", "summary", "review"])
    usage.add_argument("--attempt-id", required=True)
    usage.add_argument("--skill-id", required=True)
    usage.add_argument("--input-tokens", type=int, default=None)
    usage.add_argument("--output-tokens", type=int, default=None)
    usage.add_argument("--input-bytes", type=int, default=None)
    usage.add_argument("--output-bytes", type=int, default=None)
    usage.add_argument("--duration-ms", type=int, default=None)
    usage.add_argument("--cost-usd", help="平台实报美元费用，未知时省略")
    usage.add_argument("--cache-hit", action="store_true")
    corr = sub.add_parser("submit-correction", help=argparse.SUPPRESS)
    corr.add_argument("--run-root", required=True); corr.add_argument("--registry", default=gate.DEFAULT_REGISTRY)
    corr.add_argument("--correction", required=True)
    rw = sub.add_parser("rework", help=argparse.SUPPRESS)
    rw.add_argument("--run-root", required=True); rw.add_argument("--work-unit-id", required=True)
    rw.add_argument("--reason", default="")
    # 质量归属：每个 skill 产出后的自我校验（Goal 1）。复用 Gate 的 _substance_errors
    # 对该 skill 的 lean 契约阈值做确定性校验；通过才进入 mk_result_bundle / submit-result。
    sc = sub.add_parser("self-check", help=argparse.SUPPRESS)
    sc.add_argument("--run-root", required=True); sc.add_argument("--registry", default=gate.DEFAULT_REGISTRY)
    sc.add_argument("--skill-id", required=True); sc.add_argument("--report", required=True)
    submit = sub.add_parser("submit-result", help=argparse.SUPPRESS)
    submit.add_argument("--run-root", required=True); submit.add_argument("--registry", default=gate.DEFAULT_REGISTRY)
    submit.add_argument("--result", required=True)
    summary = sub.add_parser("register-summary", help="登记并冻结最终总结报告")
    summary.add_argument("--run-root", required=True)
    summary.add_argument("--registry", default=gate.DEFAULT_REGISTRY)
    summary.add_argument("--summary", required=True)
    rh = sub.add_parser("render-html", help="确定性渲染 HTML 展示件（register-summary 后立即执行，非阻断）")
    rh.add_argument("--run-root", required=True)
    rh.add_argument("--registry", default=gate.DEFAULT_REGISTRY)
    # P2 语义评审层
    rev = sub.add_parser("review", help="语义评审（prepare/ingest/summarize）")
    rev_sub = rev.add_subparsers(dest="review_command", required=True)
    rev_prep = rev_sub.add_parser("prepare", help="生成独立评审材料")
    rev_prep.add_argument("--run-root", required=True); rev_prep.add_argument("--registry", default=gate.DEFAULT_REGISTRY)
    rev_prep.add_argument("--scope", default=None)
    rev_prep.add_argument("--payload-mode", default="compact", choices=["compact", "full"])
    rev_ing = rev_sub.add_parser("ingest", help="登记单项评审结果")
    rev_ing.add_argument("--run-root", required=True); rev_ing.add_argument("--review", required=True)
    rev_sum = rev_sub.add_parser("summarize", help="汇总各项评审结果")
    rev_sum.add_argument("--run-root", required=True)
    rev_fix = rev_sub.add_parser("fix-list", help="导出评审 finding 源头修复清单（E13）")
    rev_fix.add_argument("--run-root", required=True)
    rev_fix.add_argument("--severity", default=None, choices=["high", "medium", "low"])
    rev_fix.add_argument("--out", default=None)
    # P3 重复运行稳定性基准
    bench = sub.add_parser("benchmark", help="重复运行稳定性基准（对比 2+ 个 run）")
    bench.add_argument("--run-roots", required=True, nargs="+")
    bench.add_argument("--output-dir", default=None)
    return p


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "start":
            root = Path(args.run_root) if args.run_root else gate.build_run_root(Path(args.repo_root), args.code, args.company)
            args.run_root = str(root)
            gate.cmd_init(args)
            state = runtime.initialize(root)
            emit({"status": "STARTED", "run_root": str(root), "budget": state["budget"]})
            return 0
        if args.command == "benchmark":
            run_roots = [Path(r) for r in args.run_roots]
            output_dir = Path(args.output_dir) if args.output_dir else run_roots[0] / "evidence/benchmark"
            report, code = benchmark.compare(run_roots, output_dir)
            emit(report)
            return code
        root = Path(args.run_root)
        if args.command == "shared":
            manifest = gate.load_manifest(root)
            emit(shared_research.reuse_metrics(root, manifest) if args.metrics
                 else shared_research.shared_facts(manifest, args.field))
            return 0
        if args.command == "usage":
            emit(runtime.usage_summary(root))
            return 0
        if args.command == "status":
            state = runtime.load_state(root)
            state["progress"] = progress(root, gate.load_manifest(root), state=state)
            emit(state)
            return 0
        if args.command == "cleanup":
            if not args.dry_run:
                raise runtime.RuntimeErrorState("cleanup 仅支持 --dry-run；删除须由用户逐项授权")
            state = runtime.load_state(root)
            emit({"status": "DRY_RUN", "run_root": str(root), "removable_attempts": [
                str(root / ATTEMPTS_REL / u["skill_id"] / (u.get("reuse_attempt") or ""))
                for u in state["work_units"] if u.get("status") in {"DONE", "FAILED"}
            ]})
            return 0
        if args.command == "doctor":
            return doctor.run_and_render(root, Path(args.registry),
                                         as_json=args.json, write=args.write, strict=args.strict)
        if args.command == "reconcile-evidence":
            import rework_evidence
            emit(rework_evidence.reconcile(root, args.skills, args.withdraw))
            return 0
        if args.command == "budget-adjust":
            emit(runtime.budget_adjust(root, stop_dispatch_at=args.stop_dispatch_at,
                                       hard_max=args.hard_max, reason=args.reason)); return 0
        if args.command == "event-log":
            emit(runtime.log_event(root, kind=args.kind, note=args.note)); return 0
        if args.command == "next-work":
            emit(runtime.next_work(root, methodology_mode=args.methodology_mode)); return 0
        if args.command == "mark-failed":
            emit(runtime.mark_failed(root, args.skill_id, args.reason, retry=args.retry)); return 0
        if args.command == "audit":
            report, code = audit_tool.audit(root, Path(args.registry)); emit(report); return code
        if args.command == "record-usage":
            emit(runtime.record_usage(
                root, phase=args.phase, attempt_id=args.attempt_id, skill_id=args.skill_id,
                input_tokens=args.input_tokens, output_tokens=args.output_tokens,
                input_bytes=args.input_bytes, output_bytes=args.output_bytes,
                duration_ms=args.duration_ms, cache_hit=args.cache_hit, cost_usd=args.cost_usd))
            return 0
        if args.command == "submit-result": emit(runtime.submit_result(root, Path(args.registry), Path(args.result))); return 0
        if args.command == "submit-correction": return correction.cmd_submit_correction(args)
        if args.command == "rework": emit(runtime.rework(root, args.work_unit_id, args.reason)); return 0
        # Gate 意图命令（register-summary/finalize/render-html/self-check/…）
        # 统一走 gate.GATE_COMMANDS 唯一 dispatch 表（候选⑩），不再各写一份。
        if args.command in gate.GATE_COMMANDS:
            return gate.GATE_COMMANDS[args.command](args)
        if args.command == "review":
            if args.review_command == "prepare":
                return review.cmd_prepare(args)
            if args.review_command == "ingest":
                return review.cmd_ingest(args)
            if args.review_command == "summarize":
                return review.cmd_summarize(args)
            if args.review_command == "fix-list":
                return review.cmd_fix_list(args)
            return 2
        return 2
    except (gate.GateError, runtime.RuntimeErrorState) as exc:
        print(f"❌ {exc}")
        return getattr(exc, "code", 1)


if __name__ == "__main__":
    raise SystemExit(main())
