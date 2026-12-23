#!/usr/bin/env python3
"""Report Audit Tool for AI Berkshire.

数据抽检工具：从研究报告中抽取15%的财务数据点，与可靠信源比对，
输出三态判决（fail-closed，证据不足时不放行）：
  PASS（准出）        全部抽检点双源核验且偏差 ≤ 1%
  INSUFFICIENT（证据不足） 空结果/样本<3/未填核验值/单一来源/两源冲突
  FAIL（打回）        任一数据点与所填全部信源不符

Zero external dependencies — uses only Python stdlib.
Requires Python >= 3.7.

工作流程（三步）：
  Step 1 — 提取数据点，随机抽样15%：
    python3 tools/report_audit.py extract --report local/reports/xxx.md --output local/audit.json

  Step 2 — 仅在清单 items 中填写两个独立发布方及其数值：
            fetched_source、fetched_value、fetched_source2、fetched_value2。

  Step 3 — 输入核验结果，输出三态判决（退出码 0/2/1）：
    python3 tools/report_audit.py verdict --report local/reports/xxx.md --results-file local/audit.json

  一步完成（仅提取+打印抽检清单，不做网络验证）：
    python3 tools/report_audit.py extract --report local/reports/xxx.md --dry-run
"""

import argparse
import contextlib
import hashlib
import io
import json
import math
import re
import secrets
import sys
from decimal import Decimal, DecimalException, localcontext
from pathlib import Path
from random import Random

if __package__:
    from .source_identity import source_identity
else:
    from source_identity import source_identity

# ---------------------------------------------------------------------------
# 数据点提取：从 Markdown 报告中识别财务数字
# ---------------------------------------------------------------------------

def _clean_num(s: str):
    """把带逗号、中文逗号的数字字符串转为 Decimal。"""
    s = s.replace(',', '').replace('，', '').strip()
    try:
        return Decimal(s)
    except DecimalException:
        return None


def _is_valid_label(label: str) -> bool:
    """判断标签是否是有意义的财务字段名，过滤噪声。"""
    label = label.strip()
    # 太短
    if len(label) < 2:
        return False
    # 纯数字或纯年份
    if re.fullmatch(r'[\d\s年季度Q]+', label):
        return False
    # 以符号/markdown标记开头
    if re.match(r'^[+\-\*#\|~\$>_`]', label):
        return False
    # 含有 markdown 粗体/代码标记
    if '**' in label or '`' in label or '__' in label:
        return False
    # 标签含有纯增速符号（如 +56%、-13% 单独作标签）
    if re.fullmatch(r'[+\-]?\d+(\.\d+)?%', label):
        return False
    # 常见无意义标签
    _SKIP = {'来源', 'sources', 'source', '说明', '注意', '备注', '数据来源',
             'n/a', '—', '-', '/', '合计', 'total', '单位', '趋势'}
    if label.lower() in _SKIP:
        return False
    return True


# 带标签的 KV 行：标签：数值 单位
_KV_LABEL_RE = re.compile(
    r'(?P<label>[\u4e00-\u9fa5A-Za-z][^\|\n：:*]{1,30})[：:]\s*[~约]?\$?'
    r'(?P<num>(?:(?<![\d,，\.])-)?[\d,，\.]+)\s*(?P<unit>亿[元美港]?元?|万亿|万[元美港]?元?|[xX倍]|%|[BMT])?'
)

# 表格单元格中的 数字+单位（负号仅在非区间语境下捕获，如 -13.5亿；"万亿"先于"万"匹配）
_CELL_NUM_RE = re.compile(
    r'[~约]?\$?((?:(?<![\d,，\.])-)?[\d,，\.]+)\s*(亿[元美港]?元?|万亿|万[元美港]?元?|[xX倍]|%|[BMT])?'
)


_ISO_DATE_RE = re.compile(r'(?<!\d)(?:19|20)\d\d-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])(?!\d)')


def _is_year_context(num_str: str, text: str, end: int) -> bool:
    """带年月日或紧跟"年"字的 19xx/20xx 是期间语境（如 "2023年约20.5亿美元"），不是待核验数据点。

    end 为数字在 text 中的结束位置；带单位的量（如 "营收2023亿元"）后跟的是单位不是"年"，
    不受此过滤影响。
    """
    cleaned = num_str.replace(',', '').replace('，', '').strip()
    return bool(_BARE_YEAR_RE.fullmatch(cleaned)) and bool(
        re.match(r'年|-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])(?!\d)', text[end:])
    )


def _table_cells(line):
    # 保留可见数值，避免域名和路径中的数字被当作财务数据。
    line = re.sub(r'\[([^\]\n]*)\]\((?:[^()\n]|\([^()\n]*\))*\)', r'\1', line)
    line = re.sub(r'<https?://[^>\s]+>', '', line)
    # 只移除行边界的分隔符。空表头和空数据格都必须占据原来的列。
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [cell.strip().strip("*_~").strip() for cell in line.split("|")]


def _parse_md_tables(lines: list) -> tuple:
    """解析 Markdown 中所有表格。

    返回 (results, year_only_cells)：results 为 (row_label, col_header, value,
    unit, lineno, raw, num_str) 列表；year_only_cells 是"整格只有年份、无真实量"
    的单元格数——年份跳过不能静默，计数交给调用方并入 stats['filtered_year']。
    """
    results = []
    year_only_cells = 0
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        # 检测表头行（含 | 且不是分隔行）
        if '|' in line and not re.match(r'^\|[\-\s\|:]+\|$', line):
            headers_raw = _table_cells(line)
            # 下一行应是分隔行
            if i + 1 < len(lines) and re.match(r'^\|[\-\s\|:]+\|$', lines[i+1].strip()):
                i += 2  # 跳过分隔行
                # 读数据行
                while i < len(lines):
                    dline = lines[i].strip()
                    if not dline or not dline.startswith('|'):
                        break
                    cells = _table_cells(dline)
                    if len(cells) < 2:
                        i += 1
                        continue
                    row_label = cells[0]
                    for col_idx, cell in enumerate(cells[1:], start=1):
                        col_header = headers_raw[col_idx] if col_idx < len(headers_raw) else f'列{col_idx}'
                        # 提取 cell 中的数字+单位；紧跟"年"的 19xx/20xx 是期间语境
                        # （如 "2023年约20.5亿美元"），跳过后取同一单元格里真正的量
                        m = None
                        # 跳过完整日期，避免只滤去年份后又取到月份或日。
                        cell, dates = _ISO_DATE_RE.subn(' ', cell)
                        saw_year = bool(dates)
                        for cand in _CELL_NUM_RE.finditer(cell):
                            if _is_year_context(cand.group(1), cell, cand.end(1)):
                                saw_year = True
                                continue
                            m = cand
                            break
                        if m:
                            val = _clean_num(m.group(1))
                            unit = (m.group(2) or '').strip()
                            if val and val.copy_abs() <= 10**15:
                                results.append((row_label, col_header, val, unit, i + 1, dline, m.group(1)))
                        elif saw_year:
                            year_only_cells += 1
                    i += 1
                continue
        i += 1
    return results, year_only_cells


# 年份型行标签（财务历史表常以年份作首列）：作期间上下文保留，不作数据丢弃
_YEAR_LABEL_RE = re.compile(r'(FY)?(19|20)\d{2}(年|财年)?(\s*[QH][1-4])?')
# 时间类列标题下的数字是期间标识，不是待核验财务数据
_TIME_HEADER_RE = re.compile(r'年份|年度|季度|日期|时间|期间')
# 定性/标识字段里的数字（建议仓位/逻辑描述/评分/股票代码等）无法从外部信源按数值核验
_QUAL_KEYWORDS = ('逻辑', '判断', '建议', '结论', '观点', '评分', '点评', '理由', '置信度', '概率',
                  '代码', '编号')
# 无单位裸年份数值（如 预测年份：2030）——仅在标签含时间语境时过滤，避免误杀真实金额
_BARE_YEAR_RE = re.compile(r'(19|20)\d{2}')
_TIME_HINT_RE = re.compile(r'年|FY|季度|日期|时间|期间')


def extract_data_points(md_text: str):
    """从 Markdown 报告中提取所有可核验的财务数据点。

    覆盖两类结构：
      1. 多列 Markdown 表格（最主要的来源）：(行标签 + 列标题) → 数值；
         年份作行标签时保留为期间上下文（如 "营收 · 2024"）
      2. 带冒号的 KV 行：标签：数值 单位

    过滤不可核验的噪声（数量计入 stats，不静默丢弃）：
      - 年份/期间数值（如 2025、2030）
      - 定性字段数字（建议仓位/逻辑/评分等，无外部信源可比对）
      - 增速/说明列数字（同比增速可推导；验算方式/来源/口径列是公式输入）

    返回 (points, stats)：
      points: list of dict {id, label, reported_value, unit, raw_text, line_number}
      stats:  {'filtered_year': int, 'filtered_qualitative': int, 'filtered_column': int}
    """
    points = []
    seen = set()
    stats = {'filtered_year': 0, 'filtered_qualitative': 0, 'filtered_column': 0}

    def _add(label, val, unit, lineno, raw, num_str=''):
        label = re.sub(r'[\*_`]+', '', label).strip()
        if not _is_valid_label(label):
            return
        if not val or val.copy_abs() > 10**15:
            return
        # 过滤纯年份/季度
        if re.fullmatch(r'(20\d{2}|Q[1-4]|\d{4}\s*Q[1-4])', label.strip()):
            return
        if any(k in label for k in _QUAL_KEYWORDS):
            stats['filtered_qualitative'] += 1
            return
        if (not unit and _BARE_YEAR_RE.fullmatch(num_str.strip())
                and _TIME_HINT_RE.search(label)):
            stats['filtered_year'] += 1
            return
        key = (label, val, unit)
        if key in seen:
            return
        seen.add(key)
        points.append({
            'id': len(points) + 1,
            'label': label,
            'reported_value': val,
            'unit': unit,
            'raw_text': raw[:120],
            'line_number': lineno,
        })

    # Unicode 负号（−/－）归一为 ASCII '-'：否则正则匹配不到符号，"−3016万"会被
    # 静默抽成 +3016——符号翻转比漏抽更危险
    md_text = md_text.replace('−', '-').replace('－', '-')
    lines = md_text.split('\n')

    # 屏蔽 ``` 代码块内容（置空行保留行号）：示例/模板表格不进抽检池
    masked = []
    in_fence = False
    for line in lines:
        if line.strip().startswith('```'):
            in_fence = not in_fence
            masked.append('')
            continue
        masked.append('' if in_fence else line)

    # --- 1. 多列表格 ---
    table_rows, year_only_cells = _parse_md_tables(masked)
    stats['filtered_year'] += year_only_cells
    for row_label, col_header, val, unit, lineno, raw, num_str in table_rows:
        header_clean = re.sub(r'[\*_`]+', '', col_header).strip()
        row_clean = re.sub(r'[\*_`]+', '', row_label).strip()
        # 时间类列（年份/日期）里的数字是期间标识，不是待核验数据
        if _TIME_HEADER_RE.search(header_clean):
            stats['filtered_year'] += 1
            continue
        # 跳过增速/说明类列标题：增速类子串匹配（覆盖"营收同比/环比增速"等变体）；
        # 验算/来源/口径只匹配列标题开头——「指标名（XX口径）」是本仓库口径标注惯例，
        # 属真实待核验指标列，子串匹配会整列误杀。跳过量计入 stats，不静默丢弃。
        if ('YOY' in header_clean.upper()
                or any(k in header_clean for k in ('同比', '环比', '增速', '涨跌',
                                                   '变化', '趋势', '说明', '备注'))
                or header_clean.startswith(('验算', '来源', '口径', '数据来源'))):
            stats['filtered_column'] += 1
            continue
        if _YEAR_LABEL_RE.fullmatch(row_clean):
            # 年份作行标签的财务历史表：年份是期间上下文，数据在各列
            if not _is_valid_label(header_clean):
                continue
            label = f"{header_clean} · {row_clean}"
        else:
            # 跳过无意义行标签
            if not _is_valid_label(row_label):
                continue
            # label = "行标签 · 列标题"（若列标题是行标签的补充）
            if col_header and col_header != row_label:
                label = f"{row_label} · {col_header}"
            else:
                label = row_label
        _add(label, val, unit, lineno, raw, num_str)

    # --- 2. KV 冒号行 ---
    for lineno, line in enumerate(masked, start=1):
        stripped = line.strip()
        if stripped.startswith('> ') or re.match(r'^#{1,6}\s', stripped):
            continue
        if '|' in stripped:
            continue  # 表格已在上面处理

        for m in _KV_LABEL_RE.finditer(stripped):
            # 与表格路径同一判据：紧跟"年"的 19xx/20xx 是期间语境，不抽为数据点
            if _is_year_context(m.group('num'), stripped, m.end('num')):
                stats['filtered_year'] += 1
                continue
            label = m.group('label')
            val = _clean_num(m.group('num'))
            unit = (m.group('unit') or '').strip()
            _add(label, val, unit, lineno, stripped, m.group('num'))

    return points, stats


def sample_points(points: list, ratio: float = 0.15, seed: int = None) -> list:
    """随机抽取 ratio 比例的数据点，最少 3 个，最多 30 个。"""
    n = max(_MIN_SAMPLE, min(30, math.ceil(len(points) * Decimal(str(ratio)))))
    n = min(n, len(points))
    rng = Random(seed)
    sampled = rng.sample(points, n)
    # 按行号排序，方便人工比对
    return sorted(sampled, key=lambda p: p['line_number'])


# ---------------------------------------------------------------------------
# 三态判决（准出/证据不足/打回）
# ---------------------------------------------------------------------------

_TOLERANCE = Decimal("0.01")
_MIN_SAMPLE = 3


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError("需提供数值")
    try:
        d = Decimal(str(value))
    except DecimalException as exc:
        raise ValueError("无效十进制数") from exc
    if not d.is_finite() or abs(d.adjusted()) > 1000:
        raise ValueError("数值非有限或超出范围")
    return d


def _compare(reported, fetched):
    """用报告值对应的上下限直接判定，避免先做除法导致边界舍入。"""
    if not reported:
        return (Decimal("Infinity"), False) if fetched else (Decimal(0), True)
    with localcontext() as ctx:
        ctx.prec = max(28, len(reported.as_tuple().digits) + 4)
        delta = abs(reported) * _TOLERANCE
        within = reported - delta <= fetched <= reported + delta
        return abs(reported - fetched) / abs(reported), within


def _percent(diff, within):
    if diff is None:
        return None
    display = f"{diff * 100:.2f}"
    # 刚超过门槛时不要让展示舍入把打回原因写成「1.00%」。
    return ">1.00" if not within and display == "1.00" else display


def render_verdict(results: list, report_name: str = "") -> dict:
    """
    根据核验结果输出三态判决（fail-closed：证据不足时不放行）。

      FAIL          任一数据点与所填全部信源不符 → 打回修正
      INSUFFICIENT  无硬失配但存在证据缺口 → 不可宣称抽检通过：
                    空结果 / 已核验点不足3个 / 有未填核验值 /
                    有单一来源数据点 / 两来源冲突待人工复核
      PASS          全部抽检点均双源核验且偏差 ≤ 1%

    results: list of dict，每项包含：
      - id, label, reported_value, unit, fetched_value, fetched_source
      - (可选) fetched_value2, fetched_source2   ← 第二来源

    返回：
      {
        'verdict': 'PASS' | 'INSUFFICIENT' | 'FAIL',
        'pass_count', 'warn_count', 'fail_count',
        'skipped_count', 'single_source_count', 'total',
        'fail_items', 'warn_items', 'insufficient_reasons',
      }
    """
    BOLD = '\033[1m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RESET = '\033[0m'

    print('=' * 70)
    print(f'{BOLD}报告数据抽检 — 三态判决（准出/证据不足/打回）{RESET}')
    if report_name:
        print(f'报告：{report_name}')
    print('=' * 70)
    print()

    fail_items = []
    warn_items = []
    single_items = []
    skipped_count = 0
    seen = set()
    reasons = []

    for item in results:
        sample_id = item.get("id") if isinstance(item, dict) else None
        if type(sample_id) is not int or sample_id <= 0:
            reasons.append("缺少有效的正整数抽检 ID")
            skipped_count += 1
            continue
        if sample_id in seen:
            reasons.append(f"抽检 ID {sample_id} 重复")
            skipped_count += 1
            continue
        seen.add(sample_id)
        label = item.get('label', '?')
        unit = item.get('unit', '')
        fetched = item.get('fetched_value')
        source = item.get('fetched_source', '?')
        fetched2 = item.get('fetched_value2')
        source2 = item.get('fetched_source2', '')

        try:
            reported = _number(item.get("reported_value"))
            fetched = _number(fetched)
            diff1, pass1 = _compare(reported, fetched)
            diff2 = pass2 = None
            if fetched2 is not None:
                fetched2 = _number(fetched2)
                diff2, pass2 = _compare(reported, fetched2)
        except ValueError as exc:
            skipped_count += 1
            reasons.append(f"抽检 ID {sample_id} 报告值或核验值缺失/无效：{exc}")
            continue

        publishers = {source_identity(source), source_identity(source2)}
        independent = len(publishers) == 2 and None not in publishers
        pct1, pct2 = _percent(diff1, pass1), _percent(diff2, pass2)
        detail = f"{source}: {fetched} (偏差 {pct1}%)"
        if diff2 is not None:
            detail += f"  |  {source2}: {fetched2} (偏差 {pct2}%)"
        record = dict(id=sample_id, label=label, reported=str(reported), unit=unit,
                      diff1_pct=pct1, diff2_pct=pct2)
        if not pass1 and not pass2:
            status = f"{RED}❌ 不通过{RESET}"
            fail_items.append(dict(record, fetched=str(fetched), source=source,
                                   fetched2=str(fetched2) if diff2 is not None else None,
                                   source2=source2, raw_text=item.get("raw_text", ""),
                                   line_number=item.get("line_number", 0)))
        elif diff2 is not None and pass1 != pass2:
            status = f"{YELLOW}⚠️ 冲突{RESET}"
            warn_items.append(record)
        elif diff2 is None or not independent:
            status = f"{YELLOW}⚠️ 缺独立来源{RESET}"
            single_items.append(record)
        else:
            status = f"{GREEN}✅ 通过{RESET}"

        print(f'  {status} [{item["id"]:>2}] {label[:35]:35s}  报告: {str(reported):>12} {unit}')
        print(f'              {" " * 38}{detail}')

    print()
    print('-' * 70)

    checked = len(results) - skipped_count
    fail_count = len(fail_items)
    warn_count = len(warn_items)
    single_count = len(single_items)
    pass_count = checked - fail_count - warn_count - single_count

    print(f'  抽检总数: {len(results)}  |  双源通过: {GREEN}{pass_count}{RESET}  |  单源: {YELLOW}{single_count}{RESET}  |  '
          f'冲突: {YELLOW}{warn_count}{RESET}  |  不通过: {RED}{fail_count}{RESET}  |  未核验: {skipped_count}')
    print()

    # --- 三态判决（fail-closed）---
    if fail_count == 0:
        if checked == 0:
            reasons.append('没有任何已核验的数据点')
        elif checked < _MIN_SAMPLE:
            reasons.append(f'已核验抽检点仅 {checked} 个（最低要求 {_MIN_SAMPLE} 个）')
        if skipped_count:
            reasons.append(f'{skipped_count} 个抽检点缺失或无效')
        if single_count:
            reasons.append(f'{single_count} 个数据点缺少两个独立信源（来源缺失或重复）')
        if warn_count:
            reasons.append(f'{warn_count} 个数据点两来源冲突（可能是 GAAP/Non-GAAP 或汇率口径差异），需人工复核')

    if fail_count > 0:
        verdict = 'FAIL'
        print(f'{BOLD}{RED}【打回】{fail_count} 个数据点核验不通过，报告需修正后重审。{RESET}')
        print()
        print(f'{BOLD}打回原因：{RESET}')
        for fi in fail_items:
            print(f'  ❌ 第 {fi["line_number"]} 行 | {fi["label"]}')
            print(f'     报告值：{fi["reported"]} {fi["unit"]}')
            print(f'     {fi["source"]}：{fi["fetched"]}  （偏差 {fi["diff1_pct"]}%）')
            if fi.get('fetched2') is not None:
                print(f'     {fi["source2"]}：{fi["fetched2"]}  （偏差 {fi["diff2_pct"]}%）')
            print(f'     原文：{fi["raw_text"][:80]}')
            print()
    elif reasons:
        verdict = 'INSUFFICIENT'
        print(f'{BOLD}{YELLOW}【证据不足】抽检未达准出标准，不可宣称"抽检通过"。缺口：{RESET}')
        for r in reasons:
            print(f'  ⚠️  {r}')
        print(f'  → 补齐核验值/第二来源后重跑 verdict。')
    else:
        verdict = 'PASS'
        print(f'{BOLD}{GREEN}【准出】全部 {pass_count} 个抽检点均通过双源核验（偏差 ≤ 1%），报告可发布。{RESET}')

    if warn_count > 0:
        print()
        print(f'{YELLOW}两源冲突明细：{RESET}')
        for wi in warn_items:
            print(f'  ⚠️  {wi["label"]}  报告:{wi["reported"]} {wi["unit"]}  偏差: {wi["diff1_pct"]}% / {wi["diff2_pct"]}%')

    print('=' * 70)

    return {
        'verdict': verdict,
        'pass_count': pass_count,
        'warn_count': warn_count,
        'fail_count': fail_count,
        'skipped_count': skipped_count,
        'single_source_count': single_count,
        'total': len(results),
        'fail_items': fail_items,
        'warn_items': warn_items,
        'insufficient_reasons': reasons if verdict == 'INSUFFICIENT' else [],
    }


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------

_SCHEMA = "report-audit/v1"


def _sample(raw, ratio, seed):
    ratio = _number(ratio)
    if not 0 < ratio <= 1 or type(seed) is not int:
        raise ValueError("抽样比例须在 (0, 1]，种子须为整数")
    points, stats = extract_data_points(raw.decode("utf-8"))
    rows = sample_points(points, ratio, seed)
    sample = {
        "schema": _SCHEMA, "report_sha256": hashlib.sha256(raw).hexdigest(),
        "seed": seed, "ratio": str(ratio), "items": rows,
    }
    # 检测误改抽样参数（不同参数也可能抽中同一批点），不充当外部签名。
    sample["sample_sha256"] = hashlib.sha256(
        json.dumps(sample, sort_keys=True, default=str).encode()).hexdigest()
    return sample, len(points), stats


def _verified_rows(raw, data):
    """从报告原始字节重建抽样。只接受核验字段的补填，行序可变。"""
    if not isinstance(data, dict) or data.get("schema") != _SCHEMA:
        raise ValueError("需要 extract 的完整清单对象，旧版数组请重新抽检")
    if data.get("report_sha256") != hashlib.sha256(raw).hexdigest():
        raise ValueError("报告版本不一致，请对当前报告重新 extract")
    sample, _, _ = _sample(raw, data.get("ratio"), data.get("seed"))
    if data.get("sample_sha256") != sample["sample_sha256"]:
        raise ValueError("抽样参数或原始清单不一致，请使用 extract 的原清单")
    expected = {row["id"]: row for row in sample["items"]}
    rows = data.get("items")
    if not isinstance(rows, list):
        raise ValueError("缺少抽检清单 items")
    for row in rows:
        key = row.get("id") if isinstance(row, dict) else None
        if type(key) is not int or key not in expected:
            raise ValueError(f"抽检 ID 无效、重复或不在原样本内：{key}")
        for field, original in expected.pop(key).items():
            actual = row.get(field)
            if field == "reported_value":
                actual = _number(actual)
            if type(actual) is not type(original) or actual != original:
                raise ValueError(f"抽检 ID {key} 的 {field} 与报告不一致")
    if expected:
        raise ValueError(f"缺少原抽检点：{sorted(expected)}")
    return rows


def _extract(args):
    raw = args.report.read_bytes()
    seed = args.seed if args.seed is not None else secrets.randbits(52)
    template, count, stats = _sample(raw, args.ratio, seed)
    rows = template["items"]
    print(f"报告数据抽检清单  {args.report}")
    print(f"总提取数据点：{count}  |  抽样比例：{Decimal(template['ratio']):.0%}  "
          f"|  抽检数量：{len(rows)}  |  随机种子：{seed}")
    print(f"已过滤年份/期间 {stats['filtered_year']}，定性字段 {stats['filtered_qualitative']}，"
          f"增速/说明列 {stats['filtered_column']}")
    print("主要覆盖表格和「标签：数值」行，正文散落数字覆盖有限。")
    for row in rows:
        print(f"{row['id']:>3}  第 {row['line_number']} 行  {row['label']}  "
              f"{row['reported_value']} {row['unit']}")
        row.update(fetched_value=None, fetched_source="", fetched_value2=None, fetched_source2="")
    if args.dry_run:
        return
    print("仅补填各项 fetched_value、fetched_source、fetched_value2、fetched_source2，使用两个独立发布方。")
    text = json.dumps(template, ensure_ascii=False, indent=2, default=str)
    if args.output:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(text + "\n")
        print(f"清单已写入 {args.output}")
    else:
        print(text)


def _verdict(args):
    try:
        text = args.results_file.read_text(encoding="utf-8") if args.results_file else args.results
        data = json.loads(text, parse_float=Decimal)
        rows = _verified_rows(args.report.read_bytes(), data)
    except (OSError, ValueError, DecimalException) as exc:
        outcome = {"verdict": "INSUFFICIENT", "insufficient_reasons": [str(exc)]}
        if not args.output_json:
            print(f"【证据不足】{exc}", file=sys.stderr)
    else:
        output = contextlib.redirect_stdout(io.StringIO()) if args.output_json else contextlib.nullcontext()
        with output:
            outcome = render_verdict(rows, str(args.report))
        outcome.update({key: data[key] for key in ("report_sha256", "sample_sha256", "seed", "ratio")})
    if args.output_json:
        print(json.dumps(outcome, ensure_ascii=False, indent=2, default=str))
    return {"PASS": 0, "FAIL": 1, "INSUFFICIENT": 2}[outcome["verdict"]]


def main():
    parser = argparse.ArgumentParser(description="报告数据抽检工具", epilog=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    ext = sub.add_parser("extract", help="提取并随机抽样")
    ext.add_argument("--report", required=True, type=Path)
    ext.add_argument("--ratio", default="0.15", help="抽样比例，默认 0.15")
    ext.add_argument("--seed", type=int, help="指定随机种子")
    output = ext.add_mutually_exclusive_group()
    output.add_argument("--dry-run", action="store_true", help="只预览")
    output.add_argument("--output", type=Path, help="新建待填 JSON 清单，不覆盖已有文件")
    vrd = sub.add_parser("verdict", help="核对报告版本、原抽检清单和双源数据")
    vrd.add_argument("--report", required=True, type=Path, help="原报告路径")
    inputs = vrd.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--results", help="补填后的完整 JSON 对象")
    inputs.add_argument("--results-file", type=Path, help="补填后的 JSON 文件路径")
    vrd.add_argument("--output-json", action="store_true", help="仅输出判决 JSON")
    args = parser.parse_args()
    if args.command == "verdict":
        return _verdict(args)
    try:
        _extract(args)
    except (OSError, ValueError, DecimalException) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
