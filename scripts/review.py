#!/usr/bin/env python3
"""复盘和增量跟踪。默认读取本地全部批次，各批分别核算。"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "scripts"))
import build_home
import research_dashboard as dashboard
import research_registry as registry
import research_review as rr
import research_summary as summary
from build_company_index import index_lock
from full_analysis_status import progress
from run_layout import MANIFEST_REL
from shared_research import shared_facts


def _snapshot(directory, name, content):
    """固定内容对应固定文件名。重复生成时校对，历史版本不被覆盖。"""
    directory.mkdir(parents=True, exist_ok=True)
    stem, ext = name.rsplit(".", 1)
    path = directory / f"{stem}-{hashlib.sha256(content.encode()).hexdigest()[:16]}.{ext}"
    if path.resolve() != path.absolute():
        raise ValueError("快照不能指向符号链接")
    try:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(content)
    except FileExistsError:
        if path.read_text(encoding="utf-8") != content:
            raise ValueError("已有快照与预期内容不同，已保留")
    return path


def read_batches(folder, command, cutoff, *, batch=None, findings=None):
    result = {"as_of": cutoff.isoformat(), "batches": []}
    pages = []
    if batch and (Path(batch).is_absolute() or ".." in Path(batch).parts):
        raise ValueError("请用 reviews 下的相对批次目录")
    paths = [folder / batch / "manifest.json"] if batch else registry.manifests(folder)
    if findings and len(paths) != 1:
        raise ValueError("导入归因时请用 --batch 指明一个批次")
    for path in paths:
        registry.entries(path, folder)
        name = str(path.parent.relative_to(folder))
        if command == "dashboard":
            notes = json.loads(findings.read_bytes(), parse_float=str) if findings else []
            data = dashboard.build(path, cutoff, notes)
            pages.append((name, data))
            result["batches"].append({"batch": name, "plans": data["plans"]})
        else:
            data = summary.summarize(path, cutoff, agenda=command == "due")
            if command == "status":
                data["panels"] = [{k: p[k] for k in ("mode", "series", "period", "comparison", "overall")}
                                  for p in data["panels"]]
            result["batches"].append(dict(data, batch=name))
    if pages:
        page = dashboard.render_batches(pages, cutoff.isoformat())
        result["output"] = str(_snapshot(folder, f"dashboard-{cutoff}.html", page))
    if not paths:
        result["message"] = "暂无登记计划，先核对草稿并执行 register"
    return result


def track(base, company, cutoff, changes=None, run_root=None):
    """从最近已交付版本提取可核查的基线，仅保存用户给出的变化。"""
    candidates = []
    manifests = ([run_root.absolute() / MANIFEST_REL] if run_root is not None
                 else (base / "Company").glob(f"*/*/{MANIFEST_REL}"))
    for mf in manifests:
        root = mf.parent.parent
        if not build_home.inside(base, mf):
            continue
        manifest = json.loads(mf.read_bytes())
        info = manifest["company"]
        if company.casefold() not in (info["name"].casefold(), info["code"].casefold()):
            continue
        day = rr.day(manifest["run"]["as_of"])
        if day <= cutoff and progress(root, manifest)["delivery"] == "已交付":
            candidates.append((day, root, manifest))
    if not candidates:
        raise ValueError("没有可核实的已交付基线，请先核对代码或建立研究基线")
    if len({m["company"]["code"] for _, _, m in candidates}) > 1:
        raise ValueError("存在同名公司，请指定证券代码")
    day, root, manifest = max(candidates, key=lambda row: row[:2])
    code = manifest["company"]["code"]
    snapshot = shared_facts(manifest)
    baseline = dict(company=code, as_of=day.isoformat(), run_id=manifest["run"]["run_id"],
                    summary=str(root / manifest["delivery"]["summary"]["path"]),
                    reports=[str(root / a["path"]) for a in manifest.get("artifacts", [])
                             if a.get("accepted") and a.get("formal") and build_home.inside(root, root / a["path"])])
    if not changes:
        return dict(baseline, shared=snapshot)
    patch = json.loads(changes.read_bytes(), parse_float=str)
    if patch["run_id"] != baseline["run_id"] or patch["company"] != code:
        raise ValueError("公司或基线版本不匹配")
    if not day <= rr.day(patch["as_of"]) <= cutoff:
        raise ValueError("变化日期应在基线日与截止日之间")
    facts = {f["fact_id"]: f for f in manifest.get("facts", [])}
    lines = [f'# {code} 研究变化', f'数据截止日：{patch["as_of"]}', f'原研究：{day} · {baseline["run_id"]}']
    if not isinstance(patch["items"], list) or not patch["items"]:
        raise ValueError("变化清单不能为空")
    seen = set()
    for entry in patch["items"]:
        if not isinstance(entry, dict) or ("fact_id" in entry) == ("excerpt" in entry):
            raise ValueError("变化项须且只能引用一个事实或原文")
        published = entry.get("published_on")
        if not published or rr.day(published).isoformat() != published:
            raise ValueError("变化项须提供来源发布日期 published_on（YYYY-MM-DD）")
        if rr.day(published) > rr.day(patch["as_of"]):
            raise ValueError("来源发布日晚于变化截止日")
        if not all(isinstance(entry.get(k), str) and entry[k].strip() for k in ("source", "impact")):
            raise ValueError("变化项须列出来源与判断影响")
        if not all(isinstance(entry.get(k, ""), str) for k in ("fact_id", "excerpt", "period")):
            raise ValueError("事实编号、原文和期间必须是文本")
        key = (entry.get("fact_id"), entry.get("excerpt"), entry.get("period", "").strip())
        if key in seen:
            raise ValueError("变化项重复，先合并同一事实同一期间的证据")
        seen.add(key)
        if "excerpt" in entry:
            excerpt = entry["excerpt"]
            if not isinstance(excerpt, str) or not excerpt.strip() or excerpt not in Path(baseline["summary"]).read_text():
                raise ValueError("旧判断须逐字来自原始总结")
            if not isinstance(entry.get("value"), str) or not entry["value"].strip():
                raise ValueError("判断变更须列出新判断")
            lines += ["## 判断变化", f"原判断：{excerpt}", f'新判断：{entry["value"]} · {entry["source"]} · {published}',
                      f'判断影响：{entry["impact"]}']
            continue
        fact = facts[entry["fact_id"]]
        if not isinstance(entry.get("value"), (str, int)) or isinstance(entry.get("value"), bool):
            raise ValueError("数值变更不能使用空值或布尔值")
        rr.number(entry["value"])
        if not entry.get("period", "").strip():
            raise ValueError("数值变更须列出期间")
        for k in ("scope", "unit", "currency"):
            if not fact.get(k) or fact.get(k) != entry.get(k):
                raise ValueError(f"新旧记录缺少或不匹配的口径 {k}")
        lines += [f'## {fact["field"]} · {entry["fact_id"]}',
                  f'范围：{fact["scope"]} · {fact["currency"]} · {fact["unit"]}',
                  f'原值（{fact["period"]}）：{fact["value"]} · {", ".join(fact["source_ids"])}',
                  f'新值（{entry["period"]}）：{entry["value"]} · {entry["source"]} · {published}',
                  f'判断影响：{entry["impact"]}']
    lines += ["本页为增量研究记录，实际观察需单独核验和登记。仅供学习研究。"]
    name = f'changes-{patch["as_of"]}.md'
    folder = root.parent.name if root.parent.parent == base / "Company" else "changes"
    output = _snapshot(base / "reports" / folder, name, "\n\n".join(lines) + "\n")
    return dict(baseline, output=str(output))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, default=ROOT / "local", help="本地资料根目录")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("status", "各批次研究概况与草稿"), ("due", "全部到期与待核证项"),
                            ("dashboard", "生成离线质量看板"), ("track", "查找基线或生成变化报告")):
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("--as-of", type=rr.day, default=date.today())
        if name == "track":
            cmd.add_argument("--company", required=True)
            cmd.add_argument("--changes", type=Path)
            cmd.add_argument("--run-root", type=Path, help="明确选择 --local 内已交付的运行目录")
        else:
            cmd.add_argument("--batch", help="按 reviews 下的相对目录选批次，主清单为 .")
        if name == "dashboard":
            cmd.add_argument("--findings", type=Path)
    reg = sub.add_parser("register", help="预览或登记已确认的研究计划")
    reg.add_argument("--plan", "--draft", dest="source", type=Path)
    reg.add_argument("--retrospective", action="store_true")
    obs = sub.add_parser("observe", help="预览或登记新的实际观察")
    obs.add_argument("--file", dest="source", type=Path, required=True)
    for cmd in (reg, obs):
        cmd.add_argument("--confirm", action="store_true", help="已人工确认，保存为新版本")
    args = parser.parse_args(argv)
    base = args.local.resolve()
    folder = base / "reviews"
    try:
        if folder.is_symlink():
            raise ValueError("reviews 目录不能是符号链接")
        drafts = [str(p) for p in sorted((base / "Company").glob("*/*/evidence/research-draft-*.json"))
                  if build_home.inside(base, p)] if args.command in ("status", "register") else []
        refresh = False
        if args.command == "track":
            result = track(base, args.company, args.as_of, args.changes, args.run_root)
            refresh = bool(args.changes)
        elif args.command == "register" and not args.source:
            if args.confirm:
                raise ValueError("确认前请用 --plan 或 --draft 明确选择计划")
            result = {"drafts": drafts, "message": "选取草稿或新版计划，先预览再确认"}
        elif args.command in ("register", "observe"):
            action = registry.register if args.command == "register" else registry.observe
            options = {"retrospective": args.retrospective} if args.command == "register" else {}
            if args.confirm:
                folder.mkdir(parents=True, exist_ok=True)
                with index_lock(folder):
                    result = action(folder, args.source, confirm=True, **options)
                refresh = True
                try:
                    result["dashboard"] = read_batches(folder, "dashboard", date.today(), batch=".")["output"]
                except (ValueError, OSError, KeyError, TypeError, ArithmeticError) as exc:
                    result["dashboard_warning"] = str(exc)
            else:
                result = action(folder, args.source, **options)
        else:
            result = read_batches(folder, args.command, args.as_of, batch=args.batch,
                                  findings=getattr(args, "findings", None))
            if args.command == "status":
                result["drafts"] = drafts
            refresh = "output" in result
        if refresh:
            try:
                result["home"] = build_home.rebuild(base)
            except (OSError, ValueError, TypeError, KeyError, ArithmeticError) as exc:
                result["home_warning"] = str(exc)
        print(json.dumps(result, ensure_ascii=False, default=str, indent=2))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
