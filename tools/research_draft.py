"""从准出论文的显式结构化附录派生本次运行的复盘草稿，不登记、不修改原件。"""
import hashlib
import json
import re
from pathlib import Path

if __package__:
    from . import research_review as rr
else:
    import research_review as rr


def generate(root: Path, manifest: dict) -> dict:
    run = manifest["run"]
    if run["status"] != "APPROVED":
        return {"status": "skipped", "reason": "未准出"}
    artifacts = [a for a in manifest["artifacts"] if a.get("artifact_id") == "artifact.thesis-tracker"
                 and a.get("accepted") and a.get("formal")]
    if not artifacts:
        return {"status": "skipped", "reason": "没有已验收的正式论文"}
    artifact, = artifacts
    root = root.resolve()
    source = (root / artifact["path"]).resolve()
    source.relative_to(root)
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != artifact["sha256"]:
        raise ValueError("论文摘要不匹配")
    text = raw.decode("utf-8").replace("\r\n", "\n")
    plan = parse_plan(text, manifest)
    if plan.get("status") == "skipped":
        return plan
    # 独立 schema 防止草稿误入复盘分母。文件名随来源版本变化，重复准出只比对。
    plan.update(schema="research-draft/v1", run_id=run["run_id"],
                origin=artifact["path"], origin_sha256=digest)
    path = root / "evidence" / f"research-draft-{digest}.json"
    path.resolve().relative_to(root)
    content = json.dumps(plan, indent=2, ensure_ascii=False) + "\n"
    try:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(content)
    except FileExistsError:
        if path.read_text(encoding="utf-8") != content:
            raise ValueError("已有草稿内容不同，拒绝覆盖")
    return {"status": "draft", "path": path.relative_to(root).as_posix(),
            "items": len(plan["items"]), "origin_sha256": digest}


def parse_plan(text: str, manifest: dict) -> dict:
    """在登记前和准出后共用附录校验，不读写正式计划。"""
    marker = r"^```research-plan[ \t]*$"
    starts = list(re.finditer(marker, text, re.MULTILINE))
    if not starts:
        return {"status": "skipped", "reason": "论文没有 research-plan 附录"}
    if len(starts) != 1:
        raise ValueError("论文只能有一个 research-plan 附录")
    contents = re.split(r"^```[ \t]*$", text[starts[0].end():], maxsplit=1, flags=re.MULTILINE)
    if len(contents) != 2:
        raise ValueError("research-plan 附录未闭合")
    payload = json.loads(contents[0], parse_float=str)
    if not isinstance(payload, dict) or set(payload) != {"items"}:
        raise ValueError("附录只接受 items 字段")
    if payload["items"] == []:
        return {"status": "skipped", "reason": "没有可登记的假设"}
    company = manifest["company"]["code"]
    if not isinstance(company, str) or not company.strip():
        raise ValueError("缺少公司代码")
    plan = dict(schema=rr.SCHEMA, as_of=manifest["run"]["as_of"], company=company, items=payload["items"])
    rr.plan_template(json.dumps(plan, allow_nan=False).encode("utf-8"))
    for row in plan["items"]:
        if not isinstance(row.get("series"), str) or not row["series"].strip():
            raise ValueError(f"{row['id']} 缺少 series")
        if {"actual", "observed_on", "registered_on", "revised_on", "benchmark_pct"} & row.keys():
            raise ValueError(f"{row['id']} 草稿不得包含登记或观察结果")
    return plan
