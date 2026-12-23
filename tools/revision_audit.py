"""Replay documented report corrections against two immutable sets of reports."""
import argparse
import hashlib
import json
import re
from decimal import Decimal, DecimalException, ROUND_HALF_UP
from pathlib import Path

if __package__:
    from .financial_rigor import _calc_eval
else:
    from financial_rigor import _calc_eval


def _read(root, name):
    if not isinstance(name, str) or Path(name).is_absolute():
        raise ValueError("报告应使用相对路径")
    path = (root / name).resolve()
    if root.resolve() not in path.parents or path.suffix != ".md":
        raise ValueError("报告必须是目录内的 Markdown 文件")
    raw = path.read_bytes()
    return raw.decode("utf-8"), hashlib.sha256(raw).hexdigest()


def _lines(text, quotes):
    if not isinstance(quotes, list) or not quotes:
        raise ValueError("缺少核查原文")
    result = []
    for quote in quotes:
        if not isinstance(quote, str) or not quote.strip() or "\n" in quote:
            raise ValueError("证据应为单行非空原文")
        result.append([n for n, line in enumerate(text.splitlines(), 1) if quote in line])
    return result


def _calculate(check, quotes):
    value = check["display"]
    if not re.fullmatch(r"-?\d+(?:\.\d+)?", value):
        raise ValueError("展示值须为十进制字符串")
    expr = check["expr"]
    if len(expr) > 512 or not re.fullmatch(r"[0-9+*/. ()-]+", expr) or "**" in expr:
        raise ValueError("复算只接受四则运算")
    actual, _, error = _calc_eval(expr)
    if error or not actual.is_finite():
        raise ValueError("复算失败")
    label = check["quote"]
    if label not in quotes or not re.search(r"(?<![0-9.−-])" + re.escape(value) + r"(?![0-9.])", label):
        raise ValueError("展示值不在对应修订引文中")
    expected = Decimal(value)
    return {"expr": expr, "display": value, "actual": str(actual),
            "matches": actual.quantize(expected, rounding=ROUND_HALF_UP) == expected}


def _facts(root, name, digest, requests, forbidden):
    """Bind asserted fields to the accepted report and its owning skill."""
    if not isinstance(requests, dict) or not requests:
        raise ValueError("账本复核须按事实编号列出预期字段")
    manifest = (root / "evidence/00-analysis-manifest.json").resolve()
    if root.resolve() not in manifest.parents:
        raise ValueError("账本不在运行目录内")
    data = json.loads(manifest.read_bytes())
    owners = [skill["skill_id"] for skill in data["skills"]
              for row in skill.get("artifact_records", [])
              if row.get("path") == name and row.get("sha256") == digest
              and row.get("formal") is True and row.get("accepted") is True]
    results = {}
    for key, spec in requests.items():
        if (not isinstance(spec, dict) or not spec or not key.strip()
                or not set(spec) <= {"field", "period", "scope", "unit", "value"}
                or any(not isinstance(v, str) or not v.strip() for v in spec.values())):
            raise ValueError("事实复核只接受非空的字段、期间、范围、单位或数值字符串")
        rows = [f for f in data["facts"] if f["fact_id"] == key]
        bound = len(owners) == len(rows) == 1 and rows[0]["skill_id"] == owners[0]
        results[key] = bound and all(rows[0].get(k) is not None and str(rows[0][k]) == v
                                     for k, v in spec.items())
        if results[key] and forbidden:
            results[key] = not any(_lines(json.dumps(rows[0], ensure_ascii=False), forbidden))
    return results


def verify(before, after, plan):
    """Require a failing baseline, removed assertions and positive replacement evidence."""
    issues = plan["issues"]
    if not isinstance(issues, list) or not issues:
        raise ValueError("修订清单为空")
    results = {}
    for item in issues:
        key = item["id"]
        if not isinstance(key, str) or not key.strip() or key in results:
            raise ValueError("修订编号为空或重复")
        name = item["report"]
        old, baseline = _read(before, name)
        new, digest = _read(after, name)
        if baseline != item["baseline_sha256"]:
            raise ValueError(f"{key} 原稿摘要不符")
        original = _lines(old, item["remove"])
        remaining = _lines(new, item["remove"])
        evidence = _lines(new, item["require"])
        forbidden = item.get("forbid", [])
        conflicts = _lines(new, forbidden) if "forbid" in item else []
        calculations = item.get("calculations", [])
        if not isinstance(calculations, list):
            raise ValueError("计算项应为列表")
        checks = [_calculate(c, item["require"]) for c in calculations]
        passed = all(original) and not any(remaining) and all(evidence) and all(c["matches"] for c in checks)
        facts = _facts(after, name, digest, item["facts"], forbidden) if "facts" in item else {}
        passed = passed and not any(conflicts) and all(facts.values())
        results[key] = dict(report=name, sha256=digest, baseline_lines=original, facts=facts,
                            remaining=remaining, forbidden_lines=conflicts, evidence_lines=evidence, calculations=checks,
                            status="PASS" if passed else "FAIL")
    return {"status": "PASS" if all(r["status"] == "PASS" for r in results.values()) else "FAIL",
            "issues": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("before", "after", "plan"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    try:
        result = verify(args.before, args.after, json.loads(args.plan.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError, DecimalException) as exc:
        print(json.dumps({"status": "INVALID", "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
