#!/usr/bin/env python3
"""
Step 9: Overview Report Generation
生成包含 Step 0-7 结果的总览 HTML 报告，并支持 Step 9a/9b/9c 的 Prompt + Fragment + Assemble 流程。
"""

import sys
import re
import io
import json
import argparse
import base64
from pathlib import Path
from datetime import datetime

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    import markdown
    def md_to_html(text):
        return markdown.markdown(text, extensions=["tables", "fenced_code"])
except ImportError:
    def md_to_html(text):
        text = text.replace("\n", "<br>")
        return f"<div style='white-space: pre-wrap;'>{text}</div>"

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    from auto.util.scp_upload import get_scp_config, upload_via_sftp, update_remote_index
except ImportError:
    print("Warning: Could not import auto.util.scp_upload utilities.")
    def get_scp_config(): return None
    def upload_via_sftp(*args): return False
    def update_remote_index(*args): return False


def load_text(path: Path):
    if path.exists():
        try:
            return path.read_text(encoding="utf-8")
        except Exception:
            return ""
    return "*暂无数据*"


def load_json(path: Path):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def image_to_data_uri(path: Path, max_width: int = 1280, quality: int = 72):
    if not path.exists():
        return None
    try:
        raw = path.read_bytes()
        if not HAS_PIL:
            return "data:image/png;base64," + base64.b64encode(raw).decode("utf-8")
        with Image.open(path) as image:
            image = image.convert("RGB")
            if image.width > max_width:
                ratio = max_width / image.width
                image = image.resize((max_width, int(image.height * ratio)))
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=quality, optimize=True)
            return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("utf-8")
    except Exception:
        try:
            return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("utf-8")
        except Exception:
            return None


def load_content(base_path: Path, fallback_text: str = "*暂无数据*"):
    html_path = base_path.with_suffix(".html_fragment")
    md_path = base_path.with_suffix(".md")
    if html_path.exists():
        try:
            return html_path.read_text(encoding="utf-8"), False
        except Exception:
            pass
    if md_path.exists():
        try:
            return md_path.read_text(encoding="utf-8"), True
        except Exception:
            pass
    return fallback_text, True


def get_html_content(base_path: Path, fallback_text: str = "*暂无数据*"):
    content, is_md = load_content(base_path, fallback_text)
    return md_to_html(content) if is_md else content


def extract_high_priority_codes_from_md(step4_md: str):
    varieties = []
    in_high_priority_section = False
    for line in step4_md.split("\n"):
        if any(token in line for token in ["高优先级品种", "【高优推荐】", "🔴"]):
            in_high_priority_section = True
            continue
        if in_high_priority_section and line.startswith("## ") and not any(token in line for token in ["高优先级品种", "【高优推荐】", "🔴"]):
            break
        if not in_high_priority_section:
            continue
        bullet_match = re.search(r"\-\s*\*\*(.*?)\*\*\s*\((.*?)\)", line)
        if bullet_match:
            varieties.append({"code": bullet_match.group(1).upper().strip(), "name": bullet_match.group(2).strip(), "source": "step4_result"})
            continue
        if line.strip().startswith("|") and "---" not in line and "品种" not in line:
            parts = [part.strip() for part in line.split("|")]
            if len(parts) > 3:
                code = parts[1]
                name = parts[2]
                if code and len(code) <= 5:
                    varieties.append({"code": code.upper(), "name": name, "source": "step4_result"})
    return dedupe_varieties(varieties)


def dedupe_varieties(items):
    seen = set()
    result = []
    for item in items:
        code = item.get("code", "").upper().strip()
        if not code or code in seen:
            continue
        seen.add(code)
        item["code"] = code
        result.append(item)
    return result


def discover_focus_varieties(output_dir: Path):
    step_result_dir = output_dir / "step_result"
    varieties = []

    merge_data = load_json(output_dir / "step4_merge_data.json")
    priority = merge_data.get("priority", {}) if isinstance(merge_data, dict) else {}
    for level in ["high", "medium"]:
        for item in priority.get(level, []):
            code = (item.get("good_code") or item.get("code") or "").upper().strip()
            name = item.get("good_name") or item.get("name") or code
            if code:
                varieties.append({"code": code, "name": name, "source": f"step4_merge:{level}"})

    if not varieties:
        step4_md = load_text(step_result_dir / "step4_result.md")
        varieties.extend(extract_high_priority_codes_from_md(step4_md))

    if not varieties:
        step5_dir = output_dir / "step5"
        if step5_dir.exists():
            for directory in sorted(step5_dir.iterdir()):
                if not directory.is_dir():
                    continue
                analysis = load_json(directory / "analysis.json")
                code = directory.name.upper()
                name = analysis.get("tech", {}).get("name") or analysis.get("code") or code
                varieties.append({"code": code, "name": name, "source": "step5_dir"})

    if not varieties:
        step7_md = load_text(step_result_dir / "step7_result.md")
        for match in re.finditer(r"^##\s+(.+?)\s+\(([A-Z]{1,5})\)", step7_md, re.MULTILINE):
            name, code = match.group(1).strip(), match.group(2).strip().upper()
            varieties.append({"code": code, "name": name, "source": "step7"})

    return dedupe_varieties(varieties)


def extract_trading_plan(step7_md: str, code: str):
    lines = step7_md.split("\n")
    plan_lines = []
    capturing = False
    pattern = re.compile(rf"##.*[\( ]{re.escape(code)}[0-9]*[\) ].*", re.IGNORECASE)
    for line in lines:
        if line.startswith("## ") and (pattern.search(line) or (f" {code} " in line.upper()) or (f"({code})" in line.upper())):
            capturing = True
            continue
        if capturing and line.startswith("## "):
            break
        if capturing:
            plan_lines.append(line)
    return "\n".join(plan_lines).strip()


def extract_substep_findings(variety_info, output_dir: Path):
    code = variety_info["code"]
    name = variety_info["name"]
    step_result_dir = output_dir / "step_result"
    findings = []
    files_to_check = {
        "新闻面 (Step 4a)": step_result_dir / "step4a_result.md",
        "技术面 (Step 4b)": step_result_dir / "step4b_result.md",
        "期权面 (Step 4c)": step_result_dir / "step4c_result.md",
        "情绪面 (Step 4d)": step_result_dir / "step4d_result.md",
    }
    prefixes = ["沪", "大", "郑", "广", "中", "INE"]
    name_variants = [name] + [f"{prefix}{name}" for prefix in prefixes]
    search_patterns = [f"({code})", f"**{code}**", f" {code} ", f"| {code} |", f"|{code}|", *name_variants]
    for subtitle, path in files_to_check.items():
        if not path.exists():
            continue
        content = load_text(path)
        relevant_lines = []
        for line in content.split("\n"):
            if line.startswith("#") or not line.strip() or "---" in line or "排名" in line or "品种" in line:
                continue
            if any(pattern.upper() in line.upper() for pattern in search_patterns):
                clean_line = line.strip()
                if clean_line.startswith("|"):
                    parts = [part.strip() for part in clean_line.split("|") if part.strip()]
                    clean_line = " | ".join(parts)
                elif clean_line.startswith("-"):
                    clean_line = clean_line[1:].strip()
                if clean_line and clean_line not in relevant_lines:
                    relevant_lines.append(clean_line)
        if relevant_lines:
            findings.append(f"**{subtitle}**:")
            findings.extend(f"- {line}" for line in relevant_lines[:5])
            findings.append("")
    if not findings:
        return f"*未在 Step 4 细分筛查中找到该品种 ({code}/{name}) 的突出信号。*"
    return "\n".join(findings).strip()


def parse_wyckoff_report(report_md: str):
    phase = "未识别"
    phase_match = re.search(r"###\s*2\.\s*当前阶段判断\s*\n\s*\n\*\*(.*?)\*\*", report_md, re.S)
    if phase_match:
        phase = phase_match.group(1).strip()

    events = []
    in_table = False
    for line in report_md.splitlines():
        if "关键威科夫事件" in line:
            in_table = True
            continue
        if in_table:
            if line.startswith("### "):
                break
            if line.strip().startswith("|") and "---" not in line and "事件代码" not in line:
                parts = [part.strip() for part in line.strip().split("|") if part.strip()]
                if len(parts) >= 5:
                    events.append({
                        "date": parts[0],
                        "event_code": parts[1],
                        "event_name": parts[2],
                        "price": parts[3],
                        "description": parts[4],
                    })
    return {"phase": phase, "events": events}


def infer_wyckoff_interpretation(phase: str, events):
    phase_text = phase or "未识别"
    if "派发" in phase_text:
        stage = "派发阶段"
        meaning = "价格仍可能维持高位震荡，但主力更可能借高波动制造分歧、分批出货，而不是单纯继续吸货。"
        outlook = "下一步重点观察是否出现 UT/UTAD 后的回落或 SOW 弱势信号；若跌破区间支撑且放量，派发向下确认概率上升。"
    elif "吸筹" in phase_text:
        stage = "吸筹阶段"
        meaning = "市场更像在低位完成换手，主力意图偏向吸货与测试抛压。"
        outlook = "重点观察 Spring、SOS、LPS 是否依次出现；若放量上破区间并回踩不破，吸筹进入上攻阶段的概率提升。"
    elif "Phase D" in phase_text or "趋势确立" in phase_text:
        stage = "趋势推进阶段"
        meaning = "结构已从整理过渡到方向性推进，主力意图偏向顺势拉抬或顺势压低，而非纯区间洗盘。"
        outlook = "重点观察趋势延续时的量价配合；若价格创新高/新低但量能衰减，需要提防末端衰竭。"
    elif "Phase C" in phase_text or "测试" in phase_text:
        stage = "测试阶段"
        meaning = "市场正在验证此前区间结构是否有效，主力意图偏向确认突破/跌破的可靠性。"
        outlook = "下一步关注测试后的跟随方向：若测试成功并放量脱离区间，则趋势确立；若失败，则回到震荡。"
    elif "Phase A" in phase_text:
        stage = "初始转折阶段"
        meaning = "市场可能刚结束前一轮单边趋势，主力正在尝试停止原趋势并建立新的区间平衡。"
        outlook = "下一步要等更明确的 ST、SOS、LPS 或 UT、SOW 信号，当前更适合跟踪而非重仓预判。"
    elif "下降趋势" in phase_text:
        stage = "下跌趋势"
        meaning = "结构仍偏空，主力意图更像顺势压制价格。"
        outlook = "若后续缺少放量止跌与 Spring 类信号，趋势性弱势大概率延续。"
    else:
        stage = phase_text
        meaning = "当前结构可识别度一般，需要结合更多量价与事件确认。"
        outlook = "下一步关键在于等待新的事件信号和量价确认。"

    event_text = "、".join([f"{item['event_code']}({item['event_name']})" for item in events[:5]]) if events else "暂未提取到明确事件"
    volume_hint = "；".join([item["description"] for item in events[:3]]) if events else "报告中未提供足够的量价事件描述，需要结合图表继续核对成交量是否在关键突破/跌破点同步放大。"
    return {
        "stage": stage,
        "meaning": meaning,
        "outlook": outlook,
        "event_text": event_text,
        "volume_hint": volume_hint,
    }


def extract_poly_highlights(poly_md: str):
    if not poly_md or poly_md == "*暂无数据*":
        return "暂无 Polymarket 摘要。"
    plain = re.sub(r"<[^>]+>", " ", poly_md)
    plain = re.sub(r"\s+", " ", plain).strip()
    return plain[:280] + ("..." if len(plain) > 280 else "")

def html_escape(value):
    value = "" if value is None else str(value)
    return (value.replace("&", "&amp;")
                 .replace("<", "&lt;")
                 .replace(">", "&gt;")
                 .replace('"', '&quot;'))

def strip_basic_markdown(value):
    value = "" if value is None else str(value)
    value = re.sub(r"\*\*(.*?)\*\*", r"\1", value)
    value = re.sub(r"__(.*?)__", r"\1", value)
    value = re.sub(r"\*(.*?)\*", r"\1", value)
    value = re.sub(r"_(.*?)_", r"\1", value)
    value = re.sub(r"`(.*?)`", r"\1", value)
    return value.strip()


def render_simple_list(items):
    safe_items = [item for item in items if item]
    if not safe_items:
        return '<p class="mb-0 text-muted">暂无数据。</p>'
    return '<ul class="mb-0">' + ''.join([f"<li>{html_escape(strip_basic_markdown(item))}</li>" for item in safe_items]) + '</ul>'


def render_findings_html(findings_md: str):
    if not findings_md or findings_md == '*暂无数据*':
        return '<p class="mb-0 text-muted">暂无多维信号摘要。</p>'

    sections = []
    current_title = None
    current_items = []

    for raw_line in findings_md.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        title_match = re.match(r"^\*\*(.*?)\*\*:\s*$", line)
        if title_match:
            if current_title:
                sections.append((current_title, current_items))
            current_title = strip_basic_markdown(title_match.group(1))
            current_items = []
            continue
        if line.startswith('- '):
            current_items.append(strip_basic_markdown(line[2:].strip()))
            continue
        current_items.append(strip_basic_markdown(line))

    if current_title:
        sections.append((current_title, current_items))

    if not sections:
        return render_simple_list([strip_basic_markdown(line) for line in findings_md.splitlines() if line.strip()])

    blocks = []
    for title, items in sections:
        if '新闻面' in title:
            continue
        items_html = ''.join([f'<li>{html_escape(item)}</li>' for item in items]) if items else '<li>暂无补充。</li>'
        blocks.append(
            f'<div class="mb-3">'
            f'<div class="small text-muted mb-1">{html_escape(title)}</div>'
            f'<ul class="mb-0">{items_html}</ul>'
            f'</div>'
        )
    return ''.join(blocks)


def render_poly_html(poly_md: str):
    if not poly_md or poly_md == '*暂无数据*':
        return '<p class="mb-0 text-muted">暂无预测市场补充。</p>'

    plain = re.sub(r'<[^>]+>', ' ', poly_md)
    plain = re.sub(r'\s+', ' ', plain)

    bullish_count = len(re.findall(r'看涨\(Yes\)\s*(\d+%)', plain))
    bearish_count = len(re.findall(r'看跌\(No\)\s*(\d+%)', plain))
    insider_flag = '高度疑似内幕' in plain
    geo_flag = any(keyword in plain for keyword in ['Iran', 'Iraq', 'Russia', 'Ukraine', '地缘', '停火'])

    summary_parts = []
    if 'Crude Oil (CL)' in plain or '原油' in plain:
        summary_parts.append('预测市场对原油相关合约的关注度很高，主线仍围绕油价上破、供给扰动和地缘升级展开。')
    elif 'Silver (SI)' in plain or '白银' in plain:
        summary_parts.append('预测市场对白银的交易仍以风险对冲和价格上破预期为主，但对极端目标价并未完全定价。')
    else:
        summary_parts.append('预测市场对该品种存在相关交易线索，但核心仍是通过宏观与地缘事件映射价格预期。')

    if insider_flag:
        summary_parts.append('部分合约出现异常订单失衡或大额挂单，说明短线情绪和事件博弈色彩较强。')
    if geo_flag:
        summary_parts.append('相关预测与地缘事件高度耦合，意味着该品种价格更容易受 headline 驱动而非平稳基本面主导。')
    if bullish_count and bearish_count:
        summary_parts.append('整体上，市场更关注方向性突破与风险对冲，而不是窄幅震荡。')

    final_text = ' '.join(summary_parts)
    return f'<p class="mb-0">{html_escape(final_text)}</p>'


def render_plan_html(plan_md: str):
    if not plan_md:
        return '<p class="mb-0 text-muted">暂无单独交易计划，建议等待下一步确认信号后再决定追随或回避。</p>'

    blocks = []
    list_items = []

    def flush_list():
        nonlocal list_items
        if list_items:
            blocks.append('<ul class="mb-3">' + ''.join([f"<li>{html_escape(strip_basic_markdown(item))}</li>" for item in list_items]) + '</ul>')
            list_items = []

    for raw_line in plan_md.splitlines():
        line = raw_line.strip()
        if not line or line == '---':
            continue
        if line.startswith('### '):
            flush_list()
            blocks.append(f'<h5 class="mt-3 mb-2">{html_escape(strip_basic_markdown(line[4:]))}</h5>')
            continue
        if line.startswith('- '):
            item_text = strip_basic_markdown(line[2:].strip())
            if item_text == '(未找到该品种的 Step 5 Agent 报告)':
                item_text = '等待更多共振信号确认后再执行，优先轻仓、严格风控。'
            list_items.append(item_text)
            continue
        flush_list()
        blocks.append(f'<p class="mb-2">{html_escape(strip_basic_markdown(line))}</p>')

    flush_list()
    return ''.join(blocks) if blocks else '<p class="mb-0 text-muted">暂无单独交易计划。</p>'


def build_multisource_summary_html(item, output_dir: Path):
    code = item['code']
    analysis = load_json(output_dir / 'step5' / code / 'analysis.json')
    tech = analysis.get('tech', {}) if isinstance(analysis, dict) else {}
    option = analysis.get('option', {}) if isinstance(analysis, dict) else {}
    chain = analysis.get('chain', {}) if isinstance(analysis, dict) else {}
    news_items = []
    if isinstance(analysis, dict):
        news_items = [strip_basic_markdown((n.get('title') or n.get('content') or '').replace('## ', '').strip()) for n in analysis.get('news', {}).get('news', [])[:5]]
    findings = extract_substep_findings(item, output_dir)
    poly_md = load_text(output_dir / 'step_result' / f"step5d_{code}_poly_result.md")

    rows = [
        ('技术方向', tech.get('signal', 'N/A')),
        ('技术评分', tech.get('score', 'N/A')),
        ('当前价格', tech.get('price', 'N/A')),
        ('期权信号', option.get('signal', 'N/A')),
        ('平均IV', option.get('avg_iv', 'N/A')),
        ('板块共振', chain.get('resonance', 'N/A')),
    ]
    table_rows = ''.join([f"<tr><th>{html_escape(k)}</th><td>{html_escape(v)}</td></tr>" for k, v in rows])

    return f"""
        <div class="card border-0 shadow-sm mb-3">
          <div class="card-body">
            <h4 class="mb-3">原始分析总览</h4>
            <table class="table table-sm table-hover mb-0"><tbody>{table_rows}</tbody></table>
          </div>
        </div>
        <div class="card border-0 shadow-sm mb-3">
          <div class="card-body">
            <h4 class="mb-3">驱动与关注点</h4>
            <div class="mb-2 text-muted small">Step 4 / Step 5 多维信号</div>
            <div class="small mb-3">{render_findings_html(findings)}</div>
          </div>
        </div>
        <div class="card border-0 shadow-sm mb-3">
          <div class="card-body">
            <h4 class="mb-3">预测市场补充</h4>
            {render_poly_html(poly_md)}
          </div>
        </div>
    """


def build_variety_prompt(item, output_dir: Path, step1_md: str, step7_md: str):
    code = item["code"]
    name = item["name"]
    step_result_dir = output_dir / "step_result"
    findings = extract_substep_findings(item, output_dir)
    poly_md = load_text(step_result_dir / f"step5d_{code}_poly_result.md")
    wyckoff_md = load_text(output_dir / f"step4e_{code}_report.md")
    trading_plan = extract_trading_plan(step7_md, code) or "暂无单独计划。"
    analysis = load_json(output_dir / "step5" / code / "analysis.json")
    tech = analysis.get("tech", {}) if isinstance(analysis, dict) else {}
    option = analysis.get("option", {}) if isinstance(analysis, dict) else {}

    return f"""# Step 9: {name} ({code}) 深度分析提示词

请基于当日 Step 1 至 Step 8 的真实输出，为该品种撰写 `step_result/step9_{code}_result.html_fragment`。
禁止把品种写死成固定示例；当前品种来自当日流水线动态筛选结果。

## 一、可用输入来源
- Step 1 预测市场摘要
- Step 4 多维筛选信号
- Step 5 单品种分析结果
- Step 7 交易计划
- Step 4e 威科夫详细报告与图表

## 二、Step 4 共振信号
{findings}

## 三、Step 5 关键信息
- 技术方向: {tech.get('signal', 'N/A')}
- 技术评分: {tech.get('score', 'N/A')}
- 当前价格: {tech.get('price', 'N/A')}
- 期权信号: {option.get('signal', 'N/A')}
- 平均IV: {option.get('avg_iv', 'N/A')}

## 四、Polymarket 摘要
{extract_poly_highlights(poly_md)}

## 五、对应品种交易计划 (Step 7)
{trading_plan}

## 六、对应品种威科夫报告
{wyckoff_md}

## 七、必须包含的威科夫深度解读
请在 HTML 片段中，至少包含以下三个小节，并直接给出结论：

### 【观察】
- 当前处于威科夫的哪个阶段（吸筹/派发/上涨/下跌）？
- 关键事件（SC / AR / ST / Spring / UTAD / SOW 等）是否出现？
- 成交量与价格的配合关系如何？

### 【解读】
- 当前阶段的市场含义是什么？
- 主力资金的意图是什么（吸货 / 出货 / 洗盘）？

### 【预期】
- 下一步最可能演变到什么阶段？
- 关键确认信号是什么？

## 八、输出要求
- 输出必须是可直接嵌入的 HTML 片段，不要输出完整 HTML 文档。
- 不要只罗列原始数据，要输出“结论 + 风险 + 执行建议”。
- 建议结构：结论摘要 → 威科夫观察/解读/预期 → 风险点 → 执行建议。
"""


def build_fragment_prompt(step0_md, step1_md, step2_md, step3_md, step6_md, step7_md, focus_varieties):
    variety_text = "\n".join([f"- {item['code']} ({item['name']}) ← 来源: {item.get('source', 'unknown')}" for item in focus_varieties]) or "- 暂未发现重点品种"
    return f"""# Step 9: HTML 片段转换提示词

请将以下步骤结果转换为更适合最终总览报告展示的 **HTML 片段**。
注意：不要输出完整 HTML 文档，只输出可直接嵌入的主体内容。

## 重点品种来源
以下重点品种必须从当日流水线结果动态读取，不能手写固定示例：
{variety_text}

## 转换要求
- 所有标题、标签、说明优先使用中文。
- 表格使用 `<table class=\"table table-sm table-hover\">`。
- 列表使用 `<ul>` / `<ol>`，尽量压缩冗余空行。
- 对“待填写”“Prompt Available”“Report Pending”等占位内容，优先转写成简洁结论，避免原样暴露在最终报告中。
- 品种 HTML 片段必须包含对应威科夫深度解读：**观察 / 解读 / 预期**。

## 待处理文件
1. `step0_result.md` → `step0_result.html_fragment`
2. `step1_result.md` → `step1_result.html_fragment`
3. `step2_result.md` → `step2_result.html_fragment`
4. `step3_result.md` → `step3_result.html_fragment`
5. `step6_result.md` → `step6_result.html_fragment`
6. `step7_result.md` → `step7_result.html_fragment`
7. 重点品种深度分析 → `step9_{{CODE}}_result.html_fragment`
8. 宏观预测 → `step9_macro_result.html_fragment`

---
### Step 0
{step0_md}

### Step 1
{step1_md}

### Step 2
{step2_md}

### Step 3
{step3_md}

### Step 6
{step6_md}

### Step 7
{step7_md}
"""


def generate_prompts(output_dir: Path, focus_varieties, step0_md, step1_md, step2_md, step3_md, step6_md, step7_md):
    step_result_dir = output_dir / "step_result"
    (step_result_dir / "step9_html_fragments_prompt.md").write_text(
        build_fragment_prompt(step0_md, step1_md, step2_md, step3_md, step6_md, step7_md, focus_varieties),
        encoding="utf-8",
    )
    print(f"✅ Generated fragments prompt: {step_result_dir / 'step9_html_fragments_prompt.md'}")

    for item in focus_varieties:
        code = item["code"]
        (step_result_dir / f"step9_{code}_prompt.md").write_text(
            build_variety_prompt(item, output_dir, step1_md, step7_md),
            encoding="utf-8",
        )
        print(f"✅ Generated variety prompt: {step_result_dir / f'step9_{code}_prompt.md'}")

    (step_result_dir / "step9_macro_prompt.md").write_text(
        f"""# Step 9: 宏观走向预测提示词 (HTML 版)

请结合 Step 0-3、Step 1 Polymarket 与重点品种表现，撰写【宏观走向预测及影响预警】的 HTML 片段。
结果保存到 `step_result/step9_macro_result.html_fragment`。

## Step 0
{step0_md}

## Step 1
{step1_md}

## Step 2
{step2_md}

## Step 3
{step3_md}
""",
        encoding="utf-8",
    )
    print(f"✅ Generated macro prompt: {step_result_dir / 'step9_macro_prompt.md'}")


def build_section(title: str, html_body: str, accent: str = "#4a6fa5"):
    return f"""
        <div class="section-card" style="border-top-color: {accent};">
            <h2 class="section-title">{title}</h2>
            <div class="html-fragment-body">{html_body}</div>
        </div>
    """


def build_wyckoff_fallback_html(item, output_dir: Path, step7_md: str):
    code = item["code"]
    plan_md = extract_trading_plan(step7_md, code)
    wyckoff_md = load_text(output_dir / f"step4e_{code}_report.md")
    parsed = parse_wyckoff_report(wyckoff_md)
    interpretation = infer_wyckoff_interpretation(parsed["phase"], parsed["events"])
    event_lines = "".join([
        f"<li>{html_escape(event['date'])}：{html_escape(event['event_code'])} / {html_escape(event['event_name'])}，价格 {html_escape(event['price'])}，{html_escape(event['description'])}</li>"
        for event in parsed["events"][:5]
    ]) or "<li>未在报告中提取到明确事件表。</li>"
    multisource_html = build_multisource_summary_html(item, output_dir)
    return f"""
        {multisource_html}
        <div class="card border-0 shadow-sm mb-3">
          <div class="card-body">
            <h4 class="mb-3">威科夫结论摘要</h4>
            <p class="mb-0">在保留原有新闻、技术、期权、情绪与预测市场分析的基础上，进一步引入威科夫结构来定义当前所处阶段、主力意图与下一步确认信号。</p>
          </div>
        </div>
        <div class="card border-0 shadow-sm mb-3">
          <div class="card-body">
            <h4 class="mb-3">【观察】</h4>
            <ul class="mb-2">
              <li>当前阶段：<strong>{html_escape(parsed['phase'])}</strong>（归类为：{html_escape(interpretation['stage'])}）。</li>
              <li>关键事件：{html_escape(interpretation['event_text'])}。</li>
              <li>量价配合：{html_escape(interpretation['volume_hint'])}</li>
            </ul>
            <ul class="mb-0">{event_lines}</ul>
          </div>
        </div>
        <div class="card border-0 shadow-sm mb-3">
          <div class="card-body">
            <h4 class="mb-3">【解读】</h4>
            <p class="mb-0">{html_escape(interpretation['meaning'])}</p>
          </div>
        </div>
        <div class="card border-0 shadow-sm mb-3">
          <div class="card-body">
            <h4 class="mb-3">【预期】</h4>
            <p class="mb-0">{html_escape(interpretation['outlook'])}</p>
          </div>
        </div>
        <div class="card border-0 shadow-sm">
          <div class="card-body">
            <h4 class="mb-3">执行建议</h4>
            {render_plan_html(plan_md)}
          </div>
        </div>
    """


def generate_overview(output_dir: Path, mode: str = "assemble"):
    step_result_dir = output_dir / "step_result"
    focus_varieties = discover_focus_varieties(output_dir)

    step0_md = load_text(step_result_dir / "step0_result.md")
    step1_md = load_text(step_result_dir / "step1_result.md")
    step2_md = load_text(step_result_dir / "step2_result.md")
    step3_md = load_text(step_result_dir / "step3_result.md")
    step6_md = load_text(step_result_dir / "step6_result.md")
    step7_md = load_text(step_result_dir / "step7_result.md")

    if mode == "prompt":
        generate_prompts(output_dir, focus_varieties, step0_md, step1_md, step2_md, step3_md, step6_md, step7_md)
        return

    date_str = output_dir.name.replace("_review", "")
    try:
        display_date = datetime.strptime(date_str, "%Y%m%d").strftime("%Y-%m-%d")
    except Exception:
        display_date = datetime.now().strftime("%Y-%m-%d")

    html_content = f"""
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>每日期货全局复盘与前瞻 - {display_date}</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background-color: #f8f9fa; font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif; color: #333; }}
            .container {{ max-width: 1040px; margin: 0 auto; padding: 30px 15px; }}
            .header-banner {{ background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); color: white; padding: 40px 30px; border-radius: 12px; margin-bottom: 30px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }}
            .header-banner h1 {{ font-weight: 700; font-size: 2.2rem; margin-bottom: 5px; }}
            .section-card {{ background: white; border-radius: 10px; padding: 25px; margin-bottom: 25px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); border-top: 4px solid #4a6fa5; }}
            .section-title {{ font-size: 1.3rem; font-weight: 700; color: #2c3e50; margin-bottom: 20px; padding-bottom: 10px; border-bottom: 1px solid #eee; }}
            .summary-note {{ background: #eef4ff; border-left: 4px solid #2a5298; padding: 14px 16px; border-radius: 6px; margin-bottom: 24px; }}
            .html-fragment-body table {{ width: 100%; margin-bottom: 1rem; color: #212529; border-collapse: collapse; }}
            .html-fragment-body th, .html-fragment-body td {{ padding: 0.5rem; border: 1px solid #dee2e6; vertical-align: top; }}
            .html-fragment-body th {{ background: #f8f9fa; font-weight: 600; text-align: inherit; }}
            .html-fragment-body ul, .html-fragment-body ol {{ padding-left: 1.5rem; }}
            .html-fragment-body blockquote {{ border-left: 4px solid #dee2e6; padding-left: 1rem; color: #6c757d; }}
            .wyckoff-container {{ text-align: center; margin: 18px 0 22px; background: #f8f9fa; padding: 10px; border-radius: 8px; border: 1px solid #e9ecef; }}
            .wyckoff-img {{ max-width: 100%; height: auto; border-radius: 4px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }}
            .prediction-box {{ background: #fff8e1; border-left: 5px solid #ffc107; padding: 20px; border-radius: 0 8px 8px 0; }}
            .code-badge {{ display: inline-block; padding: 4px 10px; background: #e9ecef; color: #495057; border-radius: 6px; font-family: monospace; font-weight: bold; }}
        </style>
    </head>
    <body>
    <div class="container">
        <div class="header-banner">
            <h1>🌍 每日期货全局复盘与前瞻</h1>
            <p>日期：{display_date} ｜ 自动分析流水线 Step 9</p>
        </div>
        <div class="summary-note">
            本报告中的重点品种由当日流水线动态识别，优先来源于 Step 4 合并结果，并可回退到 Step 5 / Step 7 的实际输出；不允许写死固定代码示例。
        </div>
    """

    html_content += build_section("📊 全球宏观与大类资产", get_html_content(step_result_dir / "step0_result"))
    html_content += build_section("🔮 预测市场与聪明钱线索", get_html_content(step_result_dir / "step1_result"), "#7b5cff")
    html_content += build_section("📈 当前盘面与市场情绪", get_html_content(step_result_dir / "step2_result"), "#00a3a3")
    html_content += build_section("🔥 板块轮动与资金流向", get_html_content(step_result_dir / "step3_result"), "#ff7f50")

    html_content += """
        <div class="section-card" style="border-top-color: #e74c3c;">
            <h2 class="section-title">🎯 重点跟进品种推演</h2>
            <p class="text-muted mb-4 small">品种列表来自当日流水线动态输出；若缺少人工 HTML 片段，则自动回退到含威科夫【观察 / 解读 / 预期】的结构化解读。</p>
    """

    if not focus_varieties:
        html_content += "<div class='alert alert-light'>今日无重点品种。</div>"

    for item in focus_varieties:
        code = item["code"]
        name = item["name"]
        result_content, is_md = load_content(step_result_dir / f"step9_{code}_result")
        variety_html = md_to_html(result_content) if (result_content != "*暂无数据*" and is_md) else result_content
        if result_content == "*暂无数据*":
            variety_html = build_wyckoff_fallback_html(item, output_dir, step7_md)

        html_content += f"""
            <div class="mb-5 pb-3 border-bottom">
                <div class="d-flex align-items-center mb-3">
                    <span class="code-badge me-2">{code}</span>
                    <span class="fs-5 fw-bold">{name} 深度策略推演</span>
                    <span class="ms-2 small text-muted">来源：{item.get('source', 'unknown')}</span>
                </div>
        """
        data_uri = image_to_data_uri(output_dir / f"step4e_{code}_wyckoff.png")
        if data_uri:
            html_content += f"""
                <div class="wyckoff-container">
                    <img src="{data_uri}" class="wyckoff-img" alt="{code} 威科夫图" loading="lazy">
                </div>
            """
        html_content += f"""
                <div class="html-fragment-body">{variety_html}</div>
            </div>
        """

    html_content += "</div>"
    html_content += build_section("💼 持仓复盘", get_html_content(step_result_dir / "step6_result"), "#5c940d")
    html_content += build_section("🧭 明日交易计划", get_html_content(step_result_dir / "step7_result"), "#6f42c1")
    html_content += f"""
        <div class="section-card prediction-box" style="border-top: none;">
            <h2 class="section-title text-warning" style="border-bottom-color: #ffe082;">🔮 宏观走向预测及影响预警</h2>
            <div class="html-fragment-body">{get_html_content(step_result_dir / 'step9_macro_result', '*等待预测生成...*')}</div>
        </div>
    """
    html_content += "</div></body></html>"

    out_filename = f"{date_str}_overview.html"
    out_path = output_dir / out_filename
    out_path.write_text(html_content, encoding="utf-8")
    print(f"✅ Overview Report assembled: {out_path}")

    config = get_scp_config()
    if config and upload_via_sftp(str(out_path), out_filename, config):
        update_remote_index(out_filename, f"全局深度复盘报告 - {display_date}", config)
        print(f"🎉 Uploaded to https://www.bitstripe.cn/files/{out_filename}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True, help="Directory containing review output")
    parser.add_argument("--mode", choices=["prompt", "assemble"], default="assemble", help="Mode: prompt or assemble")
    args = parser.parse_args()
    target_dir = PROJECT_ROOT / args.dir
    if not target_dir.exists():
        print(f"Error: {target_dir} not found.")
        sys.exit(1)
    generate_overview(target_dir, mode=args.mode)
