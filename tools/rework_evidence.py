"""Archive explicitly withdrawn evidence from superseded full submissions."""
import hashlib
import json
from pathlib import Path

import full_analysis_gate as gate
import full_analysis_runtime as runtime
import run_store
from run_layout import ATTEMPTS_REL


def _ids(root, manifest, skill):
    prior = set()
    for attempt in skill["attempts"]:
        rel = ATTEMPTS_REL / skill["skill_id"] / attempt / "result.json"
        bundle = json.loads((root / gate.safe_relative(root, str(rel))).read_bytes())
        if (bundle["run_id"] != manifest["run"]["run_id"] or bundle["attempt_id"] != attempt
                or bundle["skill_id"] != skill["skill_id"]):
            raise ValueError("提交归属不符")
        current = {v["fact_id"] for v in bundle["fact_updates"]}
        current.update(v["calculation_id"] for v in bundle["calculation_requests"])
        if attempt == skill["attempts"][-1]:
            hashes = {v["sha256"] for v in bundle["artifact_records"]}
            for record in skill["artifact_records"]:
                path = root / gate.safe_relative(root, record["path"])
                if (not record["formal"] or not record["accepted"] or record["sha256"] not in hashes
                        or hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]):
                    raise ValueError("正式文件与当前回执不符")
            if not skill["artifact_records"] or not bundle["fact_updates"]:
                raise ValueError("最新提交缺正式文件或事实")
            return prior - current
        prior.update(current)
    return set()


def reconcile(root: Path, skills, withdraw=()):
    """Preview by default. Only withdraw named IDs absent from the latest accepted bundle."""
    with runtime.runtime_lock(root):
        try:
            manifest = gate.load_manifest(root)
            state = runtime.load_state(root)
            if (manifest["run"]["run_id"] != state["run_id"] or manifest["delivery"].get("summary")
                    or not state["work_units"] or any(u["status"] != "DONE" for u in state["work_units"])):
                raise ValueError("仅可在队列完成且尚未登记总结时核对")
            selected = {s["skill_id"]: s for s in manifest["skills"] if s["skill_id"] in skills}
            if not selected or set(selected) != set(skills):
                raise ValueError("核对单元不存在")
            candidates = {k: _ids(root, manifest, s) for k, s in selected.items()}
            ids = set(withdraw)
            archived = []
            available = {}
            for table, key in [("facts", "fact_id"), ("calculations", "calculation_id")]:
                keep = []
                for row in manifest[table]:
                    owner = row.get("skill_id")
                    rid = row[key]
                    if rid in candidates.get(owner, ()):
                        available.setdefault(owner, []).append(rid)
                        if rid in ids:
                            archived.append(row)
                            continue
                    keep.append(row)
                manifest[table] = keep
            if not ids:
                return {"status": "PREVIEW", "candidates": available}
            matched = {r.get("fact_id", r.get("calculation_id")) for r in archived}
            if matched != ids or len(archived) != len(ids) or len(ids) != len(withdraw):
                raise ValueError("不得撤回重复编号、非历史项或当前回执所含记录")
            # Do not orphan an existing judgment or an active calculation.
            refs = json.dumps([manifest.get("judgments"), manifest["calculations"], manifest["facts"]])
            if any(json.dumps(i) in refs for i in ids):
                raise ValueError("仍有生效记录引用拟撤回编号")
            record = {"at": run_store.now_iso(), "attempts": {k: s["attempts"][-1] for k, s in selected.items()},
                      "records": archived}
            manifest.setdefault("superseded_evidence", []).append(record)
            gate.save_manifest(root, manifest)
            runtime.event(root, "evidence_withdrawn", ids=sorted(ids), attempts=record["attempts"])
            return {"status": "ARCHIVED", "ids": sorted(ids)}
        except (OSError, KeyError, TypeError, ValueError) as exc:
            raise gate.GateError(f"返工证据核对失败：{exc}", 2) from exc
